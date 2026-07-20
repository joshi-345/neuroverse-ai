"""Example runner for Phase 5 explainability output generation."""

from __future__ import annotations

import json
from pathlib import Path

import nibabel as nib
import numpy as np

from dataset_platform.mri_ad.phase5.explainability import Phase5ExplainabilityService


def create_synthetic_mri(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image = np.zeros((64, 64, 32), dtype=np.float32)
    image[18:46, 20:44, 10:22] = 140.0
    image += np.random.default_rng(1234).normal(0.0, 4.0, image.shape).astype(np.float32)
    image = np.clip(image, 0.0, 255.0)
    nib.save(nib.Nifti1Image(image, np.eye(4)), str(path))


def main() -> None:
    output_dir = Path("dataset_platform/mri_ad/phase5/example_output")
    output_dir.mkdir(parents=True, exist_ok=True)

    input_path = output_dir / "example_input.nii"
    create_synthetic_mri(input_path)

    service = Phase5ExplainabilityService(storage_dir=str(output_dir))
    report = service.explain(input_path, subject_id="example-subject", session_id="example-session")

    output_json = output_dir / "example_output.json"
    output_json.write_text(json.dumps(report.model_dump(), indent=2))

    print(f"Example JSON written to: {output_json}")
    print(f"Overlay image written to: {report.overlay_image_path}")
    print(f"Segmentation written to: {report.segmentation_path}")


if __name__ == "__main__":
    main()
