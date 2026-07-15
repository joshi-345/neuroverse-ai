from __future__ import annotations

import io
import json
import os
import uuid
from pathlib import Path
from typing import Any
from uuid import UUID

import pandas as pd
from fastapi import UploadFile

from dataset_platform.models.clinical import (
    AuditLog,
    ClinicalDataset,
    EncodingConfig,
    PreprocessingJob,
    PreprocessingStep,
    QualityReport,
    ScalingConfig,
    ClinicalValidationReport,
)
from dataset_platform.repositories.clinical_repository import ClinicalRepository


class ClinicalService:
    def __init__(self, repository: ClinicalRepository, root_dir: str | None = None) -> None:
        self.repository = repository
        self.root_dir = Path(root_dir or os.path.join(os.getcwd(), "clinical_storage"))
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def _infer_schema(self, dataframe: pd.DataFrame) -> dict[str, Any]:
        schema: dict[str, Any] = {}
        for column in dataframe.columns:
            dtype = dataframe[column].dtype.name
            schema[column] = {"dtype": dtype, "missing": int(dataframe[column].isna().sum())}
        return schema

    def _build_quality_report(self, dataframe: pd.DataFrame) -> dict[str, Any]:
        return {
            "rows": int(len(dataframe)),
            "columns": int(len(dataframe.columns)),
            "completeness": round(float(dataframe.notna().mean().mean()), 4),
            "consistency": 1.0,
            "validity": 1.0,
            "uniqueness": round(float(dataframe.drop_duplicates().shape[0] / max(len(dataframe), 1)), 4),
            "missing_values": int(dataframe.isna().sum().sum()),
        }

    def import_dataset(self, file: UploadFile, dataset_name: str, source: str | None = None) -> dict[str, Any]:
        payload = file.file.read()
        dataframe = pd.read_csv(io.BytesIO(payload), sep=None, engine="python")
        dataset = ClinicalDataset(
            dataset_name=dataset_name,
            source=source,
            file_name=file.filename or "dataset.csv",
            schema=self._infer_schema(dataframe),
            raw_data=dataframe.head(10).to_dict(orient="records"),
        )
        dataset = self.repository.create_dataset(dataset)
        job = self.repository.create_job(PreprocessingJob(dataset_id=dataset.id, status="completed", job_type="import", details={"source": source}))
        self.repository.create_step(PreprocessingStep(job_id=job.id, step_name="import", status="completed", details={"rows": len(dataframe)}))
        self.repository.create_audit_log(AuditLog(dataset_id=dataset.id, message="import completed", details={"source": source}))
        return {"job_id": str(job.id), "dataset_id": str(dataset.id), "status": "completed"}

    def clean_dataset(self, job_id: str, drop_duplicates: bool = True, fill_missing: str = "median") -> dict[str, Any]:
        job = self.repository.get_job(uuid.UUID(job_id))
        if not job:
            raise ValueError("job not found")
        dataset = self.repository.get_dataset(job.dataset_id) if job.dataset_id else None
        if not dataset:
            raise ValueError("dataset not found")
        dataframe = pd.DataFrame(dataset.raw_data or [])
        if drop_duplicates:
            dataframe = dataframe.drop_duplicates()
        if fill_missing == "median":
            numeric = dataframe.select_dtypes(include=["number"])
            for column in numeric.columns:
                dataframe[column] = dataframe[column].fillna(numeric[column].median())
        dataset.cleaned_data = dataframe.head(10).to_dict(orient="records")
        self.repository.update_dataset(dataset)
        self.repository.create_step(PreprocessingStep(job_id=job.id, step_name="clean", status="completed", details={"drop_duplicates": drop_duplicates}))
        return {"job_id": job_id, "status": "completed"}

    def encode_dataset(self, job_id: str, method: str = "one-hot") -> dict[str, Any]:
        job = self.repository.get_job(uuid.UUID(job_id))
        if not job:
            raise ValueError("job not found")
        dataset = self.repository.get_dataset(job.dataset_id) if job.dataset_id else None
        if not dataset:
            raise ValueError("dataset not found")
        dataframe = pd.DataFrame(dataset.cleaned_data or [])
        if method == "one-hot":
            dataframe = pd.get_dummies(dataframe)
        dataset.encoded_data = dataframe.head(10).to_dict(orient="records")
        self.repository.update_dataset(dataset)
        self.repository.create_encoding_config(EncodingConfig(dataset_id=dataset.id, method=method, config={"method": method}))
        self.repository.create_step(PreprocessingStep(job_id=job.id, step_name="encode", status="completed", details={"method": method}))
        return {"job_id": job_id, "status": "completed"}

    def scale_dataset(self, job_id: str, method: str = "standard") -> dict[str, Any]:
        job = self.repository.get_job(uuid.UUID(job_id))
        if not job:
            raise ValueError("job not found")
        dataset = self.repository.get_dataset(job.dataset_id) if job.dataset_id else None
        if not dataset:
            raise ValueError("dataset not found")
        dataframe = pd.DataFrame(dataset.encoded_data or [])
        if method == "standard":
            from sklearn.preprocessing import StandardScaler

            scaler = StandardScaler()
            numeric = dataframe.select_dtypes(include=["number"])
            scaled = scaler.fit_transform(numeric)
            dataframe.loc[:, numeric.columns] = scaled
        dataset.scaled_data = dataframe.head(10).to_dict(orient="records")
        self.repository.update_dataset(dataset)
        self.repository.create_scaling_config(ScalingConfig(dataset_id=dataset.id, method=method, config={"method": method}))
        self.repository.create_step(PreprocessingStep(job_id=job.id, step_name="scale", status="completed", details={"method": method}))
        return {"job_id": job_id, "status": "completed"}

    def validate_dataset(self, job_id: str) -> dict[str, Any]:
        job = self.repository.get_job(uuid.UUID(job_id))
        if not job:
            raise ValueError("job not found")
        dataset = self.repository.get_dataset(job.dataset_id) if job.dataset_id else None
        if not dataset:
            raise ValueError("dataset not found")
        dataframe = pd.DataFrame(dataset.scaled_data or [])
        report = {
            "missing_values": int(dataframe.isna().sum().sum()),
            "duplicates": int(dataframe.duplicated().sum()),
            "shape": [int(dataframe.shape[0]), int(dataframe.shape[1])],
        }
        # Keep the dataset's readily available QC summary complete; callers of
        # /clinical/qc should not have to join a separate quality-report row.
        dataset.quality_report = {**self._build_quality_report(dataframe), **report}
        self.repository.update_dataset(dataset)
        self.repository.create_validation_report(ClinicalValidationReport(dataset_id=dataset.id, report=report))
        self.repository.create_quality_report(QualityReport(dataset_id=dataset.id, report=self._build_quality_report(dataframe)))
        self.repository.create_step(PreprocessingStep(job_id=job.id, step_name="validate", status="completed", details=report))
        return {"job_id": job_id, "status": "completed", "report": report}

    def list_jobs(self) -> list[dict[str, Any]]:
        jobs = self.repository.list_jobs()
        return [{"job_id": str(job.id), "status": job.status, "job_type": job.job_type} for job in jobs]

    def get_metadata(self, job_id: str) -> dict[str, Any]:
        job = self.repository.get_job(uuid.UUID(job_id))
        if not job:
            raise ValueError("job not found")
        dataset = self.repository.get_dataset(job.dataset_id) if job.dataset_id else None
        if not dataset:
            raise ValueError("dataset not found")
        return {"dataset_id": str(dataset.id), "version": dataset.version, "schema": dataset.schema, "metadata": dataset.dataset_metadata or {}}

    def get_qc(self, job_id: str) -> dict[str, Any]:
        job = self.repository.get_job(uuid.UUID(job_id))
        if not job:
            raise ValueError("job not found")
        dataset = self.repository.get_dataset(job.dataset_id) if job.dataset_id else None
        if not dataset:
            raise ValueError("dataset not found")
        return dataset.quality_report or {"completeness": 0.0, "consistency": 0.0, "validity": 0.0}
