"""Row-level & hash parity verification script between baseline SQL and optimized marts."""

from __future__ import annotations

import sys
from pathlib import Path
import duckdb

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "marketplace.duckdb"


def verify_mart_parity(db_path: Path = DEFAULT_DB_PATH) -> bool:
    """Verify bidirectional EXCEPT and aggregate hash parity on fct_tariff_purchases & cohorts."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        checks = []

        # 1. Bidirectional EXCEPT between marts.fct_tariff_purchases and independent reference SQL
        ref_sql = """
            SELECT
                p.purchase_id,
                p.specialist_id,
                s.city_tier,
                s.category,
                p.purchased_at,
                p.plan_days,
                p.tariff_tier,
                p.payment_amount_usd,
                p.bonus_amount_usd,
                p.is_recurring
            FROM raw.tariff_purchases p
            INNER JOIN raw.specialists s ON p.specialist_id = s.specialist_id
            WHERE p.status = 'completed'
        """
        mart_sql = """
            SELECT
                purchase_id, specialist_id, city_tier, category, purchased_at,
                plan_days, tariff_tier, payment_amount_usd, bonus_amount_usd, is_recurring
            FROM marts.fct_tariff_purchases
        """
        diff_a = con.execute(f"SELECT COUNT(*) FROM (({ref_sql}) EXCEPT ({mart_sql}))").fetchone()[0]
        diff_b = con.execute(f"SELECT COUNT(*) FROM (({mart_sql}) EXCEPT ({ref_sql}))").fetchone()[0]

        mart_cnt, mart_sum = con.execute(
            "SELECT COUNT(*), ROUND(SUM(payment_amount_usd), 2) FROM marts.fct_tariff_purchases"
        ).fetchone()
        ref_cnt, ref_sum = con.execute(
            "SELECT COUNT(*), ROUND(SUM(payment_amount_usd), 2) FROM raw.tariff_purchases WHERE status = 'completed'"
        ).fetchone()

        # Hash aggregate check (order-insensitive sum of md5 hex prefixes)
        mart_hash = con.execute(
            "SELECT SUM(CAST(('0x' || SUBSTR(row_fingerprint, 1, 12)) AS UBIGINT)) FROM marts.fct_tariff_purchases"
        ).fetchone()[0]
        ref_hash = con.execute(
            """
            SELECT SUM(CAST(('0x' || SUBSTR(
                md5(concat_ws('|',
                    coalesce(cast(purchase_id as varchar), '__NULL__'),
                    coalesce(cast(specialist_id as varchar), '__NULL__'),
                    coalesce(cast(payment_amount_usd as varchar), '__NULL__'),
                    coalesce(cast(tariff_tier as varchar), '__NULL__')
                )), 1, 12)) AS UBIGINT))
            FROM raw.tariff_purchases
            WHERE status = 'completed'
            """
        ).fetchone()[0]

        checks.append(("fct_tariff_purchases.except_ref_minus_mart", diff_a == 0, f"diff={diff_a}"))
        checks.append(("fct_tariff_purchases.except_mart_minus_ref", diff_b == 0, f"diff={diff_b}"))
        checks.append(("fct_tariff_purchases.row_count", mart_cnt == ref_cnt, f"mart={mart_cnt}, ref={ref_cnt}"))
        checks.append(("fct_tariff_purchases.revenue_sum_usd", mart_sum == ref_sum, f"mart={mart_sum}, ref={ref_sum}"))
        checks.append(("fct_tariff_purchases.row_hash_sum", mart_hash == ref_hash, f"mart={mart_hash}, ref={ref_hash}"))

        # 2. Verify duplicate resolution reduced raw cohorts cleanly without losing unique users
        raw_pairs, clean_rows = con.execute(
            """
            SELECT
                (SELECT COUNT(DISTINCT experiment_id || ':' || CAST(specialist_id AS VARCHAR)) FROM raw.cohort_assignments),
                (SELECT COUNT(*) FROM intermediate.int_clean_cohort_assignments)
            """
        ).fetchone()
        checks.append(("cohort_deduplication.unique_pairs", raw_pairs == clean_rows, f"raw_pairs={raw_pairs}, clean={clean_rows}"))

        all_ok = True
        for name, ok, detail in checks:
            status = "PASS" if ok else "FAIL"
            print(f"[{status}] {name}: {detail}")
            if not ok:
                all_ok = False
        return all_ok
    finally:
        con.close()


if __name__ == "__main__":
    success = verify_mart_parity()
    sys.exit(0 if success else 1)
