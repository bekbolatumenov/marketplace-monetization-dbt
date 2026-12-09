"""Generate deterministic synthetic two-sided marketplace data (ServiceHub) in DuckDB."""

from __future__ import annotations

from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

SEED = 42
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "marketplace.duckdb"


def generate_data(db_path: Path = DEFAULT_DB_PATH) -> dict[str, int]:
    """Create synthetic raw tables in DuckDB and return row counts per table."""
    rng = np.random.default_rng(SEED)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    # ------------------------------------------------------------------
    # 1. Specialists (30,000 service providers)
    # ------------------------------------------------------------------
    n_specialists = 30_000
    spec_ids = np.arange(1, n_specialists + 1, dtype=np.int64)
    city_tiers = rng.choice(["tier_1_metro", "tier_2_regional", "tier_3_local"], size=n_specialists, p=[0.48, 0.34, 0.18])
    categories = rng.choice(
        ["home_repair", "cleaning", "tutoring", "beauty_wellness", "it_freelance", "moving_delivery"],
        size=n_specialists,
        p=[0.28, 0.22, 0.16, 0.14, 0.11, 0.09],
    )
    signup_offsets = rng.integers(0, 120, size=n_specialists)
    base_signup = pd.Timestamp("2026-01-01")
    signup_dates = pd.to_datetime([base_signup + pd.Timedelta(days=int(d)) for d in signup_offsets])
    is_verified = rng.random(n_specialists) < 0.72

    specialists_df = pd.DataFrame(
        {
            "specialist_id": spec_ids,
            "city_tier": city_tiers,
            "category": categories,
            "signup_date": signup_dates.date,
            "is_verified": is_verified,
        }
    )

    # ------------------------------------------------------------------
    # 2. Cohort assignments (2 experiments + ~4% guest-merge duplicates)
    # ------------------------------------------------------------------
    assignment_rows: list[pd.DataFrame] = []
    next_assignment_id = 1

    # Experiment 1: Pricing Architecture (Oct 1 - Oct 15, 2026; 24,000 specialists)
    pricing_specs = rng.choice(spec_ids, size=24_000, replace=False)
    pricing_arms = ["dynamic_control", "fix_a", "fix_b", "fix_c", "fix_d", "fix_e"]
    pricing_assigned_arm = rng.choice(pricing_arms, size=len(pricing_specs), replace=True)
    pricing_base_ts = pd.Timestamp("2026-10-01 08:00:00")
    pricing_offsets_sec = rng.integers(0, 14 * 86_400, size=len(pricing_specs))
    pricing_ts = pd.to_datetime([pricing_base_ts + pd.Timedelta(seconds=int(s)) for s in pricing_offsets_sec])

    pricing_canonical = pd.DataFrame(
        {
            "assignment_id": np.arange(next_assignment_id, next_assignment_id + len(pricing_specs)),
            "experiment_id": "exp_pricing_fixed_vs_dynamic",
            "specialist_id": pricing_specs,
            "variant": pricing_assigned_arm,
            "assigned_at": pricing_ts,
            "assignment_source": "registered_session",
        }
    )
    next_assignment_id += len(pricing_specs)
    assignment_rows.append(pricing_canonical)

    # Inject ~4% earlier conflicting guest assignments for Pricing A/B
    n_dup_pricing = int(0.04 * len(pricing_canonical))
    dup_idx_p = rng.choice(len(pricing_canonical), size=n_dup_pricing, replace=False)
    dup_pricing = pricing_canonical.iloc[dup_idx_p].copy()
    dup_pricing["assignment_id"] = np.arange(next_assignment_id, next_assignment_id + n_dup_pricing)
    dup_pricing["assigned_at"] = dup_pricing["assigned_at"] - pd.Timedelta(minutes=15)
    dup_pricing["variant"] = rng.choice(pricing_arms, size=n_dup_pricing)
    dup_pricing["assignment_source"] = "guest_cookie_merge"
    next_assignment_id += n_dup_pricing
    assignment_rows.append(dup_pricing)

    # Experiment 2: Auto-Renewal Default (May 1 - Jun 15, 2026; 30,000 specialists; 90d window)
    ar_arms = rng.choice(["autorenewal_on", "autorenewal_off"], size=n_specialists, replace=True)
    ar_base_ts = pd.Timestamp("2026-05-01 08:00:00")
    ar_offsets_sec = rng.integers(0, 45 * 86_400, size=n_specialists)
    ar_ts = pd.to_datetime([ar_base_ts + pd.Timedelta(seconds=int(s)) for s in ar_offsets_sec])

    ar_canonical = pd.DataFrame(
        {
            "assignment_id": np.arange(next_assignment_id, next_assignment_id + n_specialists),
            "experiment_id": "exp_autorenewal_default",
            "specialist_id": spec_ids,
            "variant": ar_arms,
            "assigned_at": ar_ts,
            "assignment_source": "registered_session",
        }
    )
    next_assignment_id += n_specialists
    assignment_rows.append(ar_canonical)

    n_dup_ar = int(0.04 * len(ar_canonical))
    dup_idx_ar = rng.choice(len(ar_canonical), size=n_dup_ar, replace=False)
    dup_ar = ar_canonical.iloc[dup_idx_ar].copy()
    dup_ar["assignment_id"] = np.arange(next_assignment_id, next_assignment_id + n_dup_ar)
    dup_ar["assigned_at"] = dup_ar["assigned_at"] - pd.Timedelta(minutes=20)
    dup_ar["variant"] = np.where(dup_ar["variant"] == "autorenewal_on", "autorenewal_off", "autorenewal_on")
    dup_ar["assignment_source"] = "guest_cookie_merge"
    next_assignment_id += n_dup_ar
    assignment_rows.append(dup_ar)

    cohort_assignments_df = pd.concat(assignment_rows, ignore_index=True)

    # ------------------------------------------------------------------
    # 3. Tariff Purchases (USD) driven by canonical experiment variants
    # ------------------------------------------------------------------
    purchase_records: list[dict] = []
    purchase_id = 1

    # 3A. Auto-renewal 90-day purchases (May - Sep 2026)
    rec_rng = np.random.default_rng(1042)
    for row in ar_canonical.itertuples(index=False):
        if row.variant == "autorenewal_on":
            bought_30d = rng.random() < 0.236
            renewal_prob_1 = 0.40
            renewal_prob_2 = 0.48
        else:
            bought_30d = rng.random() < 0.258  # +2.2 pp expected 30d conversion lift
            renewal_prob_1 = 0.26             # fewer renewals without default auto-renewal
            renewal_prob_2 = 0.34

        if bought_30d:
            days_to_buy = int(rng.integers(0, 28))
            first_ts = row.assigned_at + pd.Timedelta(days=days_to_buy, hours=int(rng.integers(1, 20)))
            plan_days = int(rng.choice([7, 30], p=[0.25, 0.75]))
            price = 8.0 if plan_days == 7 else 16.0
            bonus = 1.0 if rng.random() < 0.15 else 0.0
            purchase_records.append(
                {
                    "purchase_id": purchase_id,
                    "specialist_id": int(row.specialist_id),
                    "purchased_at": first_ts,
                    "plan_days": plan_days,
                    "tariff_tier": "standard_7d" if plan_days == 7 else "standard_30d",
                    "payment_amount_usd": round(price - bonus, 2),
                    "bonus_amount_usd": bonus,
                    "is_recurring": False,
                    "status": "completed",
                }
            )
            purchase_id += 1

            # Renewal 1 inside 90d window
            if days_to_buy + plan_days < 88 and rng.random() < renewal_prob_1:
                r1_ts = first_ts + pd.Timedelta(days=plan_days)
                purchase_records.append(
                    {
                        "purchase_id": purchase_id,
                        "specialist_id": int(row.specialist_id),
                        "purchased_at": r1_ts,
                        "plan_days": plan_days,
                        "tariff_tier": "standard_7d" if plan_days == 7 else "standard_30d",
                        "payment_amount_usd": price,
                        "bonus_amount_usd": 0.0,
                        "is_recurring": True if row.variant == "autorenewal_on" else bool(rec_rng.random() < 0.35),
                        "status": "completed",
                    }
                )
                purchase_id += 1

                # Renewal 2 inside 90d window
                if days_to_buy + 2 * plan_days < 88 and rng.random() < renewal_prob_2:
                    r2_ts = r1_ts + pd.Timedelta(days=plan_days)
                    purchase_records.append(
                        {
                            "purchase_id": purchase_id,
                            "specialist_id": int(row.specialist_id),
                            "purchased_at": r2_ts,
                            "plan_days": plan_days,
                            "tariff_tier": "standard_7d" if plan_days == 7 else "standard_30d",
                            "payment_amount_usd": price,
                            "bonus_amount_usd": 0.0,
                            "is_recurring": True if row.variant == "autorenewal_on" else bool(rec_rng.random() < 0.35),
                            "status": "completed",
                        }
                    )
                    purchase_id += 1

    # 3B. Pricing A/B 14-day purchases (Oct 2026)
    pricing_config = {
        "dynamic_control": (0.068, 14.0),
        "fix_a": (0.118, 12.0),  # ~+48% ARPU lift, highest payer volume
        "fix_b": (0.095, 15.0),
        "fix_c": (0.080, 18.0),
        "fix_d": (0.065, 22.0),
        "fix_e": (0.054, 26.0),  # ~2x price -> ~0.5x payers, flat total ARPU vs fix_a
    }
    for row in pricing_canonical.itertuples(index=False):
        cr, base_price = pricing_config[row.variant]
        if rng.random() < cr:
            ts = row.assigned_at + pd.Timedelta(days=int(rng.integers(0, 13)), hours=int(rng.integers(1, 20)))
            amt = base_price if row.variant != "dynamic_control" else float(rng.choice([11.0, 14.0, 17.0], p=[0.30, 0.45, 0.25]))
            purchase_records.append(
                {
                    "purchase_id": purchase_id,
                    "specialist_id": int(row.specialist_id),
                    "purchased_at": ts,
                    "plan_days": 30,
                    "tariff_tier": row.variant,
                    "payment_amount_usd": round(amt, 2),
                    "bonus_amount_usd": 0.0,
                    "is_recurring": False,
                    "status": "completed",
                }
            )
            purchase_id += 1

    # Add a small number of failed/refunded rows to verify status filtering in dbt
    for i in range(150):
        purchase_records.append(
            {
                "purchase_id": purchase_id,
                "specialist_id": int(rng.integers(1, n_specialists + 1)),
                "purchased_at": pd.Timestamp("2026-08-05 12:00:00") + pd.Timedelta(hours=i),
                "plan_days": 30,
                "tariff_tier": "standard_30d",
                "payment_amount_usd": 16.0,
                "bonus_amount_usd": 0.0,
                "is_recurring": False,
                "status": "failed" if i % 2 == 0 else "refunded",
            }
        )
        purchase_id += 1

    tariff_purchases_df = pd.DataFrame(purchase_records)

    # ------------------------------------------------------------------
    # 4. Marketplace Orders (Oct & Nov 2026 + Fraud Ring in Nov 2026)
    # ------------------------------------------------------------------
    order_frames: list[pd.DataFrame] = []
    order_id_start = 1

    for month_str, n_ord, start_dt in [
        ("2026-10", 20_000, pd.Timestamp("2026-10-01")),
        ("2026-11", 20_580, pd.Timestamp("2026-11-01")),
    ]:
        # Exclude top 35 IDs reserved for synthetic fraud ring
        org_specs = rng.integers(1, n_specialists - 35 + 1, size=n_ord)
        org_clients = rng.integers(100_000, 350_000, size=n_ord)
        org_ts = pd.to_datetime([start_dt + pd.Timedelta(minutes=int(m)) for m in rng.integers(0, 29 * 1440, size=n_ord)])
        org_amt = np.round(rng.lognormal(mean=4.05, sigma=0.42, size=n_ord).clip(18.0, 220.0), 2)
        org_status = rng.choice(["completed", "refunded"], size=n_ord, p=[0.96, 0.04])
        order_frames.append(
            pd.DataFrame(
                {
                    "order_id": np.arange(order_id_start, order_id_start + n_ord),
                    "specialist_id": org_specs,
                    "client_id": org_clients,
                    "created_at": org_ts,
                    "order_amount_usd": org_amt,
                    "order_status": org_status,
                }
            )
        )
        order_id_start += n_ord

    # Inject Fraud Ring in Nov 2026: 35 coordinated accounts running circular high-value orders
    fraud_rows: list[dict] = []
    fraud_spec_ids = np.arange(n_specialists - 34, n_specialists + 1)
    for fspec in fraud_spec_ids:
        n_fraud_orders = int(rng.integers(24, 34))
        burst_day = pd.Timestamp("2026-11-10") + pd.Timedelta(days=int(rng.integers(0, 12)))
        colluding_clients = rng.integers(900_001, 900_015, size=n_fraud_orders)
        for k in range(n_fraud_orders):
            fraud_rows.append(
                {
                    "order_id": order_id_start,
                    "specialist_id": int(fspec),
                    "client_id": int(colluding_clients[k]),
                    "created_at": burst_day + pd.Timedelta(minutes=int(rng.integers(0, 180))),
                    "order_amount_usd": round(float(rng.uniform(310.0, 490.0)), 2),
                    "order_status": "completed" if rng.random() < 0.85 else "refunded",
                }
            )
            order_id_start += 1
    order_frames.append(pd.DataFrame(fraud_rows))
    orders_df = pd.concat(order_frames, ignore_index=True)

    # ------------------------------------------------------------------
    # 5. Onboarding Funnel Events (Period 1 vs Period 2 paywall drop)
    # ------------------------------------------------------------------
    funnel_rows: list[dict] = []
    event_id = 1
    funnel_periods = [
        ("period_1_baseline", pd.Timestamp("2026-09-01"), 10_000, 0.80, 0.69, 0.45),   # 100 -> 80 -> 55.2 -> 24.8%
        ("period_2_post_release", pd.Timestamp("2026-11-01"), 10_000, 0.785, 0.675, 0.28),  # 100 -> 78.5 -> 53.0 -> 14.8%
    ]
    for period_name, p_start, n_cohort, p_prof, p_paywall, p_buy in funnel_periods:
        for idx in range(n_cohort):
            uid = (1_000_000 if period_name == "period_1_baseline" else 2_000_000) + idx
            reg_ts = p_start + pd.Timedelta(minutes=int(rng.integers(0, 20 * 1440)))
            funnel_rows.append(
                {"event_id": event_id, "cohort_period": period_name, "user_id": uid, "step_name": "registered", "event_ts": reg_ts}
            )
            event_id += 1
            if rng.random() < p_prof:
                prof_ts = reg_ts + pd.Timedelta(hours=int(rng.integers(1, 24)))
                funnel_rows.append(
                    {"event_id": event_id, "cohort_period": period_name, "user_id": uid, "step_name": "profile_completed", "event_ts": prof_ts}
                )
                event_id += 1
                if rng.random() < p_paywall:
                    pw_ts = prof_ts + pd.Timedelta(hours=int(rng.integers(1, 48)))
                    funnel_rows.append(
                        {"event_id": event_id, "cohort_period": period_name, "user_id": uid, "step_name": "paywall_viewed", "event_ts": pw_ts}
                    )
                    event_id += 1
                    if rng.random() < p_buy:
                        buy_ts = pw_ts + pd.Timedelta(hours=int(rng.integers(0, 72)))
                        funnel_rows.append(
                            {"event_id": event_id, "cohort_period": period_name, "user_id": uid, "step_name": "tariff_purchased", "event_ts": buy_ts}
                        )
                        event_id += 1

    funnel_events_df = pd.DataFrame(funnel_rows)

    # ------------------------------------------------------------------
    # Write all raw tables to DuckDB
    # ------------------------------------------------------------------
    con = duckdb.connect(str(db_path))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS raw;")
        tables = {
            "specialists": specialists_df,
            "cohort_assignments": cohort_assignments_df,
            "tariff_purchases": tariff_purchases_df,
            "orders": orders_df,
            "funnel_events": funnel_events_df,
        }
        counts: dict[str, int] = {}
        for name, df in tables.items():
            con.register("_tmp_df", df)
            con.execute(f"CREATE OR REPLACE TABLE raw.{name} AS SELECT * FROM _tmp_df;")
            con.unregister("_tmp_df")
            counts[f"raw.{name}"] = len(df)
        return counts
    finally:
        con.close()


if __name__ == "__main__":
    counts = generate_data()
    for tbl, cnt in counts.items():
        print(f"Generated {tbl}: {cnt:,} rows")
