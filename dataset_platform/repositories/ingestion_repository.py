from __future__ import annotations

import uuid
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from dataset_platform.models.ingestion import (
    DuplicateReport,
    ExtractedMetadata,
    IngestionFile,
    IngestionJob,
    IngestionLog,
    IngestionValidationReport,
    ProvenanceRecord,
    StorageLocation,
)


class IngestionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session
        self._fallback_jobs: list[IngestionJob] = []
        self._fallback_files: list[IngestionFile] = []
        self._fallback_metadata: list[ExtractedMetadata] = []
        self._fallback_validation_reports: list[IngestionValidationReport] = []
        self._fallback_duplicates: list[DuplicateReport] = []
        self._fallback_locations: list[StorageLocation] = []
        self._fallback_provenance: list[ProvenanceRecord] = []
        self._fallback_logs: list[IngestionLog] = []

    def create_job(self, job: IngestionJob) -> IngestionJob:
        if job.id is None:
            job.id = uuid.uuid4()
        self.session.add(job)
        self.session.commit()
        self.session.refresh(job)
        return job

    def get_job(self, job_id: UUID) -> IngestionJob | None:
        return self.session.get(IngestionJob, job_id)

    def list_jobs(self) -> list[IngestionJob]:
        return list(self.session.scalars(select(IngestionJob)).all())

    def update_job(self, job: IngestionJob) -> IngestionJob:
        self.session.commit()
        self.session.refresh(job)
        return job

    def create_file(self, file_entry: IngestionFile) -> IngestionFile:
        if file_entry.id is None:
            file_entry.id = uuid.uuid4()
        self.session.add(file_entry)
        self.session.commit()
        self.session.refresh(file_entry)
        return file_entry

    def list_files(self, job_id: UUID) -> list[IngestionFile]:
        return list(self.session.scalars(select(IngestionFile).where(IngestionFile.job_id == job_id)).all())

    def create_metadata(self, metadata: ExtractedMetadata) -> ExtractedMetadata:
        if metadata.id is None:
            metadata.id = uuid.uuid4()
        self.session.add(metadata)
        self.session.commit()
        self.session.refresh(metadata)
        return metadata

    def create_validation_report(self, report: IngestionValidationReport) -> IngestionValidationReport:
        if report.id is None:
            report.id = uuid.uuid4()
        self.session.add(report)
        self.session.commit()
        self.session.refresh(report)
        return report

    def create_duplicate_report(self, report: DuplicateReport) -> DuplicateReport:
        if report.id is None:
            report.id = uuid.uuid4()
        self.session.add(report)
        self.session.commit()
        self.session.refresh(report)
        return report

    def create_storage_location(self, location: StorageLocation) -> StorageLocation:
        if location.id is None:
            location.id = uuid.uuid4()
        self.session.add(location)
        self.session.commit()
        self.session.refresh(location)
        return location

    def create_provenance(self, record: ProvenanceRecord) -> ProvenanceRecord:
        if record.id is None:
            record.id = uuid.uuid4()
        self.session.add(record)
        self.session.commit()
        self.session.refresh(record)
        return record

    def create_log(self, log: IngestionLog) -> IngestionLog:
        if log.id is None:
            log.id = uuid.uuid4()
        self.session.add(log)
        self.session.commit()
        self.session.refresh(log)
        return log

    def get_metadata(self, job_id: UUID) -> list[dict[str, Any]]:
        rows = self.session.scalars(select(ExtractedMetadata).where(ExtractedMetadata.job_id == job_id)).all()
        return [row.extracted_metadata for row in rows]
