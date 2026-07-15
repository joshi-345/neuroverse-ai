"""JSON metadata extractor.

Extracts top-level keys, nested structure depth, value types, array
lengths, and basic JSON Schema inference.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from dataset_platform.ingestion.extractors.base import BaseExtractor


class JsonExtractor(BaseExtractor):
    """Extract metadata from JSON files."""

    @property
    def name(self) -> str:
        return "json"

    def extract(self, file_path: Path, payload: bytes | None = None) -> dict[str, Any]:
        if payload is not None:
            raw = payload
        else:
            raw = file_path.read_bytes()

        text = raw.decode("utf-8", errors="replace").lstrip("\ufeff")
        parsed = json.loads(text)

        root_type = type(parsed).__name__
        meta: dict[str, Any] = {
            "root_type": root_type,
            "size_bytes": len(raw),
            "valid": True,
        }

        if isinstance(parsed, dict):
            meta["keys"] = list(parsed.keys())
            meta["key_count"] = len(parsed)
            meta["key_types"] = {k: type(v).__name__ for k, v in parsed.items()}
            meta["nested_depth"] = self._max_depth(parsed)
            meta["schema"] = self._infer_schema(parsed)
        elif isinstance(parsed, list):
            meta["array_length"] = len(parsed)
            if parsed and isinstance(parsed[0], dict):
                meta["keys"] = list(parsed[0].keys())
                meta["key_count"] = len(parsed[0])
                meta["schema"] = self._infer_schema(parsed[0])
            meta["nested_depth"] = self._max_depth(parsed)
        else:
            meta["value_type"] = root_type

        return meta

    @staticmethod
    def _max_depth(obj: Any, current: int = 1) -> int:
        """Calculate maximum nesting depth."""
        if isinstance(obj, dict):
            if not obj:
                return current
            return max(JsonExtractor._max_depth(v, current + 1) for v in obj.values())
        if isinstance(obj, list):
            if not obj:
                return current
            return max(JsonExtractor._max_depth(item, current + 1) for item in obj[:50])
        return current

    @staticmethod
    def _infer_schema(obj: dict[str, Any]) -> dict[str, Any]:
        """Basic JSON Schema inference for a dict object."""
        schema: dict[str, Any] = {"type": "object", "properties": {}}
        for key, value in obj.items():
            if isinstance(value, str):
                schema["properties"][key] = {"type": "string"}
            elif isinstance(value, bool):
                schema["properties"][key] = {"type": "boolean"}
            elif isinstance(value, int):
                schema["properties"][key] = {"type": "integer"}
            elif isinstance(value, float):
                schema["properties"][key] = {"type": "number"}
            elif isinstance(value, list):
                schema["properties"][key] = {
                    "type": "array",
                    "length": len(value),
                    "item_type": type(value[0]).__name__ if value else "unknown",
                }
            elif isinstance(value, dict):
                schema["properties"][key] = JsonExtractor._infer_schema(value)
            elif value is None:
                schema["properties"][key] = {"type": "null"}
        return schema
