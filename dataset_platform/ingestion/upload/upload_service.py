"""Upload service — streaming file ingestion for single, folder, and archive uploads.

Design principles:
- Files > ``spool_threshold`` spill to disk (never hold 10 GB in RAM)
- SHA-256 checksum computed during streaming (single pass)
- Progress tracked on the ``IngestionJob`` model
- Cancellation-aware at each file boundary
"""

from __future__ import annotations

import hashlib
import io
import os
import tempfile
import zipfile
from pathlib import Path
from typing import Any, BinaryIO

from dataset_platform.configs.settings import settings
from dataset_platform.core.exceptions import FileTooLargeError, JobCancelledError


class UploadService:
    """Handles all upload modalities: single file, folder ZIP, and archive."""

    def __init__(self, staging_dir: Path | None = None) -> None:
        self.staging_dir = staging_dir or Path(settings.ingestion_root_dir) / "_staging"
        self.staging_dir.mkdir(parents=True, exist_ok=True)
        self.max_size = settings.upload_max_size_bytes
        self.chunk_size = settings.upload_chunk_size
        self.spool_threshold = settings.upload_spool_threshold

    # ── Single file ────────────────────────────────────────────────────

    def receive_single(
        self,
        stream: BinaryIO,
        filename: str,
        job_dir: Path,
    ) -> tuple[Path, str, int]:
        """Stream a single upload to *job_dir*, return ``(path, sha256, size)``."""
        dest = job_dir / filename
        dest.parent.mkdir(parents=True, exist_ok=True)

        hasher = hashlib.sha256()
        total = 0

        with open(dest, "wb") as out:
            while True:
                chunk = stream.read(self.chunk_size)
                if not chunk:
                    break
                total += len(chunk)
                if total > self.max_size:
                    try:
                        dest.unlink(missing_ok=True)
                    except OSError:
                        pass
                    raise FileTooLargeError(
                        f"File exceeds {self.max_size} bytes",
                        size_bytes=total,
                        max_bytes=self.max_size,
                    )
                hasher.update(chunk)
                out.write(chunk)

        return dest, hasher.hexdigest(), total

    # ── Archive extraction ─────────────────────────────────────────────

    def extract_archive(
        self,
        archive_path: Path,
        job_dir: Path,
        cancel_check: Any | None = None,
    ) -> list[dict[str, Any]]:
        """Extract a ZIP archive and return an inventory of extracted files.

        Parameters
        ----------
        archive_path:
            Path to the ZIP on disk.
        job_dir:
            Destination directory for extracted files.
        cancel_check:
            Callable returning ``True`` if the job has been cancelled.
        """
        entries: list[dict[str, Any]] = []

        with zipfile.ZipFile(str(archive_path), "r") as zf:
            for info in zf.infolist():
                if cancel_check and cancel_check():
                    raise JobCancelledError("Job cancelled during archive extraction")

                if info.is_dir():
                    continue

                # Sanitise path (prevent zip-slip)
                member_path = Path(info.filename)
                if ".." in member_path.parts:
                    continue

                dest = job_dir / info.filename
                dest.parent.mkdir(parents=True, exist_ok=True)

                with zf.open(info) as src, open(dest, "wb") as out:
                    hasher = hashlib.sha256()
                    size = 0
                    while True:
                        chunk = src.read(self.chunk_size)
                        if not chunk:
                            break
                        hasher.update(chunk)
                        out.write(chunk)
                        size += len(chunk)

                entries.append({
                    "relative_path": info.filename,
                    "filename": Path(info.filename).name,
                    "size_bytes": size,
                    "checksum": hasher.hexdigest(),
                    "disk_path": str(dest),
                })

        return entries

    # ── Folder upload (as ZIP) ─────────────────────────────────────────

    def receive_folder(
        self,
        stream: BinaryIO,
        filename: str,
        job_dir: Path,
    ) -> list[dict[str, Any]]:
        """Receive a ZIP-packed folder, extract, and return inventory."""
        archive_path, _, _ = self.receive_single(stream, filename, self.staging_dir)
        try:
            return self.extract_archive(archive_path, job_dir)
        finally:
            archive_path.unlink(missing_ok=True)

    # ── Progress helper ────────────────────────────────────────────────

    @staticmethod
    def compute_progress(processed: int, total: int) -> int:
        """Return progress 0-100."""
        if total <= 0:
            return 0
        return min(int(processed / total * 100), 100)
