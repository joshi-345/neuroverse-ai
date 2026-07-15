"""Storage router — routes ingested files to the correct MinIO bucket and layer.

Responsibilities:
- Determine target bucket from modality + layer
- Generate versioned object keys
- Enforce immutable raw storage (no overwrites)
- Maintain directory manifests
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID

from dataset_platform.configs.settings import settings
from dataset_platform.core.exceptions import StorageError
from dataset_platform.storage.minio_client import MinioClient


@dataclass
class StorageDestination:
    """Where a file was routed to."""

    bucket: str
    key: str
    layer: str
    etag: str | None = None
    version_id: str | None = None


class StorageRouter:
    """Routes files to the correct storage layer and bucket."""

    def __init__(self, minio_client: MinioClient | None = None) -> None:
        self.minio = minio_client or MinioClient()
        self.layers = settings.storage_layers

    # ── Routing ────────────────────────────────────────────────────────

    def route(
        self,
        file_path: Path,
        modality: str,
        layer: str,
        dataset_id: str | UUID,
        version: str,
        relative_path: str,
        content_type: str = "application/octet-stream",
        metadata: dict[str, str] | None = None,
        immutable: bool | None = None,
    ) -> StorageDestination:
        """Upload a file to the appropriate layer bucket in MinIO.

        Parameters
        ----------
        file_path:
            Local disk path of the file.
        modality:
            Data modality (e.g. ``"mri"``, ``"eeg"``).
        layer:
            Storage layer (``"raw"``, ``"validated"``, etc.).
        dataset_id:
            UUID of the dataset.
        version:
            Version string (e.g. ``"1.0.0"``).
        relative_path:
            File's relative path within the dataset.
        immutable:
            If ``None``, defaults to ``True`` for the ``raw`` layer.
        """
        if layer not in self.layers:
            raise StorageError(f"Unknown storage layer: {layer}")

        bucket = self.minio.bucket_name(modality, layer)
        key = self._versioned_key(str(dataset_id), version, relative_path)

        # Enforce immutability on raw layer
        is_immutable = immutable if immutable is not None else (layer == "raw")
        if is_immutable and self.minio.object_exists(bucket, key):
            raise StorageError(
                f"Immutable storage violation: object '{key}' already exists in '{bucket}'"
            )

        result = self.minio.upload_file(
            bucket=bucket,
            key=key,
            file_path=file_path,
            content_type=content_type,
            metadata=metadata,
        )

        return StorageDestination(
            bucket=bucket,
            key=key,
            layer=layer,
            etag=result.get("etag"),
            version_id=result.get("version_id"),
        )

    def route_bytes(
        self,
        data: bytes,
        modality: str,
        layer: str,
        dataset_id: str | UUID,
        version: str,
        relative_path: str,
        content_type: str = "application/octet-stream",
    ) -> StorageDestination:
        """Upload raw bytes to the appropriate layer."""
        if layer not in self.layers:
            raise StorageError(f"Unknown storage layer: {layer}")

        bucket = self.minio.bucket_name(modality, layer)
        key = self._versioned_key(str(dataset_id), version, relative_path)

        result = self.minio.upload_object(
            bucket=bucket,
            key=key,
            data=data,
            size=len(data),
            content_type=content_type,
        )

        return StorageDestination(
            bucket=bucket,
            key=key,
            layer=layer,
            etag=result.get("etag"),
            version_id=result.get("version_id"),
        )

    # ── Bucket initialization ──────────────────────────────────────────

    def ensure_all_buckets(self, modalities: list[str] | None = None) -> list[str]:
        """Pre-create buckets for all modality × layer combinations."""
        mods = modalities or ["mri", "ct", "eeg", "clinical", "general"]
        created: list[str] = []
        for mod in mods:
            for layer in self.layers:
                bucket = self.minio.bucket_name(mod, layer)
                self.minio.ensure_bucket(bucket)
                created.append(bucket)
        return created

    # ── Helpers ─────────────────────────────────────────────────────────

    @staticmethod
    def _versioned_key(dataset_id: str, version: str, relative_path: str) -> str:
        return f"{dataset_id}/{version}/{relative_path.lstrip('/')}"

    def manifest_payload(
        self,
        dataset_id: str,
        version: str,
        files: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Generate a manifest for a dataset version."""
        return {
            "dataset_id": dataset_id,
            "version": version,
            "file_count": len(files),
            "files": files,
        }

    @staticmethod
    def prepare_directory(root: str, dataset_id: str, version: str) -> Path:
        """Create a local directory for staging files."""
        target = Path(root) / dataset_id / version
        target.mkdir(parents=True, exist_ok=True)
        return target
