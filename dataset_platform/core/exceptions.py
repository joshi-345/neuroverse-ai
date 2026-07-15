"""Custom exception hierarchy for the ingestion platform.

All domain-specific errors inherit from ``IngestionError`` so that
callers can catch broad or narrow as needed.
"""

from __future__ import annotations

from uuid import UUID


class IngestionError(Exception):
    """Base error for all ingestion failures."""

    def __init__(self, message: str, *, job_id: UUID | None = None, file_id: UUID | None = None) -> None:
        self.message = message
        self.job_id = job_id
        self.file_id = file_id
        super().__init__(message)


class FileTypeError(IngestionError):
    """Raised when a file type cannot be detected or is unsupported."""


class FileTooLargeError(IngestionError):
    """Raised when a file exceeds the configured maximum size."""

    def __init__(self, message: str, *, size_bytes: int, max_bytes: int, **kwargs: object) -> None:
        self.size_bytes = size_bytes
        self.max_bytes = max_bytes
        super().__init__(message, **kwargs)  # type: ignore[arg-type]


class ValidationError(IngestionError):
    """Raised when file or metadata validation fails."""

    def __init__(self, message: str, *, checks: list[dict] | None = None, **kwargs: object) -> None:
        self.checks = checks or []
        super().__init__(message, **kwargs)  # type: ignore[arg-type]


class DuplicateError(IngestionError):
    """Raised when a duplicate file is detected."""

    def __init__(
        self,
        message: str,
        *,
        existing_file_id: UUID | None = None,
        match_level: str = "checksum",
        **kwargs: object,
    ) -> None:
        self.existing_file_id = existing_file_id
        self.match_level = match_level
        super().__init__(message, **kwargs)  # type: ignore[arg-type]


class StorageError(IngestionError):
    """Raised on storage layer failures (MinIO, local FS)."""


class ExtractionError(IngestionError):
    """Raised when metadata extraction fails for a specific format."""


class PipelineError(IngestionError):
    """Raised when the orchestration pipeline encounters an unrecoverable error."""


class JobNotFoundError(IngestionError):
    """Raised when a requested ingestion job does not exist."""


class JobCancelledError(IngestionError):
    """Raised when a job has been cancelled mid-processing."""
