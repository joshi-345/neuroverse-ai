from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class DatasetBase(BaseModel):
    name: str = Field(..., min_length=1)
    description: str | None = None
    research_purpose: str | None = None
    dataset_type: str = Field(..., min_length=1)
    modality: str = Field(..., min_length=1)
    disease: str | None = None
    institution: str | None = None
    source_url: str | None = None
    download_url: str | None = None
    license: str = Field(..., min_length=1)
    citation: str | None = None
    version: str = "1.0.0"
    language: str | None = None
    file_count: int = 0
    total_size_bytes: int = 0
    status: str = "draft"
    validation_status: str = "pending"
    tags: dict[str, Any] | None = None


class DatasetCreate(DatasetBase):
    pass


class DatasetUpdate(DatasetBase):
    pass


class DatasetOut(DatasetBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DatasetVersionCreate(BaseModel):
    version: str = Field(..., min_length=1)
    version_name: str | None = None
    description: str | None = None
    changelog: str | None = None
    release_notes: str | None = None
    parent_version: str | None = None
    created_by: str | None = None
    metadata_snapshot: dict[str, Any] | None = None
    validation_report: dict[str, Any] | None = None
    checksum: str | None = None
    digital_fingerprint: str | None = None
    storage_location: str | None = None
    file_manifest: dict[str, Any] | None = None
    file_count: int = 0
    dataset_size: int = 0


class DatasetVersionOut(BaseModel):
    id: UUID
    dataset_id: UUID
    version: str
    parent_version: str | None = None
    version_name: str | None = None
    description: str | None = None
    changelog: str | None = None
    release_notes: str | None = None
    created_by: str | None = None
    is_latest: bool
    created_at: datetime
    status: str
    storage_location: str | None = None
    file_manifest: dict[str, Any] | None = None
    file_count: int
    dataset_size: int
    metadata_snapshot: dict[str, Any] | None = None
    validation_report: dict[str, Any] | None = None
    checksum: str | None = None
    digital_fingerprint: str | None = None
    provenance_summary: dict[str, Any] | None = None
    lineage_summary: dict[str, Any] | None = None

    model_config = {"from_attributes": True}


class ManifestEntryOut(BaseModel):
    id: UUID
    version_id: UUID
    relative_path: str
    file_name: str
    file_extension: str | None = None
    mime_type: str | None = None
    size_bytes: int
    checksum: str | None = None
    uploaded_at: datetime
    compressed: bool
    validation_status: str
    operation: str | None = None

    model_config = {"from_attributes": True}


class MetadataOut(BaseModel):
    key: str
    value: Any


class ValidationReportOut(BaseModel):
    id: UUID
    dataset_id: UUID
    summary: str
    passed: bool
    report_json: dict[str, Any] | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
