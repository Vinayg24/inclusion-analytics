"""
Uncertainty Service — Statistical Bootstrap Confidence Intervals,
Significance Classification, and Multiple-Comparison (Benjamini-Hochberg) Control.

Inclusion Analytics Platform — Reliability & Statistical Integrity Core.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

logger = logging.getLogger(__name__)

DEFAULT_BOOTSTRAP_ITERATIONS: int = 2000
DEFAULT_ALPHA: float = 0.05
DEFAULT_MIN_SAMPLE_SIZE: int = 30
DEFAULT_PRIVACY_THRESHOLD: int = 5


def classify_significance(
    ci_low: Optional[float],
    ci_high: Optional[float],
    null_val: float = 0.0,
) -> str:
    """Classifies significance into 'clear' or 'unclear' based on whether [ci_low, ci_high] excludes null_val."""
    if ci_low is None or ci_high is None:
        return "unclear"
    if ci_low > null_val or ci_high < null_val:
        return "clear"
    return "unclear"


def compute_pay_gap_uncertainty(
    group_salaries: list[float] | np.ndarray,
    ref_salaries: list[float] | np.ndarray,
    n_boot: int = DEFAULT_BOOTSTRAP_ITERATIONS,
    alpha: float = DEFAULT_ALPHA,
    seed: int = 42,
    min_size: int = DEFAULT_MIN_SAMPLE_SIZE,
    is_suppressed: bool = False,
) -> Dict[str, Any]:
    """
    Computes 95% bootstrap percentile confidence interval for median pay gap:
    Gap (%) = (median_ref - median_group) / median_ref * 100%
    Null parity value: 0.0%
    """
    g_arr = np.array(group_salaries, dtype=float)
    g_arr = g_arr[~np.isnan(g_arr)]
    r_arr = np.array(ref_salaries, dtype=float)
    r_arr = r_arr[~np.isnan(r_arr)]

    n_g = len(g_arr)
    n_r = len(r_arr)

    # Privacy suppression check
    if is_suppressed or n_g < DEFAULT_PRIVACY_THRESHOLD or n_r < DEFAULT_PRIVACY_THRESHOLD:
        return {
            "ci_low": None,
            "ci_high": None,
            "p_value": None,
            "n_boot": n_boot,
            "seed": seed,
            "significance": "suppressed",
        }

    # Minimum sample size for stable bootstrap
    if n_g < min_size or n_r < min_size:
        return {
            "ci_low": None,
            "ci_high": None,
            "p_value": None,
            "n_boot": n_boot,
            "seed": seed,
            "significance": "insufficient_data",
        }

    # Vectorized bootstrap resampling
    rng = np.random.default_rng(seed)
    boot_g = rng.choice(g_arr, size=(n_boot, n_g), replace=True)
    boot_r = rng.choice(r_arr, size=(n_boot, n_r), replace=True)

    med_g = np.median(boot_g, axis=1)
    med_r = np.median(boot_r, axis=1)

    # Avoid division by zero if med_r <= 0
    safe_med_r = np.where(med_r == 0, 1e-6, med_r)
    gaps = (safe_med_r - med_g) / safe_med_r * 100.0

    lower_pct = 100.0 * (alpha / 2.0)
    upper_pct = 100.0 * (1.0 - alpha / 2.0)
    ci_low = float(np.percentile(gaps, lower_pct))
    ci_high = float(np.percentile(gaps, upper_pct))

    # Two-sided empirical bootstrap p-value
    prop_leq_0 = np.mean(gaps <= 0.0)
    prop_geq_0 = np.mean(gaps >= 0.0)
    p_val = 2.0 * min(prop_leq_0, prop_geq_0)
    p_val = max(1.0 / n_boot, min(1.0, float(p_val)))

    significance = "clear" if (ci_low > 0.0 or ci_high < 0.0) else "unclear"

    return {
        "ci_low": round(ci_low, 2),
        "ci_high": round(ci_high, 2),
        "p_value": round(p_val, 4),
        "n_boot": n_boot,
        "seed": seed,
        "significance": significance,
    }


def compute_promotion_gap_uncertainty(
    group_promotions: list[int] | np.ndarray,
    ref_promotions: list[int] | np.ndarray,
    n_boot: int = DEFAULT_BOOTSTRAP_ITERATIONS,
    alpha: float = DEFAULT_ALPHA,
    seed: int = 42,
    min_size: int = DEFAULT_MIN_SAMPLE_SIZE,
    is_suppressed: bool = False,
) -> Dict[str, Any]:
    """
    Computes 95% bootstrap percentile confidence interval for promotion gap:
    Gap (pp) = (Rate_group - Rate_ref) * 100
    Null parity value: 0.0 pp
    """
    g_arr = np.array(group_promotions, dtype=float)
    r_arr = np.array(ref_promotions, dtype=float)

    n_g = len(g_arr)
    n_r = len(r_arr)

    if is_suppressed or n_g < DEFAULT_PRIVACY_THRESHOLD or n_r < DEFAULT_PRIVACY_THRESHOLD:
        return {
            "ci_low": None,
            "ci_high": None,
            "p_value": None,
            "n_boot": n_boot,
            "seed": seed,
            "significance": "suppressed",
        }

    if n_g < min_size or n_r < min_size:
        return {
            "ci_low": None,
            "ci_high": None,
            "p_value": None,
            "n_boot": n_boot,
            "seed": seed,
            "significance": "insufficient_data",
        }

    rng = np.random.default_rng(seed)
    boot_g = rng.choice(g_arr, size=(n_boot, n_g), replace=True)
    boot_r = rng.choice(r_arr, size=(n_boot, n_r), replace=True)

    rate_g = np.mean(boot_g, axis=1) * 100.0
    rate_r = np.mean(boot_r, axis=1) * 100.0
    gaps = rate_g - rate_r

    lower_pct = 100.0 * (alpha / 2.0)
    upper_pct = 100.0 * (1.0 - alpha / 2.0)
    ci_low = float(np.percentile(gaps, lower_pct))
    ci_high = float(np.percentile(gaps, upper_pct))

    prop_leq_0 = np.mean(gaps <= 0.0)
    prop_geq_0 = np.mean(gaps >= 0.0)
    p_val = 2.0 * min(prop_leq_0, prop_geq_0)
    p_val = max(1.0 / n_boot, min(1.0, float(p_val)))

    significance = "clear" if (ci_low > 0.0 or ci_high < 0.0) else "unclear"

    return {
        "ci_low": round(ci_low, 2),
        "ci_high": round(ci_high, 2),
        "p_value": round(p_val, 4),
        "n_boot": n_boot,
        "seed": seed,
        "significance": significance,
    }


def compute_attrition_uncertainty(
    group_leavers: list[int] | np.ndarray,
    ref_leavers: list[int] | np.ndarray,
    n_boot: int = DEFAULT_BOOTSTRAP_ITERATIONS,
    alpha: float = DEFAULT_ALPHA,
    seed: int = 42,
    min_size: int = DEFAULT_MIN_SAMPLE_SIZE,
    is_suppressed: bool = False,
) -> Dict[str, Any]:
    """
    Computes 95% bootstrap percentile confidence interval for attrition rate difference:
    Gap (pp) = (Rate_group - Rate_ref) * 100
    Null parity value: 0.0 pp
    """
    g_arr = np.array(group_leavers, dtype=float)
    r_arr = np.array(ref_leavers, dtype=float)

    n_g = len(g_arr)
    n_r = len(r_arr)

    if is_suppressed or n_g < DEFAULT_PRIVACY_THRESHOLD or n_r < DEFAULT_PRIVACY_THRESHOLD:
        return {
            "ci_low": None,
            "ci_high": None,
            "p_value": None,
            "n_boot": n_boot,
            "seed": seed,
            "significance": "suppressed",
        }

    if n_g < min_size or n_r < min_size:
        return {
            "ci_low": None,
            "ci_high": None,
            "p_value": None,
            "n_boot": n_boot,
            "seed": seed,
            "significance": "insufficient_data",
        }

    rng = np.random.default_rng(seed)
    boot_g = rng.choice(g_arr, size=(n_boot, n_g), replace=True)
    boot_r = rng.choice(r_arr, size=(n_boot, n_r), replace=True)

    rate_g = np.mean(boot_g, axis=1) * 100.0
    rate_r = np.mean(boot_r, axis=1) * 100.0
    gaps = rate_g - rate_r

    lower_pct = 100.0 * (alpha / 2.0)
    upper_pct = 100.0 * (1.0 - alpha / 2.0)
    ci_low = float(np.percentile(gaps, lower_pct))
    ci_high = float(np.percentile(gaps, upper_pct))

    prop_leq_0 = np.mean(gaps <= 0.0)
    prop_geq_0 = np.mean(gaps >= 0.0)
    p_val = 2.0 * min(prop_leq_0, prop_geq_0)
    p_val = max(1.0 / n_boot, min(1.0, float(p_val)))

    significance = "clear" if (ci_low > 0.0 or ci_high < 0.0) else "unclear"

    return {
        "ci_low": round(ci_low, 2),
        "ci_high": round(ci_high, 2),
        "p_value": round(p_val, 4),
        "n_boot": n_boot,
        "seed": seed,
        "significance": significance,
    }


def compute_representation_uncertainty(
    unit_indicators: list[int] | np.ndarray,
    inst_share: float,
    n_boot: int = DEFAULT_BOOTSTRAP_ITERATIONS,
    alpha: float = DEFAULT_ALPHA,
    seed: int = 42,
    min_size: int = DEFAULT_MIN_SAMPLE_SIZE,
    is_suppressed: bool = False,
) -> Dict[str, Any]:
    """
    Computes 95% bootstrap percentile confidence interval for representation ratio:
    Ratio = (group_unit_share) / (group_inst_share)
    Null parity value: 1.00
    """
    u_arr = np.array(unit_indicators, dtype=float)
    n_unit = len(u_arr)
    group_size = int(np.sum(u_arr))

    if is_suppressed or group_size < DEFAULT_PRIVACY_THRESHOLD:
        return {
            "ci_low": None,
            "ci_high": None,
            "p_value": None,
            "n_boot": n_boot,
            "seed": seed,
            "significance": "suppressed",
        }

    if group_size < min_size or n_unit < min_size or inst_share <= 0.0:
        return {
            "ci_low": None,
            "ci_high": None,
            "p_value": None,
            "n_boot": n_boot,
            "seed": seed,
            "significance": "insufficient_data",
        }

    rng = np.random.default_rng(seed)
    boot_u = rng.choice(u_arr, size=(n_boot, n_unit), replace=True)
    unit_shares = np.mean(boot_u, axis=1)
    ratios = unit_shares / inst_share

    lower_pct = 100.0 * (alpha / 2.0)
    upper_pct = 100.0 * (1.0 - alpha / 2.0)
    ci_low = float(np.percentile(ratios, lower_pct))
    ci_high = float(np.percentile(ratios, upper_pct))

    prop_leq_1 = np.mean(ratios <= 1.0)
    prop_geq_1 = np.mean(ratios >= 1.0)
    p_val = 2.0 * min(prop_leq_1, prop_geq_1)
    p_val = max(1.0 / n_boot, min(1.0, float(p_val)))

    significance = "clear" if (ci_low > 1.0 or ci_high < 1.0) else "unclear"

    return {
        "ci_low": round(ci_low, 3),
        "ci_high": round(ci_high, 3),
        "p_value": round(p_val, 4),
        "n_boot": n_boot,
        "seed": seed,
        "significance": significance,
    }


def apply_benjamini_hochberg(
    items: list[Any],
    alpha: float = DEFAULT_ALPHA,
) -> list[Any]:
    """
    Applies the Benjamini-Hochberg (BH) False Discovery Rate (FDR) control
    across a set of evaluated metric items (models or dictionaries).
    
    Each item must have a 'p_value' (or None) and 'significance'.
    Populates 'adjusted_significance': 'clear' | 'unclear' | 'insufficient_data' | 'suppressed'.
    
    BH Algorithm:
    1. Filter items with valid p_values and significance == 'clear' (candidate discoveries).
    2. Sort candidate p-values in ascending order: p_(1) <= p_(2) <= ... <= p_(m).
    3. Find largest k such that p_(k) <= (k / m) * alpha.
    4. Declare items with rank <= k as adjusted_clear ('clear'), and others as 'unclear'.
    """
    def get_attr(obj: Any, key: str) -> Any:
        if isinstance(obj, dict):
            return obj.get(key)
        return getattr(obj, key, None)

    def set_attr(obj: Any, key: str, val: Any) -> None:
        if isinstance(obj, dict):
            obj[key] = val
        else:
            setattr(obj, key, val)

    eligible_indices = []
    for idx, it in enumerate(items):
        sig = get_attr(it, "significance")
        p_val = get_attr(it, "p_value")
        if sig in ("suppressed", "insufficient_data"):
            set_attr(it, "adjusted_significance", sig)
        elif p_val is not None:
            eligible_indices.append((idx, float(p_val)))
        else:
            set_attr(it, "adjusted_significance", "unclear")

    m = len(eligible_indices)
    if m == 0:
        return items

    # Sort by p-value ascending
    sorted_tests = sorted(eligible_indices, key=lambda x: x[1])

    # Find maximum rank k (1-indexed) where p_(k) <= (k / m) * alpha
    max_k = 0
    for rank_1, (orig_idx, p_val) in enumerate(sorted_tests, start=1):
        crit_val = (rank_1 / float(m)) * alpha
        if p_val <= crit_val:
            max_k = rank_1

    # Mark elements based on max_k cutoff
    for rank_1, (orig_idx, p_val) in enumerate(sorted_tests, start=1):
        if rank_1 <= max_k:
            set_attr(items[orig_idx], "adjusted_significance", "adjusted_clear")
        else:
            set_attr(items[orig_idx], "adjusted_significance", "unclear")

    return items
