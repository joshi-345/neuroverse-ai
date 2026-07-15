from __future__ import annotations

import hashlib
import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock

from dataset_platform.models.dataset import DatasetManifestEntry
from dataset_platform.models.ingestion import IngestionFile, IngestionJob
from dataset_platform.repositories.dataset_repository import DatasetRepository
from dataset_platform.repositories.ingestion_repository import IngestionRepository
from dataset_platform.repositories.storage_repository import StorageRepository


def test_storage_repository_sha256_bytes() -> None:
    assert (
        StorageRepository.sha256_bytes(b"payload")
        == hashlib.sha256(b"payload").hexdigest()
    )


def test_dataset_repository_metadata_fallback(failing_session) -> None:
    repository = DatasetRepository(failing_session)
    dataset_id = uuid.uuid4()

    metadata = repository.add_metadata(dataset_id, "modality", "MRI")

    assert metadata.id is not None
    assert metadata.dataset_id == dataset_id
    assert metadata.key == "modality"
    assert metadata.value == "MRI"
    assert repository._fallback_metadata == [metadata]


def test_dataset_repository_manifest_entry_fallback(failing_session) -> None:
    repository = DatasetRepository(failing_session)
    version_id = uuid.uuid4()
    entry = DatasetManifestEntry(
        version_id=version_id, relative_path="a/b.nii", file_name="b.nii"
    )

    stored = repository.add_manifest_entry(entry)

    assert stored.id is not None
    assert repository.list_manifest_entries(version_id) == [stored]
    assert repository.list_manifest_entries(uuid.uuid4()) == []


def test_dataset_repository_add_version_fallback(failing_session) -> None:
    repository = DatasetRepository(failing_session)
    dataset_id = uuid.uuid4()

    version = repository.add_version(dataset_id, "1.0.0", "changelog", "release notes")

    assert version.id is not None
    assert repository.list_versions(dataset_id) == [version]


def test_ingestion_repository_create_job_assigns_id() -> None:
    session = MagicMock()
    repository = IngestionRepository(session)
    job = IngestionJob(source="unit-test", job_type="upload")

    stored = repository.create_job(job)

    assert stored.id is not None
    session.add.assert_called_once_with(job)
    session.commit.assert_called_once()
    session.refresh.assert_called_once_with(job)


def test_ingestion_repository_get_and_list() -> None:
    session = MagicMock()
    sentinel = object()
    session.get.return_value = sentinel
    session.scalars.return_value.all.return_value = ["a", "b"]
    repository = IngestionRepository(session)

    assert repository.get_job(uuid.uuid4()) is sentinel
    assert repository.list_jobs() == ["a", "b"]
    assert repository.list_files(uuid.uuid4()) == ["a", "b"]


def test_ingestion_repository_create_file_keeps_existing_id() -> None:
    session = MagicMock()
    repository = IngestionRepository(session)
    existing_id = uuid.uuid4()
    file_entry = IngestionFile(
        id=existing_id,
        job_id=uuid.uuid4(),
        original_name="a.csv",
        relative_path="a.csv",
        file_type="csv",
    )

    stored = repository.create_file(file_entry)

    assert stored.id == existing_id


def test_ingestion_repository_get_metadata_unwraps_rows() -> None:
    session = MagicMock()
    rows = [
        SimpleNamespace(extracted_metadata={"rows": 2}),
        SimpleNamespace(extracted_metadata={"rows": 5}),
    ]
    session.scalars.return_value.all.return_value = rows
    repository = IngestionRepository(session)

    assert repository.get_metadata(uuid.uuid4()) == [{"rows": 2}, {"rows": 5}]
