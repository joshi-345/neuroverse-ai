from __future__ import annotations

import uuid

from dataset_platform.models.dataset import Dataset
from dataset_platform.validators.dataset_validator import DatasetValidator


def _dataset(**overrides: object) -> Dataset:
    defaults: dict[str, object] = {
        "id": uuid.uuid4(),
        "name": "Demo Dataset",
        "dataset_type": "imaging",
        "modality": "MRI",
        "license": "CC-BY-4.0",
    }
    defaults.update(overrides)
    return Dataset(**defaults)


def test_valid_dataset_passes() -> None:
    dataset = _dataset()

    report = DatasetValidator().validate_dataset(dataset)

    assert report["passed"] is True
    assert report["issues"] == []
    assert report["summary"] == "Validation passed"
    assert report["dataset_id"] == str(dataset.id)


def test_missing_name_fails() -> None:
    report = DatasetValidator().validate_dataset(_dataset(name=None))

    assert report["passed"] is False
    assert "Dataset name is required" in report["issues"]
    assert report["summary"].startswith("Validation failed")


def test_missing_modality_fails() -> None:
    report = DatasetValidator().validate_dataset(_dataset(modality=None))

    assert report["issues"] == ["Modality is required"]


def test_missing_license_fails() -> None:
    report = DatasetValidator().validate_dataset(_dataset(license=None))

    assert report["issues"] == ["License is required"]


def test_missing_dataset_type_fails() -> None:
    report = DatasetValidator().validate_dataset(_dataset(dataset_type=None))

    assert report["issues"] == ["Dataset type is required"]


def test_multiple_missing_fields_are_all_reported() -> None:
    dataset = _dataset(name=None, modality=None, license=None, dataset_type=None)

    report = DatasetValidator().validate_dataset(dataset)

    assert report["passed"] is False
    assert report["issues"] == [
        "Dataset name is required",
        "Modality is required",
        "License is required",
        "Dataset type is required",
    ]
    for issue in report["issues"]:
        assert issue in report["summary"]
