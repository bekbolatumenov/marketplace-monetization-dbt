"""Statistical testing engine: SRM check, z-test, Welch t-test, bootstrap CI, Holm-Bonferroni."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy import stats


@dataclass(frozen=True)
class SrmResult:
    chi2_stat: float
    p_value: float
    passed: bool


def srm_check(observed_counts: list[int] | np.ndarray, expected_ratios: list[float] | None = None, alpha: float = 0.01) -> SrmResult:
    """Run chi-square goodness-of-fit test for Sample Ratio Mismatch (SRM)."""
    obs = np.asarray(observed_counts, dtype=float)
    if obs.ndim != 1 or obs.size < 2:
        raise ValueError("observed_counts must be a 1D sequence with at least 2 variants")
    total = float(obs.sum())
    if expected_ratios is None:
        exp = np.full_like(obs, total / obs.size)
    else:
        ratios = np.asarray(expected_ratios, dtype=float)
        if ratios.size != obs.size or np.any(ratios <= 0):
            raise ValueError("expected_ratios must match observed_counts length and be positive")
        exp = total * (ratios / ratios.sum())
    chi2_stat, p_val = stats.chisquare(f_obs=obs, f_exp=exp)
    return SrmResult(chi2_stat=float(chi2_stat), p_value=float(p_val), passed=bool(p_val >= alpha))


def two_proportion_z_test(conv_a: np.ndarray, conv_b: np.ndarray) -> dict[str, float]:
    """Compare two binary conversion arrays (B minus A) via unpooled/pooled z-test."""
    a = np.asarray(conv_a, dtype=float)
    b = np.asarray(conv_b, dtype=float)
    n_a, n_b = a.size, b.size
    p_a, p_b = float(a.mean()), float(b.mean())
    p_pool = float((a.sum() + b.sum()) / (n_a + n_b))
    se = float(np.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b)))
    if se == 0.0:
        return {"rate_a": p_a, "rate_b": p_b, "diff_pp": 0.0, "z_stat": 0.0, "p_value": 1.0}
    z_stat = (p_b - p_a) / se
    p_val = float(2.0 * stats.norm.sf(abs(z_stat)))
    return {
        "rate_a": p_a,
        "rate_b": p_b,
        "diff_pp": (p_b - p_a) * 100.0,
        "z_stat": float(z_stat),
        "p_value": p_val,
    }


def welch_t_test(x_control: np.ndarray, x_treatment: np.ndarray) -> dict[str, float]:
    """Two-sided Welch's t-test for continuous revenue / ARPU metrics (treatment vs control)."""
    ctrl = np.asarray(x_control, dtype=float)
    trt = np.asarray(x_treatment, dtype=float)
    mean_c, mean_t = float(ctrl.mean()), float(trt.mean())
    t_stat, p_val = stats.ttest_ind(trt, ctrl, equal_var=False)
    rel_lift_pct = ((mean_t - mean_c) / mean_c * 100.0) if mean_c != 0 else 0.0
    return {
        "mean_control": mean_c,
        "mean_treatment": mean_t,
        "abs_diff": mean_t - mean_c,
        "rel_lift_pct": float(rel_lift_pct),
        "t_stat": float(t_stat),
        "p_value": float(p_val),
    }


def bootstrap_rel_lift_ci(
    x_control: np.ndarray,
    x_treatment: np.ndarray,
    n_resamples: int = 2000,
    ci: float = 0.95,
    seed: int = 42,
) -> tuple[float, float]:
    """Vectorized percentile bootstrap confidence interval for relative lift (%)."""
    rng = np.random.default_rng(seed)
    ctrl = np.asarray(x_control, dtype=float)
    trt = np.asarray(x_treatment, dtype=float)
    n_c, n_t = ctrl.size, trt.size
    batch_size = 500
    lifts: list[np.ndarray] = []
    for start in range(0, n_resamples, batch_size):
        b = min(batch_size, n_resamples - start)
        idx_c = rng.integers(0, n_c, size=(b, n_c))
        idx_t = rng.integers(0, n_t, size=(b, n_t))
        means_c = ctrl[idx_c].mean(axis=1)
        means_t = trt[idx_t].mean(axis=1)
        lifts.append(((means_t - means_c) / means_c) * 100.0)
    all_lifts = np.concatenate(lifts)
    alpha = (1.0 - ci) / 2.0
    lo, hi = np.quantile(all_lifts, [alpha, 1.0 - alpha])
    return float(lo), float(hi)


def holm_bonferroni_adjust(p_values: list[float] | np.ndarray) -> list[float]:
    """Apply Holm-Bonferroni step-down family-wise error rate correction."""
    p = np.asarray(p_values, dtype=float)
    m = p.size
    if m == 0:
        return []
    order = np.argsort(p)
    adjusted_sorted = np.empty(m, dtype=float)
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = p[idx] * (m - rank)
        running_max = max(running_max, val)
        adjusted_sorted[rank] = min(1.0, running_max)
    adjusted = np.empty(m, dtype=float)
    adjusted[order] = adjusted_sorted
    return [float(x) for x in adjusted]
