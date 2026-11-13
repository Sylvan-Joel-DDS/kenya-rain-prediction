"""Calibration helpers: are predicted probabilities trustworthy?"""

from __future__ import annotations

import numpy as np
import pandas as pd


def calibration_table(y_true, p, n_bins: int = 10, strategy: str = "quantile") -> pd.DataFrame:
    """Mean predicted probability vs observed rain frequency per bin."""
    y = np.asarray(y_true)
    p = np.asarray(p, dtype=float)
    if strategy == "quantile":
        edges = np.unique(np.quantile(p, np.linspace(0, 1, n_bins + 1)))
    else:
        edges = np.linspace(0, 1, n_bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1], right=True), 0, len(edges) - 2)
    rows = []
    for b in range(len(edges) - 1):
        mask = idx == b
        if mask.any():
            rows.append({"bin": b, "n": int(mask.sum()),
                         "mean_predicted": float(p[mask].mean()),
                         "observed_rate": float(y[mask].mean())})
    return pd.DataFrame(rows)


def expected_calibration_error(y_true, p, n_bins: int = 10) -> float:
    """Weighted mean absolute gap between predicted and observed rate across bins."""
    table = calibration_table(y_true, p, n_bins=n_bins)
    weights = table["n"] / table["n"].sum()
    return float((weights * (table["mean_predicted"] - table["observed_rate"]).abs()).sum())
