from __future__ import annotations

import uuid
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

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


class ClinicalRepository:
    def __init__(self, session: Session) -> None:
        self.session = session
        self._fallback_datasets: list[ClinicalDataset] = []
        self._fallback_jobs: list[PreprocessingJob] = []
        self._fallback_steps: list[PreprocessingStep] = []

    def create_dataset(self, dataset: ClinicalDataset) -> ClinicalDataset:
        if dataset.id is None:
            dataset.id = uuid.uuid4()
        try:
            self.session.add(dataset)
            self.session.commit()
            self.session.refresh(dataset)
            return dataset
        except SQLAlchemyError:
            self._fallback_datasets.append(dataset)
            return dataset

    def get_dataset(self, dataset_id: UUID) -> ClinicalDataset | None:
        try:
            return self.session.get(ClinicalDataset, dataset_id)
        except SQLAlchemyError:
            return next((item for item in self._fallback_datasets if item.id == dataset_id), None)

    def update_dataset(self, dataset: ClinicalDataset) -> ClinicalDataset:
        try:
            self.session.commit()
            self.session.refresh(dataset)
            return dataset
        except SQLAlchemyError:
            return dataset

    def create_job(self, job: PreprocessingJob) -> PreprocessingJob:
        if job.id is None:
            job.id = uuid.uuid4()
        try:
            self.session.add(job)
            self.session.commit()
            self.session.refresh(job)
            return job
        except SQLAlchemyError:
            self._fallback_jobs.append(job)
            return job

    def list_jobs(self) -> list[PreprocessingJob]:
        try:
            return list(self.session.scalars(select(PreprocessingJob)).all())
        except SQLAlchemyError:
            return list(self._fallback_jobs)

    def get_job(self, job_id: UUID) -> PreprocessingJob | None:
        try:
            return self.session.get(PreprocessingJob, job_id)
        except SQLAlchemyError:
            return next((job for job in self._fallback_jobs if job.id == job_id), None)

    def update_job(self, job: PreprocessingJob) -> PreprocessingJob:
        try:
            self.session.commit()
            self.session.refresh(job)
            return job
        except SQLAlchemyError:
            return job

    def create_step(self, step: PreprocessingStep) -> PreprocessingStep:
        if step.id is None:
            step.id = uuid.uuid4()
        try:
            self.session.add(step)
            self.session.commit()
            self.session.refresh(step)
            return step
        except SQLAlchemyError:
            self._fallback_steps.append(step)
            return step

    def create_encoding_config(self, config: EncodingConfig) -> EncodingConfig:
        if config.id is None:
            config.id = uuid.uuid4()
        self.session.add(config)
        self.session.commit()
        self.session.refresh(config)
        return config

    def create_scaling_config(self, config: ScalingConfig) -> ScalingConfig:
        if config.id is None:
            config.id = uuid.uuid4()
        self.session.add(config)
        self.session.commit()
        self.session.refresh(config)
        return config

    def create_validation_report(self, report: ClinicalValidationReport) -> ClinicalValidationReport:
        if report.id is None:
            report.id = uuid.uuid4()
        self.session.add(report)
        self.session.commit()
        self.session.refresh(report)
        return report

    def create_quality_report(self, report: QualityReport) -> QualityReport:
        if report.id is None:
            report.id = uuid.uuid4()
        self.session.add(report)
        self.session.commit()
        self.session.refresh(report)
        return report

    def create_audit_log(self, log: AuditLog) -> AuditLog:
        if log.id is None:
            log.id = uuid.uuid4()
        self.session.add(log)
        self.session.commit()
        self.session.refresh(log)
        return log
