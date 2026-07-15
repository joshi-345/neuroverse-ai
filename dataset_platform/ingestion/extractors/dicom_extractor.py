"""DICOM metadata extractor using ``pydicom``.

Extracts modality, study/series/SOP UIDs, manufacturer, institution,
acquisition parameters, image dimensions, pixel spacing, orientation,
and slice thickness.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from dataset_platform.ingestion.extractors.base import BaseExtractor


class DicomExtractor(BaseExtractor):
    """Extract metadata from DICOM (.dcm) files."""

    @property
    def name(self) -> str:
        return "dicom"

    def extract(self, file_path: Path, payload: bytes | None = None) -> dict[str, Any]:
        import pydicom

        if payload is not None:
            import io
            ds = pydicom.dcmread(io.BytesIO(payload), force=True)
        else:
            ds = pydicom.dcmread(str(file_path), force=True)

        def _get(tag: str, default: Any = None) -> Any:
            val = getattr(ds, tag, default)
            if val is default:
                return default
            # Convert pydicom sequences/multival to plain Python
            if hasattr(val, "original_string"):
                return str(val)
            if isinstance(val, (list, tuple)):
                return [str(v) for v in val]
            if hasattr(val, "value"):
                return str(val)
            return str(val) if val is not None else default

        meta: dict[str, Any] = {
            "modality": _get("Modality"),
            "study_instance_uid": _get("StudyInstanceUID"),
            "series_instance_uid": _get("SeriesInstanceUID"),
            "sop_instance_uid": _get("SOPInstanceUID"),
            "sop_class_uid": _get("SOPClassUID"),
            "manufacturer": _get("Manufacturer"),
            "institution_name": _get("InstitutionName"),
            "station_name": _get("StationName"),
            "study_description": _get("StudyDescription"),
            "series_description": _get("SeriesDescription"),
            "patient_id": _get("PatientID"),  # de-identified
            "study_date": _get("StudyDate"),
            "acquisition_date": _get("AcquisitionDate"),
            "rows": _get("Rows"),
            "columns": _get("Columns"),
            "bits_allocated": _get("BitsAllocated"),
            "bits_stored": _get("BitsStored"),
            "pixel_spacing": _get("PixelSpacing"),
            "image_orientation_patient": _get("ImageOrientationPatient"),
            "image_position_patient": _get("ImagePositionPatient"),
            "slice_thickness": _get("SliceThickness"),
            "spacing_between_slices": _get("SpacingBetweenSlices"),
            "repetition_time": _get("RepetitionTime"),
            "echo_time": _get("EchoTime"),
            "magnetic_field_strength": _get("MagneticFieldStrength"),
            "flip_angle": _get("FlipAngle"),
            "number_of_frames": _get("NumberOfFrames"),
            "transfer_syntax_uid": str(ds.file_meta.TransferSyntaxUID) if hasattr(ds, "file_meta") and hasattr(ds.file_meta, "TransferSyntaxUID") else None,
        }

        # Remove None values for cleaner JSONB storage
        return {k: v for k, v in meta.items() if v is not None}
