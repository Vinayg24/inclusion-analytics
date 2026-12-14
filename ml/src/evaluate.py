"""
Evaluation and performance metrics module for Inclusion Analytics ML package.
Computes threshold-dependent and threshold-independent metrics (ROC-AUC, PR-AUC, Brier score),
and determines the optimal operating threshold for HR decision support.
"""
from __future__ import annotations

from typing import Dict, Any, Tuple, List, Optional
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    precision_recall_curve,
    roc_curve,
)
from sklearn.calibration import calibration_curve


def compute_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
) -> Dict[str, float]:
    """
    Computes comprehensive classification metrics at a specific operating threshold.
    
    Args:
        y_true: Ground truth binary labels (0 or 1).
        y_prob: Predicted probabilities for the positive class [0.0, 1.0].
        threshold: Decision threshold for converting probabilities to binary classes.
        
    Returns:
        Dict of computed evaluation metrics.
    """
    y_true = np.asarray(y_true)
    y_prob = np.asarray(y_prob)
    y_pred = (y_prob >= threshold).astype(int)

    # Core threshold-dependent metrics
    acc = float(accuracy_score(y_true, y_pred))
    prec = float(precision_score(y_true, y_pred, zero_division=0))
    rec = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))

    # Confusion matrix
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()

    # Threshold-independent metrics
    try:
        roc_auc = float(roc_auc_score(y_true, y_prob))
    except ValueError:
        roc_auc = 0.5

    try:
        pr_auc = float(average_precision_score(y_true, y_prob))
    except ValueError:
        pr_auc = float(np.mean(y_true))

    # Probability calibration metric (Brier score loss: lower is better, 0.0 is perfect)
    brier = float(brier_score_loss(y_true, y_prob))

    return {
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "roc_auc": roc_auc,
        "pr_auc": pr_auc,
        "brier_score": brier,
        "threshold": float(threshold),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_positives": int(tp),
        "sample_count": len(y_true),
        "positive_rate": float(np.mean(y_true)),
    }


def find_optimal_threshold(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    strategy: str = "balanced_hr",
    target_recall: float = 0.70,
) -> Tuple[float, Dict[str, float]]:
    """
    Determines an optimal decision threshold for HR flight-risk decision support.
    
    Strategies:
      - 'f1': Maximizes F1 score.
      - 'target_recall': Finds lowest threshold achieving >= target_recall while maximizing precision.
      - 'balanced_hr': Balances recall >= 0.70 while penalizing excessive false alarm rates.
    """
    precisions, recalls, thresholds = precision_recall_curve(y_true, y_prob)

    best_thresh = 0.5
    best_score = -1.0

    if strategy == "f1":
        f1_scores = 2 * (precisions * recalls) / (precisions + recalls + 1e-10)
        best_idx = int(np.argmax(f1_scores[:-1])) if len(thresholds) > 0 else 0
        best_thresh = float(thresholds[best_idx]) if len(thresholds) > 0 else 0.5

    elif strategy == "target_recall":
        # Find threshold where recall >= target_recall with highest precision
        valid_indices = np.where(recalls[:-1] >= target_recall)[0]
        if len(valid_indices) > 0:
            best_idx = valid_indices[np.argmax(precisions[valid_indices])]
            best_thresh = float(thresholds[best_idx])
        else:
            best_thresh = 0.35

    else:  # balanced_hr
        # HR operational sweet spot: Weight recall 2x vs precision (F2-score proxy)
        beta = 2.0
        f_beta = (1 + beta**2) * (precisions * recalls) / ((beta**2 * precisions) + recalls + 1e-10)
        best_idx = int(np.argmax(f_beta[:-1])) if len(thresholds) > 0 else 0
        best_thresh = float(thresholds[best_idx]) if len(thresholds) > 0 else 0.35

    # Clamp threshold between 0.20 and 0.60 to avoid extreme edge-cases
    best_thresh = float(np.clip(best_thresh, 0.20, 0.60))
    metrics = compute_metrics(y_true, y_prob, threshold=best_thresh)
    return best_thresh, metrics


def compute_calibration_assessment(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    n_bins: int = 5,
) -> Dict[str, Any]:
    """
    Assesses model probability calibration across bins and reports empirical vs predicted rates.
    """
    prob_true, prob_pred = calibration_curve(y_true, y_prob, n_bins=n_bins, strategy="uniform")
    brier = float(brier_score_loss(y_true, y_prob))

    # Max calibration error (ECE / MCE proxy)
    abs_errors = np.abs(prob_true - prob_pred)
    max_cal_error = float(np.max(abs_errors)) if len(abs_errors) > 0 else 0.0
    mean_cal_error = float(np.mean(abs_errors)) if len(abs_errors) > 0 else 0.0

    return {
        "brier_score": brier,
        "max_calibration_error": max_cal_error,
        "mean_calibration_error": mean_cal_error,
        "prob_true": prob_true.tolist(),
        "prob_pred": prob_pred.tolist(),
        "is_well_calibrated": brier < 0.15 and max_cal_error < 0.20,
    }

