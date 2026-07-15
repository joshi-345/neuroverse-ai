from __future__ import annotations

import hashlib
import uuid
from pathlib import Path

import pytest
from fastapi import HTTPException

from dataset_platform.repositories.storage_repository import StorageRepository
from dataset_platform.services.storage_service import StorageService


@pytest.fixture()
def service(failing_session, tmp_path) -> StorageService:
    repository = StorageRepository(failing_session)
    return StorageService(repository, root_dir=str(tmp_path / "storage"))


def _payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "dataset_id": uuid.uuid4(),
        "version_id": uuid.uuid4(),
        "modality": "MRI",
        "layer": "raw",
        "file_type": "nifti",
    }
    payload.update(overrides)
    return payload


def test_upload_object_writes_file_and_computes_checksum(
    service: StorageService, make_upload
) -> None:
    data = b"nii-data"
    upload = make_upload("sample.nii.gz", data, "application/gzip")

    stored = service.upload_object(upload, _payload())

    assert stored.id is not None
    assert stored.size_bytes == len(data)
    assert stored.checksum == hashlib.sha256(data).hexdigest()
    assert stored.validation_status == "pending"
    assert Path(stored.storage_path).read_bytes() == data


def test_storage_path_is_sanitised(service: StorageService) -> None:
    path = service._storage_path("Diffusion MRI", "Raw Layer", "scan.nii")

    assert "diffusion-mri" in path
    assert "raw-layer" in path
    assert path.endswith("scan.nii")


def test_validate_object_sets_status(service: StorageService, make_upload) -> None:
    stored = service.upload_object(make_upload("a.nii", b"x"), _payload())

    validated = service.validate_object(stored.id)

    assert validated.validation_status == "validated"
    assert validated.updated_at is not None


def test_validate_missing_object_raises_404(service: StorageService) -> None:
    with pytest.raises(HTTPException) as exc:
        service.validate_object(uuid.uuid4())

    assert exc.value.status_code == 404


def test_get_missing_object_raises_404(service: StorageService) -> None:
    with pytest.raises(HTTPException) as exc:
        service.get_object(uuid.uuid4())

    assert exc.value.status_code == 404


def test_list_objects_filters_by_modality(service: StorageService, make_upload) -> None:
    service.upload_object(make_upload("a.nii", b"a"), _payload(modality="MRI"))
    service.upload_object(make_upload("b.edf", b"b"), _payload(modality="EEG"))

    assert len(service.list_objects()) == 2
    mri_only = service.list_objects("MRI")
    assert len(mri_only) == 1
    assert mri_only[0].modality == "MRI"


def test_download_object_returns_bytes_and_mime(
    service: StorageService, make_upload
) -> None:
    stored = service.upload_object(
        make_upload("a.nii", b"payload", "application/octet-stream"), _payload()
    )

    content, content_type = service.download_object(stored.id)

    assert content == b"payload"
    assert content_type == "application/octet-stream"


def test_download_missing_file_raises_404(service: StorageService, make_upload) -> None:
    stored = service.upload_object(make_upload("a.nii", b"payload"), _payload())
    Path(stored.storage_path).unlink()

    with pytest.raises(HTTPException) as exc:
        service.download_object(stored.id)

    assert exc.value.status_code == 404


def test_structure_lists_default_layers(service: StorageService) -> None:
    structure = service.structure()

    assert "raw" in structure["directories"]
    assert "validated" in structure["directories"]
    assert structure["root"].endswith("storage")
