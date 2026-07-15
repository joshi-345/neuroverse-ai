"""Shared test fixtures for the EMDIP test suite.

Provides:
- In-memory SQLite session for fast DB tests
- FastAPI test client with auth headers
- Synthetic test file generators for all 5 formats
"""

from __future__ import annotations

import csv
import io
import json
import os
import struct
import uuid
import zipfile
from pathlib import Path
from typing import Any, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

os.environ.setdefault("DATABASE_URL", "sqlite:///./dataset_platform_test.db")
os.environ.setdefault("ENVIRONMENT", "test")

from dataset_platform.database import Base, SessionLocal, engine
from dataset_platform.mri.models import Base as MRIBase
from dataset_platform.main import app


# ── Shared SQLite engine for test requests ───────────────────────────

_TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _reset_database() -> None:
    """Clear test data without repeatedly rebuilding the complete schema."""
    Base.metadata.create_all(bind=engine)
    MRIBase.metadata.create_all(bind=engine)
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())
        for table in reversed(MRIBase.metadata.sorted_tables):
            connection.execute(table.delete())


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    """Enable FK enforcement on SQLite."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Create tables, yield a session, then leave the schema in place for the test client."""
    _reset_database()
    session = _TestSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def test_client(db_session: Session) -> TestClient:
    """FastAPI test client wired to the in-memory DB."""

    def _override_db():
        try:
            yield db_session
        finally:
            pass

    from dataset_platform.api import ingestion as ingestion_api
    original_get_db = ingestion_api.get_db
    ingestion_api.get_db = _override_db

    client = TestClient(app)
    yield client

    ingestion_api.get_db = original_get_db


@pytest.fixture()
def auth_headers() -> dict[str, str]:
    """Default API-key headers for authenticated requests."""
    return {"X-API-Key": "neuroverse-dev-key"}


# ── Synthetic file generators ──────────────────────────────────────────


def make_csv_bytes(rows: int = 10, columns: list[str] | None = None) -> bytes:
    """Generate a valid CSV file as bytes."""
    cols = columns or ["patient_id", "age", "diagnosis", "score"]
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(cols)
    for i in range(rows):
        writer.writerow([f"P{i:04d}", 20 + i, "normal" if i % 2 == 0 else "abnormal", round(0.5 + i * 0.1, 2)])
    return buf.getvalue().encode("utf-8")


def make_json_bytes(data: dict[str, Any] | None = None) -> bytes:
    """Generate a valid JSON file as bytes."""
    payload = data or {
        "subject": "sub-001",
        "modality": "MRI",
        "sessions": [{"id": "ses-01", "date": "2025-01-15"}],
        "metadata": {"scanner": "Siemens Prisma", "field_strength": 3.0},
    }
    return json.dumps(payload, indent=2).encode("utf-8")


def make_dicom_bytes() -> bytes:
    """Generate a minimal DICOM-like file with the DICM magic prefix."""
    preamble = b"\x00" * 128
    magic = b"DICM"
    # Minimal data elements (not a full DICOM, but enough for detection)
    body = b"\x00" * 256
    return preamble + magic + body


def make_nifti_bytes() -> bytes:
    """Generate a minimal NIfTI-1 header (348 bytes)."""
    header = bytearray(348)
    # sizeof_hdr at offset 0 (int32 LE) = 348
    struct.pack_into("<i", header, 0, 348)
    # dim[0] = 3 at offset 40
    struct.pack_into("<h", header, 40, 3)
    # dim[1..3] at offset 42, 44, 46
    struct.pack_into("<h", header, 42, 64)
    struct.pack_into("<h", header, 44, 64)
    struct.pack_into("<h", header, 46, 32)
    # datatype = 16 (float32) at offset 70
    struct.pack_into("<h", header, 70, 16)
    # magic at offset 344 = "n+1\0"
    header[344:348] = b"n+1\x00"
    # Pad with some voxel data
    voxels = b"\x00" * 256
    return bytes(header) + voxels


def make_edf_bytes() -> bytes:
    """Generate a minimal EDF header."""
    # EDF header starts with "0       " (8 bytes)
    header = b"0       "
    # Patient info (80 bytes)
    header += b"X" * 80
    # Recording info (80 bytes)
    header += b"X" * 80
    # Start date (8 bytes)
    header += b"01.01.25"
    # Start time (8 bytes)
    header += b"12.00.00"
    # Header bytes (8 bytes)
    header += b"256     "
    # Reserved (44 bytes)
    header += b" " * 44
    # Number of data records (8 bytes)
    header += b"1       "
    # Duration of data record (8 bytes)
    header += b"1       "
    # Number of signals (4 bytes)
    header += b"1   "
    return header


def make_zip_bytes(files: dict[str, bytes] | None = None) -> bytes:
    """Generate a ZIP archive containing the given files."""
    contents = files or {
        "data/subjects.csv": make_csv_bytes(),
        "data/metadata.json": make_json_bytes(),
        "README.txt": b"Test dataset documentation\n",
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in contents.items():
            zf.writestr(name, data)
    return buf.getvalue()
