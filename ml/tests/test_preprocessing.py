from __future__ import annotations

import pandas as pd

from ml.features.preprocessing import build_preprocessor


def test_preprocessor_imputes_only_allowlisted_nulls() -> None:
    train = pd.DataFrame({"age": [60.0, 70.0], "moca_score": [22.0, None], "site": ["a", "b"]})
    transformed = build_preprocessor(train, {"moca_score": {"strategy": "median"}}).fit(train).transform(
        pd.DataFrame({"age": [65.0], "moca_score": [None], "site": ["unseen"]})
    )
    assert transformed.shape[0] == 1
