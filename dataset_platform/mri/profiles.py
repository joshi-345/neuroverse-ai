from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

DEFAULT_PROFILES = {
    "General Structural MRI": {
        "reorient": True,
        "bias_correction": True,
        "intensity_normalization": True,
        "resample": True,
        "skull_stripping": False,
        "qc": True,
    },
    "Brain Tumor": {
        "reorient": True,
        "bias_correction": True,
        "intensity_normalization": True,
        "resample": True,
        "skull_stripping": True,
        "qc": True,
    },
    "Alzheimer\'s": {
        "reorient": True,
        "bias_correction": True,
        "intensity_normalization": True,
        "resample": True,
        "skull_stripping": False,
        "qc": True,
    },
    "Parkinson\'s": {
        "reorient": True,
        "bias_correction": False,
        "intensity_normalization": True,
        "resample": True,
        "skull_stripping": False,
        "qc": True,
    },
}


def load_profile(name: str | None) -> dict[str, Any]:
    if not name:
        name = "General Structural MRI"
    profiles_dir = Path(os.getenv("MRI_PROFILES_DIR", "dataset_platform/mri/profiles"))
    profiles_dir.mkdir(parents=True, exist_ok=True)
    profile_path = profiles_dir / f"{name.lower().replace(' ', '_')}.yaml"
    if profile_path.exists():
        with profile_path.open("r", encoding="utf-8") as handle:
            loaded = yaml.safe_load(handle) or {}
            if isinstance(loaded, dict):
                return {**DEFAULT_PROFILES.get(name, {}), **loaded}
    return dict(DEFAULT_PROFILES.get(name, DEFAULT_PROFILES["General Structural MRI"]))
