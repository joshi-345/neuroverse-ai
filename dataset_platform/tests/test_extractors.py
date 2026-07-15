"""Tests for metadata extractors (CSV and JSON).

DICOM, NIfTI, and EDF extractors require real library-parseable files,
so we test their safe_extract fallback and the CSV/JSON extractors
with synthetic data.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dataset_platform.ingestion.extractors.base import build_default_registry
from dataset_platform.ingestion.extractors.csv_extractor import CsvExtractor
from dataset_platform.ingestion.extractors.json_extractor import JsonExtractor
from dataset_platform.tests.conftest import make_csv_bytes, make_json_bytes


class TestCsvExtractor:
    def test_extract_basic_csv(self, tmp_path: Path) -> None:
        data = make_csv_bytes(rows=5)
        file_path = tmp_path / "test.csv"
        file_path.write_bytes(data)

        extractor = CsvExtractor()
        meta = extractor.extract(file_path)

        assert meta["row_count"] == 5
        assert meta["column_count"] == 4
        assert "patient_id" in meta["column_names"]
        assert meta["encoding"] in ("utf-8", "ascii")  # chardet may report ascii for pure-ASCII
        assert meta["delimiter"] == ","

    def test_extract_from_payload(self) -> None:
        data = make_csv_bytes(rows=3)
        extractor = CsvExtractor()
        meta = extractor.extract(Path("dummy.csv"), payload=data)

        assert meta["row_count"] == 3
        assert len(meta["columns"]) == 4

    def test_type_inference_integer(self, tmp_path: Path) -> None:
        data = b"id,value\n1,100\n2,200\n3,300\n"
        file_path = tmp_path / "ints.csv"
        file_path.write_bytes(data)

        extractor = CsvExtractor()
        meta = extractor.extract(file_path)

        id_col = next(c for c in meta["columns"] if c["name"] == "id")
        assert id_col["inferred_type"] == "integer"

    def test_missing_value_detection(self, tmp_path: Path) -> None:
        data = b"a,b\n1,\n2,x\n3,\n"
        file_path = tmp_path / "missing.csv"
        file_path.write_bytes(data)

        extractor = CsvExtractor()
        meta = extractor.extract(file_path)

        b_col = next(c for c in meta["columns"] if c["name"] == "b")
        assert b_col["missing_count"] == 2

    def test_empty_csv(self) -> None:
        extractor = CsvExtractor()
        meta = extractor.extract(Path("empty.csv"), payload=b"")
        assert meta["row_count"] == 0


class TestJsonExtractor:
    def test_extract_dict(self) -> None:
        data = make_json_bytes()
        extractor = JsonExtractor()
        meta = extractor.extract(Path("test.json"), payload=data)

        assert meta["root_type"] == "dict"
        assert "subject" in meta["keys"]
        assert meta["key_count"] == 4
        assert meta["valid"] is True

    def test_extract_array(self) -> None:
        data = json.dumps([{"id": 1}, {"id": 2}]).encode()
        extractor = JsonExtractor()
        meta = extractor.extract(Path("array.json"), payload=data)

        assert meta["root_type"] == "list"
        assert meta["array_length"] == 2

    def test_nested_depth(self) -> None:
        data = json.dumps({"a": {"b": {"c": {"d": 1}}}}).encode()
        extractor = JsonExtractor()
        meta = extractor.extract(Path("nested.json"), payload=data)

        assert meta["nested_depth"] >= 4

    def test_schema_inference(self) -> None:
        data = json.dumps({"name": "test", "count": 42, "active": True}).encode()
        extractor = JsonExtractor()
        meta = extractor.extract(Path("schema.json"), payload=data)

        schema = meta["schema"]
        assert schema["properties"]["name"]["type"] == "string"
        assert schema["properties"]["count"]["type"] == "integer"
        assert schema["properties"]["active"]["type"] == "boolean"


class TestExtractorRegistry:
    def test_default_registry_has_all_types(self) -> None:
        registry = build_default_registry()
        expected = {"dicom", "nifti", "edf", "csv", "json"}
        assert set(registry.supported_types()) == expected

    def test_unknown_type_returns_none(self) -> None:
        registry = build_default_registry()
        assert registry.get("xlsx") is None

    def test_safe_extract_handles_errors(self) -> None:
        registry = build_default_registry()
        extractor = registry.get("csv")
        assert extractor is not None
        result = extractor.safe_extract(Path("nonexistent.csv"))
        assert "error" in result
