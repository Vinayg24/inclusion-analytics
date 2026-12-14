"""
Prototype feasibility model for promotion probability prediction.
Demonstrates end-to-end feasibility of predicting demographic promotion mobility
using the identical leak-free pipeline architecture as the attrition model.

Target Proxy:
  In the IBM HR dataset, no explicit promotion log timestamp exists.
  The closest canonical proxy is `PromotedRecently`: an employee who received a
  promotion within the last 12 months (YearsSinceLastPromotion == 0).
  Note: `YearsSinceLastPromotion` is strictly excluded from features to prevent target leakage.
"""
from __future__ import annotations

import os
import sys
import json
import joblib
import numpy as np
import pandas as pd
from datetime import datetime, timezone
from sklearn import __version__ as sklearn_version
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_validate
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier, __version__ as xgb_version

from ml.src.load_data import load_raw_data, prepare_dataset, compute_file_hash, DEFAULT_DATA_PATH
from ml.src.data_quality import validate_schema
from ml.src.preprocess import build_pipeline, NUMERIC_FEATURES
from ml.src.evaluate import compute_metrics
from ml.src.tracking import RunTracker

PROMOTION_VERSION = "0.1.0"
RANDOM_SEED = 42

MODELS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models"
)


def run_promotion_training(
    data_path: str = DEFAULT_DATA_PATH,
    models_dir: str = MODELS_DIR,
    random_seed: int = RANDOM_SEED,
) -> dict:
    """
    Trains the promotion velocity prototype classifier and exports artifacts.
    """
    tracker = RunTracker(experiment_name="promotion_prototype_v0.1")
    tracker.log_param("model_version", PROMOTION_VERSION)
    tracker.log_param("random_seed", random_seed)

    print("=" * 80)
    print(f"  INCLUSION ANALYTICS — PROMOTION PROTOTYPE MODEL (v{PROMOTION_VERSION})")
    print("=" * 80)

    # 1. Load data
    df_raw = load_raw_data(data_path)
    validate_schema(df_raw)

    # 2. Derive promotion target proxy (YearsSinceLastPromotion == 0 -> Promoted recently)
    # Target leakage prevention: drop YearsSinceLastPromotion from input features!
    target_proxy = (df_raw["YearsSinceLastPromotion"] == 0).astype(int)
    df_features = df_raw.drop(columns=["YearsSinceLastPromotion"])

    X, _, S_protected, meta = prepare_dataset(df_features, target_col="Attrition")
    y = target_proxy

    print(f"  ✓ Target proxy: 'PromotedInCurrentYear' (N={y.sum()}, {y.mean():.1%} positive rate).")
    print(f"  ✓ Feature count: {X.shape[1]} features (YearsSinceLastPromotion excluded to avoid target leakage).")

    # 3. Stratified Partition
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.20,
        stratify=y,
        random_state=random_seed,
    )

    # 4. Model Training & 5-Fold CV
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=random_seed)
    neg_count = int((y_train == 0).sum())
    pos_count = int((y_train == 1).sum())
    scale_pos_weight = neg_count / max(1, pos_count)

    xgb_model = XGBClassifier(
        n_estimators=80,
        max_depth=3,
        learning_rate=0.08,
        scale_pos_weight=scale_pos_weight,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="logloss",
        random_state=random_seed,
    )
    numeric_cols = [c for c in NUMERIC_FEATURES if c not in ("YearsSinceLastPromotion", "PromotionStagnationRatio")]
    pipeline = build_pipeline(xgb_model, numeric_cols=numeric_cols)

    cv_results = cross_validate(
        pipeline, X_train, y_train, cv=skf,
        scoring={"roc_auc": "roc_auc", "pr_auc": "average_precision", "f1": "f1"}
    )

    print(f"  ✓ 5-Fold CV ROC-AUC: {cv_results['test_roc_auc'].mean():.3f} ± {cv_results['test_roc_auc'].std():.3f}")
    print(f"  ✓ 5-Fold CV PR-AUC:  {cv_results['test_pr_auc'].mean():.3f} ± {cv_results['test_pr_auc'].std():.3f}")

    # Fit final on train and evaluate on held-out test
    pipeline.fit(X_train, y_train)
    test_probs = pipeline.predict_proba(X_test)[:, 1]
    test_metrics = compute_metrics(y_test, test_probs, threshold=0.40)

    print(f"  ✓ Test Set Accuracy: {test_metrics['accuracy']:.1%}")
    print(f"  ✓ Test Set Recall:   {test_metrics['recall']:.1%}")
    print(f"  ✓ Test Set ROC-AUC:  {test_metrics['roc_auc']:.3f}")

    # 5. Export Prototype Artifacts
    os.makedirs(models_dir, exist_ok=True)
    artifact_path = os.path.join(models_dir, f"promotion_prototype_v{PROMOTION_VERSION}.joblib")
    metadata_path = os.path.join(models_dir, f"promotion_prototype_v{PROMOTION_VERSION}_metadata.json")

    joblib.dump(pipeline, artifact_path)

    metadata = {
        "model_name": "Inclusion Analytics Promotion Velocity Prototype",
        "version": PROMOTION_VERSION,
        "is_prototype": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "proxy_definition": "PromotedInCurrentYear (YearsSinceLastPromotion == 0)",
        "target_rate": float(y.mean()),
        "test_metrics": test_metrics,
        "features": list(X.columns),
    }

    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print(f"  ✓ Saved prototype artifact: {artifact_path}")
    print(f"  ✓ Saved prototype metadata: {metadata_path}")
    tracker.end_run()

    return metadata


if __name__ == "__main__":
    run_promotion_training()
