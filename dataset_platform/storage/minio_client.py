"""MinIO client — full SDK integration for object storage.

Wraps the ``minio`` Python SDK to provide:
- Bucket management (ensure exists)
- Object upload (single + multipart)
- Object download
- Metadata retrieval
- Checksum verification
- Object deletion and existence checks
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO

from minio import Minio
from minio.error import S3Error

from dataset_platform.configs.settings import settings
from dataset_platform.core.exceptions import StorageError


@dataclass
class MinioClientConfig:
    """Configuration for the MinIO client."""

    endpoint: str
    access_key: str
    secret_key: str
    secure: bool = False
    region: str = "us-east-1"


class MinioClient:
    """Production MinIO client using the official SDK."""

    def __init__(self, config: MinioClientConfig | None = None) -> None:
        cfg = config or MinioClientConfig(
            endpoint=settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
            region=settings.minio_region,
        )
        self.config = cfg
        self._client = Minio(
            cfg.endpoint,
            access_key=cfg.access_key,
            secret_key=cfg.secret_key,
            secure=cfg.secure,
            region=cfg.region,
        )

    # ── Bucket management ──────────────────────────────────────────────

    def ensure_bucket(self, bucket_name: str) -> None:
        """Create the bucket if it does not exist."""
        try:
            if not self._client.bucket_exists(bucket_name):
                self._client.make_bucket(bucket_name)
        except S3Error as exc:
            raise StorageError(f"Failed to ensure bucket '{bucket_name}': {exc}") from exc

    def bucket_name(self, modality: str, layer: str) -> str:
        """Generate a deterministic bucket name."""
        return f"neuroverse-{modality.lower()}-{layer.lower()}"

    # ── Upload ─────────────────────────────────────────────────────────

    def upload_object(
        self,
        bucket: str,
        key: str,
        data: bytes | BinaryIO,
        size: int,
        content_type: str = "application/octet-stream",
        metadata: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Upload an object to MinIO."""
        self.ensure_bucket(bucket)
        try:
            if isinstance(data, bytes):
                stream = io.BytesIO(data)
            else:
                stream = data

            result = self._client.put_object(
                bucket_name=bucket,
                object_name=key,
                data=stream,
                length=size,
                content_type=content_type,
                metadata=metadata,
            )
            return {
                "bucket": bucket,
                "key": key,
                "etag": result.etag,
                "version_id": result.version_id,
            }
        except S3Error as exc:
            raise StorageError(f"Upload failed: {exc}") from exc

    def upload_file(
        self,
        bucket: str,
        key: str,
        file_path: Path,
        content_type: str = "application/octet-stream",
        metadata: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Upload a file from disk (handles multipart internally for large files)."""
        self.ensure_bucket(bucket)
        try:
            result = self._client.fput_object(
                bucket_name=bucket,
                object_name=key,
                file_path=str(file_path),
                content_type=content_type,
                metadata=metadata,
            )
            return {
                "bucket": bucket,
                "key": key,
                "etag": result.etag,
                "version_id": result.version_id,
            }
        except S3Error as exc:
            raise StorageError(f"File upload failed: {exc}") from exc

    # ── Download ───────────────────────────────────────────────────────

    def download_object(self, bucket: str, key: str) -> bytes:
        """Download an object and return its bytes."""
        try:
            response = self._client.get_object(bucket, key)
            return response.read()
        except S3Error as exc:
            raise StorageError(f"Download failed: {exc}") from exc
        finally:
            response.close()  # type: ignore[union-attr]
            response.release_conn()  # type: ignore[union-attr]

    # ── Metadata ───────────────────────────────────────────────────────

    def get_object_metadata(self, bucket: str, key: str) -> dict[str, Any]:
        """Retrieve object stat (size, etag, content-type, metadata)."""
        try:
            stat = self._client.stat_object(bucket, key)
            return {
                "bucket": bucket,
                "key": key,
                "size": stat.size,
                "etag": stat.etag,
                "content_type": stat.content_type,
                "last_modified": str(stat.last_modified),
                "metadata": dict(stat.metadata) if stat.metadata else {},
                "version_id": stat.version_id,
            }
        except S3Error as exc:
            raise StorageError(f"Stat failed: {exc}") from exc

    # ── Delete ─────────────────────────────────────────────────────────

    def delete_object(self, bucket: str, key: str) -> None:
        """Delete an object."""
        try:
            self._client.remove_object(bucket, key)
        except S3Error as exc:
            raise StorageError(f"Delete failed: {exc}") from exc

    # ── Existence ──────────────────────────────────────────────────────

    def object_exists(self, bucket: str, key: str) -> bool:
        """Check if an object exists."""
        try:
            self._client.stat_object(bucket, key)
            return True
        except S3Error:
            return False

    # ── Checksum verification ──────────────────────────────────────────

    def verify_checksum(self, bucket: str, key: str, expected_etag: str) -> bool:
        """Verify the uploaded object's ETag matches."""
        try:
            stat = self._client.stat_object(bucket, key)
            return stat.etag == expected_etag
        except S3Error:
            return False
