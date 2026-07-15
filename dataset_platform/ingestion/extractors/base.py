"""Base extractor and registry for format-specific metadata extraction."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class BaseExtractor(ABC):
    """Abstract base class for all metadata extractors.

    Subclasses implement ``extract`` for a specific file format and
    register themselves via ``ExtractorRegistry``.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable extractor name (e.g. ``'dicom'``)."""

    @abstractmethod
    def extract(self, file_path: Path, payload: bytes | None = None) -> dict[str, Any]:
        """Extract metadata from the given file.

        Parameters
        ----------
        file_path:
            On-disk path to the file.
        payload:
            Optionally the raw bytes (avoids re-reading small files).

        Returns
        -------
        dict
            Flat or nested metadata dictionary stored in JSONB.
        """

    def safe_extract(self, file_path: Path, payload: bytes | None = None) -> dict[str, Any]:
        """Wrapper that catches errors and returns partial metadata."""
        try:
            return self.extract(file_path, payload)
        except Exception as exc:
            return {
                "extractor": self.name,
                "error": str(exc),
                "partial": True,
            }


class ExtractorRegistry:
    """Maps file types to their corresponding extractor instances."""

    def __init__(self) -> None:
        self._extractors: dict[str, BaseExtractor] = {}

    def register(self, file_type: str, extractor: BaseExtractor) -> None:
        self._extractors[file_type] = extractor

    def get(self, file_type: str) -> BaseExtractor | None:
        return self._extractors.get(file_type)

    def supported_types(self) -> list[str]:
        return list(self._extractors.keys())


def build_default_registry() -> ExtractorRegistry:
    """Construct the registry with all built-in extractors."""
    from dataset_platform.ingestion.extractors.csv_extractor import CsvExtractor
    from dataset_platform.ingestion.extractors.dicom_extractor import DicomExtractor
    from dataset_platform.ingestion.extractors.edf_extractor import EdfExtractor
    from dataset_platform.ingestion.extractors.json_extractor import JsonExtractor
    from dataset_platform.ingestion.extractors.nifti_extractor import NiftiExtractor

    registry = ExtractorRegistry()
    registry.register("dicom", DicomExtractor())
    registry.register("nifti", NiftiExtractor())
    registry.register("edf", EdfExtractor())
    registry.register("csv", CsvExtractor())
    registry.register("json", JsonExtractor())
    return registry
