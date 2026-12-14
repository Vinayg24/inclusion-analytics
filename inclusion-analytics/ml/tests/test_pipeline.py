"""
Unit tests for preprocessing and feature engineering pipelines.
Verifies no data leakage and correct feature generation.
"""
import pytest
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from ml.src.features import FeatureEngineer
from ml.src.preprocess import build_pipeline, NUMERIC_FEATURES, CATEGORICAL_FEATURES


def test_feature_engineer_transformation():
    """Verify FeatureEngineer creates all required domain features."""
    df = pd.DataFrame({
        "YearsAtCompany": [1, 4, 8, 15],
        "YearsSinceLastPromotion": [0, 2, 4, 1],
        "MonthlyIncome": [3000, 5000, 7000, 12000],
        "JobLevel": [1, 2, 2, 4],
        "YearsInCurrentRole": [1, 3, 5, 10],
        "YearsWithCurrManager": [1, 2, 6, 8],
        "OverTime": ["Yes", "No", "Yes", "No"],
        "EnvironmentSatisfaction": [3, 4, 2, 1],
        "JobSatisfaction": [4, 3, 2, 4],
        "RelationshipSatisfaction": [2, 3, 4, 2],
        "WorkLifeBalance": [3, 2, 4, 3],
    })

    fe = FeatureEngineer()
    fe.fit(df)
    out = fe.transform(df)

    # Check new columns exist
    assert "OverTimeFlag" in out.columns
    assert "TenureBucket" in out.columns
    assert "PromotionStagnationRatio" in out.columns
    assert "IncomeVsJobLevelMedian" in out.columns
    assert "RoleStabilityRatio" in out.columns
    assert "ManagerStabilityRatio" in out.columns
    assert "CompositeSatisfaction" in out.columns

    # Verify overtime flag
    assert out["OverTimeFlag"].tolist() == [1, 0, 1, 0]

    # Verify tenure buckets
    assert out["TenureBucket"].iloc[0] == "0-2_yrs"
    assert out["TenureBucket"].iloc[1] == "3-5_yrs"
    assert out["TenureBucket"].iloc[2] == "6-10_yrs"
    assert out["TenureBucket"].iloc[3] == "11+_yrs"

    # Verify PromotionStagnationRatio = YearsSinceLastPromotion / (YearsAtCompany + 1)
    # Row 0: 0 / (1 + 1) = 0.0
    # Row 1: 2 / (4 + 1) = 0.4
    assert pytest.approx(out["PromotionStagnationRatio"].iloc[0]) == 0.0
    assert pytest.approx(out["PromotionStagnationRatio"].iloc[1]) == 0.4


def test_feature_engineer_no_leakage():
    """Verify FeatureEngineer uses fitted training medians when transforming test data."""
    train_df = pd.DataFrame({
        "MonthlyIncome": [4000, 6000],
        "JobLevel": [1, 1],
    })
    test_df = pd.DataFrame({
        "MonthlyIncome": [10000],
        "JobLevel": [1],
    })

    fe = FeatureEngineer()
    fe.fit(train_df)

    # Median for JobLevel 1 in train is 5000
    assert fe.job_level_medians_[1] == 5000.0

    out_test = fe.transform(test_df)
    # Ratio in test should be 10000 / 5000 = 2.0 (not computed from test)
    assert pytest.approx(out_test["IncomeVsJobLevelMedian"].iloc[0]) == 2.0


def test_full_pipeline_fit_predict():
    """Verify build_pipeline fits cleanly on training data and predicts probabilities."""
    from ml.src.load_data import load_raw_data, prepare_dataset

    df_raw = load_raw_data()
    X, y, _, _ = prepare_dataset(df_raw.head(100))

    pipeline = build_pipeline(LogisticRegression(max_iter=100))
    pipeline.fit(X, y)

    preds = pipeline.predict(X)
    probs = pipeline.predict_proba(X)

    assert len(preds) == len(X)
    assert probs.shape == (len(X), 2)
    assert np.all(probs >= 0.0) and np.all(probs <= 1.0)

