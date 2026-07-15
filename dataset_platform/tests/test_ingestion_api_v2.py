"""Tests for the ingestion REST API (v2 — EMDIP)."""

from __future__ import annotations

import io
import zipfile

import pytest
from fastapi.testclient import TestClient


class TestUploadEndpoint:
    def test_upload_csv(self, test_client: TestClient, auth_headers: dict) -> None:
        response = test_client.post(
            "/ingestion/upload",
            files={"file": ("sample.csv", b"patient_id,age\n1,65\n2,70\n", "text/csv")},
            data={"source": "test"},
            headers=auth_headers,
        )
        assert response.status_code == 201
        body = response.json()
        assert body["job_id"]
        assert body["status"] in {"completed", "processing", "queued"}
        assert body["file_type"] == "csv"

    def test_upload_json(self, test_client: TestClient, auth_headers: dict) -> None:
        response = test_client.post(
            "/ingestion/upload",
            files={"file": ("meta.json", b'{"subject": "sub-001"}', "application/json")},
            data={"source": "test"},
            headers=auth_headers,
        )
        assert response.status_code == 201
        assert response.json()["file_type"] == "json"

    def test_upload_requires_auth(self, test_client: TestClient) -> None:
        response = test_client.post(
            "/ingestion/upload",
            files={"file": ("test.csv", b"a,b\n1,2\n", "text/csv")},
        )
        assert response.status_code == 401


class TestFolderEndpoint:
    def test_folder_upload(self, test_client: TestClient, auth_headers: dict) -> None:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("data/sample.csv", "id,value\n1,10\n")
            zf.writestr("data/meta.json", '{"key": "value"}')
        buf.seek(0)

        response = test_client.post(
            "/ingestion/folder",
            files={"file": ("bundle.zip", buf.getvalue(), "application/zip")},
            data={"source": "test"},
            headers=auth_headers,
        )
        assert response.status_code == 201
        body = response.json()
        assert body["files_discovered"] == 2


class TestArchiveEndpoint:
    def test_archive_upload(self, test_client: TestClient, auth_headers: dict) -> None:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("subjects.csv", "id,age\n1,30\n")
        buf.seek(0)

        response = test_client.post(
            "/ingestion/archive",
            files={"file": ("archive.zip", buf.getvalue(), "application/zip")},
            headers=auth_headers,
        )
        assert response.status_code == 201


class TestJobEndpoints:
    def _create_job(self, client: TestClient, headers: dict) -> str:
        response = client.post(
            "/ingestion/upload",
            files={"file": ("test.csv", b"a,b\n1,2\n", "text/csv")},
            headers=headers,
        )
        return response.json()["job_id"]

    def test_list_jobs(self, test_client: TestClient, auth_headers: dict) -> None:
        self._create_job(test_client, auth_headers)
        response = test_client.get("/ingestion/jobs", headers=auth_headers)
        assert response.status_code == 200
        assert len(response.json()) >= 1

    def test_get_job_detail(self, test_client: TestClient, auth_headers: dict) -> None:
        job_id = self._create_job(test_client, auth_headers)
        response = test_client.get(f"/ingestion/jobs/{job_id}", headers=auth_headers)
        assert response.status_code == 200
        body = response.json()
        assert body["job_id"] == job_id
        assert "status" in body

    def test_get_job_status(self, test_client: TestClient, auth_headers: dict) -> None:
        job_id = self._create_job(test_client, auth_headers)
        response = test_client.get(f"/ingestion/jobs/{job_id}/status", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["progress"] >= 0

    def test_get_job_logs(self, test_client: TestClient, auth_headers: dict) -> None:
        job_id = self._create_job(test_client, auth_headers)
        response = test_client.get(f"/ingestion/jobs/{job_id}/logs", headers=auth_headers)
        assert response.status_code == 200
        logs = response.json()
        assert isinstance(logs, list)
        assert len(logs) >= 1  # At least "Upload started"

    def test_get_job_metadata(self, test_client: TestClient, auth_headers: dict) -> None:
        job_id = self._create_job(test_client, auth_headers)
        response = test_client.get(f"/ingestion/jobs/{job_id}/metadata", headers=auth_headers)
        assert response.status_code == 200
        body = response.json()
        assert body["job_id"] == job_id
        assert len(body["files"]) >= 1

    def test_cancel_job(self, test_client: TestClient, auth_headers: dict) -> None:
        job_id = self._create_job(test_client, auth_headers)
        response = test_client.post(f"/ingestion/jobs/{job_id}/cancel", headers=auth_headers)
        assert response.status_code == 200

    def test_get_nonexistent_job(self, test_client: TestClient, auth_headers: dict) -> None:
        import uuid
        response = test_client.get(f"/ingestion/jobs/{uuid.uuid4()}", headers=auth_headers)
        assert response.status_code == 404

    def test_filter_jobs_by_status(self, test_client: TestClient, auth_headers: dict) -> None:
        self._create_job(test_client, auth_headers)
        response = test_client.get("/ingestion/jobs?status=completed", headers=auth_headers)
        assert response.status_code == 200
