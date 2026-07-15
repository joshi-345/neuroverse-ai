from __future__ import annotations

import io
import uuid
from typing import Any

import pytest
from sqlalchemy.exc import SQLAlchemyError


class FailingSession:
    """A SQLAlchemy-session lookalike whose every operation raises.

    Repositories in this project wrap database access in ``try/except
    SQLAlchemyError`` and fall back to in-memory storage. Using this session
    lets the fallback (pure-Python) code paths be exercised without a real
    database, which is exactly the behaviour the API relies on in tests.
    """

    def add(self, *_args: Any, **_kwargs: Any) -> None:
        return None

    def commit(self) -> None:
        raise SQLAlchemyError("no database configured")

    def refresh(self, *_args: Any, **_kwargs: Any) -> None:
        raise SQLAlchemyError("no database configured")

    def delete(self, *_args: Any, **_kwargs: Any) -> None:
        raise SQLAlchemyError("no database configured")

    def get(self, *_args: Any, **_kwargs: Any) -> Any:
        raise SQLAlchemyError("no database configured")

    def scalars(self, *_args: Any, **_kwargs: Any) -> Any:
        raise SQLAlchemyError("no database configured")

    def close(self) -> None:
        return None


class FakeUpload:
    """Minimal stand-in for :class:`fastapi.UploadFile`.

    The services only ever touch ``.file`` (a binary stream), ``.filename`` and
    ``.content_type``, so a lightweight object is sufficient and avoids pulling
    in Starlette's multipart machinery.
    """

    def __init__(
        self, filename: str, data: bytes, content_type: str | None = None
    ) -> None:
        self.filename = filename
        self.content_type = content_type
        self.file = io.BytesIO(data)


class FakeIngestionRepository:
    """In-memory implementation of the ingestion repository interface.

    Mirrors the semantics of the real repository (assigns a UUID when the entity
    has none) without requiring a database connection.
    """

    def __init__(self) -> None:
        self.jobs: list[Any] = []
        self.files: list[Any] = []
        self.metadata: list[Any] = []
        self.validation_reports: list[Any] = []
        self.duplicate_reports: list[Any] = []
        self.storage_locations: list[Any] = []
        self.provenance: list[Any] = []
        self.logs: list[Any] = []

    @staticmethod
    def _ensure_id(entity: Any) -> Any:
        if getattr(entity, "id", None) is None:
            entity.id = uuid.uuid4()
        return entity

    def create_job(self, job: Any) -> Any:
        self.jobs.append(self._ensure_id(job))
        return job

    def get_job(self, job_id: uuid.UUID) -> Any:
        return next((job for job in self.jobs if job.id == job_id), None)

    def list_jobs(self) -> list[Any]:
        return list(self.jobs)

    def update_job(self, job: Any) -> Any:
        return job

    def create_file(self, file_entry: Any) -> Any:
        self.files.append(self._ensure_id(file_entry))
        return file_entry

    def list_files(self, job_id: uuid.UUID) -> list[Any]:
        return [file_entry for file_entry in self.files if file_entry.job_id == job_id]

    def create_metadata(self, metadata: Any) -> Any:
        self.metadata.append(self._ensure_id(metadata))
        return metadata

    def create_validation_report(self, report: Any) -> Any:
        self.validation_reports.append(self._ensure_id(report))
        return report

    def create_duplicate_report(self, report: Any) -> Any:
        self.duplicate_reports.append(self._ensure_id(report))
        return report

    def create_storage_location(self, location: Any) -> Any:
        self.storage_locations.append(self._ensure_id(location))
        return location

    def create_provenance(self, record: Any) -> Any:
        self.provenance.append(self._ensure_id(record))
        return record

    def create_log(self, log: Any) -> Any:
        self.logs.append(self._ensure_id(log))
        return log

    def get_metadata(self, job_id: uuid.UUID) -> list[dict[str, Any]]:
        return [row.extracted_metadata for row in self.metadata if row.job_id == job_id]


@pytest.fixture()
def failing_session() -> FailingSession:
    return FailingSession()


@pytest.fixture()
def make_upload():
    def _make(
        filename: str, data: bytes, content_type: str | None = None
    ) -> FakeUpload:
        return FakeUpload(filename, data, content_type)

    return _make


@pytest.fixture()
def fake_ingestion_repository() -> FakeIngestionRepository:
    return FakeIngestionRepository()
