"""NIfTI metadata extractor using ``nibabel``.

Extracts image dimensions, affine matrix, voxel sizes, data type,
orientation codes, and header fields.
"""

from __future__ import annotations

import gzip
import io
import tempfile
from pathlib import Path
from typing import Any

from dataset_platform.ingestion.extractors.base import BaseExtractor


class NiftiExtractor(BaseExtractor):
    """Extract metadata from NIfTI (.nii / .nii.gz) files."""

    @property
    def name(self) -> str:
        return "nifti"

    def extract(self, file_path: Path, payload: bytes | None = None) -> dict[str, Any]:
        import nibabel as nib
        import numpy as np

        if payload is not None:
            # nibabel needs a file-like or path — write to temp
            suffix = ".nii.gz" if payload[:2] == b"\x1f\x8b" else ".nii"
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                tmp.write(payload)
                tmp.flush()
                img = nib.load(tmp.name)
        else:
            img = nib.load(str(file_path))

        header = img.header
        affine = img.affine

        # Orientation codes
        try:
            orientation = nib.aff2axcodes(affine)
            orientation_str = "".join(orientation)
        except Exception:
            orientation_str = "unknown"

        meta: dict[str, Any] = {
            "dimensions": list(img.shape),
            "ndim": len(img.shape),
            "voxel_sizes": [float(v) for v in header.get_zooms()],
            "data_type": str(header.get_data_dtype()),
            "affine_matrix": affine.tolist() if isinstance(affine, np.ndarray) else affine,
            "orientation": orientation_str,
            "header_size": int(header.get("sizeof_hdr", 0)),
            "description": str(header.get("descrip", b"")).strip(),
            "qform_code": int(header.get("qform_code", 0)),
            "sform_code": int(header.get("sform_code", 0)),
            "xyzt_units": int(header.get("xyzt_units", 0)),
            "intent_code": int(header.get("intent_code", 0)),
            "compressed": str(file_path).endswith(".gz") or (payload is not None and payload[:2] == b"\x1f\x8b"),
        }

        # Total voxels
        if img.shape:
            total_voxels = 1
            for d in img.shape:
                total_voxels *= d
            meta["total_voxels"] = total_voxels

        return meta
