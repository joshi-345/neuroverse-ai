from __future__ import annotations

import json
from pathlib import Path

from train import create_synthetic_sample, run_training


def test_end_to_end_training_persists_expected_artifacts(tmp_path: Path) -> None:
    config = json.loads(Path("ml/configs/baseline.json").read_text(encoding="utf-8"))
    data_path = tmp_path / "synthetic.csv"
    create_synthetic_sample(data_path, config["random_seed"])
    metrics = run_training(data_path, config, "gradient_boosting", tmp_path)
    assert metrics["model"] == "gradient_boosting"
    assert "split_class_balance" in metrics
    assert (tmp_path / "gradient_boosting_metrics.json").is_file()
    assert (tmp_path / "gradient_boosting_model.joblib").is_file()
    assert (tmp_path / "results.jsonl").is_file()
