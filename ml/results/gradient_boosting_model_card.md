# gradient_boosting baseline

**Prediction:** Configured binary research outcome (`target_column` in run config).

**Intended use:** Reproducible research decision-support benchmark with clinician review.

**Limitations:** Synthetic/demo verification is not clinical validation; performance may not generalize across sites, cohorts, or time.

**Validated population:** None. Validation must be performed on an approved, representative study cohort.

**Hyperparameters:** `{"colsample_bytree": 0.8, "eval_metric": "logloss", "learning_rate": 0.05, "max_depth": 3, "min_child_weight": 10, "n_estimators": 150, "n_jobs": 1, "subsample": 0.8, "tree_method": "hist"}`.

**Data validation:** Configurable permitted nulls and feature ranges are in `ml/configs/baseline.json`.

**Allowlisted null handling:** `{"moca_score": {"reason": "May be unavailable at a research encounter", "strategy": "median"}}`.

**Entity split rule:** Entities are stratified using their ever-positive outcome; all records for an entity stay in one split.

**Safety notice:** This is a research/decision-support baseline, not a standalone diagnostic tool.
