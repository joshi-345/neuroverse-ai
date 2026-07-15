"""Tests for the file discovery engine."""

from __future__ import annotations

from pathlib import Path

import pytest

from dataset_platform.ingestion.discovery.file_discovery import FileDiscoveryEngine
from dataset_platform.tests.conftest import (
    make_csv_bytes,
    make_dicom_bytes,
    make_edf_bytes,
    make_json_bytes,
)


class TestFileDiscovery:
    def test_scan_flat_directory(self, tmp_path: Path) -> None:
        (tmp_path / "data.csv").write_bytes(make_csv_bytes())
        (tmp_path / "meta.json").write_bytes(make_json_bytes())

        engine = FileDiscoveryEngine()
        report = engine.scan(tmp_path)

        assert report.total_files == 2
        assert report.total_bytes > 0

    def test_scan_nested_directory(self, tmp_path: Path) -> None:
        (tmp_path / "subjects").mkdir()
        (tmp_path / "subjects" / "sub01.csv").write_bytes(make_csv_bytes())
        (tmp_path / "subjects" / "sub02.csv").write_bytes(make_csv_bytes())
        (tmp_path / "scans").mkdir()
        (tmp_path / "scans" / "scan.dcm").write_bytes(make_dicom_bytes())

        engine = FileDiscoveryEngine()
        report = engine.scan(tmp_path)

        assert report.total_files == 3
        assert "clinical_table" in report.categories
        assert "imaging" in report.categories

    def test_skips_hidden_files(self, tmp_path: Path) -> None:
        (tmp_path / ".hidden").write_bytes(b"secret")
        (tmp_path / "visible.csv").write_bytes(make_csv_bytes())

        engine = FileDiscoveryEngine()
        report = engine.scan(tmp_path)

        assert report.total_files == 1
        assert len(report.skipped) == 1

    def test_documentation_category(self, tmp_path: Path) -> None:
        (tmp_path / "README.txt").write_bytes(b"documentation")
        (tmp_path / "notes.md").write_bytes(b"# Notes")

        engine = FileDiscoveryEngine()
        report = engine.scan(tmp_path)

        assert "documentation" in report.categories
        assert len(report.categories["documentation"]) == 2

    def test_empty_directory(self, tmp_path: Path) -> None:
        engine = FileDiscoveryEngine()
        report = engine.scan(tmp_path)

        assert report.total_files == 0

    def test_report_to_dict(self, tmp_path: Path) -> None:
        (tmp_path / "data.csv").write_bytes(make_csv_bytes())

        engine = FileDiscoveryEngine()
        report = engine.scan(tmp_path)
        d = report.to_dict()

        assert "total_files" in d
        assert "categories" in d
        assert "skipped" in d
