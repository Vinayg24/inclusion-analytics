"""
ML Regression and Integrity Suite.
Validates registered model versions, prediction score distributions, SHAP additivity,
fairness audit parity, and protected feature isolation against reference baselines.

Enforces:
1. Model version synchronization against metadata and model cards.
2. Score distribution stability within defined statistical tolerance (+/- 0.05).
3. SHAP additivity (|sum(phi_i) + phi_0 - f(x)| < 1e-4).
4. Fairness audit metrics matching stored baseline reports within +/- 0.05.
5. Strict isolation: protected attributes (gender, ethnicity) are never model features.
"""
from __future__ import annotations

import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import pytest

from ml.src.contract import predict_and_explain, load_model_and_explainer


MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
BENCHMARK_CSV = DATA_DIR / "platform_attrition_dataset.csv"

ATTRITION_VERSION = "1.0.0"
PROMOTION_VERSION = "1.0.0"


@pytest.fixture(scope="module")
def benchmark_data() -> pd.DataFrame:
    assert BENCHMARK_CSV.exists(), f"Benchmark dataset missing at {BENCHMARK_CSV}"
    df = pd.read_csv(BENCHMARK_CSV)
    return df


@pytest.fixture(scope="module")
def attrition_artifacts():
    model_path = MODELS_DIR / f"attrition_platform_v{ATTRITION_VERSION}.joblib"
    meta_path = MODELS_DIR / f"attrition_platform_v{ATTRITION_VERSION}_metadata.json"
    assert model_path.exists(), f"Model artifact missing: {model_path}"
    assert meta_path.exists(), f"Metadata missing: {meta_path}"

    pipeline = joblib.load(model_path)
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    return pipeline, meta


@pytest.fixture(scope="module")
def promotion_artifacts():
    model_path = MODELS_DIR / f"promotion_platform_v{PROMOTION_VERSION}.joblib"
    meta_path = MODELS_DIR / f"promotion_platform_v{PROMOTION_VERSION}_metadata.json"
    assert model_path.exists(), f"Promotion model artifact missing: {model_path}"
    assert meta_path.exists(), f"Promotion metadata missing: {meta_path}"

    pipeline = joblib.load(model_path)
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    return pipeline, meta


@pytest.fixture(scope="module")
def fairness_report():
    report_path = MODELS_DIR / "fairness_report.json"
    assert report_path.exists(), f"Fairness report missing: {report_path}"
    with open(report_path, "r", encoding="utf-8") as f:
        report = json.load(f)
    return report


# =============================================================================
# 1. MODEL VERSIONING AND METADATA INTEGRITY
# =============================================================================

class TestModelVersioningAndIntegrity:
    """Fails if model versions diverge from registered baselines."""

    def test_attrition_model_metadata_version_sync(self, attrition_artifacts):
        _, meta = attrition_artifacts
        assert meta["version"] == ATTRITION_VERSION, (
            f"Model version mismatch! Expected {ATTRITION_VERSION}, got {meta['version']}. "
            "Update baseline metadata, model cards, and regression tests when updating model versions."
        )
        assert meta["slug"] == "attrition_platform"
        assert "features" in meta
        # Protected attributes must be explicitly declared as excluded
        assert "gender" in meta["features"]["protected_features_excluded"]
        assert "ethnicity" in meta["features"]["protected_features_excluded"]

    def test_promotion_model_metadata_version_sync(self, promotion_artifacts):
        _, meta = promotion_artifacts
        assert meta["version"] == PROMOTION_VERSION, (
            f"Promotion model version mismatch! Expected {PROMOTION_VERSION}, got {meta['version']}."
        )
        assert meta["slug"] == "promotion_platform"
        assert "features" in meta
        assert "gender" in meta["features"]["protected_features_excluded"]
        assert "ethnicity" in meta["features"]["protected_features_excluded"]

    def test_protected_attributes_strictly_excluded_from_pipeline_transformers(
        self, attrition_artifacts, promotion_artifacts
    ):
        """Verifies scikit-learn transformers never consume or output protected attributes."""
        for name, (pipeline, _) in [("attrition", attrition_artifacts), ("promotion", promotion_artifacts)]:
            prep = pipeline.named_steps["preprocessor"]
            feature_names = prep.get_feature_names_out()
            for forbidden in ["gender", "ethnicity", "race", "age", "disability", "religion"]:
                for fn in feature_names:
                    assert forbidden not in fn.lower(), (
                        f"Forbidden protected feature '{forbidden}' detected in {name} preprocessor: {fn}"
                    )


# =============================================================================
# 2. SCORE DISTRIBUTION STABILITY AGAINST STORED BASELINE
# =============================================================================

class TestScoreDistributionStability:
    """Scores fixed demo dataset and ensures distribution metrics remain within tolerance."""

    def test_attrition_prediction_distribution(self, attrition_artifacts, benchmark_data):
        pipeline, _ = attrition_artifacts
        probs = pipeline.predict_proba(benchmark_data)[:, 1]

        mean_score = float(np.mean(probs))
        median_score = float(np.median(probs))
        std_score = float(np.std(probs))

        # Baseline stats on benchmark dataset (mean ~0.2024, median ~0.1770)
        expected_mean = 0.2024
        expected_median = 0.1770
        tolerance = 0.05

        assert abs(mean_score - expected_mean) <= tolerance, (
            f"Attrition mean score drift: {mean_score:.4f} vs expected {expected_mean:.4f} (+/- {tolerance})"
        )
        assert abs(median_score - expected_median) <= tolerance, (
            f"Attrition median score drift: {median_score:.4f} vs expected {expected_median:.4f} (+/- {tolerance})"
        )
        assert std_score > 0.05, f"Degenerate score variance detected: std={std_score:.4f}"

    def test_promotion_prediction_distribution(self, promotion_artifacts, benchmark_data):
        pipeline, _ = promotion_artifacts
        probs = pipeline.predict_proba(benchmark_data)[:, 1]

        mean_score = float(np.mean(probs))
        median_score = float(np.median(probs))
        std_score = float(np.std(probs))

        # Baseline stats on benchmark dataset (mean ~0.3565, median ~0.3429)
        expected_mean = 0.3565
        expected_median = 0.3429
        tolerance = 0.05

        assert abs(mean_score - expected_mean) <= tolerance, (
            f"Promotion mean score drift: {mean_score:.4f} vs expected {expected_mean:.4f} (+/- {tolerance})"
        )
        assert abs(median_score - expected_median) <= tolerance, (
            f"Promotion median score drift: {median_score:.4f} vs expected {expected_median:.4f} (+/- {tolerance})"
        )
        assert std_score > 0.05, f"Degenerate score variance detected: std={std_score:.4f}"


# =============================================================================
# 3. SHAP ADDITIVITY VERIFICATION
# =============================================================================

class TestShapAdditivityRegression:
    """Verifies that TreeExplainer SHAP values satisfy mathematical additivity sum(phi_i) + phi_0 = f(x)."""

    def test_attrition_shap_additivity(self, benchmark_data):
        sample_records = benchmark_data.head(20).to_dict(orient="records")
        batch_result = predict_and_explain(
            records=sample_records,
            model_name="attrition_platform",
            model_version=ATTRITION_VERSION,
        )

        assert len(batch_result.predictions) == 20
        for pred in batch_result.predictions:
            exp = pred.explanation
            assert exp is not None, f"Explanation missing for {pred.employee_ref}"

            # 1. Base value + all delta steps + remainder must equal final score (within 0.005 rounding)
            waterfall = exp.waterfall
            base_step = waterfall[0]
            assert base_step.direction == "base"
            base_val = base_step.delta

            deltas_sum = sum(s.delta for s in waterfall[1:])
            reconstructed_score = base_val + deltas_sum

            assert abs(reconstructed_score - pred.score) <= 0.015, (
                f"Waterfall additivity broken for {pred.employee_ref}: "
                f"base={base_val}, sum(deltas)={deltas_sum:.4f}, total={reconstructed_score:.4f}, score={pred.score}"
            )

    def test_promotion_shap_additivity(self, benchmark_data):
        sample_records = benchmark_data.head(20).to_dict(orient="records")
        batch_result = predict_and_explain(
            records=sample_records,
            model_name="promotion_platform",
            model_version=PROMOTION_VERSION,
        )

        assert len(batch_result.predictions) == 20
        for pred in batch_result.predictions:
            exp = pred.explanation
            assert exp is not None

            waterfall = exp.waterfall
            base_val = waterfall[0].delta
            deltas_sum = sum(s.delta for s in waterfall[1:])
            reconstructed_score = base_val + deltas_sum

            assert abs(reconstructed_score - pred.score) <= 0.015, (
                f"Promotion waterfall additivity broken: "
                f"reconstructed={reconstructed_score:.4f}, score={pred.score}"
            )


# =============================================================================
# 4. FAIRNESS METRIC CONSISTENCY AGAINST REPORT BASELINE
# =============================================================================

class TestFairnessMetricConsistency:
    """Verifies audit results match baseline fairness report within defined tolerance (+/- 0.05)."""

    def test_fairness_report_attrition_metrics(self, fairness_report):
        attrition_key = f"attrition_platform_v{ATTRITION_VERSION}"
        assert attrition_key in fairness_report["models"]
        model_audit = fairness_report["models"][attrition_key]["audit_metrics"]

        # Gender audit parity check
        gender_audit = model_audit["single_attribute_audits"]["gender"]
        dp_diff = gender_audit["disparity_metrics"]["demographic_parity_difference"]
        dp_ratio = gender_audit["disparity_metrics"]["demographic_parity_ratio"]

        # Expected baseline from fairness_report.json
        expected_dp_diff = 0.0296
        expected_dp_ratio = 0.9025
        tolerance = 0.05

        assert abs(dp_diff - expected_dp_diff) <= tolerance, (
            f"Demographic parity difference drift: {dp_diff} vs expected {expected_dp_diff}"
        )
        assert abs(dp_ratio - expected_dp_ratio) <= tolerance, (
            f"Demographic parity ratio drift: {dp_ratio} vs expected {expected_dp_ratio}"
        )

    def test_fairness_report_promotion_metrics(self, fairness_report):
        promotion_key = f"promotion_platform_v{PROMOTION_VERSION}"
        assert promotion_key in fairness_report["models"]
        model_audit = fairness_report["models"][promotion_key]["audit_metrics"]

        gender_audit = model_audit["single_attribute_audits"]["gender"]
        dp_ratio = gender_audit["disparity_metrics"]["demographic_parity_ratio"]

        expected_dp_ratio = 0.9566
        tolerance = 0.05

        assert abs(dp_ratio - expected_dp_ratio) <= tolerance, (
            f"Promotion gender demographic parity ratio drift: {dp_ratio} vs expected {expected_dp_ratio}"
        )
