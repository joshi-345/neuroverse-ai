"""Duplicate detection engine.

Three-level detection:
1. **SHA-256 checksum** — exact byte-for-byte duplicates
2. **Size + metadata** — same size with matching key metadata fields
3. **Content-aware** — format-specific: e.g. DICOM StudyUID+SeriesUID+SOP
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from dataset_platform.models.ingestion import IngestionFile


@dataclass(frozen=True)
class DuplicateResult:
    """Outcome of a duplicate check on one file."""

    is_duplicate: bool
    match_level: str  # "none", "checksum", "size_metadata", "content"
    existing_file_id: UUID | None = None
    reason: str = "no duplicate found"
    details: dict[str, Any] = field(default_factory=dict)


class DuplicateDetector:
    """Detects duplicate files at multiple levels of confidence."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def check(
        self,
        checksum: str,
        size_bytes: int,
        file_type: str,
        metadata: dict[str, Any],
        exclude_job_id: UUID | None = None,
    ) -> DuplicateResult:
        """Run all three detection levels and return the first match."""

        # ── Level 1: SHA-256 checksum ──────────────────────────────────
        result = self._check_checksum(checksum, exclude_job_id)
        if result:
            return result

        # ── Level 2: Size + metadata keys ──────────────────────────────
        result = self._check_size_metadata(size_bytes, file_type, metadata, exclude_job_id)
        if result:
            return result

        # ── Level 3: Content-aware ─────────────────────────────────────
        result = self._check_content(file_type, metadata, exclude_job_id)
        if result:
            return result

        return DuplicateResult(is_duplicate=False, match_level="none")

    # ── Level implementations ──────────────────────────────────────────

    def _check_checksum(self, checksum: str, exclude_job_id: UUID | None) -> DuplicateResult | None:
        query = select(IngestionFile).where(IngestionFile.checksum == checksum)
        if exclude_job_id is not None:
            query = query.where(IngestionFile.job_id != exclude_job_id)
        existing = self.session.scalars(query).first()
        if existing:
            return DuplicateResult(
                is_duplicate=True,
                match_level="checksum",
                existing_file_id=existing.id,
                reason=f"Exact checksum match: {checksum[:12]}…",
            )
        return None

    def _check_size_metadata(
        self,
        size_bytes: int,
        file_type: str,
        metadata: dict[str, Any],
        exclude_job_id: UUID | None,
    ) -> DuplicateResult | None:
        query = (
            select(IngestionFile)
            .where(IngestionFile.size_bytes == size_bytes)
            .where(IngestionFile.file_type == file_type)
        )
        if exclude_job_id is not None:
            query = query.where(IngestionFile.job_id != exclude_job_id)
        candidates = self.session.scalars(query).all()

        for candidate in candidates:
            if self._metadata_match(candidate.file_metadata or {}, metadata, file_type):
                return DuplicateResult(
                    is_duplicate=True,
                    match_level="size_metadata",
                    existing_file_id=candidate.id,
                    reason=f"Same size ({size_bytes} bytes) and matching metadata keys",
                )
        return None

    def _check_content(
        self,
        file_type: str,
        metadata: dict[str, Any],
        exclude_job_id: UUID | None,
    ) -> DuplicateResult | None:
        """Content-aware duplicate detection for DICOM."""
        if file_type != "dicom":
            return None

        study_uid = metadata.get("study_instance_uid")
        series_uid = metadata.get("series_instance_uid")
        sop_uid = metadata.get("sop_instance_uid")

        if not (study_uid and series_uid and sop_uid):
            return None

        # Search all DICOM files for matching UIDs in their JSONB metadata
        query = select(IngestionFile).where(IngestionFile.file_type == "dicom")
        if exclude_job_id is not None:
            query = query.where(IngestionFile.job_id != exclude_job_id)
        candidates = self.session.scalars(query).all()

        for candidate in candidates:
            cmeta = candidate.file_metadata or {}
            if (
                cmeta.get("study_instance_uid") == study_uid
                and cmeta.get("series_instance_uid") == series_uid
                and cmeta.get("sop_instance_uid") == sop_uid
            ):
                return DuplicateResult(
                    is_duplicate=True,
                    match_level="content",
                    existing_file_id=candidate.id,
                    reason="Matching DICOM Study/Series/SOP Instance UIDs",
                    details={"study_uid": study_uid, "series_uid": series_uid, "sop_uid": sop_uid},
                )
        return None

    @staticmethod
    def _metadata_match(existing: dict[str, Any], new: dict[str, Any], file_type: str) -> bool:
        """Compare key metadata fields for a given file type."""
        match_keys: dict[str, list[str]] = {
            "dicom": ["modality", "study_instance_uid", "series_instance_uid"],
            "nifti": ["dimensions", "voxel_sizes", "data_type"],
            "edf": ["signal_count", "duration_seconds", "sampling_rates_hz"],
            "csv": ["column_names", "row_count"],
            "json": ["keys", "root_type"],
        }
        keys = match_keys.get(file_type, [])
        if not keys:
            return False
        return all(existing.get(k) == new.get(k) for k in keys if k in new)
