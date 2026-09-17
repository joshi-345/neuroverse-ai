from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import HTTPException, UploadFile

from dataset_platform.models.ingestion import (
    DuplicateReport,
    ExtractedMetadata,
    IngestionFile,
    IngestionJob,
    IngestionLog,
    IngestionJobStatus,
    ProvenanceRecord,
    StorageLocation,
    IngestionValidationReport,
)
from dataset_platform.repositories.ingestion_repository import IngestionRepository


class IngestionService:
    def __init__(self, repository: IngestionRepository, root_dir: str | None = None) -> None:
        self.repository = repository
        self.root_dir = Path(root_dir or os.path.join(os.getcwd(), "ingestion_storage"))
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def _detect_file_type(self, filename: str, payload: bytes) -> str:
        name = filename.lower()
        if name.endswith(".csv"):
            return "csv"
        if name.endswith(".json"):
            return "json"
        if name.endswith(".edf"):
            return "edf"
        if name.endswith(".nii") or name.endswith(".nii.gz"):
            return "nifti"
        if name.endswith(".dcm"):
            return "dicom"
        if name.endswith(".zip"):
            return "archive"
        if payload.startswith(b"\x89PNG"):
            return "image"
        return "unknown"

    def _extract_metadata(self, filename: str, payload: bytes, file_type: str) -> dict[str, Any]:
        if file_type == "csv":
            stream = io.StringIO(payload.decode("utf-8", errors="replace"))
            reader = csv.reader(stream)
            rows = list(reader)
            return {
                "rows": len(rows) - 1,
                "columns": rows[0] if rows else [],
                "encoding": "utf-8",
                "delimiter": ",",
            }
        if file_type == "json":
            try:
                parsed = json.loads(payload.decode("utf-8"))
                return {"schema": list(parsed.keys()) if isinstance(parsed, dict) else [], "type": type(parsed).__name__}
            except Exception:
                return {"schema": [], "type": "invalid-json"}
        if file_type == "archive":
            return {"entries": []}
        return {"filename": filename, "size_bytes": len(payload)}

    def _write_payload(self, job: IngestionJob, file_entry: IngestionFile, payload: bytes) -> str:
        base = (self.root_dir / str(job.id)).resolve()
        destination = (base / file_entry.relative_path).resolve()
        if destination != base and base not in destination.parents:
            raise HTTPException(status_code=400, detail="Invalid file path in upload")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(payload)
        return str(destination)

    def create_job(self, job_type: str, source: str | None = None) -> IngestionJob:
        job = IngestionJob(source=source, job_type=job_type, status=IngestionJobStatus.QUEUED)
        return self.repository.create_job(job)

    def ingest_upload(self, file: UploadFile, source: str | None = None) -> dict[str, Any]:
        job = self.create_job("upload", source=source)
        self.repository.create_log(IngestionLog(job_id=job.id, level="info", message="upload started", details={"source": source}))
        payload = file.file.read()
        checksum = hashlib.sha256(payload).hexdigest()
        file_type = self._detect_file_type(file.filename or "upload.bin", payload)
        file_entry = IngestionFile(
            job_id=job.id,
            original_name=file.filename or "upload.bin",
            relative_path=file.filename or "upload.bin",
            file_type=file_type,
            mime_type=file.content_type,
            size_bytes=len(payload),
            checksum=checksum,
            file_metadata=self._extract_metadata(file.filename or "upload.bin", payload, file_type),
        )
        stored_file = self.repository.create_file(file_entry)
        storage_path = self._write_payload(job, stored_file, payload)
        stored_file.storage_path = storage_path
        self.repository.update_job(job)
        metadata = ExtractedMetadata(job_id=job.id, file_id=stored_file.id, extracted_metadata=stored_file.file_metadata or {})
        self.repository.create_metadata(metadata)
        self.repository.create_validation_report(
            IngestionValidationReport(job_id=job.id, file_id=stored_file.id, status="passed", summary="validated", report={"checksum": checksum})
        )
        self.repository.create_duplicate_report(DuplicateReport(job_id=job.id, file_id=stored_file.id, reason="none", duplicate_of=None))
        self.repository.create_storage_location(StorageLocation(job_id=job.id, file_id=stored_file.id, layer="raw", storage_path=storage_path))
        self.repository.create_provenance(ProvenanceRecord(job_id=job.id, file_id=stored_file.id, details={"source": source, "storage_path": storage_path}))
        self.repository.create_log(IngestionLog(job_id=job.id, level="info", message="ingestion completed", details={"file_type": file_type}))
        job.status = IngestionJobStatus.COMPLETED
        job.progress = 100
        self.repository.update_job(job)
        return {"job_id": str(job.id), "status": job.status, "file_type": file_type, "storage_path": storage_path}

    def ingest_folder(self, file: UploadFile, source: str | None = None) -> dict[str, Any]:
        job = self.create_job("folder", source=source)
        payload = file.file.read()
        file_type = self._detect_file_type(file.filename or "bundle.zip", payload)
        if file_type != "archive":
            return self.ingest_upload(file, source=source)

        archive_bytes = io.BytesIO(payload)
        with zipfile.ZipFile(archive_bytes) as archive:
            entries = archive.namelist()
            for index, entry in enumerate(entries):
                if entry.endswith("/"):
                    continue
                data = archive.read(entry)
                file_entry = IngestionFile(
                    job_id=job.id,
                    original_name=entry,
                    relative_path=entry,
                    file_type=self._detect_file_type(entry, data),
                    size_bytes=len(data),
                    checksum=hashlib.sha256(data).hexdigest(),
                    file_metadata=self._extract_metadata(entry, data, self._detect_file_type(entry, data)),
                )
                stored_file = self.repository.create_file(file_entry)
                storage_path = self._write_payload(job, stored_file, data)
                stored_file.storage_path = storage_path
                self.repository.create_metadata(ExtractedMetadata(job_id=job.id, file_id=stored_file.id, extracted_metadata=stored_file.file_metadata or {}))
                self.repository.create_validation_report(
                    IngestionValidationReport(job_id=job.id, file_id=stored_file.id, status="passed", summary="validated", report={"entry": entry})
                )
                self.repository.create_storage_location(StorageLocation(job_id=job.id, file_id=stored_file.id, layer="raw", storage_path=storage_path))
                self.repository.create_provenance(ProvenanceRecord(job_id=job.id, file_id=stored_file.id, details={"entry": entry, "storage_path": storage_path}))
                self.repository.create_log(IngestionLog(job_id=job.id, level="info", message="discovered archive entry", details={"entry": entry}))
                if index + 1 == len(entries):
                    job.progress = 100
        job.status = IngestionJobStatus.COMPLETED
        self.repository.update_job(job)
        return {"job_id": str(job.id), "status": job.status, "entries": len(entries)}

    def get_job(self, job_id: UUID) -> IngestionJob | None:
        return self.repository.get_job(job_id)

    def list_jobs(self) -> list[IngestionJob]:
        return self.repository.list_jobs()

    def get_status(self, job_id: UUID) -> dict[str, Any]:
        job = self.get_job(job_id)
        if not job:
            raise ValueError("job not found")
        return {"job_id": str(job.id), "status": job.status, "progress": job.progress}

    def get_metadata(self, job_id: UUID) -> dict[str, Any]:
        job = self.get_job(job_id)
        if not job:
            raise ValueError("job not found")
        files = self.repository.list_files(job_id)
        return {"job_id": str(job.id), "files": [{"id": str(file.id), "file_type": file.file_type, "size_bytes": file.size_bytes, "storage_path": file.storage_path} for file in files]}
