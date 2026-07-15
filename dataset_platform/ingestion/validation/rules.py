"""Validation rules per file type.

Each rule is a callable ``(metadata, payload_bytes, size) -> CheckResult``.
Rules are grouped by file type so the validator can apply the correct
set automatically.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class CheckResult:
    """Outcome of a single validation check."""

    name: str
    passed: bool
    message: str
    severity: str = "error"  # "error" | "warning" | "info"
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ValidationResult:
    """Aggregated result for all checks on one file."""

    passed: bool
    checks: list[CheckResult]
    summary: str


# ── Size rules ─────────────────────────────────────────────────────────

MAX_FILE_SIZE: int = 10 * 1024 * 1024 * 1024  # 10 GB
MIN_FILE_SIZE: int = 1  # at least 1 byte


# ── Required metadata keys per format ──────────────────────────────────

REQUIRED_METADATA: dict[str, list[str]] = {
    "dicom": ["modality", "study_instance_uid", "series_instance_uid", "sop_instance_uid"],
    "nifti": ["dimensions", "voxel_sizes", "data_type"],
    "edf": ["signal_count", "duration_seconds", "channel_labels"],
    "csv": ["column_names", "row_count"],
    "json": ["root_type", "valid"],
}

# ── Unsupported / problematic DICOM transfer syntaxes ──────────────────

UNSUPPORTED_DICOM_SYNTAXES: set[str] = {
    "1.2.840.10008.1.2.4.100",  # MPEG2
}
