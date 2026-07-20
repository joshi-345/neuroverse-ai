# Classical ML Baseline Plan

## What the repository specifies

- `docs/Medical_AI_Architecture.md` describes feature engineering, experiment
  tracking, model registry, explainability, and a clinical decision-support
  layer.
- `docs/Volume2_Research_and_Data_Foundation.md` requires reproducibility,
  calibration, explainability, human review, and explicitly limits outputs to
  research/decision support rather than autonomous diagnosis.
- The implemented clinical importer accepts tabular CSV data and stores a
  schema, but no licensed real training dataset is bundled; synthetic data is
  used for verification.
- The MRI AD pipeline is implemented end to end for synthetic validation via
  Phase 4/5/6 services and API endpoints.

## Explicit assumptions and safety boundary

The first implementation is a **generic, configurable binary tabular risk
classification baseline**. The operator must supply `target_column` and,
where available, `entity_column` (for patient-level splitting). A clinical
owner must approve the target semantics, prediction horizon, eligible cohort,
feature availability at inference time, and the operating threshold before
real clinical use. The bundled synthetic data exists solely for verification.

The default configured threshold is `0.20`, intentionally making recall more
important than the arbitrary 0.50 probability cutoff. It is a software default
for the synthetic demonstration, not a clinically validated threshold.

## Implementation structure

- `ml/data/`: CSV loading, strict validation, and stratified/group-aware splits.
- `ml/features/`: sklearn `ColumnTransformer` preprocessing.
- `ml/models/`: config-driven logistic regression, elastic net, decision tree,
  random forest, and gradient boosting baselines.
- `ml/evaluation/`: discrimination, calibration, threshold metrics, confusion
  matrices, and permutation importance.
- `ml/tests/`: validation, split/leakage, preprocessing, and metric tests.
- `train.py`: end-to-end CLI, metrics/results log, and model-card output.

No neural-network code is included.
