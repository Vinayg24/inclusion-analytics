"""
Tests verifying serialized model artifact integrity, loading, output shapes,
probability ranges, and metadata completeness.
"""
import os
import json
import joblib
import pytest
import numpy as np
import pandas as pd
from ml.src.load_data import load_raw_data, prepare_dataset
from ml.src.train_attrition import MODELS_DIR, MODEL_VERSION


@pytest.fixture(scope="module")
def trained_model_and_metadata():
    """Ensure trained model artifact exists; if not, train a lightweight test artifact."""
    model_path = os.path.join(MODELS_DIR, f"attrition_v{MODEL_VERSION}.joblib")
    meta_path = os.path.join(MODELS_DIR, f"attrition_v{MODEL_VERSION}_metadata.json")

    if not os.path.exists(model_path) or not os.path.exists(meta_path):
        from ml.src.train_attrition import run_training_pipeline
        run_training_pipeline()

    model = joblib.load(model_path)
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    return model, meta


def test_saved_model_loads_and_predicts(trained_model_and_metadata):
    """Verify saved model artifact deserializes and predicts with expected shapes and range."""
    model, meta = trained_model_and_metadata

    df_raw = load_raw_data()
    X, _, _, _ = prepare_dataset(df_raw.head(25))

    preds = model.predict(X)
    probs = model.predict_proba(X)

    # 1. Prediction shape
    assert preds.shape == (25,), f"Expected shape (25,), got {preds.shape}"
    assert np.all(np.isin(preds, [0, 1])), "Predictions must be binary {0, 1}"

    # 2. Probability shape and range
    assert probs.shape == (25, 2), f"Expected probability shape (25, 2), got {probs.shape}"
    assert np.all(probs >= 0.0) and np.all(probs <= 1.0), "Probabilities must be within [0.0, 1.0]"
    # Row-wise sum must be 1.0
    row_sums = probs.sum(axis=1)
    assert np.allclose(row_sums, 1.0, atol=1e-5), "Probabilities must sum to 1.0 per row"


def test_metadata_completeness(trained_model_and_metadata):
    """Verify metadata contains versioning, threshold, feature inventory, and test metrics."""
    _, meta = trained_model_and_metadata

    assert meta["version"] == MODEL_VERSION
    assert "operating_parameters" in meta
    assert "selected_threshold" in meta["operating_parameters"]
    assert 0.20 <= meta["operating_parameters"]["selected_threshold"] <= 0.60
    assert "test_metrics_operating" in meta
    assert "pr_auc" in meta["test_metrics_operating"]
    assert "roc_auc" in meta["test_metrics_operating"]
    assert "features" in meta
    assert len(meta["features"]["raw_features"]) > 20
    assert "Gender" not in meta["features"]["raw_features"]
    assert "Age" not in meta["features"]["raw_features"]

