from __future__ import annotations

import io
import uuid
import zipfile
from pathlib import Path

import pytest

from dataset_platform.models.ingestion import IngestionJobStatus
from dataset_platform.services.ingestion_service import IngestionService


@pytest.fixture()
def service(fake_ingestion_repository, tmp_path) -> IngestionService:
    return IngestionService(
        fake_ingestion_repository, root_dir=str(tmp_path / "ingestion")
    )


@pytest.mark.parametrize(
    ("filename", "payload", "expected"),
    [
        ("data.csv", b"a,b\n1,2\n", "csv"),
        ("data.json", b"{}", "json"),
        ("signal.edf", b"0", "edf"),
        ("scan.nii", b"0", "nifti"),
        ("scan.nii.gz", b"0", "nifti"),
        ("image.dcm", b"0", "dicom"),
        ("bundle.zip", b"PK", "archive"),
        ("image.png", b"\x89PNG\r\n", "image"),
        ("notes.bin", b"random", "unknown"),
    ],
)
def test_detect_file_type(
    service: IngestionService, filename: str, payload: bytes, expected: str
) -> None:
    assert service._detect_file_type(filename, payload) == expected


def test_extract_metadata_csv(service: IngestionService) -> None:
    metadata = service._extract_metadata("d.csv", b"id,age\n1,65\n2,70\n", "csv")

    assert metadata["rows"] == 2
    assert metadata["columns"] == ["id", "age"]
    assert metadata["delimiter"] == ","


def test_extract_metadata_json_object(service: IngestionService) -> None:
    metadata = service._extract_metadata(
        "d.json", b'{"subject": "sub-001", "modality": "MRI"}', "json"
    )

    assert set(metadata["schema"]) == {"subject", "modality"}
    assert metadata["type"] == "dict"


def test_extract_metadata_invalid_json(service: IngestionService) -> None:
    metadata = service._extract_metadata("d.json", b"not-json", "json")

    assert metadata["schema"] == []
    assert metadata["type"] == "invalid-json"


def test_extract_metadata_archive_and_fallback(service: IngestionService) -> None:
    assert service._extract_metadata("b.zip", b"PK", "archive") == {"entries": []}

    fallback = service._extract_metadata("scan.nii", b"abc", "nifti")
    assert fallback["filename"] == "scan.nii"
    assert fallback["size_bytes"] == 3


def test_ingest_upload_creates_completed_job_with_metadata(
    service: IngestionService, make_upload
) -> None:
    upload = make_upload("sample.csv", b"patient_id,age\n1,65\n2,70\n", "text/csv")

    result = service.ingest_upload(upload, source="unit-test")

    assert result["status"] == IngestionJobStatus.COMPLETED
    assert result["file_type"] == "csv"
    assert Path(result["storage_path"]).exists()

    job_id = uuid.UUID(result["job_id"])
    metadata = service.get_metadata(job_id)
    assert metadata["files"][0]["file_type"] == "csv"


def test_ingest_upload_persists_records(
    service: IngestionService, fake_ingestion_repository, make_upload
) -> None:
    service.ingest_upload(make_upload("sample.csv", b"a,b\n1,2\n"), source="unit-test")

    assert len(fake_ingestion_repository.files) == 1
    assert len(fake_ingestion_repository.metadata) == 1
    assert len(fake_ingestion_repository.validation_reports) == 1
    assert len(fake_ingestion_repository.duplicate_reports) == 1
    assert len(fake_ingestion_repository.storage_locations) == 1
    assert len(fake_ingestion_repository.provenance) == 1
    assert len(fake_ingestion_repository.logs) == 2


def test_ingest_folder_extracts_nested_archive(
    service: IngestionService, make_upload
) -> None:
    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, mode="w") as archive:
        archive.writestr("nested/", "")
        archive.writestr("nested/record.json", '{"subject": "sub-001"}')
        archive.writestr("nested/notes.txt", "clinical notes")

    upload = make_upload("bundle.zip", archive_bytes.getvalue(), "application/zip")

    result = service.ingest_folder(upload, source="unit-test")

    assert result["status"] == IngestionJobStatus.COMPLETED
    assert result["entries"] == 3

    job_id = uuid.UUID(result["job_id"])
    metadata = service.get_metadata(job_id)
    assert len(metadata["files"]) == 2


def test_ingest_folder_falls_back_to_upload_for_non_archive(
    service: IngestionService, fake_ingestion_repository, make_upload
) -> None:
    data = b"a,b\n1,2\n"
    upload = make_upload("sample.csv", data, "text/csv")

    result = service.ingest_folder(upload, source="unit-test")

    assert result["file_type"] == "csv"
    assert "entries" not in result
    # The whole payload must be persisted (stream is rewound before delegating).
    stored_path = Path(result["storage_path"])
    assert stored_path.read_bytes() == data
    assert fake_ingestion_repository.files[0].size_bytes == len(data)
    # Only the delegated upload job exists; no orphaned "folder" job is left behind.
    assert len(fake_ingestion_repository.jobs) == 1
    assert fake_ingestion_repository.jobs[0].job_type == "upload"


def test_job_lookup_helpers(service: IngestionService, make_upload) -> None:
    result = service.ingest_upload(make_upload("sample.csv", b"a,b\n1,2\n"))
    job_id = uuid.UUID(result["job_id"])

    assert service.get_job(job_id) is not None
    assert len(service.list_jobs()) == 1

    status = service.get_status(job_id)
    assert status["status"] == IngestionJobStatus.COMPLETED
    assert status["progress"] == 100


def test_get_status_missing_job_raises(service: IngestionService) -> None:
    with pytest.raises(ValueError):
        service.get_status(uuid.uuid4())


def test_get_metadata_missing_job_raises(service: IngestionService) -> None:
    with pytest.raises(ValueError):
        service.get_metadata(uuid.uuid4())
