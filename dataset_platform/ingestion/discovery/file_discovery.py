"""File discovery engine.

Recursively scans an uploaded/extracted directory and classifies every
file into a category: ``imaging``, ``eeg``, ``clinical_table``,
``metadata_file``, ``documentation``, or ``unknown``.

Produces an ``InventoryReport`` before any processing begins.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dataset_platform.ingestion.detection.file_type_detector import (
    FileTypeDetector,
    FileTypeResult,
)


@dataclass
class FileInfo:
    """Metadata for a single discovered file."""

    relative_path: str
    filename: str
    size_bytes: int
    category: str
    detected_type: str
    confidence: float
    detection_method: str


@dataclass
class InventoryReport:
    """Result of scanning an uploaded directory."""

    total_files: int = 0
    total_bytes: int = 0
    categories: dict[str, list[FileInfo]] = field(default_factory=dict)
    skipped: list[str] = field(default_factory=list)

    def add(self, info: FileInfo) -> None:
        self.total_files += 1
        self.total_bytes += info.size_bytes
        self.categories.setdefault(info.category, []).append(info)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_files": self.total_files,
            "total_bytes": self.total_bytes,
            "categories": {
                cat: [
                    {
                        "relative_path": f.relative_path,
                        "filename": f.filename,
                        "size_bytes": f.size_bytes,
                        "detected_type": f.detected_type,
                    }
                    for f in files
                ]
                for cat, files in self.categories.items()
            },
            "skipped": self.skipped,
        }


# ── Category mapping ───────────────────────────────────────────────────

_TYPE_TO_CATEGORY: dict[str, str] = {
    "dicom": "imaging",
    "nifti": "imaging",
    "edf": "eeg",
    "csv": "clinical_table",
    "json": "metadata_file",
    "archive": "archive",
}

_DOC_EXTENSIONS: set[str] = {
    ".txt", ".md", ".rst", ".pdf", ".doc", ".docx", ".rtf", ".log",
}


class FileDiscoveryEngine:
    """Recursively scans a directory and builds an inventory."""

    def __init__(self, detector: FileTypeDetector | None = None) -> None:
        self.detector = detector or FileTypeDetector()

    def scan(self, root_dir: Path) -> InventoryReport:
        """Walk *root_dir* and classify every file."""
        report = InventoryReport()

        for path in sorted(root_dir.rglob("*")):
            # Skip directories, symlinks, hidden files
            if path.is_dir():
                continue
            if path.is_symlink():
                report.skipped.append(str(path.relative_to(root_dir)))
                continue
            if path.name.startswith("."):
                report.skipped.append(str(path.relative_to(root_dir)))
                continue

            relative = str(path.relative_to(root_dir))
            size = path.stat().st_size

            # Read header for detection
            header = b""
            try:
                with open(path, "rb") as f:
                    header = f.read(4096)
            except OSError:
                report.skipped.append(relative)
                continue

            result: FileTypeResult = self.detector.detect(path.name, header)

            # Determine category
            category = _TYPE_TO_CATEGORY.get(result.detected_type, "unknown")
            if category == "unknown" and path.suffix.lower() in _DOC_EXTENSIONS:
                category = "documentation"

            info = FileInfo(
                relative_path=relative,
                filename=path.name,
                size_bytes=size,
                category=category,
                detected_type=result.detected_type,
                confidence=result.confidence,
                detection_method=result.method,
            )
            report.add(info)

        return report
