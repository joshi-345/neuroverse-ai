"""File validation engine.

Runs a battery of checks on each ingested file:
- Non-empty / non-zero
- Size within limits
- Encoding validity
- Format-specific integrity (parseable)
- Required metadata presence
- Corruption detection
- Schema correctness (JSON)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from dataset_platform.ingestion.validation.rules import (
    MAX_FILE_SIZE,
    MIN_FILE_SIZE,
    REQUIRED_METADATA,
    CheckResult,
    ValidationResult,
)


class FileValidator:
    """Validates individual files before they proceed through the pipeline."""

    def __init__(self, max_size: int = MAX_FILE_SIZE) -> None:
        self.max_size = max_size

    def validate(
        self,
        file_path: Path | None,
        payload: bytes,
        file_type: str,
        metadata: dict[str, Any],
    ) -> ValidationResult:
        """Run all applicable checks and return a ``ValidationResult``."""
        checks: list[CheckResult] = []

        checks.append(self._check_non_empty(payload))
        checks.append(self._check_size(payload))
        checks.append(self._check_encoding(payload, file_type))
        checks.append(self._check_integrity(payload, file_type))
        checks.extend(self._check_required_metadata(metadata, file_type))

        if file_type == "json":
            checks.append(self._check_json_schema(payload))

        passed = all(c.passed for c in checks if c.severity == "error")
        failed_names = [c.name for c in checks if not c.passed and c.severity == "error"]
        summary = "All checks passed" if passed else f"Failed: {', '.join(failed_names)}"

        return ValidationResult(passed=passed, checks=checks, summary=summary)

    # ── Individual checks ──────────────────────────────────────────────

    def _check_non_empty(self, payload: bytes) -> CheckResult:
        if len(payload) < MIN_FILE_SIZE:
            return CheckResult(name="non_empty", passed=False, message="File is empty")
        return CheckResult(name="non_empty", passed=True, message="File is not empty")

    def _check_size(self, payload: bytes) -> CheckResult:
        if len(payload) > self.max_size:
            return CheckResult(
                name="size_limit",
                passed=False,
                message=f"File exceeds max size ({len(payload)} > {self.max_size})",
                details={"size_bytes": len(payload), "max_bytes": self.max_size},
            )
        return CheckResult(name="size_limit", passed=True, message="File within size limits")

    def _check_encoding(self, payload: bytes, file_type: str) -> CheckResult:
        if file_type in ("csv", "json"):
            try:
                payload.decode("utf-8")
                return CheckResult(name="encoding", passed=True, message="Valid UTF-8 encoding")
            except UnicodeDecodeError:
                # Try latin-1 fallback
                try:
                    payload.decode("latin-1")
                    return CheckResult(
                        name="encoding",
                        passed=True,
                        message="Valid Latin-1 encoding",
                        severity="warning",
                    )
                except Exception:
                    return CheckResult(name="encoding", passed=False, message="Invalid text encoding")
        return CheckResult(name="encoding", passed=True, message="Binary format — encoding check skipped", severity="info")

    def _check_integrity(self, payload: bytes, file_type: str) -> CheckResult:
        """Attempt to parse the file to detect corruption."""
        try:
            if file_type == "dicom":
                return self._check_dicom_integrity(payload)
            if file_type == "nifti":
                return self._check_nifti_integrity(payload)
            if file_type == "edf":
                return self._check_edf_integrity(payload)
            if file_type == "csv":
                return self._check_csv_integrity(payload)
            if file_type == "json":
                return self._check_json_integrity(payload)
        except Exception as exc:
            return CheckResult(name="integrity", passed=False, message=f"Integrity check failed: {exc}")
        return CheckResult(name="integrity", passed=True, message="Integrity check skipped for unknown format", severity="info")

    def _check_dicom_integrity(self, payload: bytes) -> CheckResult:
        # Check DICM magic at offset 128
        if len(payload) >= 132 and payload[128:132] == b"DICM":
            return CheckResult(name="integrity", passed=True, message="Valid DICOM header")
        # Some DICOM files lack the preamble — try pydicom
        try:
            import io
            import pydicom
            pydicom.dcmread(io.BytesIO(payload), force=True)
            return CheckResult(name="integrity", passed=True, message="Parseable DICOM (no preamble)", severity="warning")
        except Exception:
            return CheckResult(name="integrity", passed=False, message="Corrupted or invalid DICOM file")

    def _check_nifti_integrity(self, payload: bytes) -> CheckResult:
        import struct
        raw = payload
        if payload[:2] == b"\x1f\x8b":
            import gzip
            try:
                raw = gzip.decompress(payload)
            except Exception:
                return CheckResult(name="integrity", passed=False, message="Corrupted gzip-compressed NIfTI")
        if len(raw) >= 4:
            hdr_size = struct.unpack_from("<i", raw, 0)[0]
            if hdr_size in (348, 540):
                return CheckResult(name="integrity", passed=True, message=f"Valid NIfTI header (size={hdr_size})")
        return CheckResult(name="integrity", passed=False, message="Invalid NIfTI header")

    def _check_edf_integrity(self, payload: bytes) -> CheckResult:
        if len(payload) >= 8 and payload[:8] == b"0       ":
            return CheckResult(name="integrity", passed=True, message="Valid EDF header")
        return CheckResult(name="integrity", passed=False, message="Invalid EDF header")

    def _check_csv_integrity(self, payload: bytes) -> CheckResult:
        import csv as csv_mod
        import io
        try:
            text = payload.decode("utf-8", errors="replace")
            reader = csv_mod.reader(io.StringIO(text))
            rows = 0
            for _ in reader:
                rows += 1
                if rows > 10:
                    break
            if rows >= 2:
                return CheckResult(name="integrity", passed=True, message=f"Parseable CSV ({rows}+ rows)")
            return CheckResult(name="integrity", passed=False, message="CSV has fewer than 2 rows")
        except Exception as exc:
            return CheckResult(name="integrity", passed=False, message=f"CSV parse error: {exc}")

    def _check_json_integrity(self, payload: bytes) -> CheckResult:
        try:
            json.loads(payload.decode("utf-8", errors="replace"))
            return CheckResult(name="integrity", passed=True, message="Valid JSON")
        except json.JSONDecodeError as exc:
            return CheckResult(name="integrity", passed=False, message=f"Invalid JSON: {exc}")

    def _check_required_metadata(self, metadata: dict[str, Any], file_type: str) -> list[CheckResult]:
        required = REQUIRED_METADATA.get(file_type, [])
        results: list[CheckResult] = []
        for key in required:
            if key in metadata and metadata[key] is not None:
                results.append(CheckResult(name=f"required_{key}", passed=True, message=f"'{key}' present"))
            else:
                results.append(CheckResult(name=f"required_{key}", passed=False, message=f"Required metadata '{key}' missing"))
        return results

    def _check_json_schema(self, payload: bytes) -> CheckResult:
        """Basic schema correctness — ensures valid JSON structure."""
        try:
            parsed = json.loads(payload.decode("utf-8", errors="replace"))
            if isinstance(parsed, (dict, list)):
                return CheckResult(name="schema", passed=True, message="JSON has valid structure (dict or list)")
            return CheckResult(
                name="schema",
                passed=True,
                message=f"JSON root is a scalar ({type(parsed).__name__})",
                severity="warning",
            )
        except json.JSONDecodeError:
            return CheckResult(name="schema", passed=False, message="JSON schema check failed — not parseable")
