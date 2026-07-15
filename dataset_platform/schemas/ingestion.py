"""Pydantic v2 request / response schemas for the ingestion API."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ── Response schemas ───────────────────────────────────────────────────


class UploadResponse(BaseModel):
    """Returned after a successful upload."""

    job_id: str
    status: str
    file_type: str | None = None
    files_discovered: int = 0
    storage_path: str | None = None


class IngestionJobResponse(BaseModel):
    """Full detail for a single ingestion job."""

    job_id: str
    status: str
    job_type: str
    source: str | None = None
    progress: int = 0
    total_files: int = 0
    processed_files: int = 0
    total_bytes: int = 0
    processed_bytes: int = 0
    error_message: str | None = None
    user_id: str | None = None
    priority: int = 0
    created_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class IngestionJobListItem(BaseModel):
    """Lightweight job listing entry."""

    job_id: str
    status: str
    job_type: str
    progress: int = 0
    total_files: int = 0
    created_at: datetime | None = None


class IngestionStatusResponse(BaseModel):
    """Lightweight status check."""

    job_id: str
    status: str
    progress: int


class IngestionFileResponse(BaseModel):
    """Metadata for a single ingested file."""

    file_id: str
    original_name: str
    file_type: str
    detected_type: str | None = None
    size_bytes: int = 0
    checksum: str | None = None
    validation_status: str = "pending"
    is_duplicate: bool = False
    metadata: dict[str, Any] | None = None
    storage_path: str | None = None


class IngestionLogResponse(BaseModel):
    """A single structured log entry."""

    log_id: str
    level: str
    message: str
    details: dict[str, Any] | None = None
    created_at: datetime | None = None


class IngestionMetadataResponse(BaseModel):
    """Extracted metadata for a job."""

    job_id: str
    files: list[IngestionFileResponse]


class ValidationCheckResponse(BaseModel):
    """A single validation check result."""

    name: str
    passed: bool
    message: str
    severity: str = "error"


class ValidationReportResponse(BaseModel):
    """Validation report for a file."""

    file_id: str | None = None
    status: str
    summary: str
    checks: list[ValidationCheckResponse] = []


class NotificationResponse(BaseModel):
    """A single notification."""

    notification_id: str
    event: str
    message: str
    payload: dict[str, Any] | None = None
    delivered: bool = False
    created_at: datetime | None = None


class CancelResponse(BaseModel):
    """Response after cancelling a job."""

    job_id: str
    status: str
    message: str = "Cancellation requested"
