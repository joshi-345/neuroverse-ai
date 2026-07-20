"""Pydantic contracts for Alzheimer's MRI dataset manifests.

These contracts describe the MSD hippocampus segmentation manifest and the OASIS
AD/CN classification manifest in a way that is consistent with the platform's
existing schema-driven API style.
"""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field, validator


class HippocampusManifestEntry(BaseModel):
    subject_id: str = Field(..., min_length=1)
    image_path: str = Field(..., min_length=1)
    label_path: str = Field(..., min_length=1)
    split: Literal["train", "val", "test"] = Field(...)
    site: str | None = None
    metadata: dict[str, Any] | None = None

    @validator("image_path", "label_path")
    def _non_empty_path(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("paths must not be empty")
        return value


class OasisClassificationEntry(BaseModel):
    subject_id: str = Field(..., min_length=1)
    image_path: str = Field(..., min_length=1)
    label: Literal["AD", "CN"] = Field(...)
    cdr: float = Field(..., ge=0.0, le=3.0)
    age: int = Field(..., ge=40, le=120)
    gender: Literal["M", "F", "Other"] | str = Field(...)
    diagnosis: Literal["AD", "CN"] = Field(...)
    metadata: dict[str, Any] | None = None

    @validator("image_path")
    def _validate_image_path(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("image_path must not be empty")
        return value

    @validator("diagnosis")
    def _match_label_and_diagnosis(cls, value: str, values: dict[str, Any]) -> str:
        if "label" in values and values["label"] != value:
            raise ValueError("diagnosis must match label")
        return value


class HippocampusManifest(BaseModel):
    dataset_name: str = Field("MSD Task04 Hippocampus", min_length=1)
    version: str = Field("1.0.0", min_length=1)
    entries: list[HippocampusManifestEntry] = Field(..., min_length=1)


class OasisClassificationManifest(BaseModel):
    dataset_name: str = Field("OASIS AD vs CN", min_length=1)
    version: str = Field("1.0.0", min_length=1)
    entries: list[OasisClassificationEntry] = Field(..., min_length=1)
