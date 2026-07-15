"""Leakage-safe preprocessing with explicit, allowlisted imputation only."""

from __future__ import annotations

from typing import Any

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def build_preprocessor(frame: pd.DataFrame, allowed_nulls: dict[str, dict[str, Any]] | None = None) -> ColumnTransformer:
    """Build a transformer; only config-allowlisted columns receive imputation."""
    null_config = allowed_nulls or {}
    numeric = frame.select_dtypes(include=["number", "bool"]).columns.tolist()
    categorical = [column for column in frame.columns if column not in numeric]
    allowed_numeric = [column for column in numeric if column in null_config]
    required_numeric = [column for column in numeric if column not in null_config]
    allowed_categorical = [column for column in categorical if column in null_config]
    required_categorical = [column for column in categorical if column not in null_config]
    transformers: list[tuple[str, Pipeline, list[str]]] = []
    if required_numeric:
        transformers.append(("numeric", Pipeline([("scale", StandardScaler())]), required_numeric))
    if allowed_numeric:
        transformers.append(("nullable_numeric", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), allowed_numeric))
    if required_categorical:
        transformers.append(("categorical", Pipeline([("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), required_categorical))
    if allowed_categorical:
        transformers.append(("nullable_categorical", Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), allowed_categorical))
    return ColumnTransformer(transformers=transformers, remainder="drop")
