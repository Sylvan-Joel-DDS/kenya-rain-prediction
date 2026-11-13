"""Load the saved model and score feature rows; explain the main drivers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from kenya_rain.config import MODELS_DIR


def load_bundle(path: Path | None = None) -> dict[str, Any]:
    path = path or MODELS_DIR / "rain_model.joblib"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run `make train` first.")
    return joblib.load(path)


def predict_rain_probability(bundle: dict[str, Any], rows: pd.DataFrame) -> np.ndarray:
    feats = bundle["metadata"]["features"]
    return bundle["pipeline"].predict_proba(rows[["city", *feats]])[:, 1]


def top_factors(bundle: dict[str, Any], row: pd.DataFrame, k: int = 5) -> pd.DataFrame:
    """Main drivers for one row.

    Logistic regression: signed contribution (coefficient x scaled value) for this row.
    Tree models: global feature importance, with this row's value shown for context.
    """
    pipe = bundle["pipeline"]
    feats = bundle["metadata"]["features"]
    pre, clf = pipe.named_steps["pre"], pipe.named_steps["clf"]
    names = list(pre.get_feature_names_out())
    X = pre.transform(row[["city", *feats]])
    X = X.toarray() if hasattr(X, "toarray") else np.asarray(X)

    if hasattr(clf, "coef_"):
        contrib = clf.coef_[0] * X[0]
        out = pd.DataFrame({"feature": names, "effect": contrib})
        out["kind"] = "contribution to this forecast"
    else:
        out = pd.DataFrame({"feature": names, "effect": clf.feature_importances_})
        out["kind"] = "global importance"
    out["feature"] = out["feature"].str.replace(r"^(num|city)__", "", regex=True)
    out = out[~out["feature"].str.startswith("city_")]
    return out.reindex(out["effect"].abs().sort_values(ascending=False).index).head(k).reset_index(drop=True)
