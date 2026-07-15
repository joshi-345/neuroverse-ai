from __future__ import annotations

import numpy as np

from ml.evaluation.metrics import evaluate_binary_classifier


def test_metrics_include_calibration_and_threshold_confusion_matrix() -> None:
    results = evaluate_binary_classifier(np.array([0, 0, 1, 1]), np.array([0.1, 0.3, 0.7, 0.9]), 0.2)
    assert results["recall"] == 1.0
    assert results["confusion_matrix"] == [[1, 1], [0, 2]]
    assert results["calibration_curve"]["observed"]
