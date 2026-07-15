"""Configurable sklearn model definitions."""

from __future__ import annotations

from typing import Any

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier


def build_estimator(model_name: str, parameters: dict[str, Any], random_seed: int):
    """Return the configured estimator; all tunable values come from config."""
    params = {**parameters, "random_state": random_seed}
    factories = {
        "logistic_regression": LogisticRegression,
        "ridge_logistic": LogisticRegression,
        "lasso_logistic": LogisticRegression,
        "elastic_net_logistic": LogisticRegression,
        "decision_tree": DecisionTreeClassifier,
        "random_forest": RandomForestClassifier,
        "gradient_boosting": XGBClassifier,
    }
    if model_name not in factories:
        raise ValueError(f"Unsupported model '{model_name}'")
    return factories[model_name](**params)
