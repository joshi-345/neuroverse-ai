"""Tests for the duplicate detection engine."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy.orm import Session

from dataset_platform.ingestion.duplicate.detector import DuplicateDetector
from dataset_platform.models.ingestion import IngestionFile, IngestionJob


@pytest.fixture()
def seeded_session(db_session: Session) -> Session:
    """Seed the DB with a job and file for duplicate matching."""
    job = IngestionJob(
        id=uuid.uuid4(),
        source="seed",
        status="completed",
        job_type="upload",
    )
    db_session.add(job)
    db_session.flush()

    file_entry = IngestionFile(
        id=uuid.uuid4(),
        job_id=job.id,
        original_name="scan.dcm",
        relative_path="scan.dcm",
        file_type="dicom",
        size_bytes=1024,
        checksum="abc123def456",
        file_metadata={
            "modality": "MR",
            "study_instance_uid": "1.2.3.4",
            "series_instance_uid": "1.2.3.5",
            "sop_instance_uid": "1.2.3.6",
        },
    )
    db_session.add(file_entry)
    db_session.flush()
    return db_session


class TestChecksumDuplicate:
    def test_exact_checksum_match(self, seeded_session: Session) -> None:
        detector = DuplicateDetector(seeded_session)
        result = detector.check("abc123def456", 1024, "dicom", {})
        assert result.is_duplicate
        assert result.match_level == "checksum"

    def test_no_match(self, seeded_session: Session) -> None:
        detector = DuplicateDetector(seeded_session)
        result = detector.check("zzz999", 512, "csv", {})
        assert not result.is_duplicate
        assert result.match_level == "none"


class TestSizeMetadataDuplicate:
    def test_same_size_and_metadata(self, seeded_session: Session) -> None:
        detector = DuplicateDetector(seeded_session)
        result = detector.check(
            "different_checksum",
            1024,
            "dicom",
            {
                "modality": "MR",
                "study_instance_uid": "1.2.3.4",
                "series_instance_uid": "1.2.3.5",
            },
        )
        assert result.is_duplicate
        assert result.match_level == "size_metadata"


class TestContentAwareDuplicate:
    def test_dicom_uid_match(self, seeded_session: Session) -> None:
        detector = DuplicateDetector(seeded_session)
        result = detector.check(
            "totally_different_checksum",
            2048,  # different size
            "dicom",
            {
                "study_instance_uid": "1.2.3.4",
                "series_instance_uid": "1.2.3.5",
                "sop_instance_uid": "1.2.3.6",
            },
        )
        assert result.is_duplicate
        assert result.match_level == "content"

    def test_non_dicom_skips_content(self, seeded_session: Session) -> None:
        detector = DuplicateDetector(seeded_session)
        result = detector.check(
            "new_checksum",
            2048,
            "csv",
            {"study_instance_uid": "1.2.3.4"},
        )
        assert not result.is_duplicate


class TestExcludeJobId:
    def test_excludes_own_job(self, seeded_session: Session) -> None:
        # Get the seeded job ID
        job = seeded_session.query(IngestionJob).first()
        assert job is not None

        detector = DuplicateDetector(seeded_session)
        result = detector.check(
            "abc123def456",
            1024,
            "dicom",
            {},
            exclude_job_id=job.id,
        )
        assert not result.is_duplicate  # Same checksum but excluded
