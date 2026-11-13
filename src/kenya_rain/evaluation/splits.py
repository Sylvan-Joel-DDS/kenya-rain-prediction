"""Time-ordered splits. Rows are never shuffled."""

from __future__ import annotations

import pandas as pd


def time_split(
    df: pd.DataFrame, split_cfg: dict[str, list[int]], date_col: str = "date"
) -> dict[str, pd.DataFrame]:
    """Split by calendar year ranges, e.g. train 2016-2022, validation 2023, test 2024-2025."""
    years = pd.to_datetime(df[date_col]).dt.year
    out: dict[str, pd.DataFrame] = {}
    for name, key in (("train", "train_years"), ("valid", "validation_years"), ("test", "test_years")):
        lo, hi = split_cfg[key]
        out[name] = df[(years >= lo) & (years <= hi)].copy()
    if any(part.empty for part in out.values()):
        empty = [k for k, v in out.items() if v.empty]
        raise ValueError(f"Empty split(s): {empty}. Check split years against the data range.")
    assert out["train"][date_col].max() < out["valid"][date_col].min() < out["test"][date_col].min()
    return out
