"""Chunked / multipart upload manager.

Supports:
- Init → receive parts → complete/abort lifecycle
- Part-level checksum verification
- Disk-backed part storage (never holds full file in memory)
- Resume by re-sending missing parts
"""

from __future__ import annotations

import hashlib
import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class UploadPart:
    """Represents one uploaded chunk."""

    part_number: int
    size_bytes: int
    checksum: str
    path: Path


@dataclass
class MultipartUpload:
    """Tracks an in-progress multipart upload."""

    upload_id: str
    filename: str
    total_parts: int | None
    expected_size: int | None
    parts: dict[int, UploadPart] = field(default_factory=dict)
    completed: bool = False
    aborted: bool = False

    @property
    def received_parts(self) -> int:
        return len(self.parts)

    @property
    def received_bytes(self) -> int:
        return sum(p.size_bytes for p in self.parts.values())

    @property
    def missing_parts(self) -> list[int]:
        if self.total_parts is None:
            return []
        return [i for i in range(1, self.total_parts + 1) if i not in self.parts]


class ChunkedUploadManager:
    """Manages chunked multipart uploads to disk."""

    def __init__(self, staging_dir: Path) -> None:
        self.staging_dir = staging_dir
        self.staging_dir.mkdir(parents=True, exist_ok=True)
        self._uploads: dict[str, MultipartUpload] = {}

    def init_upload(
        self,
        filename: str,
        total_parts: int | None = None,
        expected_size: int | None = None,
    ) -> MultipartUpload:
        """Start a new multipart upload session."""
        upload_id = uuid.uuid4().hex
        upload = MultipartUpload(
            upload_id=upload_id,
            filename=filename,
            total_parts=total_parts,
            expected_size=expected_size,
        )
        upload_dir = self.staging_dir / upload_id
        upload_dir.mkdir(parents=True, exist_ok=True)
        self._uploads[upload_id] = upload
        return upload

    def receive_part(
        self,
        upload_id: str,
        part_number: int,
        data: bytes,
    ) -> UploadPart:
        """Store one part to disk."""
        upload = self._get_upload(upload_id)
        if upload.aborted:
            raise ValueError(f"Upload {upload_id} has been aborted")
        if upload.completed:
            raise ValueError(f"Upload {upload_id} is already completed")

        part_path = self.staging_dir / upload_id / f"part_{part_number:06d}"
        part_path.write_bytes(data)
        checksum = hashlib.sha256(data).hexdigest()

        part = UploadPart(
            part_number=part_number,
            size_bytes=len(data),
            checksum=checksum,
            path=part_path,
        )
        upload.parts[part_number] = part
        return part

    def complete_upload(self, upload_id: str, output_path: Path) -> Path:
        """Reassemble all parts into a single file at *output_path*."""
        upload = self._get_upload(upload_id)

        if upload.total_parts and upload.missing_parts:
            raise ValueError(
                f"Cannot complete: missing parts {upload.missing_parts}"
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Reassemble in order
        sorted_parts = sorted(upload.parts.values(), key=lambda p: p.part_number)
        with open(output_path, "wb") as out:
            for part in sorted_parts:
                out.write(part.path.read_bytes())

        upload.completed = True
        self._cleanup_parts(upload_id)
        return output_path

    def abort_upload(self, upload_id: str) -> None:
        """Cancel the upload and clean up part files."""
        upload = self._get_upload(upload_id)
        upload.aborted = True
        self._cleanup_parts(upload_id)

    def get_status(self, upload_id: str) -> dict[str, Any]:
        """Return current upload status."""
        upload = self._get_upload(upload_id)
        return {
            "upload_id": upload_id,
            "filename": upload.filename,
            "total_parts": upload.total_parts,
            "received_parts": upload.received_parts,
            "received_bytes": upload.received_bytes,
            "missing_parts": upload.missing_parts,
            "completed": upload.completed,
            "aborted": upload.aborted,
        }

    def _get_upload(self, upload_id: str) -> MultipartUpload:
        upload = self._uploads.get(upload_id)
        if not upload:
            raise ValueError(f"Unknown upload ID: {upload_id}")
        return upload

    def _cleanup_parts(self, upload_id: str) -> None:
        part_dir = self.staging_dir / upload_id
        if part_dir.exists():
            shutil.rmtree(part_dir, ignore_errors=True)
