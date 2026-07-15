# ridge_logistic baseline

**Prediction:** Configured binary research outcome (`target_column` in run config).

**Intended use:** Reproducible research decision-support benchmark with clinician review.

**Limitations:** Synthetic/demo verification is not clinical validation; performance may not generalize across sites, cohorts, or time.

**Validated population:** None. Validation must be performed on an approved, representative study cohort.

**Hyperparameters:** `{"C": 1.0, "class_weight": "balanced", "max_iter": 1000, "penalty": "l2", "solver": "liblinear"}`.

**Data validation:** Configurable permitted nulls and feature ranges are in `ml/configs/baseline.json`.

**Entity split rule:** Entities are stratified using their ever-positive outcome; all records for an entity stay in one split.

**Safety notice:** This is a research/decision-support baseline, not a standalone diagnostic tool.
