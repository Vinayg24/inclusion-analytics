"""
Training script for the Inclusion Analytics Attrition Risk Model (v1.0.0).
Executes a leak-free, reproducible machine learning workflow:
  1. Data loading & quality validation
  2. Protected attribute isolation (Gender, Age kept only for auditing)
  3. Stratified split (70% train, 15% validation, 15% held-out test, seed=42)
  4. 5-Fold Stratified Cross-Validation on training folds
  5. Baseline (Logistic Regression) vs Main Model (XGBoost with scale_pos_weight)
  6. Hyperparameter tuning via RandomizedSearchCV strictly on training folds
  7. Probability calibration & Brier score evaluation
  8. HR-tailored decision threshold selection (optimizing recall for flight risk retention)
  9. Final untouched evaluation on held-out test set
  10. Explainability & proxy audit
  11. Serialization to models/attrition_v1.0.0.joblib & metadata JSON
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
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    train_test_split,
    StratifiedKFold,
    cross_validate,
    RandomizedSearchCV,
)
from sklearn.calibration import CalibratedClassifierCV
from xgboost import XGBClassifier, __version__ as xgb_version

from ml.src.load_data import (
    load_raw_data,
    prepare_dataset,
    compute_file_hash,
    DEFAULT_DATA_PATH,
)
from ml.src.data_quality import validate_schema
from ml.src.preprocess import build_pipeline
from ml.src.evaluate import (
    compute_metrics,
    find_optimal_threshold,
    compute_calibration_assessment,
)
from ml.src.explain import (
    compute_permutation_importance,
    inspect_model_importances,
    audit_proxy_correlations,
)
from ml.src.tracking import RunTracker

# Model versioning constant
MODEL_VERSION = "1.0.0"
RANDOM_SEED = 42

# Models storage directory
MODELS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models"
)


def run_training_pipeline(
    data_path: str = DEFAULT_DATA_PATH,
    models_dir: str = MODELS_DIR,
    random_seed: int = RANDOM_SEED,
) -> dict:
    """
    Executes the end-to-end model training workflow and exports verified artifacts.
    """
    tracker = RunTracker(experiment_name="attrition_v1")
    tracker.log_param("model_version", MODEL_VERSION)
    tracker.log_param("random_seed", random_seed)

    print("=" * 80)
    print(f"  INCLUSION ANALYTICS — ATTRITION RISK MODEL TRAINING (v{MODEL_VERSION})")
    print("=" * 80)

    # 1. Load and Validate Raw Data
    print("\n[Step 1/8] Ingesting and validating raw dataset...")
    df_raw = load_raw_data(data_path)
    data_hash = compute_file_hash(data_path)
    tracker.log_param("data_hash", data_hash)

    quality_report = validate_schema(df_raw)
    print(f"  ✓ Data quality checks passed: {quality_report['row_count']} rows, "
          f"{quality_report['column_count']} columns, 0 nulls, 0 duplicates.")

    # 2. Schema Preparation & Protected Attribute Isolation
    print("\n[Step 2/8] Isolating protected attributes from model features...")
    X, y, S_protected, meta = prepare_dataset(df_raw)
    print(f"  ✓ Feature count: {X.shape[1]} features (protected attributes {meta['protected_columns']} isolated).")
    print(f"  ✓ Target distribution: {meta['positive_count']} Attrition Yes ({meta['base_rate']:.1%}), "
          f"{meta['negative_count']} Attrition No.")

    # 3. Stratified Partitioning (70% Train, 15% Validation, 15% Held-out Test)
    print("\n[Step 3/8] Performing stratified 3-way partition (70% train, 15% val, 15% held-out test)...")
    X_train_full, X_test, y_train_full, y_test, S_train_full, S_test = train_test_split(
        X, y, S_protected,
        test_size=0.15,
        stratify=y,
        random_state=random_seed,
    )

    val_relative_ratio = 0.15 / 0.85
    X_train, X_val, y_train, y_val, S_train, S_val = train_test_split(
        X_train_full, y_train_full, S_train_full,
        test_size=val_relative_ratio,
        stratify=y_train_full,
        random_state=random_seed,
    )

    print(f"  ✓ Partition sizes: Train={len(X_train)} ({len(X_train)/len(X):.0%}), "
          f"Validation={len(X_val)} ({len(X_val)/len(X):.0%}), "
          f"Held-out Test={len(X_test)} ({len(X_test)/len(X):.0%}).")

    # 4. 5-Fold Stratified Cross-Validation on Training Folds
    print("\n[Step 4/8] Running 5-Fold Stratified Cross-Validation on training folds...")
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=random_seed)

    # Class imbalance scale factor
    neg_count = int((y_train == 0).sum())
    pos_count = int((y_train == 1).sum())
    scale_pos_weight = neg_count / max(1, pos_count)
    print(f"  ✓ Class imbalance ratio in train fold: {scale_pos_weight:.2f}:1")

    # Define Baseline and Main Model Pipelines
    baseline_lr = LogisticRegression(
        class_weight="balanced",
        max_iter=1000,
        random_state=random_seed,
        solver="lbfgs",
    )
    baseline_pipeline = build_pipeline(baseline_lr)

    main_xgb = XGBClassifier(
        n_estimators=100,
        max_depth=4,
        learning_rate=0.08,
        scale_pos_weight=scale_pos_weight,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="logloss",
        random_state=random_seed,
    )
    main_pipeline = build_pipeline(main_xgb)

    scoring_dict = {
        "accuracy": "accuracy",
        "precision": "precision",
        "recall": "recall",
        "f1": "f1",
        "roc_auc": "roc_auc",
        "pr_auc": "average_precision",
    }

    cv_baseline = cross_validate(baseline_pipeline, X_train, y_train, cv=skf, scoring=scoring_dict)
    cv_main = cross_validate(main_pipeline, X_train, y_train, cv=skf, scoring=scoring_dict)

    print("\n  5-Fold Cross-Validation Comparison (Mean ± Std on Train Folds):")
    print("  " + "-" * 72)
    print(f"  {'Metric':<18} | {'Baseline (Logistic Reg)':<24} | {'Main (XGBoost)':<24}")
    print("  " + "-" * 72)
    for m in ["accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"]:
        b_mean = cv_baseline[f"test_{m}"].mean()
        b_std = cv_baseline[f"test_{m}"].std()
        m_mean = cv_main[f"test_{m}"].mean()
        m_std = cv_main[f"test_{m}"].std()
        print(f"  {m:<18} | {b_mean:.3f} ± {b_std:.3f}{' '*12} | {m_mean:.3f} ± {m_std:.3f}")
        tracker.log_metric(f"cv_baseline_{m}_mean", b_mean)
        tracker.log_metric(f"cv_main_{m}_mean", m_mean)
    print("  " + "-" * 72)

    # 5. Hyperparameter Tuning with RandomizedSearchCV
    print("\n[Step 5/8] Hyperparameter tuning with RandomizedSearchCV on training folds...")
    param_dist = {
        "classifier__max_depth": [3, 4, 5, 6],
        "classifier__n_estimators": [60, 100, 150, 200],
        "classifier__learning_rate": [0.03, 0.05, 0.08, 0.12],
        "classifier__subsample": [0.7, 0.8, 0.9],
        "classifier__colsample_bytree": [0.6, 0.7, 0.8, 0.9],
        "classifier__min_child_weight": [1, 2, 3],
        "classifier__gamma": [0.0, 0.1, 0.2],
    }

    random_search = RandomizedSearchCV(
        main_pipeline,
        param_distributions=param_dist,
        n_iter=15,
        scoring="average_precision",
        cv=skf,
        random_state=random_seed,
        n_jobs=-1,
    )
    random_search.fit(X_train, y_train)
    best_pipeline = random_search.best_estimator_
    best_params = random_search.best_params_
    print(f"  ✓ Best CV PR-AUC: {random_search.best_score_:.4f}")
    print(f"  ✓ Optimal Hyperparameters: {best_params}")
    tracker.log_params(best_params)

    # 6. Probability Calibration & Operating Threshold Selection on Validation Set
    print("\n[Step 6/8] Assessing calibration and selecting operating threshold on validation set...")
    val_raw_probs = best_pipeline.predict_proba(X_val)[:, 1]
    cal_assess = compute_calibration_assessment(y_val, val_raw_probs)
    print(f"  ✓ Raw model Brier score on validation: {cal_assess['brier_score']:.4f}")

    # Probability calibrator (Isotonic / Sigmoid)
    try:
        from sklearn.frozen import FrozenEstimator
        calibrated_model = CalibratedClassifierCV(
            estimator=FrozenEstimator(best_pipeline),
            method="sigmoid",
        )
    except ImportError:
        calibrated_model = CalibratedClassifierCV(
            estimator=best_pipeline,
            method="sigmoid",
            cv="prefit",
        )
    calibrated_model.fit(X_val, y_val)
    val_cal_probs = calibrated_model.predict_proba(X_val)[:, 1]
    cal_assess_after = compute_calibration_assessment(y_val, val_cal_probs)
    print(f"  ✓ Calibrated model Brier score on validation: {cal_assess_after['brier_score']:.4f}")

    # Determine optimal operating threshold for HR flight-risk intervention
    operating_threshold, val_metrics_opt = find_optimal_threshold(
        y_val, val_cal_probs, strategy="balanced_hr", target_recall=0.70
    )
    print(f"  ✓ Selected operating threshold: {operating_threshold:.3f}")
    print(f"    - Validation Recall at threshold:    {val_metrics_opt['recall']:.1%}")
    print(f"    - Validation Precision at threshold: {val_metrics_opt['precision']:.1%}")
    print(f"    - Validation F1 at threshold:        {val_metrics_opt['f1']:.3f}")
    tracker.log_param("operating_threshold", operating_threshold)

    # 7. Final Evaluation ONCE on Untouched Held-Out Test Set
    print("\n[Step 7/8] Evaluating final model ONCE on untouched held-out test set...")
    test_probs = calibrated_model.predict_proba(X_test)[:, 1]

    # Metrics at standard 0.5 threshold
    test_metrics_default = compute_metrics(y_test, test_probs, threshold=0.5)
    # Metrics at tuned operating threshold
    test_metrics_opt = compute_metrics(y_test, test_probs, threshold=operating_threshold)

    print("\n  Held-Out Test Set Final Results (Untouched N=221):")
    print("  " + "-" * 72)
    print(f"  {'Metric':<24} | {'Default (0.50)':<20} | {'Operating (' + f'{operating_threshold:.2f}' + ')':<20}")
    print("  " + "-" * 72)
    print(f"  {'Accuracy':<24} | {test_metrics_default['accuracy']:.1%}{' '*14} | {test_metrics_opt['accuracy']:.1%}")
    print(f"  {'Precision':<24} | {test_metrics_default['precision']:.1%}{' '*14} | {test_metrics_opt['precision']:.1%}")
    print(f"  {'Recall (Sensitivity)':<24} | {test_metrics_default['recall']:.1%}{' '*14} | {test_metrics_opt['recall']:.1%}")
    print(f"  {'F1 Score':<24} | {test_metrics_default['f1']:.3f}{' '*15} | {test_metrics_opt['f1']:.3f}")
    print(f"  {'ROC-AUC':<24} | {test_metrics_default['roc_auc']:.3f}{' '*15} | {test_metrics_opt['roc_auc']:.3f}")
    print(f"  {'PR-AUC (Avg Precision)':<24} | {test_metrics_default['pr_auc']:.3f}{' '*15} | {test_metrics_opt['pr_auc']:.3f}")
    print(f"  {'Brier Score':<24} | {test_metrics_default['brier_score']:.4f}{' '*14} | {test_metrics_opt['brier_score']:.4f}")
    print("  " + "-" * 72)
    print(f"  Confusion Matrix (Operating Threshold): TP={test_metrics_opt['true_positives']}, "
          f"FP={test_metrics_opt['false_positives']}, TN={test_metrics_opt['true_negatives']}, "
          f"FN={test_metrics_opt['false_negatives']}")

    tracker.log_metrics({f"test_{k}": v for k, v in test_metrics_opt.items() if isinstance(v, (int, float))})

    # 8. Feature Importance & Proxy Audit
    print("\n[Step 8/8] Conducting feature importance inspection and protected attribute proxy audit...")
    perm_importance = compute_permutation_importance(best_pipeline, X_val, y_val, random_state=random_seed)
    print("\n  Top 8 Predictors by Permutation Importance (PR-AUC Drop on Val):")
    for idx, row in perm_importance.head(8).iterrows():
        print(f"    {idx+1}. {row['feature']:<26}: {row['importance_mean']:+.4f} ± {row['importance_std']:.4f}")

    proxy_flags = audit_proxy_correlations(X, S_protected, correlation_threshold=0.35)
    if proxy_flags:
        print(f"\n  ⚠ Proxy Warnings ({len(proxy_flags)} features flagged):")
        for flag in proxy_flags:
            print(f"    - {flag['recommendation']}")
    else:
        print("\n  ✓ Proxy audit clear: No feature exhibits |r| >= 0.35 with protected attributes.")

    # 9. Artifact Export & Metadata Serialization
    os.makedirs(models_dir, exist_ok=True)
    artifact_filename = f"attrition_v{MODEL_VERSION}.joblib"
    artifact_path = os.path.join(models_dir, artifact_filename)
    metadata_filename = f"attrition_v{MODEL_VERSION}_metadata.json"
    metadata_path = os.path.join(models_dir, metadata_filename)

    # Save calibrated pipeline
    joblib.dump(calibrated_model, artifact_path)
    tracker.log_artifact("model_joblib", artifact_path)
    print(f"\n  ✓ Saved serialized model artifact: {artifact_path}")

    # Build comprehensive metadata JSON
    metadata = {
        "model_name": "Inclusion Analytics Attrition Risk Predictor",
        "version": MODEL_VERSION,
        "task": "binary_classification",
        "target": "Attrition",
        "target_mapping": {"No": 0, "Yes": 1},
        "created_at": datetime.now(timezone.utc).isoformat(),
        "random_seed": random_seed,
        "frameworks": {
            "python": sys.version.split()[0],
            "scikit_learn": sklearn_version,
            "xgboost": xgb_version,
            "joblib": joblib.__version__,
        },
        "data_provenance": {
            "source": "IBM HR Analytics Employee Attrition (Kaggle/Watson)",
            "sha256": data_hash,
            "total_records": len(df_raw),
            "train_records": len(X_train),
            "val_records": len(X_val),
            "test_records": len(X_test),
            "base_rate": meta["base_rate"],
        },
        "operating_parameters": {
            "default_threshold": 0.50,
            "selected_threshold": operating_threshold,
            "calibration_method": "sigmoid",
            "risk_bands": {
                "low": "< 0.30",
                "medium": "0.30 - 0.55",
                "high": ">= 0.55",
            },
        },
        "features": {
            "count": len(X.columns),
            "raw_features": list(X.columns),
            "protected_attributes_excluded": meta["protected_columns"],
            "top_permutation_features": perm_importance["feature"].head(8).tolist(),
        },
        "test_metrics_operating": {
            "accuracy": test_metrics_opt["accuracy"],
            "precision": test_metrics_opt["precision"],
            "recall": test_metrics_opt["recall"],
            "f1": test_metrics_opt["f1"],
            "roc_auc": test_metrics_opt["roc_auc"],
            "pr_auc": test_metrics_opt["pr_auc"],
            "brier_score": test_metrics_opt["brier_score"],
            "confusion_matrix": {
                "tp": test_metrics_opt["true_positives"],
                "fp": test_metrics_opt["false_positives"],
                "tn": test_metrics_opt["true_negatives"],
                "fn": test_metrics_opt["false_negatives"],
            },
        },
        "cv_metrics_mean": {
            "accuracy": float(cv_main["test_accuracy"].mean()),
            "precision": float(cv_main["test_precision"].mean()),
            "recall": float(cv_main["test_recall"].mean()),
            "f1": float(cv_main["test_f1"].mean()),
            "roc_auc": float(cv_main["test_roc_auc"].mean()),
            "pr_auc": float(cv_main["test_pr_auc"].mean()),
        },
    }

    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    tracker.log_artifact("metadata_json", metadata_path)
    print(f"  ✓ Saved model metadata: {metadata_path}")

    tracker.end_run()
    print("\n" + "=" * 80)
    print("  TRAINING COMPLETE — MODEL READY FOR BACKEND CALLS & SHAP PIPELINE")
    print("=" * 80)

    return metadata


if __name__ == "__main__":
    run_training_pipeline()

