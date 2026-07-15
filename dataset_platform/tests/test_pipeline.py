"""Tests for the ingestion pipeline orchestrator.

Uses an in-memory SQLite session and real pipeline logic (no mocks for
the pipeline internals) — only MinIO / Celery are stubbed.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from dataset_platform.ingestion.pipeline import IngestionPipeline
from dataset_platform.models.ingestion import (
    DuplicateReport,
    ExtractedMetadata,
    IngestionFile,
    IngestionJob,
    IngestionJobStatus,
    IngestionJobType,
    IngestionLog,
    IngestionValidationReport,
    ProvenanceRecord,
    StorageLocation,
)
from dataset_platform.tests.conftest import make_csv_bytes, make_json_bytes


@pytest.fixture()
def job_with_files(db_session: Session, tmp_path: Path) -> tuple[IngestionJob, Path]:
    """Create a job and stage real files on disk."""
    job_id = uuid.uuid4()
    job_dir = tmp_path / str(job_id)
    job_dir.mkdir(parents=True)

    # Write test files
    csv_path = job_dir / "subjects.csv"
    csv_path.write_bytes(make_csv_bytes(rows=5))

    json_path = job_dir / "metadata.json"
    json_path.write_bytes(make_json_bytes())

    job = IngestionJob(
        id=job_id,
        source=str(tmp_path),
        job_type=IngestionJobType.UPLOAD,
        status=IngestionJobStatus.QUEUED,
    )
    db_session.add(job)

    # Pre-register files (simulating what upload endpoints do)
    for f in [csv_path, json_path]:
        entry = IngestionFile(
            job_id=job_id,
            original_name=f.name,
            relative_path=f.name,
            file_type="unknown",
            size_bytes=f.stat().st_size,
            storage_path=str(f),
        )
        db_session.add(entry)

    db_session.flush()
    return job, job_dir


class TestPipelineRun:
    def test_pipeline_completes(self, db_session: Session, job_with_files) -> None:
        job, job_dir = job_with_files
        pipeline = IngestionPipeline(db_session)

        result = pipeline.run(job)

        assert result["status"] == "completed"
        assert result["files_processed"] == 2
        assert job.status == IngestionJobStatus.COMPLETED
        assert job.progress == 100

    def test_files_get_detected_types(self, db_session: Session, job_with_files) -> None:
        job, _ = job_with_files
        pipeline = IngestionPipeline(db_session)
        pipeline.run(job)

        from sqlalchemy import select
        files = db_session.scalars(
            select(IngestionFile).where(IngestionFile.job_id == job.id)
        ).all()

        types = {f.original_name: f.detected_type for f in files}
        assert types["subjects.csv"] == "csv"
        assert types["metadata.json"] == "json"

    def test_metadata_extracted(self, db_session: Session, job_with_files) -> None:
        job, _ = job_with_files
        pipeline = IngestionPipeline(db_session)
        pipeline.run(job)

        from sqlalchemy import select
        metadata_records = db_session.scalars(
            select(ExtractedMetadata).where(ExtractedMetadata.job_id == job.id)
        ).all()

        assert len(metadata_records) == 2
        extractor_names = {m.extractor_name for m in metadata_records}
        assert "csv" in extractor_names
        assert "json" in extractor_names

    def test_validation_reports_created(self, db_session: Session, job_with_files) -> None:
        job, _ = job_with_files
        pipeline = IngestionPipeline(db_session)
        pipeline.run(job)

        from sqlalchemy import select
        reports = db_session.scalars(
            select(IngestionValidationReport).where(IngestionValidationReport.job_id == job.id)
        ).all()
        assert len(reports) == 2

    def test_duplicate_reports_created(self, db_session: Session, job_with_files) -> None:
        job, _ = job_with_files
        pipeline = IngestionPipeline(db_session)
        pipeline.run(job)

        from sqlalchemy import select
        reports = db_session.scalars(
            select(DuplicateReport).where(DuplicateReport.job_id == job.id)
        ).all()
        assert len(reports) == 2

    def test_storage_locations_created(self, db_session: Session, job_with_files) -> None:
        job, _ = job_with_files
        pipeline = IngestionPipeline(db_session)
        pipeline.run(job)

        from sqlalchemy import select
        locations = db_session.scalars(
            select(StorageLocation).where(StorageLocation.job_id == job.id)
        ).all()
        assert len(locations) == 2

    def test_provenance_recorded(self, db_session: Session, job_with_files) -> None:
        job, _ = job_with_files
        pipeline = IngestionPipeline(db_session)
        pipeline.run(job)

        from sqlalchemy import select
        records = db_session.scalars(
            select(ProvenanceRecord).where(ProvenanceRecord.job_id == job.id)
        ).all()
        assert len(records) == 2
        assert all(r.action == "imported" for r in records)

    def test_logs_generated(self, db_session: Session, job_with_files) -> None:
        job, _ = job_with_files
        pipeline = IngestionPipeline(db_session)
        pipeline.run(job)

        from sqlalchemy import select
        logs = db_session.scalars(
            select(IngestionLog).where(IngestionLog.job_id == job.id)
        ).all()
        assert len(logs) >= 2  # At least "Pipeline started" + "Pipeline completed"

    def test_checksums_computed(self, db_session: Session, job_with_files) -> None:
        job, _ = job_with_files
        pipeline = IngestionPipeline(db_session)
        pipeline.run(job)

        from sqlalchemy import select
        files = db_session.scalars(
            select(IngestionFile).where(IngestionFile.job_id == job.id)
        ).all()
        assert all(f.checksum is not None for f in files)
        assert all(len(f.checksum) == 64 for f in files)  # SHA-256 hex


class TestPipelineCancellation:
    def test_cancelled_job_stops(self, db_session: Session, job_with_files) -> None:
        job, _ = job_with_files
        job.cancellation_requested = True
        db_session.flush()

        pipeline = IngestionPipeline(db_session)
        result = pipeline.run(job)

        assert result["status"] == "cancelled"
        assert job.status == IngestionJobStatus.CANCELLED


class TestPipelineEmptyJob:
    def test_no_files(self, db_session: Session, tmp_path: Path) -> None:
        """A job with no staged files should complete with 0 processed."""
        job_id = uuid.uuid4()
        job = IngestionJob(
            id=job_id,
            source=str(tmp_path),
            job_type=IngestionJobType.UPLOAD,
            status=IngestionJobStatus.QUEUED,
        )
        db_session.add(job)
        db_session.flush()

        pipeline = IngestionPipeline(db_session)
        result = pipeline.run(job)

        assert result["status"] == "completed"
        assert result["files_processed"] == 0
