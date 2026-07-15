"""Ingestion REST API — full EMDIP implementation.

Endpoints:
    POST /ingestion/upload          — single-file upload
    POST /ingestion/folder          — folder (ZIP) upload
    POST /ingestion/archive         — archive upload with extraction
    GET  /ingestion/jobs            — list jobs (with filters)
    GET  /ingestion/jobs/{id}       — full job detail
    GET  /ingestion/jobs/{id}/status — lightweight status
    POST /ingestion/jobs/{id}/cancel — request cancellation
    GET  /ingestion/jobs/{id}/logs   — structured log entries
    GET  /ingestion/jobs/{id}/metadata — extracted metadata
"""

from __future__ import annotations

import hashlib
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from dataset_platform.configs.settings import settings
from dataset_platform.core.security import require_api_key
from dataset_platform.database import SessionLocal
from dataset_platform.ingestion.detection.file_type_detector import FileTypeDetector
from dataset_platform.ingestion.extractors.base import build_default_registry
from dataset_platform.ingestion.notifications.notification_service import NotificationService
from dataset_platform.ingestion.upload.upload_service import UploadService
from dataset_platform.ingestion.validation.validator import FileValidator
from dataset_platform.ingestion.duplicate.detector import DuplicateDetector
from dataset_platform.models.ingestion import (
    DuplicateReport,
    ExtractedMetadata,
    IngestionFile,
    IngestionJob,
    IngestionJobStatus,
    IngestionJobType,
    IngestionLog,
    IngestionNotification,
    IngestionValidationReport,
    ProvenanceRecord,
    StorageLocation,
)
from dataset_platform.schemas.ingestion import (
    CancelResponse,
    IngestionFileResponse,
    IngestionJobListItem,
    IngestionJobResponse,
    IngestionLogResponse,
    IngestionMetadataResponse,
    IngestionStatusResponse,
    NotificationResponse,
    UploadResponse,
)

router = APIRouter()

# ── Dependencies ───────────────────────────────────────────────────────


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_upload_service() -> UploadService:
    return UploadService()


def get_detector() -> FileTypeDetector:
    return FileTypeDetector()


# ── Helper ─────────────────────────────────────────────────────────────


def _process_single_file(
    db: Session,
    job: IngestionJob,
    filename: str,
    payload: bytes,
    storage_path: str,
    detector: FileTypeDetector,
) -> IngestionFile:
    """Run detection, extraction, validation, duplicate check on a single file."""
    checksum = hashlib.sha256(payload).hexdigest()
    header = payload[:4096]
    detection = detector.detect(filename, header)

    registry = build_default_registry()
    extractor = registry.get(detection.detected_type)
    metadata: dict[str, Any] = {}
    if extractor:
        metadata = extractor.safe_extract(Path(storage_path), payload)
    else:
        metadata = {"filename": filename, "size_bytes": len(payload)}

    # Validation
    validator = FileValidator()
    validation = validator.validate(Path(storage_path), payload, detection.detected_type, metadata)

    # Duplicate check
    dup_detector = DuplicateDetector(db)
    dup_result = dup_detector.check(checksum, len(payload), detection.detected_type, metadata, exclude_job_id=job.id)

    file_entry = IngestionFile(
        job_id=job.id,
        original_name=filename,
        relative_path=filename,
        file_type=detection.detected_type,
        detected_type=detection.detected_type,
        mime_type=None,
        size_bytes=len(payload),
        checksum=checksum,
        file_metadata=metadata,
        storage_path=storage_path,
        validation_status="passed" if validation.passed else "failed",
        is_duplicate=dup_result.is_duplicate,
    )
    db.add(file_entry)
    db.flush()

    # Extracted metadata record
    db.add(ExtractedMetadata(
        job_id=job.id,
        file_id=file_entry.id,
        extractor_name=extractor.name if extractor else "none",
        extracted_metadata=metadata,
    ))

    # Validation report
    db.add(IngestionValidationReport(
        job_id=job.id,
        file_id=file_entry.id,
        status="passed" if validation.passed else "failed",
        summary=validation.summary,
        checks=[{"name": c.name, "passed": c.passed, "message": c.message} for c in validation.checks],
        report={"passed": validation.passed},
    ))

    # Duplicate report
    db.add(DuplicateReport(
        job_id=job.id,
        file_id=file_entry.id,
        is_duplicate=dup_result.is_duplicate,
        match_level=dup_result.match_level,
        duplicate_of=str(dup_result.existing_file_id) if dup_result.existing_file_id else None,
        reason=dup_result.reason,
    ))

    # Storage location
    db.add(StorageLocation(
        job_id=job.id,
        file_id=file_entry.id,
        layer="raw",
        storage_path=storage_path,
        checksum=checksum,
        size_bytes=len(payload),
    ))

    # Provenance
    db.add(ProvenanceRecord(
        job_id=job.id,
        file_id=file_entry.id,
        action="imported",
        actor=job.user_id or "system",
        details={
            "source": job.source,
            "file_type": detection.detected_type,
            "checksum": checksum,
            "storage_path": storage_path,
            "validation_passed": validation.passed,
        },
    ))

    db.flush()
    return file_entry


# ── Endpoints ──────────────────────────────────────────────────────────


@router.post("/upload", status_code=201, response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    source: str | None = Form(None),
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
) -> UploadResponse:
    """Upload a single file for ingestion."""
    job = IngestionJob(source=source, job_type=IngestionJobType.UPLOAD, status=IngestionJobStatus.PROCESSING)
    db.add(job)
    db.flush()

    # Log
    db.add(IngestionLog(job_id=job.id, level="info", message="Upload started", details={"source": source}))

    payload = await file.read()
    filename = file.filename or "upload.bin"

    # Write to staging
    job_dir = Path(settings.ingestion_root_dir) / str(job.id)
    job_dir.mkdir(parents=True, exist_ok=True)
    dest = job_dir / filename
    dest.write_bytes(payload)

    detector = get_detector()
    file_entry = _process_single_file(db, job, filename, payload, str(dest), detector)

    job.status = IngestionJobStatus.COMPLETED
    job.progress = 100
    job.total_files = 1
    job.processed_files = 1
    job.total_bytes = len(payload)
    job.processed_bytes = len(payload)
    job.completed_at = datetime.now(timezone.utc)

    db.add(IngestionLog(job_id=job.id, level="info", message="Ingestion completed", details={"file_type": file_entry.file_type}))
    db.commit()

    return UploadResponse(
        job_id=str(job.id),
        status=job.status,
        file_type=file_entry.file_type,
        files_discovered=1,
        storage_path=str(dest),
    )


@router.post("/folder", status_code=201, response_model=UploadResponse)
async def upload_folder(
    file: UploadFile = File(...),
    source: str | None = Form(None),
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
) -> UploadResponse:
    """Upload a ZIP-packed folder for ingestion."""
    job = IngestionJob(source=source, job_type=IngestionJobType.FOLDER, status=IngestionJobStatus.PROCESSING)
    db.add(job)
    db.flush()

    upload_svc = get_upload_service()
    job_dir = Path(settings.ingestion_root_dir) / str(job.id)
    job_dir.mkdir(parents=True, exist_ok=True)

    payload = await file.read()
    archive_path = job_dir / (file.filename or "bundle.zip")
    archive_path.write_bytes(payload)

    # Extract
    try:
        entries = upload_svc.extract_archive(archive_path, job_dir)
    except Exception as exc:
        job.status = IngestionJobStatus.FAILED
        job.error_message = str(exc)
        db.commit()
        raise HTTPException(status_code=400, detail=f"Archive extraction failed: {exc}")

    detector = get_detector()
    processed = 0
    for entry in entries:
        data = Path(entry["disk_path"]).read_bytes()
        _process_single_file(db, job, entry["filename"], data, entry["disk_path"], detector)
        processed += 1

    job.status = IngestionJobStatus.COMPLETED
    job.progress = 100
    job.total_files = len(entries)
    job.processed_files = processed
    job.completed_at = datetime.now(timezone.utc)
    db.commit()

    return UploadResponse(
        job_id=str(job.id),
        status=job.status,
        files_discovered=len(entries),
    )


@router.post("/archive", status_code=201, response_model=UploadResponse)
async def upload_archive(
    file: UploadFile = File(...),
    source: str | None = Form(None),
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
) -> UploadResponse:
    """Upload a ZIP/archive for ingestion with automatic extraction."""
    job = IngestionJob(source=source, job_type=IngestionJobType.ARCHIVE, status=IngestionJobStatus.PROCESSING)
    db.add(job)
    db.flush()

    upload_svc = get_upload_service()
    job_dir = Path(settings.ingestion_root_dir) / str(job.id)
    job_dir.mkdir(parents=True, exist_ok=True)

    payload = await file.read()
    archive_path = job_dir / (file.filename or "archive.zip")
    archive_path.write_bytes(payload)

    try:
        entries = upload_svc.extract_archive(archive_path, job_dir)
    except Exception as exc:
        job.status = IngestionJobStatus.FAILED
        job.error_message = str(exc)
        db.commit()
        raise HTTPException(status_code=400, detail=f"Archive extraction failed: {exc}")

    detector = get_detector()
    processed = 0
    for entry in entries:
        data = Path(entry["disk_path"]).read_bytes()
        _process_single_file(db, job, entry["filename"], data, entry["disk_path"], detector)
        processed += 1

    job.status = IngestionJobStatus.COMPLETED
    job.progress = 100
    job.total_files = len(entries)
    job.processed_files = processed
    job.completed_at = datetime.now(timezone.utc)
    db.commit()

    return UploadResponse(
        job_id=str(job.id),
        status=job.status,
        files_discovered=len(entries),
    )


@router.get("/jobs", response_model=list[IngestionJobListItem])
async def list_jobs(
    status: str | None = Query(None),
    job_type: str | None = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
) -> list[IngestionJobListItem]:
    """List ingestion jobs with optional filters."""
    query = select(IngestionJob).order_by(IngestionJob.created_at.desc())
    if status:
        query = query.where(IngestionJob.status == status)
    if job_type:
        query = query.where(IngestionJob.job_type == job_type)
    query = query.limit(limit).offset(offset)

    jobs = db.scalars(query).all()
    return [
        IngestionJobListItem(
            job_id=str(j.id),
            status=j.status,
            job_type=j.job_type,
            progress=j.progress,
            total_files=j.total_files,
            created_at=j.created_at,
        )
        for j in jobs
    ]


@router.get("/jobs/{job_id}", response_model=IngestionJobResponse)
async def get_job(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
) -> IngestionJobResponse:
    """Get full job details."""
    job = db.get(IngestionJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return IngestionJobResponse(
        job_id=str(job.id),
        status=job.status,
        job_type=job.job_type,
        source=job.source,
        progress=job.progress,
        total_files=job.total_files,
        processed_files=job.processed_files,
        total_bytes=job.total_bytes,
        processed_bytes=job.processed_bytes,
        error_message=job.error_message,
        user_id=job.user_id,
        priority=job.priority,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
    )


@router.get("/jobs/{job_id}/status", response_model=IngestionStatusResponse)
async def get_job_status(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
) -> IngestionStatusResponse:
    """Lightweight status check."""
    job = db.get(IngestionJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return IngestionStatusResponse(job_id=str(job.id), status=job.status, progress=job.progress)


@router.post("/jobs/{job_id}/cancel", response_model=CancelResponse)
async def cancel_job(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
) -> CancelResponse:
    """Request cancellation of a running job."""
    job = db.get(IngestionJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status in (IngestionJobStatus.COMPLETED, IngestionJobStatus.CANCELLED, IngestionJobStatus.FAILED):
        return CancelResponse(job_id=str(job.id), status=job.status, message="Job already terminal")

    job.cancellation_requested = True
    job.status = IngestionJobStatus.CANCELLED
    job.completed_at = datetime.now(timezone.utc)
    db.commit()

    return CancelResponse(job_id=str(job.id), status="cancelled")


@router.get("/jobs/{job_id}/logs", response_model=list[IngestionLogResponse])
async def get_logs(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
) -> list[IngestionLogResponse]:
    """Get structured log entries for a job."""
    logs = db.scalars(
        select(IngestionLog)
        .where(IngestionLog.job_id == job_id)
        .order_by(IngestionLog.created_at)
    ).all()
    return [
        IngestionLogResponse(
            log_id=str(log.id),
            level=log.level,
            message=log.message,
            details=log.details,
            created_at=log.created_at,
        )
        for log in logs
    ]


@router.get("/jobs/{job_id}/metadata", response_model=IngestionMetadataResponse)
async def get_job_metadata(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
) -> IngestionMetadataResponse:
    """Get extracted metadata for all files in a job."""
    job = db.get(IngestionJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    files = db.scalars(select(IngestionFile).where(IngestionFile.job_id == job_id)).all()
    return IngestionMetadataResponse(
        job_id=str(job.id),
        files=[
            IngestionFileResponse(
                file_id=str(f.id),
                original_name=f.original_name,
                file_type=f.file_type,
                detected_type=f.detected_type,
                size_bytes=f.size_bytes,
                checksum=f.checksum,
                validation_status=f.validation_status,
                is_duplicate=f.is_duplicate,
                metadata=f.file_metadata,
                storage_path=f.storage_path,
            )
            for f in files
        ],
    )
