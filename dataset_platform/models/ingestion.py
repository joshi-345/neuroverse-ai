"""Ingestion ORM models — NeuroVerse EMDIP.

Tables
------
- ``ingestion_jobs``          – top-level job envelope
- ``ingestion_files``         – individual files within a job
- ``extracted_metadata``      – JSONB metadata per file
- ``ingestion_validation_reports`` – validation results
- ``duplicate_reports``       – duplicate detection results
- ``storage_locations``       – where each file was placed
- ``provenance_records``      – lineage & source tracking
- ``ingestion_logs``          – structured audit log entries
- ``ingestion_notifications`` – event notifications for UI/hooks
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum as PyEnum
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from dataset_platform.database import Base, JSONType


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ── Enums ──────────────────────────────────────────────────────────────


class IngestionJobStatus(str, PyEnum):
    QUEUED = "queued"
    DISCOVERING = "discovering"
    DETECTING = "detecting"
    EXTRACTING = "extracting"
    VALIDATING = "validating"
    DEDUPLICATING = "deduplicating"
    STORING = "storing"
    REGISTERING = "registering"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PARTIALLY_COMPLETED = "partially_completed"


class IngestionJobType(str, PyEnum):
    UPLOAD = "upload"
    FOLDER = "folder"
    ARCHIVE = "archive"
    MULTIPART = "multipart"
    BULK = "bulk"


class NotificationEvent(str, PyEnum):
    UPLOAD_STARTED = "upload_started"
    VALIDATION_COMPLETE = "validation_complete"
    DATASET_REGISTERED = "dataset_registered"
    ERROR_OCCURRED = "error_occurred"
    PROCESSING_FINISHED = "processing_finished"
    JOB_CANCELLED = "job_cancelled"


# ── IngestionJob ───────────────────────────────────────────────────────


class IngestionJob(Base):
    __tablename__ = "ingestion_jobs"
    __table_args__ = (
        Index("ix_ingestion_jobs_status", "status"),
        Index("ix_ingestion_jobs_user", "user_id"),
        Index("ix_ingestion_jobs_created", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default=IngestionJobStatus.QUEUED)
    job_type: Mapped[str] = mapped_column(String(100), default=IngestionJobType.UPLOAD)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    progress: Mapped[int] = mapped_column(Integer, default=0)

    # ── New EMDIP fields ───────────────────────────────────────────────
    user_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dataset_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)

    total_files: Mapped[int] = mapped_column(Integer, default=0)
    processed_files: Mapped[int] = mapped_column(Integer, default=0)
    total_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    processed_bytes: Mapped[int] = mapped_column(BigInteger, default=0)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, default=3)
    cancellation_requested: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    # ── Relationships ──────────────────────────────────────────────────
    files: Mapped[list["IngestionFile"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    logs: Mapped[list["IngestionLog"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    notifications: Mapped[list["IngestionNotification"]] = relationship(back_populates="job", cascade="all, delete-orphan")


# ── IngestionFile ──────────────────────────────────────────────────────


class IngestionFile(Base):
    __tablename__ = "ingestion_files"
    __table_args__ = (
        Index("ix_ingestion_files_job", "job_id"),
        Index("ix_ingestion_files_checksum", "checksum"),
        Index("ix_ingestion_files_type", "file_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_jobs.id"), nullable=False)
    original_name: Mapped[str] = mapped_column(String(500), nullable=False)
    relative_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_type: Mapped[str] = mapped_column(String(100), nullable=False)
    detected_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    checksum: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    storage_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    validation_status: Mapped[str] = mapped_column(String(50), default="pending")
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    job: Mapped["IngestionJob"] = relationship(back_populates="files")


# ── ExtractedMetadata ──────────────────────────────────────────────────


class ExtractedMetadata(Base):
    __tablename__ = "extracted_metadata"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_jobs.id"), nullable=False)
    file_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_files.id"), nullable=True)
    extractor_name: Mapped[str] = mapped_column(String(100), default="unknown")
    extracted_metadata: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# ── IngestionValidationReport ──────────────────────────────────────────


class IngestionValidationReport(Base):
    __tablename__ = "ingestion_validation_reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_jobs.id"), nullable=False)
    file_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_files.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="passed")
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    checks: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONType, nullable=True)
    report: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# ── DuplicateReport ───────────────────────────────────────────────────


class DuplicateReport(Base):
    __tablename__ = "duplicate_reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_jobs.id"), nullable=False)
    file_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_files.id"), nullable=True)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    match_level: Mapped[str] = mapped_column(String(50), default="none")
    duplicate_of: Mapped[str | None] = mapped_column(String(255), nullable=True)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# ── StorageLocation ────────────────────────────────────────────────────


class StorageLocation(Base):
    __tablename__ = "storage_locations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_jobs.id"), nullable=False)
    file_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_files.id"), nullable=True)
    bucket: Mapped[str] = mapped_column(String(255), default="neuroverse-datasets")
    layer: Mapped[str] = mapped_column(String(100), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    checksum: Mapped[str | None] = mapped_column(String(255), nullable=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# ── ProvenanceRecord ──────────────────────────────────────────────────


class ProvenanceRecord(Base):
    __tablename__ = "provenance_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_jobs.id"), nullable=False)
    file_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_files.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(100), default="imported")
    actor: Mapped[str] = mapped_column(String(255), default="system")
    details: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# ── IngestionLog ───────────────────────────────────────────────────────


class IngestionLog(Base):
    __tablename__ = "ingestion_logs"
    __table_args__ = (
        Index("ix_ingestion_logs_job", "job_id"),
        Index("ix_ingestion_logs_level", "level"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_jobs.id"), nullable=False)
    level: Mapped[str] = mapped_column(String(50), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    job: Mapped["IngestionJob"] = relationship(back_populates="logs")


# ── IngestionNotification ─────────────────────────────────────────────


class IngestionNotification(Base):
    __tablename__ = "ingestion_notifications"
    __table_args__ = (
        Index("ix_ingestion_notifications_job", "job_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("ingestion_jobs.id"), nullable=False)
    event: Mapped[str] = mapped_column(String(100), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    delivered: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    job: Mapped["IngestionJob"] = relationship(back_populates="notifications")
