"""Tests for the validation engine."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dataset_platform.ingestion.validation.validator import FileValidator
from dataset_platform.tests.conftest import make_csv_bytes, make_dicom_bytes, make_json_bytes


@pytest.fixture()
def validator() -> FileValidator:
    return FileValidator()


class TestNonEmptyCheck:
    def test_empty_file_fails(self, validator: FileValidator) -> None:
        result = validator.validate(None, b"", "csv", {})
        non_empty = next(c for c in result.checks if c.name == "non_empty")
        assert not non_empty.passed

    def test_non_empty_file_passes(self, validator: FileValidator) -> None:
        result = validator.validate(None, b"data", "csv", {})
        non_empty = next(c for c in result.checks if c.name == "non_empty")
        assert non_empty.passed


class TestSizeCheck:
    def test_within_limits(self, validator: FileValidator) -> None:
        result = validator.validate(None, b"x" * 100, "csv", {})
        size_check = next(c for c in result.checks if c.name == "size_limit")
        assert size_check.passed

    def test_exceeds_limit(self) -> None:
        small_validator = FileValidator(max_size=10)
        result = small_validator.validate(None, b"x" * 20, "csv", {})
        size_check = next(c for c in result.checks if c.name == "size_limit")
        assert not size_check.passed


class TestEncodingCheck:
    def test_valid_utf8(self, validator: FileValidator) -> None:
        result = validator.validate(None, "hello".encode("utf-8"), "csv", {})
        enc = next(c for c in result.checks if c.name == "encoding")
        assert enc.passed

    def test_binary_format_skips(self, validator: FileValidator) -> None:
        result = validator.validate(None, b"\x00\x01\x02", "dicom", {})
        enc = next(c for c in result.checks if c.name == "encoding")
        assert enc.passed  # Skipped for binary formats


class TestIntegrityCheck:
    def test_valid_csv_integrity(self, validator: FileValidator) -> None:
        data = make_csv_bytes()
        result = validator.validate(None, data, "csv", {})
        integrity = next(c for c in result.checks if c.name == "integrity")
        assert integrity.passed

    def test_valid_json_integrity(self, validator: FileValidator) -> None:
        data = make_json_bytes()
        result = validator.validate(None, data, "json", {})
        integrity = next(c for c in result.checks if c.name == "integrity")
        assert integrity.passed

    def test_invalid_json_fails(self, validator: FileValidator) -> None:
        result = validator.validate(None, b"{broken json", "json", {})
        integrity = next(c for c in result.checks if c.name == "integrity")
        assert not integrity.passed

    def test_dicom_magic_passes(self, validator: FileValidator) -> None:
        data = make_dicom_bytes()
        result = validator.validate(None, data, "dicom", {})
        integrity = next(c for c in result.checks if c.name == "integrity")
        assert integrity.passed


class TestRequiredMetadata:
    def test_csv_missing_metadata(self, validator: FileValidator) -> None:
        data = make_csv_bytes()
        result = validator.validate(None, data, "csv", {})
        required_checks = [c for c in result.checks if c.name.startswith("required_")]
        failed = [c for c in required_checks if not c.passed]
        assert len(failed) > 0  # Missing column_names, row_count

    def test_csv_with_metadata(self, validator: FileValidator) -> None:
        data = make_csv_bytes()
        meta = {"column_names": ["a", "b"], "row_count": 10}
        result = validator.validate(None, data, "csv", meta)
        required_checks = [c for c in result.checks if c.name.startswith("required_")]
        assert all(c.passed for c in required_checks)


class TestOverallResult:
    def test_all_pass_with_valid_csv(self, validator: FileValidator) -> None:
        data = make_csv_bytes()
        meta = {"column_names": ["a"], "row_count": 5}
        result = validator.validate(None, data, "csv", meta)
        assert result.passed
        assert "All checks passed" in result.summary

    def test_fails_on_empty(self, validator: FileValidator) -> None:
        result = validator.validate(None, b"", "csv", {})
        assert not result.passed
