"""Strict tabular data validation and reproducible, entity-safe splitting."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from sklearn.model_selection import train_test_split


class DataValidationError(ValueError):
    """Raised when a training dataset violates the clinical data contract."""


@dataclass(frozen=True)
class DatasetSplit:
    """Feature/label partitions and class prevalence recorded for auditability."""

    x_train: pd.DataFrame
    x_validation: pd.DataFrame
    x_test: pd.DataFrame
    y_train: pd.Series
    y_validation: pd.Series
    y_test: pd.Series
    class_balance: dict[str, float]


def load_csv(path: str | Path) -> pd.DataFrame:
    """Load a CSV dataset, failing with a clear message for missing/empty input."""
    source = Path(path)
    if not source.is_file():
        raise DataValidationError(f"Training CSV does not exist: {source}")
    frame = pd.read_csv(source)
    if frame.empty:
        raise DataValidationError("Training CSV contains no rows")
    return frame


def _validate_nulls(frame: pd.DataFrame, allowed_nulls: dict[str, dict[str, Any]]) -> None:
    """Reject nulls except for explicitly configured fields with a strategy."""
    for column in frame.columns:
        null_rows = frame.index[frame[column].isna()].tolist()
        if not null_rows:
            continue
        if column in allowed_nulls and allowed_nulls[column].get("strategy") in {"median", "most_frequent"}:
            continue
        preview = null_rows[:10]
        raise DataValidationError(
            f"Unexpected nulls in column '{column}': {len(null_rows)} rows; indexes={preview}. "
            "Add an explicit allowed_nulls strategy in config to permit imputation."
        )


def _validate_ranges(frame: pd.DataFrame, feature_ranges: dict[str, dict[str, Any]]) -> None:
    """Validate clinician-auditable numeric bounds and categorical memberships."""
    for column, rules in feature_ranges.items():
        if column not in frame:
            continue
        values = frame[column].dropna()
        if "allowed_values" in rules:
            invalid = values[~values.isin(rules["allowed_values"])]
            if not invalid.empty:
                raise DataValidationError(
                    f"Out-of-range value for '{column}' at index {invalid.index[0]}: {invalid.iloc[0]!r}; "
                    f"allowed values={rules['allowed_values']}"
                )
        for bound in ("min", "max"):
            if bound in rules:
                invalid = values[values < rules[bound]] if bound == "min" else values[values > rules[bound]]
                if not invalid.empty:
                    relation = ">=" if bound == "min" else "<="
                    raise DataValidationError(
                        f"Out-of-range value for '{column}' at index {invalid.index[0]}: {invalid.iloc[0]!r}; "
                        f"expected {relation} {rules[bound]}"
                    )


def validate_dataset(
    frame: pd.DataFrame,
    target_column: str,
    entity_column: str | None,
    validation_config: dict[str, Any] | None = None,
) -> None:
    """Validate target, leakage, null policy, and configured clinical ranges."""
    validation_config = validation_config or {}
    if target_column not in frame:
        raise DataValidationError(f"Target column '{target_column}' is missing")
    if entity_column and entity_column not in frame:
        raise DataValidationError(f"Entity column '{entity_column}' is missing")
    if frame.columns.duplicated().any():
        raise DataValidationError("Dataset contains duplicate column names")
    _validate_nulls(frame, validation_config.get("allowed_nulls", {}))
    labels = set(frame[target_column].unique())
    if not labels.issubset({0, 1, False, True}) or len(labels) != 2:
        raise DataValidationError("This baseline requires a binary 0/1 target with both classes present")
    leakage_names = {"outcome", "outcome_date", "label", "target", "diagnosis_after_index"}
    found = [column for column in frame.columns if column.lower() in leakage_names and column != target_column]
    if found:
        raise DataValidationError(f"Potential label-leakage columns require removal/approval: {found}")
    _validate_ranges(frame, validation_config.get("feature_ranges", {}))


def _stratified_entity_frames(
    frame: pd.DataFrame, target_column: str, entity_column: str, random_seed: int, test_size: float, validation_size: float
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split whole entities using their *ever-positive* outcome for stratification."""
    entity_labels = frame.groupby(entity_column, sort=False)[target_column].max().astype(int)
    entities = entity_labels.index.to_numpy()
    train_entities, test_entities = train_test_split(entities, test_size=test_size, stratify=entity_labels.to_numpy(), random_state=random_seed)
    remaining_labels = entity_labels.loc[train_entities]
    validation_fraction = validation_size / (1 - test_size)
    train_entities, validation_entities = train_test_split(
        train_entities, test_size=validation_fraction, stratify=remaining_labels.to_numpy(), random_state=random_seed + 1
    )
    return (
        frame[frame[entity_column].isin(train_entities)],
        frame[frame[entity_column].isin(validation_entities)],
        frame[frame[entity_column].isin(test_entities)],
    )


def split_dataset(
    frame: pd.DataFrame,
    target_column: str,
    entity_column: str | None,
    random_seed: int,
    test_size: float,
    validation_size: float,
    validation_config: dict[str, Any] | None = None,
) -> DatasetSplit:
    """Create stratified splits; entities use an explicit ever-positive rule."""
    validate_dataset(frame, target_column, entity_column, validation_config)
    if entity_column:
        try:
            train_frame, validation_frame, test_frame = _stratified_entity_frames(
                frame, target_column, entity_column, random_seed, test_size, validation_size
            )
        except ValueError as exc:
            raise DataValidationError(
                "Entity-level stratification needs enough positive and negative entities for train/validation/test"
            ) from exc
    else:
        remaining, test_frame = train_test_split(frame, test_size=test_size, stratify=frame[target_column], random_state=random_seed)
        train_frame, validation_frame = train_test_split(
            remaining, test_size=validation_size / (1 - test_size), stratify=remaining[target_column], random_state=random_seed + 1
        )
    features = [column for column in frame.columns if column not in {target_column, entity_column}]
    balances = {"overall": float(frame[target_column].mean()), "train": float(train_frame[target_column].mean()),
                "validation": float(validation_frame[target_column].mean()), "test": float(test_frame[target_column].mean())}
    return DatasetSplit(train_frame[features], validation_frame[features], test_frame[features], train_frame[target_column].astype(int),
                        validation_frame[target_column].astype(int), test_frame[target_column].astype(int), balances)
