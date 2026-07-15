"""Celery tasks for asynchronous ingestion processing.

Each task corresponds to a pipeline stage:
1. ``process_ingestion_job`` — main orchestrator
2. ``extract_metadata_task``
3. ``validate_file_task``
4. ``detect_duplicates_task``
5. ``route_to_storage_task``
6. ``register_dataset_task``
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from dataset_platform.ingestion.queue.celery_app import celery_app
from dataset_platform.core.logging import get_logger

logger = get_logger("tasks")


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    acks_late=True,
    name="dataset_platform.ingestion.queue.tasks.process_ingestion_job",
)
def process_ingestion_job(self, job_id: str) -> dict:
    """Main orchestrator task — runs the full ingestion pipeline for a job.

    This task is designed to be run inside a Celery worker. It obtains
    a sync database session, instantiates the pipeline, and runs it.
    """
    from dataset_platform.database import get_sync_session
    from dataset_platform.ingestion.pipeline import IngestionPipeline
    from dataset_platform.models.ingestion import IngestionJob, IngestionJobStatus

    session = get_sync_session()
    try:
        job = session.get(IngestionJob, uuid.UUID(job_id))
        if not job:
            logger.error("Job not found", job_id=job_id)
            return {"status": "error", "message": "Job not found"}

        if job.cancellation_requested:
            job.status = IngestionJobStatus.CANCELLED
            session.commit()
            return {"status": "cancelled", "job_id": job_id}

        job.status = IngestionJobStatus.PROCESSING
        job.started_at = datetime.now(timezone.utc)
        session.commit()

        pipeline = IngestionPipeline(session)
        result = pipeline.run(job)

        session.commit()
        logger.info("Job completed", job_id=job_id, status=job.status)
        return {"status": job.status, "job_id": job_id, "result": result}

    except Exception as exc:
        session.rollback()
        # Update job status to failed
        try:
            job = session.get(IngestionJob, uuid.UUID(job_id))
            if job:
                job.status = IngestionJobStatus.FAILED
                job.error_message = str(exc)[:2000]
                job.completed_at = datetime.now(timezone.utc)
                session.commit()
        except Exception:
            pass

        logger.error("Job failed", job_id=job_id, error=str(exc))

        # Retry with exponential backoff
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
        return {"status": "failed", "job_id": job_id, "error": str(exc)}
    finally:
        session.close()


@celery_app.task(name="dataset_platform.ingestion.queue.tasks.extract_metadata_task")
def extract_metadata_task(job_id: str, file_id: str) -> dict:
    """Extract metadata for a single file."""
    from dataset_platform.database import get_sync_session
    from dataset_platform.ingestion.extractors.base import build_default_registry
    from dataset_platform.models.ingestion import ExtractedMetadata, IngestionFile

    session = get_sync_session()
    try:
        file_entry = session.get(IngestionFile, uuid.UUID(file_id))
        if not file_entry:
            return {"status": "error", "message": "File not found"}

        registry = build_default_registry()
        extractor = registry.get(file_entry.file_type)

        if extractor and file_entry.storage_path:
            metadata = extractor.safe_extract(Path(file_entry.storage_path))
        else:
            metadata = {"filename": file_entry.original_name, "size_bytes": file_entry.size_bytes}

        file_entry.file_metadata = metadata

        em = ExtractedMetadata(
            job_id=uuid.UUID(job_id),
            file_id=file_entry.id,
            extractor_name=extractor.name if extractor else "none",
            extracted_metadata=metadata,
        )
        session.add(em)
        session.commit()

        return {"status": "ok", "file_id": file_id}
    finally:
        session.close()


@celery_app.task(name="dataset_platform.ingestion.queue.tasks.validate_file_task")
def validate_file_task(job_id: str, file_id: str) -> dict:
    """Validate a single file."""
    from dataset_platform.database import get_sync_session
    from dataset_platform.ingestion.validation.validator import FileValidator
    from dataset_platform.models.ingestion import IngestionFile, IngestionValidationReport

    session = get_sync_session()
    try:
        file_entry = session.get(IngestionFile, uuid.UUID(file_id))
        if not file_entry or not file_entry.storage_path:
            return {"status": "error", "message": "File not found"}

        payload = Path(file_entry.storage_path).read_bytes()
        validator = FileValidator()
        result = validator.validate(
            file_path=Path(file_entry.storage_path),
            payload=payload,
            file_type=file_entry.file_type,
            metadata=file_entry.file_metadata or {},
        )

        file_entry.validation_status = "passed" if result.passed else "failed"

        report = IngestionValidationReport(
            job_id=uuid.UUID(job_id),
            file_id=file_entry.id,
            status="passed" if result.passed else "failed",
            summary=result.summary,
            checks=[{"name": c.name, "passed": c.passed, "message": c.message} for c in result.checks],
            report={"passed": result.passed, "summary": result.summary},
        )
        session.add(report)
        session.commit()

        return {"status": "ok", "passed": result.passed}
    finally:
        session.close()


@celery_app.task(name="dataset_platform.ingestion.queue.tasks.detect_duplicates_task")
def detect_duplicates_task(job_id: str, file_id: str) -> dict:
    """Check for duplicates of a single file."""
    from dataset_platform.database import get_sync_session
    from dataset_platform.ingestion.duplicate.detector import DuplicateDetector
    from dataset_platform.models.ingestion import DuplicateReport, IngestionFile

    session = get_sync_session()
    try:
        file_entry = session.get(IngestionFile, uuid.UUID(file_id))
        if not file_entry:
            return {"status": "error", "message": "File not found"}

        detector = DuplicateDetector(session)
        result = detector.check(
            checksum=file_entry.checksum or "",
            size_bytes=file_entry.size_bytes,
            file_type=file_entry.file_type,
            metadata=file_entry.file_metadata or {},
            exclude_job_id=uuid.UUID(job_id),
        )

        file_entry.is_duplicate = result.is_duplicate

        report = DuplicateReport(
            job_id=uuid.UUID(job_id),
            file_id=file_entry.id,
            is_duplicate=result.is_duplicate,
            match_level=result.match_level,
            duplicate_of=str(result.existing_file_id) if result.existing_file_id else None,
            reason=result.reason,
        )
        session.add(report)
        session.commit()

        return {"status": "ok", "is_duplicate": result.is_duplicate}
    finally:
        session.close()
