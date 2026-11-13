"""Raw JSON -> tidy hourly table -> daily table."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from kenya_rain.config import RAW_DIR


def flatten_response(payload: dict[str, Any], city: str, var_map: dict[str, str]) -> pd.DataFrame:
    """Flatten one Open-Meteo JSON payload into an hourly frame with internal column names."""
    hourly = payload["hourly"]
    missing = [v for v in var_map if v not in hourly]
    if missing:
        raise KeyError(f"Variables missing from response for {city}: {missing}")
    df = pd.DataFrame({"time": pd.to_datetime(hourly["time"])})  # local time, tz-naive
    for api_name, col in var_map.items():
        df[col] = pd.to_numeric(pd.Series(hourly[api_name]), errors="coerce")
    df.insert(0, "city", city)
    return df


def load_raw_hourly(
    var_map: dict[str, str], raw_dir: Path | None = None, cities: list[str] | None = None
) -> pd.DataFrame:
    """Read every raw JSON under ``raw_dir/<city>/`` into one hourly table."""
    raw_dir = raw_dir or RAW_DIR
    frames = []
    for city_dir in sorted(p for p in raw_dir.iterdir() if p.is_dir()):
        if cities and city_dir.name not in cities:
            continue
        for path in sorted(city_dir.glob("*.json")):
            payload = json.loads(path.read_text(encoding="utf-8"))
            frames.append(flatten_response(payload, city_dir.name, var_map))
    if not frames:
        raise FileNotFoundError(f"No raw JSON found in {raw_dir}. Run `make collect` first.")
    hourly = pd.concat(frames, ignore_index=True)
    return (
        hourly.drop_duplicates(["city", "time"], keep="last")
        .sort_values(["city", "time"])
        .reset_index(drop=True)
    )


def aggregate_daily(hourly: pd.DataFrame, min_hours_per_day: int = 24) -> pd.DataFrame:
    """Aggregate hourly rows to local-day rows, per city.

    Rainfall is summed; temperature gets mean/min/max; wind mean/max; the rest are means.
    Days with fewer than ``min_hours_per_day`` hourly rows are dropped, not interpolated.
    """
    df = hourly.copy()
    df["date"] = df["time"].dt.normalize()
    grouped = df.groupby(["city", "date"], sort=True)
    daily = grouped.agg(
        n_hours=("time", "size"),
        precip_mm=("precip_mm", lambda s: s.sum(min_count=len(s))),
        temp_mean=("temp_c", "mean"),
        temp_min=("temp_c", "min"),
        temp_max=("temp_c", "max"),
        humidity_mean=("humidity_pct", "mean"),
        pressure_mean=("pressure_hpa", "mean"),
        wind_mean=("wind_speed", "mean"),
        wind_max=("wind_speed", "max"),
        cloud_mean=("cloud_pct", "mean"),
    ).reset_index()
    return daily[daily["n_hours"] >= min_hours_per_day].reset_index(drop=True)
