"""Config-driven entry point for NeuroVerse classical ML baselines."""

from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from joblib import dump
from sklearn.pipeline import Pipeline

from ml.data.dataset import load_csv, split_dataset
from ml.evaluation.metrics import evaluate_binary_classifier, permutation_feature_importance
from ml.features.preprocessing import build_preprocessor
from ml.models.factory import build_estimator


def create_synthetic_sample(path: Path, seed: int) -> None:
    """Create a deterministic, non-clinical verification dataset."""
    generator = np.random.default_rng(seed)
    count = 240
    age = generator.normal(67, 9, count).clip(40, 90)
    moca = generator.normal(24, 4, count).clip(0, 30)
    hippocampal_volume = generator.normal(6.2, 0.8, count).clip(3, 9)
    score = -2.0 + 0.07 * (age - 60) - 0.18 * (moca - 24) - 0.9 * (hippocampal_volume - 6)
    labels = generator.binomial(1, 1 / (1 + np.exp(-score)))
    pd.DataFrame({"patient_id": [f"synthetic-{index:03d}" for index in range(count)], "age": age, "moca_score": moca,
                  "hippocampal_volume": hippocampal_volume, "apoe4_carrier": generator.choice(["yes", "no"], count),
                  "progression_within_horizon": labels}).to_csv(path, index=False)


def run_training(data_path: Path, config: dict[str, Any], model_name: str, output_dir: Path) -> dict[str, Any]:
    """Train one configured model and persist metrics, importance, and model card."""
    frame = load_csv(data_path)
    validation_config = config.get("validation", {})
    split = split_dataset(frame, config["target_column"], config.get("entity_column"), config["random_seed"], config["test_size"], config["validation_size"], validation_config)
    pipeline = Pipeline([("preprocess", build_preprocessor(split.x_train, validation_config.get("allowed_nulls"))), ("model", build_estimator(model_name, config["models"][model_name], config["random_seed"]))])
    started = time.perf_counter()
    pipeline.fit(split.x_train, split.y_train)
    duration = time.perf_counter() - started
    probabilities = pipeline.predict_proba(split.x_test)[:, 1]
    metrics = evaluate_binary_classifier(split.y_test.to_numpy(), probabilities, config["decision_threshold"])
    metrics.update({"model": model_name, "training_seconds": duration, "timestamp": datetime.now(UTC).isoformat(), "config": config["models"][model_name], "validation_policy": validation_config, "split_class_balance": split.class_balance,
                    "feature_importance": permutation_feature_importance(pipeline, split.x_test, split.y_test, config["random_seed"])})
    output_dir.mkdir(parents=True, exist_ok=True)
    dump(pipeline, output_dir / f"{model_name}_model.joblib")
    (output_dir / f"{model_name}_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    results_path = output_dir / "results.jsonl"
    with results_path.open("a", encoding="utf-8") as results_file:
        results_file.write(json.dumps({key: value for key, value in metrics.items() if key != "feature_importance"}) + "\n")
    (output_dir / f"{model_name}_model_card.md").write_text(
        f"# {model_name} baseline\n\n"
        "**Prediction:** Configured binary research outcome (`target_column` in run config).\n\n"
        "**Intended use:** Reproducible research decision-support benchmark with clinician review.\n\n"
        "**Limitations:** Synthetic/demo verification is not clinical validation; performance may not generalize across sites, cohorts, or time.\n\n"
        "**Validated population:** None. Validation must be performed on an approved, representative study cohort.\n\n"
        f"**Hyperparameters:** `{json.dumps(config['models'][model_name], sort_keys=True)}`.\n\n"
        "**Data validation:** Configurable permitted nulls and feature ranges are in `ml/configs/baseline.json`.\n\n"
        f"**Allowlisted null handling:** `{json.dumps(validation_config.get('allowed_nulls', {}), sort_keys=True)}`.\n\n"
        "**Entity split rule:** Entities are stratified using their ever-positive outcome; all records for an entity stay in one split.\n\n"
        "**Safety notice:** This is a research/decision-support baseline, not a standalone diagnostic tool.\n",
        encoding="utf-8",
    )
    return metrics


def main() -> None:
    """Parse CLI configuration and train one selected baseline."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("ml/configs/baseline.json"))
    parser.add_argument("--data", type=Path, default=None)
    parser.add_argument("--model", default="logistic_regression")
    parser.add_argument("--output-dir", type=Path, default=Path("ml/results"))
    arguments = parser.parse_args()
    config = json.loads(arguments.config.read_text(encoding="utf-8"))
    if arguments.model not in config["models"]:
        raise ValueError(f"Model '{arguments.model}' has no configuration")
    data_path = arguments.data or arguments.output_dir / "synthetic_clinical_baseline.csv"
    if not data_path.exists():
        data_path.parent.mkdir(parents=True, exist_ok=True)
        create_synthetic_sample(data_path, config["random_seed"])
    metrics = run_training(data_path, config, arguments.model, arguments.output_dir)
    print(json.dumps({key: metrics[key] for key in ("model", "roc_auc", "pr_auc", "precision", "recall", "f1", "training_seconds")}, indent=2))


if __name__ == "__main__":
    main()
