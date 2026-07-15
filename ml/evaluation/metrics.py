"""Metrics appropriate for imbalanced binary clinical research endpoints."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score


def evaluate_binary_classifier(y_true: np.ndarray, probabilities: np.ndarray, threshold: float) -> dict[str, Any]:
    """Calculate threshold-dependent, discrimination, and calibration metrics."""
    if not 0 < threshold < 1:
        raise ValueError("Decision threshold must be strictly between 0 and 1")
    predicted = (probabilities >= threshold).astype(int)
    calibration_true, calibration_predicted = calibration_curve(y_true, probabilities, n_bins=10, strategy="quantile")
    return {
        "roc_auc": float(roc_auc_score(y_true, probabilities)),
        "pr_auc": float(average_precision_score(y_true, probabilities)),
        "precision": float(precision_score(y_true, predicted, zero_division=0)),
        "recall": float(recall_score(y_true, predicted, zero_division=0)),
        "f1": float(f1_score(y_true, predicted, zero_division=0)),
        "threshold": threshold,
        "confusion_matrix": confusion_matrix(y_true, predicted, labels=[0, 1]).tolist(),
        "calibration_curve": {"observed": calibration_true.tolist(), "predicted": calibration_predicted.tolist()},
    }


def permutation_feature_importance(model: Any, x_test: Any, y_test: Any, random_seed: int) -> list[dict[str, float | str]]:
    """Return model-agnostic permutation importance for the supplied pipeline."""
    result = permutation_importance(model, x_test, y_test, n_repeats=5, random_state=random_seed, scoring="average_precision")
    names = list(x_test.columns)
    return [
        {"feature": names[index], "importance_mean": float(result.importances_mean[index]), "importance_std": float(result.importances_std[index])}
        for index in np.argsort(result.importances_mean)[::-1]
    ]
