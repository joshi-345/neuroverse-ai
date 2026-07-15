"""File-type detection engine using magic bytes, header analysis, and
extension fallback.

The detector never relies solely on file extensions — it reads the first
N bytes of the file and compares against known magic byte signatures.
"""

from __future__ import annotations

import gzip
import io
import json
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from dataset_platform.ingestion.detection.signatures import (
    DICOM_MAGIC,
    DICOM_PREAMBLE_OFFSET,
    EDF_MAGIC,
    GZIP_MAGIC,
    NIFTI1_HEADER_SIZE,
    NIFTI1_MAGIC_N1,
    NIFTI1_MAGIC_NI1,
    NIFTI2_MAGIC,
    ZIP_MAGIC,
)

DetectionMethod = Literal["magic", "extension", "heuristic", "content"]


@dataclass(frozen=True)
class FileTypeResult:
    """Result of file-type detection."""

    detected_type: str  # e.g. "dicom", "nifti", "edf", "csv", "json", "archive", "unknown"
    confidence: float  # 0.0 – 1.0
    method: DetectionMethod
    details: dict[str, object] = field(default_factory=dict)


class FileTypeDetector:
    """Detects file types via magic bytes first, then extension fallback."""

    # ── Extension map (fallback) ───────────────────────────────────────
    _EXT_MAP: dict[str, str] = {
        ".dcm": "dicom",
        ".dicom": "dicom",
        ".nii": "nifti",
        ".nii.gz": "nifti",
        ".edf": "edf",
        ".csv": "csv",
        ".tsv": "csv",
        ".json": "json",
        ".jsonl": "json",
        ".zip": "archive",
        ".tar": "archive",
        ".tar.gz": "archive",
        ".tgz": "archive",
        ".gz": "archive",
    }

    def detect(self, filename: str, header: bytes) -> FileTypeResult:
        """Detect the file type from *header* bytes and *filename*.

        Parameters
        ----------
        filename:
            Original filename (used for extension fallback).
        header:
            First ≥ 348 bytes of the file.  Larger buffers improve
            confidence for CSV/JSON heuristics.
        """
        # 1) Magic-byte checks (high confidence) ───────────────────────
        result = self._check_dicom(header)
        if result:
            return result

        result = self._check_nifti(filename, header)
        if result:
            return result

        result = self._check_edf(header)
        if result:
            return result

        result = self._check_zip(header)
        if result:
            return result

        # 2) Content-based heuristics ───────────────────────────────────
        result = self._check_json(header)
        if result:
            return result

        result = self._check_csv(header)
        if result:
            return result

        # 3) Extension fallback ─────────────────────────────────────────
        result = self._check_extension(filename)
        if result:
            return result

        return FileTypeResult(detected_type="unknown", confidence=0.0, method="heuristic")

    # ── Magic-byte detectors ───────────────────────────────────────────

    def _check_dicom(self, header: bytes) -> FileTypeResult | None:
        if len(header) >= DICOM_PREAMBLE_OFFSET + 4:
            if header[DICOM_PREAMBLE_OFFSET : DICOM_PREAMBLE_OFFSET + 4] == DICOM_MAGIC:
                return FileTypeResult(detected_type="dicom", confidence=0.99, method="magic")
        return None

    def _check_nifti(self, filename: str, header: bytes) -> FileTypeResult | None:
        # Handle gzip-compressed NIfTI
        raw_header = header
        is_gzip = header[:2] == GZIP_MAGIC
        if is_gzip:
            try:
                raw_header = gzip.decompress(header)
            except Exception:
                # Partial gzip — try extension fallback
                if filename.lower().endswith((".nii.gz",)):
                    return FileTypeResult(
                        detected_type="nifti",
                        confidence=0.7,
                        method="extension",
                        details={"compressed": True},
                    )
                return None

        if len(raw_header) >= NIFTI1_HEADER_SIZE:
            # Check header-size field (bytes 0-3 as int32 LE)
            hdr_size = struct.unpack_from("<i", raw_header, 0)[0]
            if hdr_size == NIFTI1_HEADER_SIZE:
                magic_field = raw_header[344:348]
                if magic_field in (NIFTI1_MAGIC_N1, NIFTI1_MAGIC_NI1):
                    return FileTypeResult(
                        detected_type="nifti",
                        confidence=0.98,
                        method="magic",
                        details={"version": 1, "compressed": is_gzip},
                    )
            # NIfTI-2: header size at bytes 0-3 = 540
            if hdr_size == 540 and len(raw_header) >= 8:
                magic2 = raw_header[4:8]
                if magic2 == NIFTI2_MAGIC:
                    return FileTypeResult(
                        detected_type="nifti",
                        confidence=0.98,
                        method="magic",
                        details={"version": 2, "compressed": is_gzip},
                    )
        return None

    def _check_edf(self, header: bytes) -> FileTypeResult | None:
        if len(header) >= 8 and header[:8] == EDF_MAGIC:
            return FileTypeResult(detected_type="edf", confidence=0.97, method="magic")
        return None

    def _check_zip(self, header: bytes) -> FileTypeResult | None:
        if len(header) >= 4 and header[:4] == ZIP_MAGIC:
            return FileTypeResult(detected_type="archive", confidence=0.99, method="magic")
        return None

    # ── Content heuristics ─────────────────────────────────────────────

    def _check_json(self, header: bytes) -> FileTypeResult | None:
        try:
            text = header.decode("utf-8", errors="strict").lstrip("\ufeff").strip()
        except (UnicodeDecodeError, ValueError):
            return None
        if text and text[0] in "{[":
            try:
                json.loads(text)
                return FileTypeResult(detected_type="json", confidence=0.90, method="content")
            except json.JSONDecodeError:
                # Partial JSON — still looks like JSON
                if len(text) > 20:
                    return FileTypeResult(detected_type="json", confidence=0.60, method="heuristic")
        return None

    def _check_csv(self, header: bytes) -> FileTypeResult | None:
        try:
            text = header.decode("utf-8", errors="strict")
        except (UnicodeDecodeError, ValueError):
            return None
        lines = text.split("\n")
        if len(lines) < 2:
            return None
        # Detect consistent delimiter usage
        for delimiter in (",", "\t", ";", "|"):
            counts = [line.count(delimiter) for line in lines[:10] if line.strip()]
            if counts and min(counts) > 0 and max(counts) - min(counts) <= 1:
                return FileTypeResult(
                    detected_type="csv",
                    confidence=0.80,
                    method="heuristic",
                    details={"delimiter": delimiter},
                )
        return None

    # ── Extension fallback ─────────────────────────────────────────────

    def _check_extension(self, filename: str) -> FileTypeResult | None:
        name = filename.lower()
        # Check compound extensions first
        for ext in sorted(self._EXT_MAP, key=len, reverse=True):
            if name.endswith(ext):
                return FileTypeResult(
                    detected_type=self._EXT_MAP[ext],
                    confidence=0.50,
                    method="extension",
                )
        return None
