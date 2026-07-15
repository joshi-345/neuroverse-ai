"""CSV metadata extractor.

Extracts column names, data types, missing value counts, row count,
detected encoding, and delimiter.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any

from dataset_platform.ingestion.extractors.base import BaseExtractor


class CsvExtractor(BaseExtractor):
    """Extract metadata from CSV / TSV files."""

    @property
    def name(self) -> str:
        return "csv"

    def extract(self, file_path: Path, payload: bytes | None = None) -> dict[str, Any]:
        if payload is not None:
            raw = payload
        else:
            raw = file_path.read_bytes()

        # ── Encoding detection ─────────────────────────────────────────
        encoding = "utf-8"
        try:
            import chardet
            result = chardet.detect(raw[:10_000])
            encoding = result.get("encoding") or "utf-8"
        except ImportError:
            pass

        text = raw.decode(encoding, errors="replace")

        # ── Dialect / delimiter detection ──────────────────────────────
        sample = text[:8192]
        try:
            dialect = csv.Sniffer().sniff(sample)
            delimiter = dialect.delimiter
        except csv.Error:
            delimiter = ","

        # ── Parse rows ─────────────────────────────────────────────────
        reader = csv.reader(io.StringIO(text), delimiter=delimiter)
        rows = list(reader)

        if not rows:
            return {"columns": [], "row_count": 0, "encoding": encoding, "delimiter": delimiter}

        header = rows[0]
        data_rows = rows[1:]
        row_count = len(data_rows)

        # ── Per-column analysis ────────────────────────────────────────
        columns: list[dict[str, Any]] = []
        for col_idx, col_name in enumerate(header):
            values = [row[col_idx] for row in data_rows if col_idx < len(row)]
            missing = sum(1 for v in values if v.strip() == "")
            inferred_type = self._infer_type(values)
            columns.append({
                "name": col_name,
                "inferred_type": inferred_type,
                "missing_count": missing,
                "missing_pct": round(missing / max(row_count, 1) * 100, 2),
                "sample_values": [v for v in values[:5] if v.strip()],
            })

        return {
            "column_names": header,
            "column_count": len(header),
            "columns": columns,
            "row_count": row_count,
            "encoding": encoding,
            "delimiter": delimiter,
            "size_bytes": len(raw),
        }

    @staticmethod
    def _infer_type(values: list[str]) -> str:
        """Simple type inference for a column."""
        non_empty = [v for v in values if v.strip()]
        if not non_empty:
            return "empty"

        # Check integer
        try:
            for v in non_empty[:100]:
                int(v)
            return "integer"
        except ValueError:
            pass

        # Check float
        try:
            for v in non_empty[:100]:
                float(v)
            return "float"
        except ValueError:
            pass

        # Check boolean
        bool_vals = {"true", "false", "yes", "no", "1", "0"}
        if all(v.lower() in bool_vals for v in non_empty[:100]):
            return "boolean"

        return "string"
