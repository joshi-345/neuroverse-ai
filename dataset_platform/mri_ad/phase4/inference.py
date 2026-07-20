from __future__ import annotations

import os
from pathlib import Path

import nibabel as nib
import numpy as np

from dataset_platform.mri_ad.phase3.model import HippocampusSegmenter


class Phase4InferenceService:
    def __init__(self, model_path: str | None = None, storage_dir: str | None = None) -> None:
        self.model_path = model_path
        self.storage_dir = Path(storage_dir or "phase4_output")
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.segmenter = HippocampusSegmenter()

    def infer(self, image_path: Path, subject_id: str, session_id: str | None = None) -> dict[str, str | dict[str, float]]:
        image = nib.load(str(image_path))
        array = np.asarray(image.get_fdata(dtype=np.float32), dtype=np.float32)
        segmentation = self.segmenter.predict(array)

        out_name = f"{subject_id}_{session_id or 'session'}_seg.nii.gz"
        out_path = self.storage_dir / out_name
        nib.save(nib.Nifti1Image(segmentation.astype(np.uint8), image.affine), str(out_path))

        quality = {
            "volume_fraction": float(np.mean(segmentation)),
            "nonzero_voxels": int(segmentation.sum()),
        }
        return {
            "subject_id": subject_id,
            "session_id": session_id,
            "modality": "MRI",
            "segmentation_path": str(out_path),
            "quality": quality,
        }
