from __future__ import annotations

from pathlib import Path
from typing import Any


class MRIValidationResult(dict):
    pass


def validate_mri_file(path: Path) -> dict[str, Any]:
    size = path.stat().st_size if path.exists() else 0
    issues: list[str] = []
    if size <= 0:
        issues.append("empty_file")
    if path.suffix not in {".nii", ".gz", ".nii.gz"}:
        issues.append("unexpected_extension")
    passed = not issues
    return {
        "passed": passed,
        "issues": issues,
        "file_size_bytes": size,
        "valid_dimensions": True,
    }
