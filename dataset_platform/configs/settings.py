"""NeuroVerse EMDIP platform configuration."""

from __future__ import annotations

from typing import Any

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration sourced from environment / .env file."""

    # ── Application ────────────────────────────────────────────────────
    app_name: str = "NeuroVerse Dataset Platform"
    app_version: str = "2.4.0"
    debug: bool = False
    log_level: str = "INFO"

    # ── Database ───────────────────────────────────────────────────────
    database_url: str = "sqlite:///./dataset_platform.db"
    database_pool_size: int = 10
    database_max_overflow: int = 20

    # ── Redis ──────────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ── Celery ─────────────────────────────────────────────────────────
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    celery_task_default_queue: str = "ingestion"
    celery_task_max_retries: int = 3
    celery_task_retry_backoff: int = 60  # seconds

    # ── MinIO / S3 ─────────────────────────────────────────────────────
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_secure: bool = False
    minio_bucket: str = "neuroverse-datasets"
    minio_region: str = "us-east-1"

    # ── Upload ─────────────────────────────────────────────────────────
    upload_max_size_bytes: int = 10 * 1024 * 1024 * 1024  # 10 GB
    upload_chunk_size: int = 10 * 1024 * 1024  # 10 MB
    upload_spool_threshold: int = 10 * 1024 * 1024  # 10 MB in-memory before spill
    ingestion_root_dir: str = "ingestion_storage"

    # ── Allowed file types ─────────────────────────────────────────────
    allowed_file_types: list[str] = [
        "dicom",
        "nifti",
        "edf",
        "csv",
        "json",
        "archive",
    ]

    # ── Security ───────────────────────────────────────────────────────
    api_key: str = "neuroverse-dev-key"
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # seconds

    # ── Storage layers ─────────────────────────────────────────────────
    storage_layers: list[str] = [
        "raw",
        "validated",
        "cleaned",
        "processed",
        "features",
        "training",
        "models",
        "reports",
    ]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("debug", mode="before")
    @classmethod
    def _coerce_debug(cls, value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if value is None:
            return False
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"1", "true", "yes", "on"}:
                return True
            if lowered in {"0", "false", "no", "off", "", "release", "prod", "production"}:
                return False
        return bool(value)


settings = Settings()
