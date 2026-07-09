import io
import time
import zipfile

from fastapi.testclient import TestClient

from dataset_platform.main import app

client = TestClient(app)


def test_upload_creates_ingestion_job_and_extracts_metadata() -> None:
    response = client.post(
        "/ingestion/upload",
        files={"file": ("sample.csv", b"patient_id,age\n1,65\n2,70\n", "text/csv")},
        data={"source": "unit-test"},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["job_id"]
    assert payload["status"] in {"queued", "processing", "completed"}

    job_id = payload["job_id"]
    for _ in range(30):
        status_response = client.get(f"/ingestion/jobs/{job_id}/status")
        if status_response.json()["status"] == "completed":
            break
        time.sleep(0.1)

    metadata_response = client.get(f"/ingestion/jobs/{job_id}/metadata")
    assert metadata_response.status_code == 200
    metadata_payload = metadata_response.json()
    assert metadata_payload["files"]
    assert metadata_payload["files"][0]["file_type"] == "csv"


def test_folder_upload_creates_job_for_nested_archive() -> None:
    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, mode="w") as archive:
        archive.writestr("nested/record.json", '{"subject": "sub-001", "modality": "MRI"}')
        archive.writestr("nested/notes.txt", "clinical notes")

    response = client.post(
        "/ingestion/folder",
        files={"file": ("bundle.zip", archive_bytes.getvalue(), "application/zip")},
        data={"source": "unit-test"},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["job_id"]
    assert payload["status"] in {"queued", "processing", "completed"}
