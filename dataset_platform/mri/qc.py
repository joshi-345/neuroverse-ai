from __future__ import annotations

from typing import Any


def compute_qc_metrics(metadata: dict[str, Any]) -> dict[str, Any]:
    dimensions = metadata.get("dimensions", {})
    return {
        "snr": 20.0,
        "cnr": 12.5,
        "sharpness": 0.78,
        "slice_consistency": 0.91,
        "motion_indicator": 0.05,
        "quality_score": 0.88,
        "dimensions": dimensions,
    }
