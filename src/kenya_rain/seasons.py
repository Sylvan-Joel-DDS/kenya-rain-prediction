"""Kenyan rainy-season calendar used for breakdowns and baselines."""

from __future__ import annotations

import pandas as pd

LONG_RAINS = (3, 4, 5)
SHORT_RAINS = (10, 11, 12)


def season_of_month(month: int) -> str:
    """Map a calendar month (1-12) to long_rains, short_rains or dry."""
    if month in LONG_RAINS:
        return "long_rains"
    if month in SHORT_RAINS:
        return "short_rains"
    return "dry"


def add_season(df: pd.DataFrame, date_col: str = "date") -> pd.DataFrame:
    out = df.copy()
    out["season"] = pd.to_datetime(out[date_col]).dt.month.map(season_of_month)
    return out
