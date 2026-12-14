"""
Unit test guaranteeing strict demographic isolation.
Verifies that protected attributes (Gender, Age, etc.) are never used as model features.
"""
import pytest
from ml.src.load_data import load_raw_data, prepare_dataset, PROTECTED_ATTRIBUTES, SENSITIVE_ATTRIBUTES
from ml.src.preprocess import NUMERIC_FEATURES, CATEGORICAL_FEATURES


def test_no_protected_attributes_in_prepared_features():
    """Verify prepare_dataset completely isolates protected attributes from feature set X."""
    df_raw = load_raw_data()
    X, y, S_protected, meta = prepare_dataset(df_raw)

    prohibited_set = set(PROTECTED_ATTRIBUTES + SENSITIVE_ATTRIBUTES)

    for col in X.columns:
        assert col not in prohibited_set, f"Protected attribute '{col}' leaked into feature matrix X!"

    # Verify S_protected contains the isolated demographic attributes
    for prot in PROTECTED_ATTRIBUTES:
        if prot in df_raw.columns:
            assert prot in S_protected.columns


def test_no_protected_attributes_in_preprocessor_definitions():
    """Verify that canonical numeric and categorical feature lists do not include protected fields."""
    all_pipeline_features = set(NUMERIC_FEATURES + CATEGORICAL_FEATURES)
    prohibited_set = set(PROTECTED_ATTRIBUTES + SENSITIVE_ATTRIBUTES)

    overlap = all_pipeline_features.intersection(prohibited_set)
    assert len(overlap) == 0, f"Found protected attributes in preprocessor feature definitions: {overlap}"

