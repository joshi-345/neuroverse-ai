from __future__ import annotations

from typing import Any

from dataset_platform.models.dataset import Dataset


class DatasetValidator:
    def validate_dataset(self, dataset: Dataset) -> dict[str, Any]:
        issues: list[str] = []
        if not dataset.name:
            issues.append("Dataset name is required")
        if not dataset.modality:
            issues.append("Modality is required")
        if not dataset.license:
            issues.append("License is required")
        if not dataset.dataset_type:
            issues.append("Dataset type is required")

        passed = len(issues) == 0
        summary = "Validation passed" if passed else f"Validation failed: {'; '.join(issues)}"

        return {
            "passed": passed,
            "summary": summary,
            "issues": issues,
            "dataset_id": str(dataset.id),
        }
