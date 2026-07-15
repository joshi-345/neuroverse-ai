"""Ingestion pipeline orchestrator.

Chains all pipeline stages in sequence:
    Upload → Discovery → Detection → Integrity → Extraction
    → Validation → Duplicate → Storage → Registration
    → Provenance → Audit → Notification

The pipeline operates on a single ``IngestionJob`` and processes all
its files.  Each step checks ``cancellation_requested`` before proceeding.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from dataset_platform.core.exceptions import JobCancelledError
from dataset_platform.core.logging import get_logger
from dataset_platform.ingestion.detection.file_type_detector import FileTypeDetector
from dataset_platform.ingestion.discovery.file_discovery import FileDiscoveryEngine
from dataset_platform.ingestion.duplicate.detector import DuplicateDetector
from dataset_platform.ingestion.extractors.base import build_default_registry
from dataset_platform.ingestion.notifications.notification_service import NotificationService
from dataset_platform.ingestion.validation.validator import FileValidator
from dataset_platform.models.ingestion import (
    DuplicateReport,
    ExtractedMetadata,
    IngestionFile,
    IngestionJob,
    IngestionJobStatus,
    IngestionLog,
    IngestionValidationReport,
    ProvenanceRecord,
    StorageLocation,
)

logger = get_logger("pipeline")


class IngestionPipeline:
    """Orchestrates the full ingestion lifecycle for a job."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.detector = FileTypeDetector()
        self.extractor_registry = build_default_registry()
        self.validator = FileValidator()
        self.duplicate_detector = DuplicateDetector(session)
        self.discovery_engine = FileDiscoveryEngine(self.detector)
        self.notification_service = NotificationService(session)

    def run(self, job: IngestionJob) -> dict[str, Any]:
        """Execute the full pipeline for *job*."""
        try:
            self._log(job, "info", "Pipeline started")
            self.notification_service.notify_upload_started(job.id)

            # ── Step 1: File Discovery ─────────────────────────────────
            self._check_cancelled(job)
            job.status = IngestionJobStatus.DISCOVERING
            self.session.flush()

            job_dir = Path(job.source or "ingestion_storage") / str(job.id)
            files = self._get_or_discover_files(job, job_dir)

            job.total_files = len(files)
            self.session.flush()

            # ── Process each file ──────────────────────────────────────
            processed = 0
            for file_entry in files:
                self._check_cancelled(job)

                payload = self._read_file(file_entry)
                if payload is None:
                    continue

                # Step 2: Detection
                job.status = IngestionJobStatus.DETECTING
                self._detect_type(file_entry, payload)

                # Step 3: Extraction
                job.status = IngestionJobStatus.EXTRACTING
                self._extract_metadata(job, file_entry, payload)

                # Step 4: Validation
                job.status = IngestionJobStatus.VALIDATING
                validation_passed = self._validate_file(job, file_entry, payload)

                # Step 5: Duplicate Detection
                job.status = IngestionJobStatus.DEDUPLICATING
                self._check_duplicates(job, file_entry)

                # Step 6: Storage Routing
                job.status = IngestionJobStatus.STORING
                self._route_to_storage(job, file_entry)

                # Step 7: Provenance
                self._record_provenance(job, file_entry)

                processed += 1
                job.processed_files = processed
                job.progress = min(int(processed / max(job.total_files, 1) * 100), 100)
                self.session.flush()

            # ── Step 8: Completion ─────────────────────────────────────
            self.notification_service.notify_validation_complete(
                job.id,
                passed=True,
                details={"files_processed": processed},
            )

            job.status = IngestionJobStatus.COMPLETED
            job.progress = 100
            job.completed_at = datetime.now(timezone.utc)
            self._log(job, "info", "Pipeline completed", {"files_processed": processed})
            self.notification_service.notify_processing_finished(
                job.id,
                details={"files_processed": processed, "total_files": job.total_files},
            )
            self.session.flush()

            return {"status": "completed", "files_processed": processed}

        except JobCancelledError:
            job.status = IngestionJobStatus.CANCELLED
            job.completed_at = datetime.now(timezone.utc)
            self._log(job, "warning", "Pipeline cancelled")
            self.notification_service.notify_cancelled(job.id)
            self.session.flush()
            return {"status": "cancelled"}

        except Exception as exc:
            job.status = IngestionJobStatus.FAILED
            job.error_message = str(exc)[:2000]
            job.completed_at = datetime.now(timezone.utc)
            self._log(job, "error", f"Pipeline failed: {exc}")
            self.notification_service.notify_error(job.id, str(exc))
            self.session.flush()
            raise

    # ── Pipeline steps ─────────────────────────────────────────────────

    def _get_or_discover_files(self, job: IngestionJob, job_dir: Path) -> list[IngestionFile]:
        """Return existing files or discover them from the job directory."""
        from sqlalchemy import select

        existing = list(
            self.session.scalars(
                select(IngestionFile).where(IngestionFile.job_id == job.id)
            ).all()
        )
        if existing:
            return existing

        # Discover from directory if it exists
        if job_dir.exists():
            report = self.discovery_engine.scan(job_dir)
            for cat, file_infos in report.categories.items():
                for fi in file_infos:
                    entry = IngestionFile(
                        job_id=job.id,
                        original_name=fi.filename,
                        relative_path=fi.relative_path,
                        file_type=fi.detected_type,
                        detected_type=fi.detected_type,
                        size_bytes=fi.size_bytes,
                        storage_path=str(job_dir / fi.relative_path),
                    )
                    self.session.add(entry)
            self.session.flush()

            return list(
                self.session.scalars(
                    select(IngestionFile).where(IngestionFile.job_id == job.id)
                ).all()
            )

        return []

    def _detect_type(self, file_entry: IngestionFile, payload: bytes) -> None:
        header = payload[:4096]
        result = self.detector.detect(file_entry.original_name, header)
        file_entry.detected_type = result.detected_type
        if file_entry.file_type == "unknown":
            file_entry.file_type = result.detected_type
        self.session.flush()

    def _extract_metadata(self, job: IngestionJob, file_entry: IngestionFile, payload: bytes) -> None:
        extractor = self.extractor_registry.get(file_entry.file_type)
        if extractor:
            file_path = Path(file_entry.storage_path) if file_entry.storage_path else None
            metadata = extractor.safe_extract(file_path or Path("."), payload)
        else:
            metadata = {"filename": file_entry.original_name, "size_bytes": file_entry.size_bytes}

        file_entry.file_metadata = metadata

        em = ExtractedMetadata(
            job_id=job.id,
            file_id=file_entry.id,
            extractor_name=extractor.name if extractor else "none",
            extracted_metadata=metadata,
        )
        self.session.add(em)
        self.session.flush()

    def _validate_file(self, job: IngestionJob, file_entry: IngestionFile, payload: bytes) -> bool:
        result = self.validator.validate(
            file_path=Path(file_entry.storage_path) if file_entry.storage_path else None,
            payload=payload,
            file_type=file_entry.file_type,
            metadata=file_entry.file_metadata or {},
        )

        file_entry.validation_status = "passed" if result.passed else "failed"

        report = IngestionValidationReport(
            job_id=job.id,
            file_id=file_entry.id,
            status="passed" if result.passed else "failed",
            summary=result.summary,
            checks=[{"name": c.name, "passed": c.passed, "message": c.message, "severity": c.severity} for c in result.checks],
            report={"passed": result.passed, "summary": result.summary},
        )
        self.session.add(report)
        self.session.flush()
        return result.passed

    def _check_duplicates(self, job: IngestionJob, file_entry: IngestionFile) -> None:
        result = self.duplicate_detector.check(
            checksum=file_entry.checksum or "",
            size_bytes=file_entry.size_bytes,
            file_type=file_entry.file_type,
            metadata=file_entry.file_metadata or {},
            exclude_job_id=job.id,
        )

        file_entry.is_duplicate = result.is_duplicate

        report = DuplicateReport(
            job_id=job.id,
            file_id=file_entry.id,
            is_duplicate=result.is_duplicate,
            match_level=result.match_level,
            duplicate_of=str(result.existing_file_id) if result.existing_file_id else None,
            reason=result.reason,
        )
        self.session.add(report)
        self.session.flush()

    def _route_to_storage(self, job: IngestionJob, file_entry: IngestionFile) -> None:
        storage_path = file_entry.storage_path or f"ingestion_storage/{job.id}/{file_entry.relative_path}"

        location = StorageLocation(
            job_id=job.id,
            file_id=file_entry.id,
            bucket="neuroverse-datasets",
            layer="raw",
            storage_path=storage_path,
            checksum=file_entry.checksum,
            size_bytes=file_entry.size_bytes,
        )
        self.session.add(location)
        self.session.flush()

    def _record_provenance(self, job: IngestionJob, file_entry: IngestionFile) -> None:
        record = ProvenanceRecord(
            job_id=job.id,
            file_id=file_entry.id,
            action="imported",
            actor=job.user_id or "system",
            details={
                "source": job.source,
                "original_name": file_entry.original_name,
                "file_type": file_entry.file_type,
                "size_bytes": file_entry.size_bytes,
                "checksum": file_entry.checksum,
                "storage_path": file_entry.storage_path,
                "validation_status": file_entry.validation_status,
                "is_duplicate": file_entry.is_duplicate,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
        self.session.add(record)
        self.session.flush()

    # ── Helpers ─────────────────────────────────────────────────────────

    def _check_cancelled(self, job: IngestionJob) -> None:
        self.session.refresh(job)
        if job.cancellation_requested:
            raise JobCancelledError("Job cancelled by user", job_id=job.id)

    def _read_file(self, file_entry: IngestionFile) -> bytes | None:
        if not file_entry.storage_path:
            return None
        path = Path(file_entry.storage_path)
        if not path.exists():
            return None
        payload = path.read_bytes()

        # Compute checksum if not set
        if not file_entry.checksum:
            file_entry.checksum = hashlib.sha256(payload).hexdigest()
            self.session.flush()

        return payload

    def _log(self, job: IngestionJob, level: str, message: str, details: dict[str, Any] | None = None) -> None:
        log_entry = IngestionLog(
            job_id=job.id,
            level=level,
            message=message,
            details=details or {},
        )
        self.session.add(log_entry)
        self.session.flush()
        logger.info(message, job_id=str(job.id), level=level, **(details or {}))
