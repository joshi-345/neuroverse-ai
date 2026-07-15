"""Tests for the chunked upload manager."""

from __future__ import annotations

from pathlib import Path

import pytest

from dataset_platform.ingestion.upload.chunked_upload import ChunkedUploadManager


class TestChunkedUpload:
    def test_init_and_complete(self, tmp_path: Path) -> None:
        mgr = ChunkedUploadManager(tmp_path / "staging")
        upload = mgr.init_upload("large_file.bin", total_parts=3)

        mgr.receive_part(upload.upload_id, 1, b"part1")
        mgr.receive_part(upload.upload_id, 2, b"part2")
        mgr.receive_part(upload.upload_id, 3, b"part3")

        output = tmp_path / "output" / "large_file.bin"
        mgr.complete_upload(upload.upload_id, output)

        assert output.exists()
        assert output.read_bytes() == b"part1part2part3"

    def test_missing_parts_prevents_complete(self, tmp_path: Path) -> None:
        mgr = ChunkedUploadManager(tmp_path / "staging")
        upload = mgr.init_upload("file.bin", total_parts=3)

        mgr.receive_part(upload.upload_id, 1, b"part1")
        # Part 2 and 3 missing

        with pytest.raises(ValueError, match="missing parts"):
            mgr.complete_upload(upload.upload_id, tmp_path / "out.bin")

    def test_abort(self, tmp_path: Path) -> None:
        mgr = ChunkedUploadManager(tmp_path / "staging")
        upload = mgr.init_upload("file.bin")
        mgr.receive_part(upload.upload_id, 1, b"data")

        mgr.abort_upload(upload.upload_id)

        with pytest.raises(ValueError, match="aborted"):
            mgr.receive_part(upload.upload_id, 2, b"more")

    def test_status(self, tmp_path: Path) -> None:
        mgr = ChunkedUploadManager(tmp_path / "staging")
        upload = mgr.init_upload("file.bin", total_parts=2)
        mgr.receive_part(upload.upload_id, 1, b"data")

        status = mgr.get_status(upload.upload_id)
        assert status["received_parts"] == 1
        assert status["missing_parts"] == [2]
        assert not status["completed"]

    def test_unknown_upload_id(self, tmp_path: Path) -> None:
        mgr = ChunkedUploadManager(tmp_path / "staging")
        with pytest.raises(ValueError, match="Unknown upload ID"):
            mgr.receive_part("nonexistent", 1, b"data")
