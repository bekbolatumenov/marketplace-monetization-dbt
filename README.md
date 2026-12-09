# Marketplace Monetization Analytics & dbt Warehouse

An end-to-end **Product Analytics & Analytics Engineering** portfolio project built around a synthetic two-sided services marketplace (**ServiceHub**, 30K+ specialists). It demonstrates how monetization A/B experimentation, billing anti-fraud reconciliation, and paywall funnel diagnostics rest on a tested, parity-verified **dbt + DuckDB** warehouse (with BigQuery-compatible SQL macros).

> *All data, users, and USD figures are 100% synthetic (`seed=42`) and demonstrate reusable experimentation and data engineering patterns.*

---

## Architecture

```mermaid
flowchart LR
    RAW["raw.* (DuckDB / BigQuery schema)\nspecialists, cohorts, purchases,\norders, funnel_events"] --> STG["staging (views)\nTyped & standardized"]
    STG --> INT["intermediate (tables)\nint_specialist_identity_map\nint_clean_cohort_assignments\nint_fraud_flags"]
    INT --> MARTS["marts (tables)\nfct_tariff_purchases\nfct_experiment_pricing\nfct_experiment_autorenewal\nmart_gmv_reconciliation\nmart_paywall_funnel"]
    MARTS --> PARITY["scripts/verify_parity.py\nEXCEPT + row-hash validation"]
    MARTS --> STATS["analytics/stats_engine.py\nSRM, Welch t-test, Bootstrap,\nHolm-Bonferroni"]
```

---

## What This Repo Demonstrates

1. **Pricing Architecture A/B Test (Multiple Testing & Elasticity):** Compares dynamic pricing against 5 fixed tiers across 24K specialists using Holm-Bonferroni correction and vectorized bootstrap confidence intervals — showing why flat pricing lifts ARPU and why the lowest fixed tier maximizes paying-specialist liquidity.
2. **Short-Term Conversion vs. 90-Day LTV Trade-off (Auto-Renewal):** Evaluates turning auto-renewal OFF by default across 30K specialists over a mature 90-day window — demonstrating how a statistically significant +1.5 pp 30-day conversion lift hides a destructive drop in 90-day LTV.
3. **Billing Integrity, Duplicate Resolution & Anti-Fraud:**
   - Resolves ~4% conflicting guest-to-registered A/B cohort duplicates deterministically in `int_clean_cohort_assignments`.
   - Identifies circular high-velocity fraud rings inflating reported MoM GMV growth (`int_fraud_flags` & `mart_gmv_reconciliation`).
   - Validates exact row-level & hash parity between raw completed transactions and marts (`scripts/verify_parity.py` + dbt singular tests).
4. **Dual-Dialect SQL Macros (DuckDB Tested + BigQuery-Compatible Target):** Runs end-to-end locally in seconds via DuckDB (exercised in CI with `dbt-duckdb`), while all dbt macros (`safe_divide`, `row_hash`, `add_days`) and `profiles.yml` include BigQuery-compatible branches (optional, not exercised in CI).

---

## Observed Results (Synthetic Run — [`reports/experiment_summary.md`](reports/experiment_summary.md))

| Module | Key Metric | Observed Outcome |
|---|---|---|
| **Pricing Architecture A/B** (`n = 24,000`) | 14-day ARPU lift vs. dynamic control | **+39.5% to +59.9%** across 5 fixed tiers (Holm-adj. *p* < 0.001; `fix_a` wins volume at 11.86% CR vs. 5.71% for `fix_e`) |
| **Auto-Renewal Default A/B** (`n = 30,000`) | 30d CR vs. 90d ARPU trade-off | Disabling (`ON → OFF`) raises 30d CR **+2.54 pp** (*p* < 0.0001) but cuts 90d ARPU **−5.92%** ($5.17 → $4.86, *p* = 0.0120; recurring rev −77.0%) → keep ON |
| **Billing Anti-Fraud** (`mart_gmv_reconciliation`) | Month 2 MoM GMV growth | **+34.69% reported → +3.20% clean** after isolating 35 accounts / 976 circular orders ($393.6K) |
| **Paywall Funnel Diagnostics** (`mart_paywall_funnel`) | 14-day activation drop | **25.28% → 14.81% (−10.47 pp)**; isolated **−17.27 pp** step drop at `paywall_viewed → tariff_purchased` |

*Regenerate anytime with `uv run python -X utf8 analytics/run_experiments.py`.*

---

## Quickstart (Local DuckDB)

```bash
# 1. Install dependencies (Python 3.12)
uv sync --python 3.12

# 2. Generate deterministic synthetic marketplace data
uv run python -X utf8 scripts/generate_marketplace_data.py

# 3. Build all dbt models & run schema + singular tests
uv run dbt build --project-dir dbt_project --profiles-dir dbt_project

# 4. Run row-level & hash parity verification
uv run python -X utf8 scripts/verify_parity.py

# 5. Compute statistical analyses & generate reports/experiment_summary.md
uv run python -X utf8 analytics/run_experiments.py

# 6. Run full pytest suite
uv run pytest -v
```

---

## BigQuery Target Configuration (Optional / Untested in CI)

All dbt models and cross-dialect macros (`safe_divide`, `row_hash`, `add_days`) include BigQuery-compatible branches in `profiles.yml` (untested in CI; requires installing `dbt-bigquery` and loading seed tables into your GCP project):

```bash
export DBT_TARGET=bigquery
export GCP_PROJECT=your-gcp-project-id
export BQ_DATASET=servicehub_analytics
dbt build --project-dir dbt_project --profiles-dir dbt_project
```

---

## Author

**Bekbolat Umenov** — Product & Monetization Analyst | SQL, dbt, Experimentation & AI Self-Serve
- Email: `bekbolat.umenov@gmail.com`
- LinkedIn: [linkedin.com/in/bekbolat-umenov](https://www.linkedin.com/in/bekbolat-umenov)
