"""Unit tests for the experimentation statistics engine."""

import numpy as np
import pytest
from analytics.stats_engine import (
    bootstrap_rel_lift_ci,
    holm_bonferroni_adjust,
    srm_check,
    two_proportion_z_test,
    welch_t_test,
)


def test_srm_check_balanced_passes():
    res = srm_check([5020, 4980])
    assert res.passed is True
    assert res.p_value > 0.5


def test_srm_check_imbalanced_fails():
    res = srm_check([5500, 4500])
    assert res.passed is False
    assert res.p_value < 1e-10


def test_two_proportion_z_test_detects_lift():
    a = np.array([1] * 200 + [0] * 800)
    b = np.array([1] * 260 + [0] * 740)
    res = two_proportion_z_test(a, b)
    assert res["diff_pp"] == pytest.approx(6.0)
    assert res["p_value"] < 0.01


def test_welch_t_test_and_bootstrap_ci():
    rng = np.random.default_rng(7)
    ctrl = rng.normal(10.0, 2.0, size=1000)
    trt = rng.normal(12.0, 2.5, size=1000)
    w = welch_t_test(ctrl, trt)
    lo, hi = bootstrap_rel_lift_ci(ctrl, trt, n_resamples=500, seed=7)
    assert w["rel_lift_pct"] == pytest.approx(20.0, abs=3.0)
    assert w["p_value"] < 1e-10
    assert lo < w["rel_lift_pct"] < hi


def test_holm_bonferroni_step_down_monotonicity():
    raw = [0.002, 0.04, 0.03, 0.25]
    adj = holm_bonferroni_adjust(raw)
    # Sorted raw: 0.002 (*4=0.008), 0.03 (*3=0.09), 0.04 (*2=0.08 -> clamped to 0.09), 0.25 (*1=0.25)
    assert adj[0] == pytest.approx(0.008)
    assert adj[2] == pytest.approx(0.09)
    assert adj[1] == pytest.approx(0.09)
    assert adj[3] == pytest.approx(0.25)
