"""
Oaxaca-Blinder Pay Gap Decomposition Service.

Implements the econometric twofold decomposition of log compensation gaps:
  Delta ln(W) = (X_bar_ref - X_bar_focal)' beta_ref + [X_bar_focal' (beta_ref - beta_focal) + (alpha_ref - alpha_focal)]
               = Explained (Observable Endowments) + Unexplained (Coefficients & Unmeasured Factors)

Key Invariants:
1. PROTECTED ATTRIBUTES (gender, ethnicity) can NEVER be included as covariates.
2. Twofold variant with reference group wage structure (beta_ref) is applied.
3. Statistical guards: minimum group size (N >= 30), minimum cell size (k >= 5), rank/collinearity checks.
4. Bootstrap 95% percentile confidence intervals for all components.
5. Absolute privacy preservation: only macro aggregate components are returned.
"""
from __future__ import annotations

import logging
import math
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np
import pandas as pd
import statsmodels.api as sm

logger = logging.getLogger(__name__)

# Constants
DEFAULT_MIN_GROUP_SIZE = 30
DEFAULT_MIN_CELL_SIZE = 5
DEFAULT_BOOTSTRAP_ITERATIONS = 1000
DEFAULT_SEED = 42
MIN_SALARY = 15000.0
MAX_SALARY = 1000000.0

PROTECTED_ATTRIBUTES: Set[str] = {
    "gender",
    "ethnicity",
    "race",
    "sex",
    "age",
    "religion",
    "disability",
    "sexual_orientation",
}

APPROVED_DEFAULT_COVARIATES: List[str] = [
    "department",
    "job_level",
    "tenure",
]


class DecompositionError(Exception):
    """Base exception for decomposition service errors."""
    pass


class ProtectedAttributeViolationError(DecompositionError):
    """Raised when a protected demographic attribute is supplied as an explanatory covariate."""
    pass


class InsufficientDataError(DecompositionError):
    """Raised when sample size is below econometric quality thresholds."""
    pass


def validate_covariates(covariates: List[str]) -> List[str]:
    """
    Validates and cleans the list of explanatory covariates.
    Strictly forbids inclusion of protected demographic attributes.
    """
    cleaned: List[str] = []
    for c in covariates:
        norm = c.strip().lower()
        if norm in PROTECTED_ATTRIBUTES:
            raise ProtectedAttributeViolationError(
                f"Protected attribute '{c}' cannot be used as an explanatory covariate in Oaxaca-Blinder decomposition. "
                "Demographic factors cannot explain away pay disparity."
            )
        if norm not in cleaned:
            cleaned.append(norm)
    return cleaned


def build_design_matrix(
    df: pd.DataFrame,
    covariates: List[str],
    min_cell_size: int = DEFAULT_MIN_CELL_SIZE,
) -> Tuple[pd.DataFrame, Dict[str, List[str]]]:
    """
    Constructs a full-rank OLS design matrix from raw employee DataFrame.
    Categorical columns are dummy-encoded. Cells with fewer than min_cell_size
    observations across groups are excluded to maintain privacy and matrix stability.
    
    Returns:
        design_df: DataFrame with numeric columns ready for OLS (without constant).
        factor_mapping: Mapping from broad factor category -> list of column names.
    """
    factor_mapping: Dict[str, List[str]] = {}
    cols_to_concat = []

    for cov in covariates:
        if cov not in df.columns:
            continue

        if cov in ("department", "role", "role_family"):
            factor_group = "Role & Department"
        elif cov in ("job_level", "tenure", "experience_years", "work_exp"):
            factor_group = "Experience & Seniority"
        elif cov in ("education", "degree"):
            factor_group = "Education & Training"
        elif cov in ("country", "location", "region"):
            factor_group = "Location & Geography"
        else:
            factor_group = "Other Observable Factors"

        if factor_group not in factor_mapping:
            factor_mapping[factor_group] = []

        series = df[cov]
        if series.dtype == "object" or series.dtype.name == "category" or isinstance(series.iloc[0], str):
            # Categorical dummy encoding
            val_counts = series.value_counts()
            # Prune rare categories
            valid_categories = val_counts[val_counts >= min_cell_size].index.tolist()
            if len(valid_categories) <= 1:
                continue

            filtered_series = series.where(series.isin(valid_categories), other=np.nan)
            dummies = pd.get_dummies(filtered_series, prefix=cov, drop_first=True, dtype=float)
            cols_to_concat.append(dummies)
            factor_mapping[factor_group].extend(dummies.columns.tolist())
        else:
            # Continuous numerical covariate
            num_series = pd.to_numeric(series, errors="coerce")
            # Fill missing with median
            median_val = num_series.median()
            filled_series = num_series.fillna(median_val if not np.isnan(median_val) else 0.0)
            col_df = pd.DataFrame({cov: filled_series}, index=df.index)
            cols_to_concat.append(col_df)
            factor_mapping[factor_group].append(cov)

    if not cols_to_concat:
        raise InsufficientDataError("No valid explanatory covariates available to construct design matrix.")

    full_matrix = pd.concat(cols_to_concat, axis=1)

    # Prune empty factor groups
    factor_mapping = {k: v for k, v in factor_mapping.items() if v}

    return full_matrix, factor_mapping


def run_oaxaca_twofold(
    y_ref: np.ndarray,
    X_ref: np.ndarray,
    y_focal: np.ndarray,
    X_focal: np.ndarray,
    col_names: List[str],
    factor_mapping: Dict[str, List[str]],
) -> Dict[str, Any]:
    """
    Computes twofold Oaxaca-Blinder decomposition using reference group wage structure (beta_ref).
    
    Y = ln(salary)
    Delta ln(W) = y_bar_ref - y_bar_focal
    Explained = sum_j (X_bar_ref,j - X_bar_focal,j) * beta_ref,j
    Unexplained = Delta ln(W) - Explained
    """
    # Add constant
    X_ref_c = sm.add_constant(X_ref, has_constant="add")
    X_focal_c = sm.add_constant(X_focal, has_constant="add")

    # Fit OLS models
    try:
        model_ref = sm.OLS(y_ref, X_ref_c).fit()
        model_focal = sm.OLS(y_focal, X_focal_c).fit()
    except Exception as e:
        logger.warning("OLS regression failed in Oaxaca-Blinder: %s", e)
        raise InsufficientDataError(f"Collinearity or rank deficiency prevented OLS estimation: {e}")

    mean_y_ref = float(np.mean(y_ref))
    mean_y_focal = float(np.mean(y_focal))
    total_gap_log = mean_y_ref - mean_y_focal

    mean_x_ref = np.mean(X_ref, axis=0)
    mean_x_focal = np.mean(X_focal, axis=0)

    # beta_ref without constant (index 0 is const)
    beta_ref_slopes = model_ref.params[1:]

    # Overall explained component: Delta X * beta_ref
    diff_X = mean_x_ref - mean_x_focal
    var_contributions = diff_X * beta_ref_slopes
    total_explained_log = float(np.sum(var_contributions))
    total_unexplained_log = float(total_gap_log - total_explained_log)

    # Detailed contributions by factor group
    factor_results = []
    col_to_idx = {name: idx for idx, name in enumerate(col_names)}

    for factor_group, vars_in_group in factor_mapping.items():
        indices = [col_to_idx[v] for v in vars_in_group if v in col_to_idx]
        if not indices:
            continue
        group_log_diff = float(np.sum(var_contributions[indices]))
        group_percent = float((group_log_diff / total_gap_log * 100.0) if total_gap_log != 0 else 0.0)
        factor_results.append({
            "factor_group": factor_group,
            "variables": vars_in_group,
            "log_diff": round(group_log_diff, 4),
            "percent_of_gap": round(group_percent, 1),
        })

    # Total percentages
    explained_percent = (total_explained_log / total_gap_log * 100.0) if total_gap_log != 0 else 0.0
    unexplained_percent = (total_unexplained_log / total_gap_log * 100.0) if total_gap_log != 0 else 0.0

    # Geometric / approximate percentage gap
    gap_percent = (1.0 - math.exp(-total_gap_log)) * 100.0

    return {
        "total_gap_log": round(total_gap_log, 4),
        "total_gap_percent": round(gap_percent, 1),
        "explained_log": round(total_explained_log, 4),
        "explained_percent": round(explained_percent, 1),
        "unexplained_log": round(total_unexplained_log, 4),
        "unexplained_percent": round(unexplained_percent, 1),
        "factors": factor_results,
        "r_squared_focal": round(float(model_focal.rsquared), 3),
        "r_squared_ref": round(float(model_ref.rsquared), 3),
    }


def compute_decomposition(
    employees_df: pd.DataFrame,
    focal_filter: pd.Series,
    ref_filter: pd.Series,
    covariates: Optional[List[str]] = None,
    min_group_size: int = DEFAULT_MIN_GROUP_SIZE,
    n_boot: int = DEFAULT_BOOTSTRAP_ITERATIONS,
    seed: int = DEFAULT_SEED,
    min_salary: float = MIN_SALARY,
    max_salary: float = MAX_SALARY,
) -> Dict[str, Any]:
    """
    Computes Oaxaca-Blinder pay gap decomposition with bootstrap confidence intervals.
    
    Guards:
    1. Sample size >= min_group_size (default 30) per cohort.
    2. Zero protected attributes in covariates.
    3. Handles missing covariates and enforces salary range bounds.
    """
    active_covariates = validate_covariates(covariates or APPROVED_DEFAULT_COVARIATES)

    # 1. Salary cleaning and cohort partitioning
    df = employees_df.copy()
    if "salary" not in df.columns:
        raise InsufficientDataError("Dataset does not contain a salary column required for pay gap decomposition.")

    df["salary"] = pd.to_numeric(df["salary"], errors="coerce")
    df = df.dropna(subset=["salary"])
    df = df[(df["salary"] >= min_salary) & (df["salary"] <= max_salary)]

    df_ref = df[ref_filter.reindex(df.index, fill_value=False)].copy()
    df_focal = df[focal_filter.reindex(df.index, fill_value=False)].copy()

    n_ref = len(df_ref)
    n_focal = len(df_focal)

    # Guard 1: Privacy suppression floor (k < 5)
    if n_focal < 5 or n_ref < 5:
        return {
            "status": "suppressed",
            "message": "Fewer than 5 observations in demographic group; suppressed for privacy.",
            "sample_sizes": {"focal_count": n_focal, "reference_count": n_ref},
            "limitation_disclaimer": "Unexplained does not mean discrimination. It can reflect factors not measured here.",
        }

    # Guard 2: Minimum econometric stability threshold (n >= 30)
    if n_focal < min_group_size or n_ref < min_group_size:
        return {
            "status": "insufficient_data",
            "message": f"Sample size (focal={n_focal}, reference={n_ref}) is below the minimum threshold of {min_group_size} required for reliable econometric decomposition.",
            "sample_sizes": {"focal_count": n_focal, "reference_count": n_ref},
            "limitation_disclaimer": "Unexplained does not mean discrimination. It can reflect factors not measured here.",
        }

    # Combined dataset for consistent one-hot dummy columns
    combined = pd.concat([df_ref.assign(_is_ref=1), df_focal.assign(_is_ref=0)], ignore_index=True)

    try:
        X_all, factor_mapping = build_design_matrix(combined, active_covariates)
    except InsufficientDataError as e:
        return {
            "status": "insufficient_data",
            "message": str(e),
            "sample_sizes": {"focal_count": n_focal, "reference_count": n_ref},
            "limitation_disclaimer": "Unexplained does not mean discrimination. It can reflect factors not measured here.",
        }

    col_names = X_all.columns.tolist()
    y_all = np.log(combined["salary"].to_numpy(dtype=float))
    is_ref_mask = (combined["_is_ref"] == 1).to_numpy()

    y_ref = y_all[is_ref_mask]
    X_ref = X_all.iloc[is_ref_mask].to_numpy(dtype=float)
    y_focal = y_all[~is_ref_mask]
    X_focal = X_all.iloc[~is_ref_mask].to_numpy(dtype=float)

    # Point estimate decomposition
    point = run_oaxaca_twofold(y_ref, X_ref, y_focal, X_focal, col_names, factor_mapping)

    # Bootstrap Confidence Intervals
    rng = np.random.default_rng(seed)
    boot_gap_pct = []
    boot_exp_pct = []
    boot_unexp_pct = []
    boot_factor_pct: Dict[str, List[float]] = {f["factor_group"]: [] for f in point["factors"]}

    for _ in range(n_boot):
        idx_ref_b = rng.choice(n_ref, size=n_ref, replace=True)
        idx_focal_b = rng.choice(n_focal, size=n_focal, replace=True)

        try:
            b_res = run_oaxaca_twofold(
                y_ref[idx_ref_b],
                X_ref[idx_ref_b],
                y_focal[idx_focal_b],
                X_focal[idx_focal_b],
                col_names,
                factor_mapping,
            )
            boot_gap_pct.append(b_res["total_gap_percent"])
            boot_exp_pct.append(b_res["explained_percent"])
            boot_unexp_pct.append(b_res["unexplained_percent"])
            for f in b_res["factors"]:
                fg = f["factor_group"]
                if fg in boot_factor_pct:
                    boot_factor_pct[fg].append(f["percent_of_gap"])
        except Exception:
            continue

    # Compute 95% Percentiles
    def get_ci(arr: List[float]) -> Tuple[Optional[float], Optional[float]]:
        if len(arr) < (n_boot * 0.5):
            return None, None
        return round(float(np.percentile(arr, 2.5)), 1), round(float(np.percentile(arr, 97.5)), 1)

    ci_gap_low, ci_gap_high = get_ci(boot_gap_pct)
    ci_exp_low, ci_exp_high = get_ci(boot_exp_pct)
    ci_unexp_low, ci_unexp_high = get_ci(boot_unexp_pct)

    factors_with_ci = []
    for f in point["factors"]:
        fg = f["factor_group"]
        f_low, f_high = get_ci(boot_factor_pct.get(fg, []))
        factors_with_ci.append({
            **f,
            "ci_low": f_low,
            "ci_high": f_high,
        })

    exp_pct = point["explained_percent"]
    unexp_pct = point["unexplained_percent"]

    summary = (
        f"About {exp_pct:.1f}% of the gap is associated with differences in observable factors "
        f"like role and experience; {unexp_pct:.1f}% is not explained by the factors in this data."
    )

    return {
        "status": "available",
        "sample_sizes": {
            "focal_count": n_focal,
            "reference_count": n_ref,
        },
        "decomposition_variant": "twofold_reference_coefficients",
        "currency": "USD",
        "total_gap_log": point["total_gap_log"],
        "total_gap_percent": point["total_gap_percent"],
        "ci_low": ci_gap_low,
        "ci_high": ci_gap_high,
        "explained": {
          "log_diff": point["explained_log"],
          "percent_of_gap": exp_pct,
          "ci_low": ci_exp_low,
          "ci_high": ci_exp_high,
          "factors": factors_with_ci,
        },
        "unexplained": {
          "log_diff": point["unexplained_log"],
          "percent_of_gap": unexp_pct,
          "ci_low": ci_unexp_low,
          "ci_high": ci_unexp_high,
        },
        "summary_sentence": summary,
        "limitation_disclaimer": "Unexplained does not mean discrimination. It can reflect factors not measured here.",
        "covariates_used": active_covariates,
        "protected_attributes_excluded": list(PROTECTED_ATTRIBUTES),
        "model_diagnostics": {
          "r_squared_focal": point["r_squared_focal"],
          "r_squared_reference": point["r_squared_ref"],
          "n_boot": n_boot,
          "seed": seed,
        },
    }

