"""
Fairness Auditing Engine for Inclusion Analytics.
Evaluates algorithmic disparities across demographic cohorts using Fairlearn.

Principles & Guarantees:
1. Honesty: Never declares a model "fair". Only reports measured statistical disparities,
   confidence intervals, and methodological limits.
2. Privacy & Small-Cell Suppression: Any intersectional or demographic subgroup with
   fewer than 30 samples is flagged as "insufficient data" and suppressed to prevent
   unreliable estimates or indirect individual identification.
3. Separation of Concerns: Protected attributes (gender, ethnicity) are strictly received
   from an audit-only dataframe and never accessed as model features.
4. Confidence Bounds: Uses bootstrap resampling (95% CI) to ensure small differences
   are not over-interpreted.
5. Proxy Detection: Measures association (mutual information) between features and
   protected attributes to identify indirect disparity pathways.
6. Non-Legal Disclaimer: Explains that screening heuristics (e.g. four-fifths rule)
   are statistical screening tools, not formal legal determinations of discrimination.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np
import pandas as pd
from sklearn.feature_selection import mutual_info_classif
from sklearn.metrics import brier_score_loss, confusion_matrix
import fairlearn.metrics as flm


logger = logging.getLogger(__name__)

MIN_SAMPLES_THRESHOLD: int = 30
DEMOGRAPHIC_PARITY_RATIO_THRESHOLD: float = 0.80
EQUAL_OPPORTUNITY_DIFF_THRESHOLD: float = 0.10
EQUALIZED_ODDS_DIFF_THRESHOLD: float = 0.10
PROXY_MUTUAL_INFO_THRESHOLD: float = 0.05

FOUR_FIFTHS_RULE_DISCLAIMER: str = (
    "The 80% (four-fifths) parity ratio rule is an empirical regulatory screening heuristic "
    "originating from the EEOC Uniform Guidelines on Employee Selection Procedures. It serves "
    "as an automated initial flag for potential disparate impact requiring further audit, NOT as "
    "a legal determination of unlawful discrimination or proof of discriminatory intent. Real-world "
    "legal assessment requires formal job-relatedness validation and business necessity defense."
)

FAIRNESS_LIMITATIONS_DISCLAIMER: str = (
    "Algorithmic fairness metrics capture mathematical parity across isolated statistical "
    "definitions. Different fairness definitions (e.g., demographic parity vs. equalized odds vs. "
    "calibration) are mathematically incompatible when base rates differ across groups (the "
    "Impossibility Theorem of Machine Learning Fairness). A model meeting demographic parity may "
    "exhibit disparate error rates, and vice versa. This audit documents measured trade-offs but "
    "cannot certify that a deployment is bias-free."
)


def _safe_float(val: Any) -> Optional[float]:
    """Converts numpy / pandas numeric types to Python float or None if NaN/inf."""
    if val is None or pd.isna(val) or np.isinf(val):
        return None
    return round(float(val), 4)


def compute_group_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: Optional[np.ndarray],
    sensitive_group: pd.Series,
    min_samples: int = MIN_SAMPLES_THRESHOLD,
) -> Dict[str, Any]:
    """
    Computes disaggregated group metrics using Fairlearn MetricFrame with
    strict privacy/reliability small-cell suppression (< min_samples).
    """
    sensitive_group = pd.Series(sensitive_group).astype(str)
    unique_groups = sensitive_group.unique()

    group_results: Dict[str, Any] = {}
    valid_groups_for_disparity = []

    for grp in unique_groups:
        mask = (sensitive_group == grp)
        count = int(mask.sum())

        if count < min_samples:
            group_results[grp] = {
                "count": count,
                "insufficient_data": True,
                "reason": f"Sample size (N={count}) is below privacy & statistical threshold of {min_samples}.",
                "base_rate": None,
                "selection_rate": None,
                "true_positive_rate": None,
                "false_positive_rate": None,
                "calibration_brier": None,
            }
            continue

        valid_groups_for_disparity.append(grp)
        y_t_grp = y_true[mask]
        y_p_grp = y_pred[mask]
        y_prob_grp = y_prob[mask] if y_prob is not None else None

        base_rate = float(y_t_grp.mean())
        sel_rate = float(y_p_grp.mean())

        # TPR and FPR
        tn, fp, fn, tp = confusion_matrix(y_t_grp, y_p_grp, labels=[0, 1]).ravel()
        tpr = float(tp / (tp + fn)) if (tp + fn) > 0 else 0.0
        fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0

        brier = None
        if y_prob_grp is not None:
            brier = float(brier_score_loss(y_t_grp, y_prob_grp))

        group_results[grp] = {
            "count": count,
            "insufficient_data": False,
            "base_rate": _safe_float(base_rate),
            "selection_rate": _safe_float(sel_rate),
            "true_positive_rate": _safe_float(tpr),
            "false_positive_rate": _safe_float(fpr),
            "calibration_brier": _safe_float(brier),
        }

    # Summary disparity metrics across valid groups with sufficient sample size
    if len(valid_groups_for_disparity) >= 2:
        valid_mask = sensitive_group.isin(valid_groups_for_disparity)
        valid_y_t = y_true[valid_mask]
        valid_y_p = y_pred[valid_mask]
        valid_sens = sensitive_group[valid_mask]

        dp_diff = flm.demographic_parity_difference(valid_y_t, valid_y_p, sensitive_features=valid_sens)
        dp_ratio = flm.demographic_parity_ratio(valid_y_t, valid_y_p, sensitive_features=valid_sens)
        eq_odds_diff = flm.equalized_odds_difference(valid_y_t, valid_y_p, sensitive_features=valid_sens)
        eq_opp_diff = flm.equal_opportunity_difference(valid_y_t, valid_y_p, sensitive_features=valid_sens)

        disparities = {
            "demographic_parity_difference": _safe_float(dp_diff),
            "demographic_parity_ratio": _safe_float(dp_ratio),
            "equalized_odds_difference": _safe_float(eq_odds_diff),
            "equal_opportunity_difference": _safe_float(eq_opp_diff),
            "evaluated_groups_count": len(valid_groups_for_disparity),
            "suppressed_groups_count": len(unique_groups) - len(valid_groups_for_disparity),
        }
    else:
        disparities = {
            "demographic_parity_difference": None,
            "demographic_parity_ratio": None,
            "equalized_odds_difference": None,
            "equal_opportunity_difference": None,
            "evaluated_groups_count": len(valid_groups_for_disparity),
            "suppressed_groups_count": len(unique_groups) - len(valid_groups_for_disparity),
            "note": "Fewer than 2 groups had sufficient sample size (N >= 30) for disparity calculation.",
        }

    return {
        "groups": group_results,
        "disparities": disparities,
    }


def compute_bootstrap_confidence_intervals(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    sensitive_features: pd.Series,
    n_bootstraps: int = 500,
    ci_level: float = 0.95,
    min_samples: int = MIN_SAMPLES_THRESHOLD,
    random_state: int = 42,
) -> Dict[str, Any]:
    """
    Computes bootstrap confidence intervals for key disparity metrics
    (Demographic Parity Difference/Ratio, Equalized Odds, Equal Opportunity).
    """
    rng = np.random.RandomState(random_state)
    n = len(y_true)

    dp_diffs: List[float] = []
    dp_ratios: List[float] = []
    eq_odds: List[float] = []
    eq_opps: List[float] = []

    sens_s = pd.Series(sensitive_features).reset_index(drop=True)

    for _ in range(n_bootstraps):
        idx = rng.choice(n, size=n, replace=True)
        b_yt = y_true[idx]
        b_yp = y_pred[idx]
        b_sens = sens_s.iloc[idx]

        # Filter out groups under minimum sample threshold in this sample
        counts = b_sens.value_counts()
        valid = counts[counts >= min_samples].index
        if len(valid) < 2:
            continue

        mask = b_sens.isin(valid)
        v_yt = b_yt[mask]
        v_yp = b_yp[mask]
        v_sens = b_sens[mask]

        try:
            dp_d = flm.demographic_parity_difference(v_yt, v_yp, sensitive_features=v_sens)
            dp_r = flm.demographic_parity_ratio(v_yt, v_yp, sensitive_features=v_sens)
            eo_d = flm.equalized_odds_difference(v_yt, v_yp, sensitive_features=v_sens)
            eopp_d = flm.equal_opportunity_difference(v_yt, v_yp, sensitive_features=v_sens)

            if not np.isnan(dp_d):
                dp_diffs.append(float(dp_d))
            if not np.isnan(dp_r) and not np.isinf(dp_r):
                dp_ratios.append(float(dp_r))
            if not np.isnan(eo_d):
                eq_odds.append(float(eo_d))
            if not np.isnan(eopp_d):
                eq_opps.append(float(eopp_d))
        except Exception:
            continue

    alpha = (1.0 - ci_level) / 2.0
    lower_p = alpha * 100
    upper_p = (1.0 - alpha) * 100

    def _calc_ci(vals: List[float]) -> Dict[str, Optional[float]]:
        if len(vals) < 20:
            return {"mean": None, "ci_lower": None, "ci_upper": None, "ci_level": ci_level}
        return {
            "mean": _safe_float(np.mean(vals)),
            "ci_lower": _safe_float(np.percentile(vals, lower_p)),
            "ci_upper": _safe_float(np.percentile(vals, upper_p)),
            "ci_level": ci_level,
        }

    return {
        "demographic_parity_difference": _calc_ci(dp_diffs),
        "demographic_parity_ratio": _calc_ci(dp_ratios),
        "equalized_odds_difference": _calc_ci(eq_odds),
        "equal_opportunity_difference": _calc_ci(eq_opps),
        "bootstrap_iterations_completed": len(dp_diffs),
    }


def detect_proxies(
    X: pd.DataFrame,
    sensitive_df: pd.DataFrame,
    threshold: float = PROXY_MUTUAL_INFO_THRESHOLD,
    random_state: int = 42,
) -> List[Dict[str, Any]]:
    """
    Evaluates mutual information association between each model feature and
    each protected demographic attribute to detect indirect proxy pathways.
    """
    results: List[Dict[str, Any]] = []

    # Features to examine (exclude employee IDs)
    feat_cols = [c for c in X.columns if c not in ("employee_id", "employee_ref", "hire_date")]

    for sens_col in sensitive_df.columns:
        sens_series = sensitive_df[sens_col].astype(str)
        # Numerical encoding for categorical target in mutual info
        sens_encoded, _ = pd.factorize(sens_series)

        for feat in feat_cols:
            col_series = X[feat]

            try:
                if pd.api.types.is_numeric_dtype(col_series):
                    val_arr = col_series.fillna(col_series.median()).values.reshape(-1, 1)
                    discrete = [False]
                else:
                    encoded, _ = pd.factorize(col_series.astype(str))
                    val_arr = encoded.reshape(-1, 1)
                    discrete = [True]

                mi = float(mutual_info_classif(
                    val_arr,
                    sens_encoded,
                    discrete_features=discrete,
                    random_state=random_state,
                )[0])
            except Exception:
                mi = 0.0

            is_flagged = mi >= threshold

            flag_reason = (
                f"Feature exhibits mutual information of {mi:.3f} >= {threshold:.3f} with protected "
                f"attribute '{sens_col}'. This indicates potential proxy risk where historical demographic "
                f"disparities (e.g. occupational sorting, wage compression) may indirectly influence predictions."
                if is_flagged else
                f"Mutual information of {mi:.3f} is below screening threshold {threshold:.3f}."
            )

            results.append({
                "feature": feat,
                "protected_attribute": sens_col,
                "mutual_information": _safe_float(mi),
                "is_proxy_flagged": is_flagged,
                "explanation": flag_reason,
            })

    # Sort flagged first, then by mutual info descending
    results.sort(key=lambda x: (not x["is_proxy_flagged"], -x["mutual_information"]))
    return results


def audit_model_fairness(
    model: Any,
    X: pd.DataFrame,
    y: Union[np.ndarray, pd.Series],
    sensitive_df: pd.DataFrame,
    decision_threshold: float = 0.50,
    n_bootstraps: int = 500,
    min_samples: int = MIN_SAMPLES_THRESHOLD,
    random_state: int = 42,
) -> Dict[str, Any]:
    """
    Comprehensive fairness audit of a trained model pipeline.
    Evaluates:
      1. Single-attribute fairness (gender, ethnicity).
      2. Intersectional fairness (gender x ethnicity) with small-cell suppression.
      3. Bootstrap confidence intervals (95% CI).
      4. Proxy association analysis.
      5. Four-fifths screening evaluation and limitation disclaimers.
    """
    y_true = np.asarray(y).astype(int)
    y_prob = model.predict_proba(X)[:, 1]
    y_pred = (y_prob >= decision_threshold).astype(int)

    # 1. Single attribute audits
    attribute_audits: Dict[str, Any] = {}
    screening_flags: List[Dict[str, Any]] = []

    for attr in sensitive_df.columns:
        sens_s = sensitive_df[attr].reset_index(drop=True)
        metrics = compute_group_metrics(y_true, y_pred, y_prob, sens_s, min_samples=min_samples)
        ci = compute_bootstrap_confidence_intervals(
            y_true, y_pred, sens_s,
            n_bootstraps=n_bootstraps,
            min_samples=min_samples,
            random_state=random_state,
        )

        dp_ratio = metrics["disparities"].get("demographic_parity_ratio")
        is_ratio_flagged = (dp_ratio is not None and dp_ratio < DEMOGRAPHIC_PARITY_RATIO_THRESHOLD)

        eo_diff = metrics["disparities"].get("equal_opportunity_difference")
        is_eo_flagged = (eo_diff is not None and eo_diff > EQUAL_OPPORTUNITY_DIFF_THRESHOLD)

        if is_ratio_flagged:
            screening_flags.append({
                "attribute": attr,
                "metric": "demographic_parity_ratio",
                "value": dp_ratio,
                "threshold": DEMOGRAPHIC_PARITY_RATIO_THRESHOLD,
                "rule": "Four-Fifths Screening Heuristic (Ratio < 0.80)",
                "interpretation": (
                    f"Selection rate ratio across {attr} cohorts is {dp_ratio:.3f} < 0.80. "
                    "This triggers an organizational review flag under the four-fifths screening rule."
                ),
            })

        if is_eo_flagged:
            screening_flags.append({
                "attribute": attr,
                "metric": "equal_opportunity_difference",
                "value": eo_diff,
                "threshold": EQUAL_OPPORTUNITY_DIFF_THRESHOLD,
                "rule": "Equal Opportunity Disparity (> 0.10)",
                "interpretation": (
                    f"True positive rate gap across {attr} cohorts is {eo_diff:.3f} > 0.10. "
                    "Model exhibits divergent recall between groups."
                ),
            })

        attribute_audits[attr] = {
            "group_breakdown": metrics["groups"],
            "disparity_metrics": metrics["disparities"],
            "confidence_intervals": ci,
            "screening_flagged": is_ratio_flagged or is_eo_flagged,
        }

    # 2. Intersectional audit (gender x ethnicity)
    if "gender" in sensitive_df.columns and "ethnicity" in sensitive_df.columns:
        intersectional_series = (
            sensitive_df["gender"].astype(str) + " * " + sensitive_df["ethnicity"].astype(str)
        )
        intersectional_metrics = compute_group_metrics(
            y_true, y_pred, y_prob, intersectional_series, min_samples=min_samples
        )
        intersectional_audit = {
            "group_breakdown": intersectional_metrics["groups"],
            "disparity_metrics": intersectional_metrics["disparities"],
            "insufficient_data_groups_suppressed": sum(
                1 for g in intersectional_metrics["groups"].values() if g.get("insufficient_data")
            ),
        }
    else:
        intersectional_audit = {"status": "skipped", "reason": "Requires both gender and ethnicity columns."}

    # 3. Proxy detection on input features
    proxy_report = detect_proxies(X, sensitive_df, threshold=PROXY_MUTUAL_INFO_THRESHOLD, random_state=random_state)
    flagged_proxies = [p for p in proxy_report if p["is_proxy_flagged"]]

    return {
        "audit_metadata": {
            "decision_threshold": decision_threshold,
            "min_samples_threshold": min_samples,
            "demographic_parity_ratio_screening_threshold": DEMOGRAPHIC_PARITY_RATIO_THRESHOLD,
            "equal_opportunity_diff_threshold": EQUAL_OPPORTUNITY_DIFF_THRESHOLD,
            "evaluated_samples": len(y_true),
        },
        "single_attribute_audits": attribute_audits,
        "intersectional_audit": intersectional_audit,
        "proxy_analysis": {
            "total_features_evaluated": len(proxy_report),
            "flagged_proxies_count": len(flagged_proxies),
            "flagged_proxies": flagged_proxies,
            "all_features": proxy_report,
        },
        "screening_flags": screening_flags,
        "disclaimers": {
            "four_fifths_rule": FOUR_FIFTHS_RULE_DISCLAIMER,
            "fairness_limitations": FAIRNESS_LIMITATIONS_DISCLAIMER,
        },
    }


def fairness_snapshot(
    predictions_df: pd.DataFrame,
    audit_df: pd.DataFrame,
    min_samples: int = MIN_SAMPLES_THRESHOLD,
) -> Dict[str, Any]:
    """
    Drift-ready fairness monitoring function.
    Can be executed by backend background tasks or audit crons against live predictions.

    Args:
        predictions_df: DataFrame with ['employee_ref', 'score', 'risk_band']
                        and optionally 'actual' if known.
        audit_df: DataFrame with ['employee_ref', 'gender', 'ethnicity'].
        min_samples: Privacy & statistical suppression threshold (default 30).

    Returns:
        Structured disparity snapshot comparing selection rates and parity ratios.
    """
    merged = pd.merge(predictions_df, audit_df, on="employee_ref", how="inner")
    if len(merged) == 0:
        return {
            "status": "error",
            "message": "No matching employee records found between predictions and audit data.",
        }

    # Derive binary selection from score >= 0.30 or risk_band in ('Medium', 'High')
    if "score" in merged.columns:
        y_pred = (merged["score"] >= 0.30).astype(int).values
    elif "risk_band" in merged.columns:
        y_pred = merged["risk_band"].isin(["Medium", "High"]).astype(int).values
    else:
        y_pred = np.zeros(len(merged), dtype=int)

    has_ground_truth = "actual" in merged.columns
    y_true = merged["actual"].astype(int).values if has_ground_truth else y_pred

    snapshot_data: Dict[str, Any] = {
        "timestamp": pd.Timestamp.now(tz="UTC").isoformat(),
        "total_records": len(merged),
        "has_ground_truth": has_ground_truth,
        "attributes": {},
    }

    for attr in ["gender", "ethnicity"]:
        if attr in merged.columns:
            sens_s = merged[attr].astype(str)
            metrics = compute_group_metrics(
                y_true=y_true,
                y_pred=y_pred,
                y_prob=merged["score"].values if "score" in merged.columns else None,
                sensitive_group=sens_s,
                min_samples=min_samples,
            )
            snapshot_data["attributes"][attr] = {
                "groups": metrics["groups"],
                "disparities": metrics["disparities"],
            }

    return snapshot_data

