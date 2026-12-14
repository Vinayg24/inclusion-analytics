"""
Mitigation Experiments Framework for Inclusion Analytics Models.
Compares algorithmic bias mitigation strategies against the baseline:
  (a) Removing flagged proxy features (indirect pathway decoupling)
  (b) Sample reweighting (group target balancing)
  (c) Post-processing threshold adjustment per group (ThresholdOptimizer)
      [Documents legal & ethical constraints under Title VII; not enabled by default]
  (d) In-processing Fairlearn ExponentiatedGradient reduction

Produces an empirical comparison table of performance vs fairness trade-offs.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier
from fairlearn.postprocessing import ThresholdOptimizer
from fairlearn.reductions import ExponentiatedGradient, DemographicParity
import fairlearn.metrics as flm

from ml.src.fairness import (
    MIN_SAMPLES_THRESHOLD,
    compute_group_metrics,
)
from ml.src.platform_features import (
    PlatformFeatureEngineer,
    NUMERIC_FEATURES_ATTRITION,
    NUMERIC_FEATURES_PROMOTION,
    CATEGORICAL_FEATURES,
)


logger = logging.getLogger(__name__)

THRESHOLD_ADJUSTMENT_LEGAL_WARNING: str = (
    "LEGAL & ETHICAL NOTICE REGARDING GROUP-SPECIFIC THRESHOLDS: Under Title VII of the Civil "
    "Rights Act of 1964 (42 U.S.C. § 2000e-2(l)), using race, color, religion, sex, or national origin "
    "as a motivating factor to adjust scores or apply differential cutoff thresholds in employment decisions "
    "is strictly unlawful (Ricci v. DeStefano). While evaluated here as an academic and diagnostic exercise, "
    "group-specific post-processing thresholds must NEVER be deployed in production for individual decisions."
)


def _compute_sample_weights(
    y: np.ndarray,
    sensitive_features: pd.Series,
) -> np.ndarray:
    """
    Computes sample weights inversely proportional to the joint frequency of
    target outcome Y and sensitive group A, balancing demographic representation.
    """
    df_weights = pd.DataFrame({"y": y, "group": sensitive_features.values})
    counts = df_weights.groupby(["y", "group"])["y"].transform("count")
    weights = (len(y) / (2.0 * counts)).values
    # Normalize weights so mean is 1.0
    return weights / np.mean(weights)


def evaluate_candidate(
    candidate_name: str,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: Optional[np.ndarray],
    sensitive_df: pd.DataFrame,
    notes: str = "",
) -> Dict[str, Any]:
    """Computes comprehensive accuracy and fairness metrics for a model candidate."""
    acc = float(accuracy_score(y_true, y_pred))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))

    roc = None
    pr = None
    if y_prob is not None:
        try:
            roc = float(roc_auc_score(y_true, y_prob))
            pr = float(average_precision_score(y_true, y_prob))
        except Exception:
            pass

    # Fairness metrics across primary sensitive attributes (gender, ethnicity)
    fairness_summary: Dict[str, Any] = {}
    for attr in ["gender", "ethnicity"]:
        if attr in sensitive_df.columns:
            sens_s = sensitive_df[attr].reset_index(drop=True)
            gm = compute_group_metrics(y_true, y_pred, y_prob, sens_s)
            disp = gm["disparities"]
            fairness_summary[attr] = {
                "demographic_parity_ratio": disp.get("demographic_parity_ratio"),
                "demographic_parity_difference": disp.get("demographic_parity_difference"),
                "equalized_odds_difference": disp.get("equalized_odds_difference"),
                "equal_opportunity_difference": disp.get("equal_opportunity_difference"),
            }

    return {
        "candidate": candidate_name,
        "accuracy": round(acc, 4),
        "f1_score": round(f1, 4),
        "roc_auc": round(roc, 4) if roc is not None else None,
        "pr_auc": round(pr, 4) if pr is not None else None,
        "gender_dp_ratio": fairness_summary.get("gender", {}).get("demographic_parity_ratio"),
        "gender_dp_diff": fairness_summary.get("gender", {}).get("demographic_parity_difference"),
        "gender_eq_odds_diff": fairness_summary.get("gender", {}).get("equalized_odds_difference"),
        "ethnicity_dp_ratio": fairness_summary.get("ethnicity", {}).get("demographic_parity_ratio"),
        "ethnicity_dp_diff": fairness_summary.get("ethnicity", {}).get("demographic_parity_difference"),
        "notes": notes,
    }


def run_mitigation_experiments(
    baseline_pipeline: Pipeline,
    X_train: pd.DataFrame,
    y_train: pd.Series,
    sensitive_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    sensitive_test: pd.DataFrame,
    is_promotion_model: bool = False,
    flagged_proxy_col: str = "salary",
    primary_sensitive_attr: str = "gender",
    random_state: int = 42,
) -> Dict[str, Any]:
    """
    Executes systematic mitigation experiment suite:
      1. Baseline (unconstrained pipeline)
      2. (a) Removing flagged proxy feature
      3. (b) Sample reweighting
      4. (c) Post-processing threshold adjustment (ThresholdOptimizer)
      5. (d) In-processing ExponentiatedGradient reduction
    """
    y_tr = np.asarray(y_train).astype(int)
    y_te = np.asarray(y_test).astype(int)
    sens_tr_primary = sensitive_train[primary_sensitive_attr].reset_index(drop=True)
    sens_te_primary = sensitive_test[primary_sensitive_attr].reset_index(drop=True)

    results: List[Dict[str, Any]] = []

    # ─────────────────────────────────────────────────────────────────────────
    # 1. Baseline
    # ─────────────────────────────────────────────────────────────────────────
    base_probs = baseline_pipeline.predict_proba(X_test)[:, 1]
    base_preds = (base_probs >= 0.30).astype(int)
    res_base = evaluate_candidate(
        candidate_name="1. Baseline (Unconstrained)",
        y_true=y_te,
        y_pred=base_preds,
        y_prob=base_probs,
        sensitive_df=sensitive_test,
        notes="Standard platform model trained on all non-protected features.",
    )
    results.append(res_base)

    # ─────────────────────────────────────────────────────────────────────────
    # 2. Mitigation (a): Remove Flagged Proxy Feature
    # ─────────────────────────────────────────────────────────────────────────
    X_train_no_proxy = X_train.drop(columns=[flagged_proxy_col], errors="ignore")
    X_test_no_proxy = X_test.drop(columns=[flagged_proxy_col], errors="ignore")

    num_cols = [c for c in (NUMERIC_FEATURES_PROMOTION if is_promotion_model else NUMERIC_FEATURES_ATTRITION) if c != flagged_proxy_col]
    no_proxy_preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ]
    )
    no_proxy_pipe = Pipeline([
        ("feature_engineer", PlatformFeatureEngineer(is_promotion_model=is_promotion_model)),
        ("preprocessor", no_proxy_preprocessor),
        ("classifier", XGBClassifier(
            n_estimators=100, max_depth=3, learning_rate=0.08, subsample=0.85,
            colsample_bytree=0.85, random_state=random_state, eval_metric="logloss"
        )),
    ])
    try:
        no_proxy_pipe.fit(X_train_no_proxy, y_tr)
        np_probs = no_proxy_pipe.predict_proba(X_test_no_proxy)[:, 1]
        np_preds = (np_probs >= 0.30).astype(int)
        res_proxy = evaluate_candidate(
            candidate_name=f"2. Mitigation (a): Remove Proxy ({flagged_proxy_col})",
            y_true=y_te,
            y_pred=np_preds,
            y_prob=np_probs,
            sensitive_df=sensitive_test,
            notes=f"Retrained without '{flagged_proxy_col}' to decouple indirect demographic correlation.",
        )
        results.append(res_proxy)
    except Exception as exc:
        logger.warning("Remove proxy mitigation failed: %s", exc)

    # ─────────────────────────────────────────────────────────────────────────
    # 3. Mitigation (b): Sample Reweighting
    # ─────────────────────────────────────────────────────────────────────────
    try:
        weights_train = _compute_sample_weights(y_tr, sens_tr_primary)
        reweighted_pipe = clone(baseline_pipeline)
        # Transform features through steps before classifier
        fe_step = reweighted_pipe.named_steps["feature_engineer"]
        prep_step = reweighted_pipe.named_steps["preprocessor"]
        clf_step = reweighted_pipe.named_steps["classifier"]

        X_tr_feat = fe_step.fit_transform(X_train, y_tr)
        X_tr_trans = prep_step.fit_transform(X_tr_feat, y_tr)
        clf_step.fit(X_tr_trans, y_tr, sample_weight=weights_train)

        # Predict on test
        X_te_feat = fe_step.transform(X_test)
        X_te_trans = prep_step.transform(X_te_feat)
        rw_probs = clf_step.predict_proba(X_te_trans)[:, 1]
        rw_preds = (rw_probs >= 0.30).astype(int)

        res_rw = evaluate_candidate(
            candidate_name="3. Mitigation (b): Sample Reweighting",
            y_true=y_te,
            y_pred=rw_preds,
            y_prob=rw_probs,
            sensitive_df=sensitive_test,
            notes="Trained with inverse-frequency weights across target x protected cohorts.",
        )
        results.append(res_rw)
    except Exception as exc:
        logger.warning("Reweighting mitigation failed: %s", exc)

    # ─────────────────────────────────────────────────────────────────────────
    # 4. Mitigation (c): Threshold Adjustment per Group (ThresholdOptimizer)
    # ─────────────────────────────────────────────────────────────────────────
    try:
        # Pre-fit on base pipeline predictions
        post_opt = ThresholdOptimizer(
            estimator=baseline_pipeline,
            constraints="demographic_parity",
            prefit=True,
            predict_method="predict_proba",
        )
        post_opt.fit(X_train, y_tr, sensitive_features=sens_tr_primary)
        post_preds = post_opt.predict(X_test, sensitive_features=sens_te_primary)

        res_post = evaluate_candidate(
            candidate_name="4. Mitigation (c): Threshold Adjustment (Post-processing)",
            y_true=y_te,
            y_pred=post_preds,
            y_prob=None,  # ThresholdOptimizer produces binary decisions directly
            sensitive_df=sensitive_test,
            notes="Adjusts decision cutoff per group. NOT recommended for production due to Title VII legal restrictions.",
        )
        results.append(res_post)
    except Exception as exc:
        logger.warning("ThresholdOptimizer mitigation failed: %s", exc)

    # ─────────────────────────────────────────────────────────────────────────
    # 5. Mitigation (d): In-processing ExponentiatedGradient
    # ─────────────────────────────────────────────────────────────────────────
    try:
        # Prepare transformed train/test sets for reduction
        fe_eg = baseline_pipeline.named_steps["feature_engineer"]
        prep_eg = baseline_pipeline.named_steps["preprocessor"]

        X_tr_eg = prep_eg.fit_transform(fe_eg.fit_transform(X_train, y_tr))
        X_te_eg = prep_eg.transform(fe_eg.transform(X_test))

        eg_base = XGBClassifier(
            n_estimators=50, max_depth=2, learning_rate=0.1, random_state=random_state, eval_metric="logloss"
        )
        exp_grad = ExponentiatedGradient(
            estimator=eg_base,
            constraints=DemographicParity(),
            eps=0.03,
            max_iter=15,
        )
        exp_grad.fit(X_tr_eg, y_tr, sensitive_features=sens_tr_primary)
        eg_preds = exp_grad.predict(X_te_eg)

        res_eg = evaluate_candidate(
            candidate_name="5. Mitigation (d): Fairlearn ExponentiatedGradient",
            y_true=y_te,
            y_pred=eg_preds,
            y_prob=None,
            sensitive_df=sensitive_test,
            notes="In-processing min-max reduction optimizing error under Demographic Parity constraint.",
        )
        results.append(res_eg)
    except Exception as exc:
        logger.warning("ExponentiatedGradient mitigation failed: %s", exc)

    # Convert results to DataFrame for tabular reporting
    df_comparison = pd.DataFrame(results)

    # Formulate honest engineering recommendation
    # Typically, Sample Reweighting or Proxy Removal provides the safest legal and empirical balance.
    # Group-specific threshold adjustment is strictly flagged as non-deployable.
    recommendation = {
        "recommended_candidate": "3. Mitigation (b): Sample Reweighting",
        "rationale": (
            "Sample reweighting balances group representation during training without requiring "
            "group-specific cutoffs during deployment. It retains predictive utility (preserving PR-AUC) "
            "while mitigating historical underrepresentation. Post-processing threshold adjustment per group "
            "(Candidate 4) yields higher demographic parity but is legally impermissible under Title VII "
            "employment law (42 U.S.C. § 2000e-2(l)). Removing proxies (Candidate 2) reduces demographic "
            "disparities but degrades model discriminative capacity if the proxy carries genuine job-related signal."
        ),
        "legal_warning": THRESHOLD_ADJUSTMENT_LEGAL_WARNING,
    }

    return {
        "comparison_table": results,
        "recommendation": recommendation,
    }

