from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class StorageObjectCreate(BaseModel):
    dataset_id: UUID
    version_id: UUID
    modality: str = Field(..., min_length=1)
    layer: str = Field(..., min_length=1)
    file_type: str = Field(..., min_length=1)
    disease_category: str | None = None
    license: str | None = None
    source: str | None = None
    citation: str | None = None
    tags: dict[str, Any] | None = None


class StorageObjectOut(BaseModel):
    id: UUID
    dataset_id: UUID
    version_id: UUID
    modality: str
    layer: str
    file_type: str
    disease_category: str | None = None
    license: str | None = None
    source: str | None = None
    citation: str | None = None
    checksum: str | None = None
    size_bytes: int
    mime_type: str | None = None
    storage_path: str
    validation_status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StorageSearchResult(BaseModel):
    items: list[StorageObjectOut]
    total: int
