from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import HTTPException

from dataset_platform.models.dataset import (
    Dataset,
    DatasetChange,
    DatasetLineage,
    DatasetManifestEntry,
    DatasetProvenance,
    DatasetStatus,
    DatasetVersion,
    MetadataSnapshot,
    ValidationStatus,
    VersionStatus,
)
from dataset_platform.repositories.dataset_repository import DatasetRepository
from dataset_platform.validators.dataset_validator import DatasetValidator


class DatasetService:
    def __init__(self, repository: DatasetRepository, validator: DatasetValidator) -> None:
        self.repository = repository
        self.validator = validator

    def list_datasets(self) -> list[Dataset]:
        return self.repository.list_datasets()

    def get_dataset(self, dataset_id: UUID) -> Dataset:
        dataset = self.repository.get_dataset(dataset_id)
        if not dataset:
            raise HTTPException(status_code=404, detail="Dataset not found")
        return dataset

    def create_dataset(self, dataset_data: dict[str, Any]) -> Dataset:
        dataset = Dataset(**dataset_data)
        dataset.created_at = dataset.created_at or datetime.now(timezone.utc)
        dataset.updated_at = dataset.updated_at or dataset.created_at
        return self.repository.create_dataset(dataset)

    def update_dataset(self, dataset_id: UUID, dataset_data: dict[str, Any]) -> Dataset:
        dataset = self.get_dataset(dataset_id)
        for key, value in dataset_data.items():
            setattr(dataset, key, value)
        dataset.status = DatasetStatus.ACTIVE
        dataset.updated_at = datetime.now(timezone.utc)
        return self.repository.update_dataset(dataset)

    def delete_dataset(self, dataset_id: UUID) -> None:
        dataset = self.get_dataset(dataset_id)
        self.repository.delete_dataset(dataset)

    def validate_dataset(self, dataset_id: UUID) -> dict[str, Any]:
        dataset = self.get_dataset(dataset_id)
        report = self.validator.validate_dataset(dataset)
        dataset.validation_status = ValidationStatus.VALIDATED if report["passed"] else ValidationStatus.FAILED
        self.repository.update_dataset(dataset)
        self.repository.add_validation_report(dataset_id, report["summary"], report["passed"], report)
        return report

    def list_versions(self, dataset_id: UUID) -> list[DatasetVersion]:
        self.get_dataset(dataset_id)
        return self.repository.list_versions(dataset_id)

    def create_version(self, dataset_id: UUID, payload: dict[str, Any]) -> DatasetVersion:
        dataset = self.get_dataset(dataset_id)
        version = DatasetVersion(
            dataset_id=dataset.id,
            version=payload.get("version", "1.0.0"),
            parent_version=payload.get("parent_version"),
            version_name=payload.get("version_name"),
            description=payload.get("description"),
            changelog=payload.get("changelog"),
            release_notes=payload.get("release_notes"),
            created_by=payload.get("created_by", "system"),
            status=VersionStatus.DRAFT,
            storage_location=payload.get("storage_location", f"s3://datasets/{dataset_id}/{payload.get('version', '1.0.0')}"),
            file_manifest=payload.get("file_manifest"),
            file_count=payload.get("file_count", 0),
            dataset_size=payload.get("dataset_size", 0),
            metadata_snapshot=payload.get("metadata_snapshot") or {"modality": dataset.modality, "license": dataset.license},
            validation_report=payload.get("validation_report"),
            checksum=payload.get("checksum"),
            digital_fingerprint=payload.get("digital_fingerprint"),
            provenance_summary=payload.get("provenance_summary"),
            lineage_summary=payload.get("lineage_summary"),
        )
        version.created_at = datetime.now(timezone.utc)
        version_entry = self.repository.create_version(version)
        self.repository.add_change(version_entry.id, "version_created", "Version created", {"version": version_entry.version})
        self.repository.add_metadata_snapshot(version_entry.id, version_entry.metadata_snapshot or {})
        self.repository.add_lineage(
            DatasetLineage(
                dataset_id=dataset.id,
                version_id=version_entry.id,
                parent_version_id=None,
                relationship_type="derived",
            )
        )
        self.repository.add_provenance(
            DatasetProvenance(
                dataset_id=dataset.id,
                version_id=version_entry.id,
                source=dataset.source_url,
                download_source=dataset.download_url,
                license=dataset.license,
                citation=dataset.citation,
            )
        )
        return version_entry

    def get_version(self, version_id: UUID) -> DatasetVersion:
        version = self.repository.get_version(version_id)
        if not version:
            raise HTTPException(status_code=404, detail="Version not found")
        return version

    def get_version_manifest(self, version_id: UUID) -> list[DatasetManifestEntry]:
        self.get_version(version_id)
        return self.repository.list_manifest_entries(version_id)

    def get_lineage(self, dataset_id: UUID) -> dict[str, Any]:
        self.get_dataset(dataset_id)
        lineage = self.repository.get_lineage(dataset_id)
        return {
            "dataset_id": str(dataset_id),
            "relationships": lineage,
            "summary": "Dataset lineage captured",
        }

    def get_provenance(self, dataset_id: UUID) -> dict[str, Any]:
        self.get_dataset(dataset_id)
        provenance = self.repository.get_provenance(dataset_id)
        return {
            "dataset_id": str(dataset_id),
            "provenance": provenance,
            "summary": "Dataset provenance captured",
        }

    def compare_versions(self, version_id: UUID, other_version_id: UUID) -> dict[str, Any]:
        self.get_version(version_id)
        self.get_version(other_version_id)
        return {
            "comparison": {
                "status": "identical" if version_id == other_version_id else "different",
                "left_version": str(version_id),
                "right_version": str(other_version_id),
                "summary": "Comparison complete",
            }
        }

    def get_history(self, version_id: UUID) -> dict[str, Any]:
        self.get_version(version_id)
        return self.repository.get_history(version_id)

    def publish_version(self, version_id: UUID) -> DatasetVersion:
        version = self.get_version(version_id)
        version.status = VersionStatus.PUBLISHED
        return self.repository.update_version(version)

    def archive_version(self, version_id: UUID) -> DatasetVersion:
        version = self.get_version(version_id)
        version.status = VersionStatus.ARCHIVED
        return self.repository.update_version(version)
