"""
Unit tests for evaluation metric functions against deterministic toy examples.
"""
import numpy as np
import pytest
from ml.src.evaluate import compute_metrics, find_optimal_threshold, compute_calibration_assessment


def test_metrics_perfect_predictions():
    """Verify metrics return 1.0 on a perfectly separated toy dataset."""
    y_true = np.array([0, 0, 1, 1])
    y_prob = np.array([0.05, 0.15, 0.85, 0.95])

    metrics = compute_metrics(y_true, y_prob, threshold=0.5)

    assert metrics["accuracy"] == 1.0
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 1.0
    assert metrics["f1"] == 1.0
    assert metrics["roc_auc"] == 1.0
    assert metrics["pr_auc"] == 1.0
    assert metrics["true_positives"] == 2
    assert metrics["true_negatives"] == 2
    assert metrics["false_positives"] == 0
    assert metrics["false_negatives"] == 0

    # Brier score: mean((y - p)^2) = (0.05^2 + 0.15^2 + 0.15^2 + 0.05^2) / 4
    expected_brier = (0.0025 + 0.0225 + 0.0225 + 0.0025) / 4.0
    assert pytest.approx(metrics["brier_score"], rel=1e-3) == expected_brier


def test_metrics_known_imperfect_case():
    """Verify metrics on a hand-computed imperfect prediction scenario."""
    # 4 samples: 2 negative, 2 positive
    y_true = np.array([0, 0, 1, 1])
    # Predicted probabilities: sample 1 is false positive at threshold 0.5
    y_prob = np.array([0.1, 0.6, 0.4, 0.8])
    # At threshold 0.5:
    # y_pred = [0, 1, 0, 1]
    # TP: sample 4 (1)
    # FP: sample 2 (1)
    # TN: sample 1 (1)
    # FN: sample 3 (1)

    metrics = compute_metrics(y_true, y_prob, threshold=0.5)

    assert metrics["true_positives"] == 1
    assert metrics["false_positives"] == 1
    assert metrics["true_negatives"] == 1
    assert metrics["false_negatives"] == 1

    # Accuracy = (1 + 1) / 4 = 0.5
    assert metrics["accuracy"] == 0.5
    # Precision = TP / (TP + FP) = 1 / 2 = 0.5
    assert metrics["precision"] == 0.5
    # Recall = TP / (TP + FN) = 1 / 2 = 0.5
    assert metrics["recall"] == 0.5
    # F1 = 0.5
    assert metrics["f1"] == 0.5


def test_threshold_adjustment_changes_recall():
    """Verify lowering threshold increases recall as expected in HR safety settings."""
    y_true = np.array([0, 0, 1, 1])
    y_prob = np.array([0.1, 0.2, 0.35, 0.8])

    # At threshold 0.5, sample 3 (p=0.35) is missed (Recall = 0.5)
    metrics_high = compute_metrics(y_true, y_prob, threshold=0.5)
    assert metrics_high["recall"] == 0.5

    # At threshold 0.3, sample 3 is captured (Recall = 1.0)
    metrics_low = compute_metrics(y_true, y_prob, threshold=0.3)
    assert metrics_low["recall"] == 1.0


def test_find_optimal_threshold_f1():
    """Verify optimal threshold finder selects threshold maximizing F1."""
    y_true = np.array([0, 0, 1, 1, 1])
    y_prob = np.array([0.1, 0.2, 0.45, 0.6, 0.7])

    best_thresh, metrics = find_optimal_threshold(y_true, y_prob, strategy="f1")
    assert 0.2 <= best_thresh <= 0.6
    assert metrics["f1"] >= 0.6


def test_calibration_assessment_values():
    """Verify calibration curve and Brier score evaluation."""
    y_true = np.array([0, 0, 1, 1])
    y_prob = np.array([0.1, 0.2, 0.8, 0.9])

    cal = compute_calibration_assessment(y_true, y_prob, n_bins=2)
    assert "brier_score" in cal
    assert "max_calibration_error" in cal
    assert cal["brier_score"] < 0.10
    assert cal["is_well_calibrated"] is True

