"""
Unit and integration test suite for the Fairness Auditing & Mitigation Engine.
Verifies:
1. Metric functions return exact known values on toy synthetic matrices.
2. Demographic cells under minimum threshold (N < 30) are strictly suppressed.
3. Proxy detection flags a deliberately planted proxy feature.
4. Mitigation pipelines never use or leak protected attributes into features.
5. fairness_report.json conforms strictly to its Pydantic schema.
6. Auditing is fully deterministic given a fixed random seed.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
import pytest
from pydantic import BaseModel, Field

from ml.src.fairness import (
    MIN_SAMPLES_THRESHOLD,
    DEMOGRAPHIC_PARITY_RATIO_THRESHOLD,
    compute_group_metrics,
    compute_bootstrap_confidence_intervals,
    detect_proxies,
    audit_model_fairness,
    fairness_snapshot,
)
from ml.src.platform_features import (
    PlatformFeatureEngineer,
    NUMERIC_FEATURES_ATTRITION,
    NUMERIC_FEATURES_PROMOTION,
)
from ml.src.train_platform_promotion import build_promotion_pipeline


# ── Pydantic Schema for fairness_report.json ─────────────────────────────────

class DisparityMetricsSchema(BaseModel):
    demographic_parity_difference: Optional[float] = None
    demographic_parity_ratio: Optional[float] = None
    equalized_odds_difference: Optional[float] = None
    equal_opportunity_difference: Optional[float] = None
    evaluated_groups_count: int
    suppressed_groups_count: int


class GroupMetricsSchema(BaseModel):
    count: int
    insufficient_data: bool
    base_rate: Optional[float] = None
    selection_rate: Optional[float] = None
    true_positive_rate: Optional[float] = None
    false_positive_rate: Optional[float] = None
    calibration_brier: Optional[float] = None


class AttributeAuditSchema(BaseModel):
    group_breakdown: Dict[str, GroupMetricsSchema]
    disparity_metrics: DisparityMetricsSchema
    confidence_intervals: Dict[str, Any]
    screening_flagged: bool


class ProxyItemSchema(BaseModel):
    feature: str
    protected_attribute: str
    mutual_information: float
    is_proxy_flagged: bool
    explanation: str


class CandidateComparisonSchema(BaseModel):
    candidate: str
    accuracy: float
    f1_score: float
    roc_auc: Optional[float] = None
    pr_auc: Optional[float] = None
    gender_dp_ratio: Optional[float] = None
    gender_dp_diff: Optional[float] = None
    gender_eq_odds_diff: Optional[float] = None
    notes: str


class ModelFairnessReportSchema(BaseModel):
    model_name: str
    model_version: str
    audited_at: str
    task: str
    target: str
    decision_threshold: float
    audit_metrics: Dict[str, Any]
    mitigation_experiments: Dict[str, Any]


class MasterFairnessReportSchema(BaseModel):
    report_version: str
    generated_at: str
    framework: str
    data_honesty_statement: str
    disclaimers: Dict[str, str]
    models: Dict[str, ModelFairnessReportSchema]


# ── Test Cases ───────────────────────────────────────────────────────────────

def test_metric_functions_known_toy_examples():
    """
    Constructs a deterministic toy confusion matrix with known proportions
    and verifies mathematical correctness of selection rate, TPR, FPR, and parity ratios.
    Group A (40 samples):
      - 20 positives: 15 predicted positive (TP=15, FN=5) -> TPR = 15/20 = 0.75
      - 20 negatives: 5 predicted positive (FP=5, TN=15) -> FPR = 5/20 = 0.25
      -> Selection Rate A = (15 + 5) / 40 = 20 / 40 = 0.50
    Group B (40 samples):
      - 20 positives: 10 predicted positive (TP=10, FN=10) -> TPR = 10/20 = 0.50
      - 20 negatives: 2 predicted positive (FP=2, TN=18) -> FPR = 2/20 = 0.10
      -> Selection Rate B = (10 + 2) / 40 = 12 / 40 = 0.30
    
    Expected Disparities:
      - Demographic Parity Difference = 0.50 - 0.30 = 0.20
      - Demographic Parity Ratio = 0.30 / 0.50 = 0.60
      - Equal Opportunity Difference = |0.75 - 0.50| = 0.25
      - Equalized Odds Difference = max(|0.75 - 0.50|, |0.25 - 0.10|) = max(0.25, 0.15) = 0.25
    """
    y_true_a = [1] * 20 + [0] * 20
    y_pred_a = [1] * 15 + [0] * 5 + [1] * 5 + [0] * 15

    y_true_b = [1] * 20 + [0] * 20
    y_pred_b = [1] * 10 + [0] * 10 + [1] * 2 + [0] * 18

    y_true = np.array(y_true_a + y_true_b)
    y_pred = np.array(y_pred_a + y_pred_b)
    sens = pd.Series(["GroupA"] * 40 + ["GroupB"] * 40)

    res = compute_group_metrics(y_true, y_pred, y_prob=None, sensitive_group=sens, min_samples=30)

    # Group A checks
    ga = res["groups"]["GroupA"]
    assert ga["count"] == 40
    assert ga["selection_rate"] == 0.50
    assert ga["true_positive_rate"] == 0.75
    assert ga["false_positive_rate"] == 0.25

    # Group B checks
    gb = res["groups"]["GroupB"]
    assert gb["count"] == 40
    assert gb["selection_rate"] == 0.30
    assert gb["true_positive_rate"] == 0.50
    assert gb["false_positive_rate"] == 0.10

    # Disparity checks
    disp = res["disparities"]
    assert abs(disp["demographic_parity_difference"] - 0.20) < 1e-3
    assert abs(disp["demographic_parity_ratio"] - 0.60) < 1e-3
    assert abs(disp["equal_opportunity_difference"] - 0.25) < 1e-3
    assert abs(disp["equalized_odds_difference"] - 0.25) < 1e-3


def test_small_cells_under_min_samples_are_suppressed():
    """
    Verifies that any group cell with count < 30 has rates suppressed (insufficient_data = True)
    and is excluded from overall disparity computation to safeguard privacy and stability.
    """
    y_true = np.array([1, 0] * 50)
    y_pred = np.array([1, 0] * 50)
    # Group A: 50, Group B: 40, Group C: 10 (<30)
    sens = pd.Series(["GroupA"] * 50 + ["GroupB"] * 40 + ["GroupC"] * 10)

    res = compute_group_metrics(y_true, y_pred, y_prob=None, sensitive_group=sens, min_samples=30)

    assert res["groups"]["GroupA"]["insufficient_data"] is False
    assert res["groups"]["GroupB"]["insufficient_data"] is False
    assert res["groups"]["GroupC"]["insufficient_data"] is True
    assert res["groups"]["GroupC"]["selection_rate"] is None
    assert res["groups"]["GroupC"]["true_positive_rate"] is None
    assert res["groups"]["GroupC"]["false_positive_rate"] is None

    # Group C was excluded from disparity calculation
    assert res["disparities"]["evaluated_groups_count"] == 2
    assert res["disparities"]["suppressed_groups_count"] == 1


def test_proxy_detection_finds_deliberately_planted_proxy():
    """
    Generates a test dataframe with:
      - 'neutral_feature': uniformly random noise
      - 'planted_gender_proxy': deterministic copy of gender + slight noise
    Verifies detect_proxies flags 'planted_gender_proxy' while leaving 'neutral_feature' unflagged.
    """
    rng = np.random.RandomState(42)
    n = 300
    genders = rng.choice(["Female", "Male"], size=n)

    # Convert Female=1, Male=0
    g_binary = (genders == "Female").astype(int)

    # Deliberately planted proxy strongly correlated with gender
    planted_proxy = g_binary * 50000.0 + rng.normal(0, 1000.0, size=n)
    neutral_feature = rng.normal(100.0, 15.0, size=n)

    df_X = pd.DataFrame({
        "planted_gender_proxy": planted_proxy,
        "neutral_feature": neutral_feature,
    })
    df_sens = pd.DataFrame({"gender": genders})

    report = detect_proxies(df_X, df_sens, threshold=0.05, random_state=42)

    flagged = [p["feature"] for p in report if p["is_proxy_flagged"]]
    assert "planted_gender_proxy" in flagged
    assert "neutral_feature" not in flagged

    proxy_entry = next(p for p in report if p["feature"] == "planted_gender_proxy")
    assert proxy_entry["mutual_information"] > 0.40


def test_mitigation_never_uses_protected_attributes_as_features():
    """
    Verifies that the promotion and platform feature pipelines never accept, retain,
    or use 'gender' or 'ethnicity' as features during preprocessing or mitigation.
    """
    fe = PlatformFeatureEngineer(is_promotion_model=True)
    df_with_protected = pd.DataFrame({
        "employee_id": ["E1", "E2"],
        "department": ["Engineering", "Sales"],
        "job_level": ["Senior", "Associate"],
        "tenure": [3.5, 2.0],
        "salary": [120000.0, 85000.0],
        "promoted_flag": [1, 0],
        "gender": ["Female", "Male"],
        "ethnicity": ["Asian", "White"],
    })

    df_trans = fe.fit_transform(df_with_protected)

    # Protected attributes must be strictly purged
    assert "gender" not in df_trans.columns
    assert "ethnicity" not in df_trans.columns
    # For promotion model, promoted_flag (target) must be strictly purged
    assert "promoted_flag" not in df_trans.columns


def test_fairness_report_json_validates_against_pydantic_schema():
    """
    Loads ml/models/fairness_report.json and verifies it strictly conforms to
    the MasterFairnessReportSchema specification.
    """
    report_path = Path(__file__).resolve().parent.parent / "models" / "fairness_report.json"
    assert report_path.exists(), "fairness_report.json must be generated prior to running test"

    with open(report_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Validates with Pydantic
    parsed = MasterFairnessReportSchema(**data)
    assert parsed.report_version == "1.0.0"
    assert "attrition_platform_v1.0.0" in parsed.models
    assert "promotion_platform_v1.0.0" in parsed.models

    # Verify four-fifths disclaimer is present
    assert "four_fifths_rule" in parsed.disclaimers
    assert "EEOC Uniform Guidelines" in parsed.disclaimers["four_fifths_rule"]


def test_fairness_audit_deterministic_with_fixed_seed():
    """
    Verifies that running compute_bootstrap_confidence_intervals with the same
    seed produces identical numerical bounds.
    """
    rng = np.random.RandomState(42)
    y_true = rng.randint(0, 2, 200)
    y_pred = rng.randint(0, 2, 200)
    sens = pd.Series(rng.choice(["Female", "Male"], 200))

    ci_1 = compute_bootstrap_confidence_intervals(y_true, y_pred, sens, n_bootstraps=50, random_state=42)
    ci_2 = compute_bootstrap_confidence_intervals(y_true, y_pred, sens, n_bootstraps=50, random_state=42)

    assert ci_1["demographic_parity_difference"]["ci_lower"] == ci_2["demographic_parity_difference"]["ci_lower"]
    assert ci_1["demographic_parity_difference"]["ci_upper"] == ci_2["demographic_parity_difference"]["ci_upper"]
    assert ci_1["demographic_parity_ratio"]["ci_lower"] == ci_2["demographic_parity_ratio"]["ci_lower"]


def test_fairness_snapshot_runs_on_unlabelled_live_predictions():
    """
    Verifies that the drift-ready fairness_snapshot function runs on predictions
    dataframe and audit dataframe, computing selection rate parity even when actuals are missing.
    """
    pred_df = pd.DataFrame({
        "employee_ref": [f"EMP_{i:03d}" for i in range(100)],
        "score": np.linspace(0.05, 0.95, 100),
        "risk_band": ["Low"] * 40 + ["Medium"] * 30 + ["High"] * 30,
    })
    audit_df = pd.DataFrame({
        "employee_ref": [f"EMP_{i:03d}" for i in range(100)],
        "gender": ["Female"] * 50 + ["Male"] * 50,
        "ethnicity": ["Asian"] * 35 + ["White"] * 35 + ["Two or More Races"] * 30,
    })

    snap = fairness_snapshot(pred_df, audit_df, min_samples=30)
    assert snap["total_records"] == 100
    assert snap["has_ground_truth"] is False
    assert "gender" in snap["attributes"]
    assert "ethnicity" in snap["attributes"]
    assert snap["attributes"]["gender"]["disparities"]["demographic_parity_ratio"] is not None

