from __future__ import annotations

from pathlib import Path
from typing import List

import numpy as np

from dataset_platform.mri_ad.phase3.model import HippocampusSegmenter
from dataset_platform.mri_ad.synthetic import generate_synthetic_oasis_manifest


def load_images_from_manifest(manifest_dir: Path, subject_count: int = 2) -> tuple[List[np.ndarray], List[np.ndarray]]:
    manifest = generate_synthetic_oasis_manifest(manifest_dir, subject_count=subject_count, ad_ratio=0.5)
    images = []
    masks = []
    for entry in manifest.entries:
        img_path = manifest_dir / entry.image_path
        mask_path = manifest_dir / entry.label_path
        import nibabel as nib

        img = np.asarray(nib.load(str(img_path)).get_fdata(), dtype=np.float32)
        m = np.asarray(nib.load(str(mask_path)).get_fdata(), dtype=np.uint8)
        images.append(img)
        masks.append(m)
    return images, masks


def run_training(manifest_dir: Path, epochs: int = 1) -> None:
    images, masks = load_images_from_manifest(manifest_dir, subject_count=2)
    model = HippocampusSegmenter()
    model.train(images, masks, epochs=epochs)


if __name__ == "__main__":
    run_training(Path("./tmp_phase3_manifest"))
