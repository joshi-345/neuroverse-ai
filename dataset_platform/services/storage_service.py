from __future__ import annotations

import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import HTTPException, UploadFile

from dataset_platform.models.storage import StorageObject
from dataset_platform.repositories.storage_repository import StorageRepository


class StorageService:
    def __init__(self, repository: StorageRepository, root_dir: str | None = None) -> None:
        self.repository = repository
        self.root_dir = Path(root_dir or os.path.join(os.getcwd(), "storage"))
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def _storage_path(self, modality: str, layer: str, filename: str) -> str:
        safe_modality = modality.lower().replace(" ", "-")
        safe_layer = layer.lower().replace(" ", "-")
        safe_filename = os.path.basename(filename) or "upload.bin"
        base = self.root_dir.resolve()
        destination = (base / safe_layer / safe_modality / safe_filename).resolve()
        if base not in destination.parents:
            raise HTTPException(status_code=400, detail="Invalid storage path")
        return str(destination)

    def upload_object(self, file: UploadFile, payload: dict[str, Any]) -> StorageObject:
        data = file.file.read()
        checksum = hashlib.sha256(data).hexdigest()
        storage_path = self._storage_path(payload["modality"], payload["layer"], file.filename or "upload.bin")
        storage_path_obj = Path(storage_path)
        storage_path_obj.parent.mkdir(parents=True, exist_ok=True)
        storage_path_obj.write_bytes(data)

        storage_object = StorageObject(
            dataset_id=str(payload["dataset_id"]),
            version_id=str(payload["version_id"]),
            modality=payload["modality"],
            layer=payload["layer"],
            file_type=payload["file_type"],
            disease_category=payload.get("disease_category"),
            license=payload.get("license"),
            source=payload.get("source"),
            citation=payload.get("citation"),
            checksum=checksum,
            size_bytes=len(data),
            mime_type=file.content_type,
            storage_path=storage_path,
            validation_status="pending",
            object_metadata=payload.get("tags") or {},
        )
        return self.repository.create_object(storage_object)

    def validate_object(self, object_id: UUID) -> StorageObject:
        storage_object = self.repository.get_object(object_id)
        if not storage_object:
            raise HTTPException(status_code=404, detail="Object not found")
        storage_object.validation_status = "validated"
        storage_object.updated_at = datetime.now(timezone.utc)
        return self.repository.update_object(storage_object)

    def get_object(self, object_id: UUID) -> StorageObject:
        storage_object = self.repository.get_object(object_id)
        if not storage_object:
            raise HTTPException(status_code=404, detail="Object not found")
        return storage_object

    def list_objects(self, modality: str | None = None) -> list[StorageObject]:
        return self.repository.list_objects(modality)

    def download_object(self, object_id: UUID) -> tuple[bytes, str]:
        storage_object = self.get_object(object_id)
        path = Path(storage_object.storage_path)
        if not path.exists():
            raise HTTPException(status_code=404, detail="Object file not found")
        return path.read_bytes(), storage_object.mime_type or "application/octet-stream"

    def structure(self) -> dict[str, Any]:
        directories = []
        for root, dirs, _files in os.walk(self.root_dir):
            relative = os.path.relpath(root, self.root_dir)
            if relative == ".":
                directories.append("raw")
                directories.append("validated")
                directories.append("cleaned")
                directories.append("processed")
                directories.append("features")
                directories.append("training")
                directories.append("models")
                directories.append("inference")
                directories.append("reports")
                directories.append("experiments")
                directories.append("metadata")
                directories.append("lineage")
                directories.append("provenance")
                directories.append("audit")
                directories.append("cache")
                directories.append("backups")
                directories.append("archives")
            else:
                directories.append(relative)
        return {"root": str(self.root_dir), "directories": sorted(set(directories))}
