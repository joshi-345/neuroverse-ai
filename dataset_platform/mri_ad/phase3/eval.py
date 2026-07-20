from __future__ import annotations

import numpy as np


def dice_score(pred: np.ndarray, target: np.ndarray) -> float:
    pred = (pred > 0).astype(np.uint8)
    target = (target > 0).astype(np.uint8)
    inter = float((pred & target).sum())
    denom = float(pred.sum() + target.sum())
    if denom == 0.0:
        return 1.0
    return 2.0 * inter / denom
