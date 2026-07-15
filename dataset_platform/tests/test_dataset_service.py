from __future__ import annotations

import uuid

import pytest
from fastapi import HTTPException

from dataset_platform.models.dataset import (
    DatasetStatus,
    ValidationStatus,
    VersionStatus,
)
from dataset_platform.repositories.dataset_repository import DatasetRepository
from dataset_platform.services.dataset_service import DatasetService
from dataset_platform.validators.dataset_validator import DatasetValidator


@pytest.fixture()
def service(failing_session) -> DatasetService:
    repository = DatasetRepository(failing_session)
    return DatasetService(repository, DatasetValidator())


def _create(service: DatasetService, **overrides: object):
    payload: dict[str, object] = {
        "name": "Demo MRI Dataset",
        "description": "Neuro imaging sample",
        "dataset_type": "imaging",
        "modality": "MRI",
        "license": "CC-BY-4.0",
    }
    payload.update(overrides)
    return service.create_dataset(payload)


def test_create_dataset_assigns_id_and_timestamps(service: DatasetService) -> None:
    dataset = _create(service)

    assert dataset.id is not None
    assert dataset.created_at is not None
    assert dataset.updated_at == dataset.created_at
    assert service.list_datasets() == [dataset]


def test_get_dataset_roundtrip(service: DatasetService) -> None:
    dataset = _create(service)

    assert service.get_dataset(dataset.id) is dataset


def test_get_missing_dataset_raises_404(service: DatasetService) -> None:
    with pytest.raises(HTTPException) as exc:
        service.get_dataset(uuid.uuid4())

    assert exc.value.status_code == 404


def test_update_dataset_mutates_and_activates(service: DatasetService) -> None:
    dataset = _create(service)

    updated = service.update_dataset(
        dataset.id, {"name": "Renamed", "disease": "alzheimer"}
    )

    assert updated.name == "Renamed"
    assert updated.disease == "alzheimer"
    assert updated.status == DatasetStatus.ACTIVE


def test_delete_dataset_removes_it(service: DatasetService) -> None:
    dataset = _create(service)

    service.delete_dataset(dataset.id)

    assert service.list_datasets() == []


def test_validate_dataset_marks_validated(service: DatasetService) -> None:
    dataset = _create(service)

    report = service.validate_dataset(dataset.id)

    assert report["passed"] is True
    assert dataset.validation_status == ValidationStatus.VALIDATED


def test_validate_dataset_marks_failed_when_invalid(service: DatasetService) -> None:
    dataset = _create(service, license=None)

    report = service.validate_dataset(dataset.id)

    assert report["passed"] is False
    assert dataset.validation_status == ValidationStatus.FAILED


def test_version_lifecycle(service: DatasetService) -> None:
    dataset = _create(service)

    assert service.list_versions(dataset.id) == []

    version = service.create_version(
        dataset.id,
        {
            "version": "1.1.0",
            "version_name": "Initial release",
            "description": "First curated release",
        },
    )

    assert version.version == "1.1.0"
    assert version.status == VersionStatus.DRAFT
    assert version.created_at is not None
    assert version.metadata_snapshot == {"modality": "MRI", "license": "CC-BY-4.0"}
    assert service.list_versions(dataset.id) == [version]
    assert service.get_version(version.id) is version
    assert service.get_version_manifest(version.id) == []


def test_get_missing_version_raises_404(service: DatasetService) -> None:
    with pytest.raises(HTTPException) as exc:
        service.get_version(uuid.uuid4())

    assert exc.value.status_code == 404


def test_lineage_and_provenance_recorded_on_version_creation(
    service: DatasetService,
) -> None:
    dataset = _create(service, license="MIT")
    version = service.create_version(dataset.id, {"version": "1.0.0"})

    lineage = service.get_lineage(dataset.id)
    assert lineage["dataset_id"] == str(dataset.id)
    assert lineage["relationships"][0]["version_id"] == str(version.id)
    assert lineage["relationships"][0]["relationship_type"] == "derived"

    provenance = service.get_provenance(dataset.id)
    assert provenance["dataset_id"] == str(dataset.id)
    assert provenance["provenance"][0]["license"] == "MIT"


def test_history_contains_version_created_change(service: DatasetService) -> None:
    dataset = _create(service)
    version = service.create_version(dataset.id, {"version": "1.0.0"})

    history = service.get_history(version.id)

    assert history["version_id"] == str(version.id)
    change_types = [change["change_type"] for change in history["changes"]]
    assert "version_created" in change_types


def test_compare_versions_identical_and_different(service: DatasetService) -> None:
    dataset = _create(service)
    first = service.create_version(dataset.id, {"version": "1.0.0"})
    second = service.create_version(dataset.id, {"version": "2.0.0"})

    identical = service.compare_versions(first.id, first.id)
    assert identical["comparison"]["status"] == "identical"

    different = service.compare_versions(first.id, second.id)
    assert different["comparison"]["status"] == "different"


def test_publish_and_archive_version(service: DatasetService) -> None:
    dataset = _create(service)
    version = service.create_version(dataset.id, {"version": "1.0.0"})

    assert service.publish_version(version.id).status == VersionStatus.PUBLISHED
    assert service.archive_version(version.id).status == VersionStatus.ARCHIVED
