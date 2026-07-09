from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class StorageObject:
    bucket: str
    key: str
    size_bytes: int
    checksum: str | None = None


class MinioAdapter:
    """Minimal adapter that prepares immutable versioned paths for future MinIO integration."""

    def __init__(self, endpoint: str, access_key: str, secret_key: str, bucket: str) -> None:
        self.endpoint = endpoint
        self.access_key = access_key
        self.secret_key = secret_key
        self.bucket = bucket

    def versioned_path(self, dataset_id: str, version: str, relative_path: str) -> str:
        return f"{dataset_id}/{version}/{relative_path.lstrip('/')}"

    def manifest_payload(self, dataset_id: str, version: str, files: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "bucket": self.bucket,
            "dataset_id": dataset_id,
            "version": version,
            "files": files,
        }

    def prepare_directory(self, root: str, dataset_id: str, version: str) -> Path:
        target = Path(root) / dataset_id / version
        target.mkdir(parents=True, exist_ok=True)
        return target
