"""
Unit test verifying reproducibility of model training with identical random seed.
"""
import pytest
import numpy as np
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier
from ml.src.load_data import load_raw_data, prepare_dataset
from ml.src.preprocess import build_pipeline


def test_training_reproducibility_with_same_seed():
    """Verify that training twice with the exact same seed generates identical probability outputs."""
    df_raw = load_raw_data().head(200)
    X, y, _, _ = prepare_dataset(df_raw)

    seed = 42

    # Run 1
    X_train1, X_test1, y_train1, y_test1 = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=seed
    )
    pipe1 = build_pipeline(XGBClassifier(n_estimators=20, max_depth=3, random_state=seed))
    pipe1.fit(X_train1, y_train1)
    probs1 = pipe1.predict_proba(X_test1)[:, 1]

    # Run 2
    X_train2, X_test2, y_train2, y_test2 = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=seed
    )
    pipe2 = build_pipeline(XGBClassifier(n_estimators=20, max_depth=3, random_state=seed))
    pipe2.fit(X_train2, y_train2)
    probs2 = pipe2.predict_proba(X_test2)[:, 1]

    assert np.allclose(probs1, probs2, atol=1e-7), (
        "Model training is not reproducible with fixed seed!"
    )

