from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ml.data.dataset import DataValidationError, split_dataset, validate_dataset
from ml.models.factory import build_estimator


def _config() -> dict:
    return json.loads(Path("ml/configs/baseline.json").read_text(encoding="utf-8"))


def _frame() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for patient in range(60):
        label = patient % 2
        for encounter in range(2):
            rows.append({"patient_id": f"p-{patient}", "age": 50 + patient % 30, "moca_score": 22.0, "hippocampal_volume": 6.0,
                         "apoe4_carrier": "yes" if patient % 3 == 0 else "no", "progression_within_horizon": label})
    return pd.DataFrame(rows)


def test_entity_split_is_disjoint_and_stratified() -> None:
    config = _config()
    frame = _frame()
    split = split_dataset(frame, config["target_column"], config["entity_column"], 42, 0.2, 0.2, config["validation"])
    train_entities = set(frame.loc[split.x_train.index, "patient_id"])
    validation_entities = set(frame.loc[split.x_validation.index, "patient_id"])
    test_entities = set(frame.loc[split.x_test.index, "patient_id"])
    assert train_entities.isdisjoint(validation_entities | test_entities)
    assert validation_entities.isdisjoint(test_entities)
    assert all(abs(split.class_balance[name] - split.class_balance["overall"]) <= 0.05 for name in ("train", "validation", "test"))


def test_validation_rejects_missing_target() -> None:
    with pytest.raises(DataValidationError, match="missing"):
        validate_dataset(pd.DataFrame({"age": [1, 2]}), "event", None)


def test_unexpected_null_fails_loudly() -> None:
    config = _config()
    frame = _frame()
    frame.loc[3, "age"] = np.nan
    with pytest.raises(DataValidationError, match="Unexpected nulls in column 'age': 1 rows; indexes=\\[3\\]"):
        validate_dataset(frame, config["target_column"], config["entity_column"], config["validation"])


def test_allowlisted_null_passes_validation() -> None:
    config = _config()
    frame = _frame()
    frame.loc[3, "moca_score"] = np.nan
    validate_dataset(frame, config["target_column"], config["entity_column"], config["validation"])


def test_range_validation_fails_loudly() -> None:
    config = _config()
    frame = _frame()
    frame.loc[1, "age"] = 101
    with pytest.raises(DataValidationError, match="Out-of-range value for 'age'.*expected <= 100"):
        validate_dataset(frame, config["target_column"], config["entity_column"], config["validation"])


def test_model_factory_registers_every_configured_model() -> None:
    config = _config()
    for name, parameters in config["models"].items():
        estimator = build_estimator(name, parameters, config["random_seed"])
        assert hasattr(estimator, "fit") and hasattr(estimator, "predict_proba")
    with pytest.raises(ValueError, match="Unsupported model"):
        build_estimator("unknown", {}, 42)
