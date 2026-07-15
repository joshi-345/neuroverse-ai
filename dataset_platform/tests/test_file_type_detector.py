"""Tests for the file type detection engine."""

from __future__ import annotations

import json

import pytest

from dataset_platform.ingestion.detection.file_type_detector import FileTypeDetector
from dataset_platform.tests.conftest import (
    make_csv_bytes,
    make_dicom_bytes,
    make_edf_bytes,
    make_json_bytes,
    make_nifti_bytes,
    make_zip_bytes,
)


@pytest.fixture()
def detector() -> FileTypeDetector:
    return FileTypeDetector()


class TestMagicByteDetection:
    """Tests for magic-byte-based detection."""

    def test_detect_dicom(self, detector: FileTypeDetector) -> None:
        data = make_dicom_bytes()
        result = detector.detect("scan.dcm", data)
        assert result.detected_type == "dicom"
        assert result.confidence >= 0.9
        assert result.method == "magic"

    def test_detect_dicom_without_extension(self, detector: FileTypeDetector) -> None:
        data = make_dicom_bytes()
        result = detector.detect("unknown_file", data)
        assert result.detected_type == "dicom"
        assert result.method == "magic"

    def test_detect_nifti(self, detector: FileTypeDetector) -> None:
        data = make_nifti_bytes()
        result = detector.detect("brain.nii", data)
        assert result.detected_type == "nifti"
        assert result.confidence >= 0.9
        assert result.method == "magic"

    def test_detect_edf(self, detector: FileTypeDetector) -> None:
        data = make_edf_bytes()
        result = detector.detect("recording.edf", data)
        assert result.detected_type == "edf"
        assert result.confidence >= 0.9
        assert result.method == "magic"

    def test_detect_zip(self, detector: FileTypeDetector) -> None:
        data = make_zip_bytes()
        result = detector.detect("archive.zip", data)
        assert result.detected_type == "archive"
        assert result.confidence >= 0.9
        assert result.method == "magic"


class TestContentHeuristics:
    """Tests for content-based detection."""

    def test_detect_csv(self, detector: FileTypeDetector) -> None:
        data = make_csv_bytes()
        result = detector.detect("data.csv", data)
        assert result.detected_type == "csv"
        assert result.method in ("heuristic", "extension")

    def test_detect_csv_without_extension(self, detector: FileTypeDetector) -> None:
        data = make_csv_bytes()
        result = detector.detect("unknown_file", data)
        assert result.detected_type == "csv"
        assert result.method == "heuristic"

    def test_detect_json(self, detector: FileTypeDetector) -> None:
        data = make_json_bytes()
        result = detector.detect("metadata.json", data)
        assert result.detected_type == "json"
        assert result.method in ("content", "extension")

    def test_detect_json_array(self, detector: FileTypeDetector) -> None:
        data = json.dumps([1, 2, 3]).encode()
        result = detector.detect("data.json", data)
        assert result.detected_type == "json"

    def test_detect_tsv_as_csv(self, detector: FileTypeDetector) -> None:
        data = b"col1\tcol2\tcol3\nval1\tval2\tval3\n"
        result = detector.detect("data.tsv", data)
        assert result.detected_type == "csv"


class TestExtensionFallback:
    """Tests for extension-based fallback."""

    def test_extension_fallback_nii_gz(self, detector: FileTypeDetector) -> None:
        # Empty content, only extension
        result = detector.detect("brain.nii.gz", b"\x00" * 10)
        assert result.detected_type == "nifti"
        assert result.method == "extension"

    def test_extension_fallback_dcm(self, detector: FileTypeDetector) -> None:
        result = detector.detect("image.dcm", b"\x00" * 10)
        assert result.detected_type == "dicom"
        assert result.method == "extension"


class TestUnknownFormat:
    """Tests for unknown/unrecognized formats."""

    def test_unknown_binary(self, detector: FileTypeDetector) -> None:
        result = detector.detect("mystery.xyz", b"\xde\xad\xbe\xef" * 100)
        assert result.detected_type == "unknown"

    def test_empty_file(self, detector: FileTypeDetector) -> None:
        result = detector.detect("empty.txt", b"")
        assert result.detected_type == "unknown"
