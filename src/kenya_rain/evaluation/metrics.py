"""Classification and probability-quality metrics, plus per-city / per-season breakdowns."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from kenya_rain.seasons import add_season


def probability_metrics(y_true, p) -> dict[str, float]:
    """Threshold-free metrics. Returns NaN where undefined (single-class slice)."""
    y_true = np.asarray(y_true)
    p = np.asarray(p, dtype=float)
    single_class = len(np.unique(y_true)) < 2
    return {
        "roc_auc": np.nan if single_class else float(roc_auc_score(y_true, p)),
        "pr_auc": np.nan if single_class else float(average_precision_score(y_true, p)),
        "brier": float(brier_score_loss(y_true, p)),
    }


def threshold_metrics(y_true, p, threshold: float) -> dict[str, float]:
    y_true = np.asarray(y_true)
    pred = (np.asarray(p, dtype=float) >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {
        "threshold": float(threshold),
        "precision": float(precision_score(y_true, pred, zero_division=0)),
        "recall": float(recall_score(y_true, pred, zero_division=0)),
        "f1": float(f1_score(y_true, pred, zero_division=0)),
        "accuracy": float((tp + tn) / max(len(y_true), 1)),
        "tp": int(tp), "fp": int(fp), "tn": int(tn), "fn": int(fn),
    }


def best_threshold(y_true, p, grid: np.ndarray | None = None) -> float:
    """Threshold that maximises F1 on the rain class. Call on validation data only."""
    grid = np.linspace(0.05, 0.95, 91) if grid is None else grid
    scores = [threshold_metrics(y_true, p, t)["f1"] for t in grid]
    return float(grid[int(np.argmax(scores))])


def evaluate(y_true, p, threshold: float) -> dict[str, Any]:
    return {**probability_metrics(y_true, p), **threshold_metrics(y_true, p, threshold)}


def brier_skill_score(brier: float, brier_reference: float) -> float:
    """1 is perfect, 0 matches the reference (e.g. climatology), negative is worse."""
    return float(1 - brier / brier_reference) if brier_reference > 0 else float("nan")


def breakdown(
    df: pd.DataFrame, p_col: str, threshold: float, by: str, y_col: str = "rain_tomorrow"
) -> pd.DataFrame:
    """Metrics per group. ``by`` is 'city' or 'season' (season derived from the date)."""
    data = add_season(df) if by == "season" else df
    rows = []
    for key, g in data.groupby(by):
        rows.append({by: key, "n": len(g), "rain_rate": float(g[y_col].mean()),
                     **evaluate(g[y_col], g[p_col], threshold)})
    return pd.DataFrame(rows)
