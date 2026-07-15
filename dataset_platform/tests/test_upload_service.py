"""Tests for the upload service."""

from __future__ import annotations

import io
from pathlib import Path

import pytest

from dataset_platform.core.exceptions import FileTooLargeError
from dataset_platform.ingestion.upload.upload_service import UploadService
from dataset_platform.tests.conftest import make_csv_bytes, make_zip_bytes


class TestSingleUpload:
    def test_receive_single_file(self, tmp_path: Path) -> None:
        svc = UploadService(staging_dir=tmp_path / "staging")
        job_dir = tmp_path / "job1"
        data = make_csv_bytes()

        path, checksum, size = svc.receive_single(
            io.BytesIO(data), "test.csv", job_dir
        )

        assert path.exists()
        assert path.read_bytes() == data
        assert len(checksum) == 64  # SHA-256 hex
        assert size == len(data)

    def test_size_limit_enforced(self, tmp_path: Path) -> None:
        svc = UploadService(staging_dir=tmp_path / "staging")
        svc.max_size = 10  # tiny limit

        with pytest.raises(FileTooLargeError):
            svc.receive_single(
                io.BytesIO(b"x" * 20),
                "big.bin",
                tmp_path / "job2",
            )


class TestArchiveExtraction:
    def test_extract_zip(self, tmp_path: Path) -> None:
        svc = UploadService(staging_dir=tmp_path / "staging")
        archive = make_zip_bytes()
        archive_path = tmp_path / "test.zip"
        archive_path.write_bytes(archive)

        job_dir = tmp_path / "job3"
        entries = svc.extract_archive(archive_path, job_dir)

        assert len(entries) == 3  # subjects.csv, metadata.json, README.txt
        for entry in entries:
            assert Path(entry["disk_path"]).exists()
            assert entry["size_bytes"] > 0
            assert len(entry["checksum"]) == 64

    def test_zip_slip_prevention(self, tmp_path: Path) -> None:
        """Paths with '..' should be skipped."""
        import zipfile

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("../../../etc/passwd", "hack")
            zf.writestr("safe/file.txt", "ok")
        buf.seek(0)

        archive_path = tmp_path / "evil.zip"
        archive_path.write_bytes(buf.getvalue())

        svc = UploadService(staging_dir=tmp_path / "staging")
        entries = svc.extract_archive(archive_path, tmp_path / "job4")

        assert len(entries) == 1  # Only safe/file.txt
        assert entries[0]["filename"] == "file.txt"


class TestFolderUpload:
    def test_receive_folder_zip(self, tmp_path: Path) -> None:
        svc = UploadService(staging_dir=tmp_path / "staging")
        archive = make_zip_bytes()

        job_dir = tmp_path / "job5"
        entries = svc.receive_folder(
            io.BytesIO(archive), "bundle.zip", job_dir
        )

        assert len(entries) == 3


class TestProgressComputation:
    def test_progress_zero(self) -> None:
        assert UploadService.compute_progress(0, 100) == 0

    def test_progress_50(self) -> None:
        assert UploadService.compute_progress(50, 100) == 50

    def test_progress_100(self) -> None:
        assert UploadService.compute_progress(100, 100) == 100

    def test_progress_capped(self) -> None:
        assert UploadService.compute_progress(200, 100) == 100

    def test_progress_zero_total(self) -> None:
        assert UploadService.compute_progress(50, 0) == 0
