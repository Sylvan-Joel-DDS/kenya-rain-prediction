"""Feature engineering and target construction.

Leakage rule: every feature on row *t* uses information up to the end of day *t* only.
The target ``rain_tomorrow`` is built from day *t+1* and nothing else looks at it.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

ID_COLUMNS = ["city", "date"]
TARGET = "rain_tomorrow"


def feature_columns(precip_lags: int = 7, rolling_windows: tuple[int, ...] = (3, 7)) -> list[str]:
    """Numeric model inputs, in a stable order. ``city`` is added separately as categorical."""
    cols = ["precip_mm", "rainy_today"]
    cols += [f"precip_lag_{k}" for k in range(1, precip_lags + 1)]
    cols += [f"rain_days_{w}d" for w in rolling_windows]
    cols += [f"humidity_mean_roll{w}" for w in rolling_windows]
    cols += [f"temp_mean_roll{w}" for w in rolling_windows]
    cols += [
        "temp_mean", "temp_min", "temp_max", "temp_mean_change_1d",
        "humidity_mean","humidity_anomaly", "pressure_mean", "pressure_change_24h",
        "wind_mean", "wind_max", "cloud_mean",
        "month_sin", "month_cos",
    ]
    return cols


def complete_calendar(daily: pd.DataFrame) -> pd.DataFrame:
    """Reindex each city to an unbroken daily range so shifts always mean 'N calendar days'."""
    parts = []
    for city, g in daily.groupby("city"):
        full = pd.date_range(g["date"].min(), g["date"].max(), freq="D")
        g = g.set_index("date").reindex(full).rename_axis("date").reset_index()
        g["city"] = city
        parts.append(g)
    return pd.concat(parts, ignore_index=True)


def _city_features(
    g: pd.DataFrame, precip_lags: int, windows: tuple[int, ...], threshold_mm: float
) -> pd.DataFrame:
    g = g.sort_values("date").copy()
    rainy = (g["precip_mm"] >= threshold_mm).astype(float).where(g["precip_mm"].notna())
    g["rainy_today"] = rainy
    for k in range(1, precip_lags + 1):
        g[f"precip_lag_{k}"] = g["precip_mm"].shift(k)
    for w in windows:
        g[f"rain_days_{w}d"] = rainy.rolling(w, min_periods=w).sum()
        g[f"humidity_mean_roll{w}"] = g["humidity_mean"].rolling(w, min_periods=w).mean()
        g[f"temp_mean_roll{w}"] = g["temp_mean"].rolling(w, min_periods=w).mean()
    roll7 = (
        g[f"humidity_mean_roll{7}"]
        if 7 in windows
        else g["humidity_mean"].rolling(7, min_periods=7).mean()
    )
    g["humidity_anomaly"] = g["humidity_mean"] - roll7
    g["temp_mean_change_1d"] = g["temp_mean"].diff(1)
    g["pressure_change_24h"] = g["pressure_mean"].diff(1)
    # target: tomorrow's total rainfall, same city only
    tomorrow = g["precip_mm"].shift(-1)
    g[TARGET] = (tomorrow >= threshold_mm).astype(float).where(tomorrow.notna())
    return g


def add_features(
    daily: pd.DataFrame,
    precip_lags: int = 7,
    rolling_windows: tuple[int, ...] = (3, 7),
    threshold_mm: float = 1.0,
    start_date: str | pd.Timestamp | None = None,
    with_target: bool = True,
) -> pd.DataFrame:
    """Build the modelling table from the daily table.

    Parameters
    ----------
    start_date:
        Drop earlier rows (the buffer days that exist only to complete the first lags).
    with_target:
        True for training (drops each city's last day, which has no tomorrow).
        False for live use: keeps rows that have complete features, target left empty.
    """
    daily = complete_calendar(daily)
    parts = [
        _city_features(g, precip_lags, tuple(rolling_windows), threshold_mm)
        for _, g in daily.groupby("city")
    ]
    df = pd.concat(parts, ignore_index=True)

    month = df["date"].dt.month
    df["month"] = month
    df["month_tomorrow"] = (df["date"] + pd.Timedelta(days=1)).dt.month
    df["month_sin"] = np.sin(2 * np.pi * month / 12)
    df["month_cos"] = np.cos(2 * np.pi * month / 12)

    if start_date is not None:
        df = df[df["date"] >= pd.Timestamp(start_date)]
    needed = feature_columns(precip_lags, tuple(rolling_windows))
    if with_target:
        needed = needed + [TARGET]
    df = df.dropna(subset=needed)
    if with_target:
        df[TARGET] = df[TARGET].astype(int)
    return df.sort_values(ID_COLUMNS).reset_index(drop=True)


def selected_features(features_cfg: dict) -> list[str]:
    """Return configured model features after removing dropped features."""
    features = feature_columns(
        features_cfg["precip_lags"],
        tuple(features_cfg["rolling_windows"]),
    )
    drop = list(features_cfg.get("drop") or [])   # an empty `drop:` in YAML is None

    unknown = set(drop) - set(features)
    if unknown:
        raise ValueError(f"Unknown features in drop: {sorted(unknown)}")

    return [feature for feature in features if feature not in drop]
