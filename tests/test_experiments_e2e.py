"""End-to-end integration tests verifying dbt warehouse marts, parity, and experiment insights."""

from pathlib import Path
from analytics.run_experiments import run_all_analyses
from scripts.verify_parity import verify_mart_parity

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "marketplace.duckdb"
REPORT_PATH = PROJECT_ROOT / "reports" / "experiment_summary.md"


def test_mart_parity_has_zero_discrepancies():
    assert DB_PATH.exists(), "DuckDB warehouse missing — run generate_marketplace_data.py and dbt build first"
    assert verify_mart_parity(DB_PATH) is True


def test_end_to_end_experiment_conclusions():
    summary = run_all_analyses(DB_PATH, REPORT_PATH)

    # 1. Both experiments pass SRM
    assert summary["pricing_srm"].passed is True
    assert summary["autorenewal_srm"].passed is True

    # 2. All 5 fixed tiers show significant positive ARPU lift (+30% to +70%)
    for arm in summary["pricing_arms"]:
        assert 30.0 <= arm["arpu_lift_pct"] <= 75.0
        assert arm["p_holm"] < 0.005

    # 3. Auto-renewal OFF lifts 30d CR (> +0.5 pp) but harms 90d ARPU (< -3%)
    assert summary["autorenewal_cr_30d"]["diff_pp"] > 0.5
    assert summary["autorenewal_cr_30d"]["p_value"] < 0.01
    assert summary["autorenewal_rev_90d"]["rel_lift_pct"] < -3.0
    assert summary["autorenewal_rev_90d"]["p_value"] < 0.05

    # 4. Anti-fraud strips inflated Nov GMV growth (>20% reported -> <6% clean)
    assert summary["gmv_nov"]["reported_mom_growth_pct"] > 20.0
    assert 0.0 < summary["gmv_nov"]["clean_mom_growth_pct"] < 6.0

    # 5. Paywall bottleneck accounts for major activation drop
    assert summary["funnel_drop_pp"] < -8.0
    assert summary["paywall_step_drop_pp"] < -12.0
    assert REPORT_PATH.exists()
