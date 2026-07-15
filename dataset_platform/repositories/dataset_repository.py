from __future__ import annotations

import uuid
from typing import Any
from uuid import UUID

from loguru import logger
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from dataset_platform.models.dataset import (
    Dataset,
    DatasetChange,
    DatasetLineage,
    DatasetManifestEntry,
    DatasetMetadata,
    DatasetProvenance,
    DatasetVersion,
    MetadataSnapshot,
    ValidationReport,
)


class DatasetRepository:
    def __init__(self, session: Session) -> None:
        self.session = session
        self._fallback_datasets: list[Dataset] = []
        self._fallback_metadata: list[DatasetMetadata] = []
        self._fallback_versions: list[DatasetVersion] = []
        self._fallback_reports: list[ValidationReport] = []
        self._fallback_manifest_entries: list[DatasetManifestEntry] = []
        self._fallback_lineage: list[DatasetLineage] = []
        self._fallback_provenance: list[DatasetProvenance] = []
        self._fallback_changes: list[DatasetChange] = []
        self._fallback_snapshots: list[MetadataSnapshot] = []

    def _recover_from_db_error(self, operation: str, error: SQLAlchemyError) -> None:
        """Surface a database error and roll back so the session stays usable.

        The in-memory fallback keeps the API responsive when the database is
        unavailable, but the failure must not be swallowed silently: it is
        logged, and the transaction is rolled back so a failed commit/query
        does not leave the session in an unusable ``PendingRollbackError`` state
        for the remainder of the request.
        """
        logger.warning("Database operation '{}' failed; using in-memory fallback: {}", operation, error)
        try:
            self.session.rollback()
        except SQLAlchemyError as rollback_error:
            logger.error("Rollback after '{}' failed: {}", operation, rollback_error)

    def list_datasets(self) -> list[Dataset]:
        try:
            return list(self.session.scalars(select(Dataset)).all())
        except SQLAlchemyError as error:
            self._recover_from_db_error("list_datasets", error)
            return list(self._fallback_datasets)

    def get_dataset(self, dataset_id: UUID) -> Dataset | None:
        try:
            return self.session.get(Dataset, dataset_id)
        except SQLAlchemyError as error:
            self._recover_from_db_error("get_dataset", error)
            return next((dataset for dataset in self._fallback_datasets if dataset.id == dataset_id), None)

    def create_dataset(self, dataset: Dataset) -> Dataset:
        if dataset.id is None:
            dataset.id = uuid.uuid4()
        try:
            self.session.add(dataset)
            self.session.commit()
            self.session.refresh(dataset)
            return dataset
        except SQLAlchemyError as error:
            self._recover_from_db_error("create_dataset", error)
            self._fallback_datasets.append(dataset)
            return dataset

    def update_dataset(self, dataset: Dataset) -> Dataset:
        try:
            self.session.commit()
            self.session.refresh(dataset)
            return dataset
        except SQLAlchemyError as error:
            self._recover_from_db_error("update_dataset", error)
            for index, current in enumerate(self._fallback_datasets):
                if current.id == dataset.id:
                    self._fallback_datasets[index] = dataset
                    break
            return dataset

    def delete_dataset(self, dataset: Dataset) -> None:
        try:
            self.session.delete(dataset)
            self.session.commit()
        except SQLAlchemyError as error:
            self._recover_from_db_error("delete_dataset", error)
            self._fallback_datasets = [current for current in self._fallback_datasets if current.id != dataset.id]

    def add_metadata(self, dataset_id: UUID, key: str, value: Any) -> DatasetMetadata:
        metadata = DatasetMetadata(dataset_id=dataset_id, key=key, value=value)
        if metadata.id is None:
            metadata.id = uuid.uuid4()
        try:
            self.session.add(metadata)
            self.session.commit()
            self.session.refresh(metadata)
            return metadata
        except SQLAlchemyError as error:
            self._recover_from_db_error("add_metadata", error)
            self._fallback_metadata.append(metadata)
            return metadata

    def add_version(self, dataset_id: UUID, version: str, changelog: str | None, release_notes: str | None) -> DatasetVersion:
        version_entry = DatasetVersion(dataset_id=dataset_id, version=version, changelog=changelog, release_notes=release_notes)
        if version_entry.id is None:
            version_entry.id = uuid.uuid4()
        try:
            self.session.add(version_entry)
            self.session.commit()
            self.session.refresh(version_entry)
            return version_entry
        except SQLAlchemyError as error:
            self._recover_from_db_error("add_version", error)
            self._fallback_versions.append(version_entry)
            return version_entry

    def add_validation_report(self, dataset_id: UUID, summary: str, passed: bool, report_json: dict[str, Any] | None) -> ValidationReport:
        report = ValidationReport(dataset_id=dataset_id, summary=summary, passed=passed, report_json=report_json)
        if report.id is None:
            report.id = uuid.uuid4()
        try:
            self.session.add(report)
            self.session.commit()
            self.session.refresh(report)
            return report
        except SQLAlchemyError as error:
            self._recover_from_db_error("add_validation_report", error)
            self._fallback_reports.append(report)
            return report

    def list_versions(self, dataset_id: UUID) -> list[DatasetVersion]:
        try:
            return list(self.session.scalars(select(DatasetVersion).where(DatasetVersion.dataset_id == dataset_id)).all())
        except SQLAlchemyError as error:
            self._recover_from_db_error("list_versions", error)
            return [version for version in self._fallback_versions if version.dataset_id == dataset_id]

    def create_version(self, version: DatasetVersion) -> DatasetVersion:
        if version.id is None:
            version.id = uuid.uuid4()
        try:
            self.session.add(version)
            self.session.commit()
            self.session.refresh(version)
            return version
        except SQLAlchemyError as error:
            self._recover_from_db_error("create_version", error)
            self._fallback_versions.append(version)
            return version

    def get_version(self, version_id: UUID) -> DatasetVersion | None:
        try:
            return self.session.get(DatasetVersion, version_id)
        except SQLAlchemyError as error:
            self._recover_from_db_error("get_version", error)
            return next((version for version in self._fallback_versions if version.id == version_id), None)

    def update_version(self, version: DatasetVersion) -> DatasetVersion:
        try:
            self.session.commit()
            self.session.refresh(version)
            return version
        except SQLAlchemyError as error:
            self._recover_from_db_error("update_version", error)
            for index, current in enumerate(self._fallback_versions):
                if current.id == version.id:
                    self._fallback_versions[index] = version
                    break
            return version

    def add_manifest_entry(self, entry: DatasetManifestEntry) -> DatasetManifestEntry:
        if entry.id is None:
            entry.id = uuid.uuid4()
        try:
            self.session.add(entry)
            self.session.commit()
            self.session.refresh(entry)
            return entry
        except SQLAlchemyError as error:
            self._recover_from_db_error("add_manifest_entry", error)
            self._fallback_manifest_entries.append(entry)
            return entry

    def list_manifest_entries(self, version_id: UUID) -> list[DatasetManifestEntry]:
        try:
            return list(self.session.scalars(select(DatasetManifestEntry).where(DatasetManifestEntry.version_id == version_id)).all())
        except SQLAlchemyError as error:
            self._recover_from_db_error("list_manifest_entries", error)
            return [entry for entry in self._fallback_manifest_entries if entry.version_id == version_id]

    def add_lineage(self, lineage: DatasetLineage) -> DatasetLineage:
        if lineage.id is None:
            lineage.id = uuid.uuid4()
        try:
            self.session.add(lineage)
            self.session.commit()
            self.session.refresh(lineage)
            return lineage
        except SQLAlchemyError as error:
            self._recover_from_db_error("add_lineage", error)
            self._fallback_lineage.append(lineage)
            return lineage

    def get_lineage(self, dataset_id: UUID) -> list[dict[str, Any]]:
        try:
            rows = self.session.scalars(select(DatasetLineage).where(DatasetLineage.dataset_id == dataset_id)).all()
            return [
                {
                    "id": str(row.id),
                    "version_id": str(row.version_id),
                    "parent_version_id": str(row.parent_version_id) if row.parent_version_id else None,
                    "relationship_type": row.relationship_type,
                }
                for row in rows
            ]
        except SQLAlchemyError as error:
            self._recover_from_db_error("get_lineage", error)
            return [
                {
                    "id": str(row.id),
                    "version_id": str(row.version_id),
                    "parent_version_id": str(row.parent_version_id) if row.parent_version_id else None,
                    "relationship_type": row.relationship_type,
                }
                for row in self._fallback_lineage if row.dataset_id == dataset_id
            ]

    def add_provenance(self, provenance: DatasetProvenance) -> DatasetProvenance:
        if provenance.id is None:
            provenance.id = uuid.uuid4()
        try:
            self.session.add(provenance)
            self.session.commit()
            self.session.refresh(provenance)
            return provenance
        except SQLAlchemyError as error:
            self._recover_from_db_error("add_provenance", error)
            self._fallback_provenance.append(provenance)
            return provenance

    def get_provenance(self, dataset_id: UUID) -> list[dict[str, Any]]:
        try:
            rows = self.session.scalars(select(DatasetProvenance).where(DatasetProvenance.dataset_id == dataset_id)).all()
            return [
                {
                    "id": str(row.id),
                    "version_id": str(row.version_id),
                    "source": row.source,
                    "download_source": row.download_source,
                    "license": row.license,
                    "citation": row.citation,
                }
                for row in rows
            ]
        except SQLAlchemyError as error:
            self._recover_from_db_error("get_provenance", error)
            return [
                {
                    "id": str(row.id),
                    "version_id": str(row.version_id),
                    "source": row.source,
                    "download_source": row.download_source,
                    "license": row.license,
                    "citation": row.citation,
                }
                for row in self._fallback_provenance if row.dataset_id == dataset_id
            ]

    def add_change(self, version_id: UUID, change_type: str, description: str, details: dict[str, Any] | None) -> DatasetChange:
        change = DatasetChange(version_id=version_id, change_type=change_type, description=description, details=details)
        if change.id is None:
            change.id = uuid.uuid4()
        try:
            self.session.add(change)
            self.session.commit()
            self.session.refresh(change)
            return change
        except SQLAlchemyError as error:
            self._recover_from_db_error("add_change", error)
            self._fallback_changes.append(change)
            return change

    def add_metadata_snapshot(self, version_id: UUID, snapshot: dict[str, Any]) -> MetadataSnapshot:
        metadata_snapshot = MetadataSnapshot(version_id=version_id, snapshot=snapshot)
        if metadata_snapshot.id is None:
            metadata_snapshot.id = uuid.uuid4()
        try:
            self.session.add(metadata_snapshot)
            self.session.commit()
            self.session.refresh(metadata_snapshot)
            return metadata_snapshot
        except SQLAlchemyError as error:
            self._recover_from_db_error("add_metadata_snapshot", error)
            self._fallback_snapshots.append(metadata_snapshot)
            return metadata_snapshot

    def get_history(self, version_id: UUID) -> dict[str, Any]:
        try:
            changes = self.session.scalars(select(DatasetChange).where(DatasetChange.version_id == version_id)).all()
        except SQLAlchemyError as error:
            self._recover_from_db_error("get_history", error)
            changes = [change for change in self._fallback_changes if change.version_id == version_id]
        return {
            "version_id": str(version_id),
            "changes": [
                {
                    "id": str(change.id),
                    "change_type": change.change_type,
                    "description": change.description,
                    "details": change.details,
                    "created_at": change.created_at.isoformat() if change.created_at else None,
                }
                for change in changes
            ],
        }
