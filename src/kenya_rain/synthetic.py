"""Synthetic Open-Meteo-style data for tests and the offline ``demo`` command.

This is NOT real weather. It has realistic structure (two rainy seasons, persistence,
humidity/cloud rising before rain) so the whole pipeline can be exercised without network.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

API_VARS = ["precipitation", "temperature_2m", "relative_humidity_2m", "pressure_msl",
            "wind_speed_10m", "cloud_cover"]


def make_synthetic_hourly(
    cities: tuple[str, ...] = ("nairobi", "mombasa"),
    start: str = "2015-12-25",
    end: str = "2018-12-31",
    seed: int = 0,
) -> pd.DataFrame:
    """Hourly frame with the internal column names (city, time, precip_mm, ...)."""
    rng = np.random.default_rng(seed)
    days = pd.date_range(start, end, freq="D")
    n = len(days)
    doy = days.dayofyear.to_numpy()
    frames = []
    for offset, city in enumerate(cities):
        season = 0.8 * np.cos(2 * np.pi * (doy - 110) / 365.25) + 0.6 * np.cos(4 * np.pi * (doy - 300) / 365.25)
        z = np.zeros(n)
        for t in range(1, n):
            z[t] = 0.7 * z[t - 1] + rng.normal(0, 1)
        wet = z + season + 0.2 * offset
        rain_day = np.roll(wet, -1) > 0.9      # tomorrow's wetness drives tomorrow's rain
        amount = rain_day * rng.gamma(2.0, 3.0, n)
        hours = pd.date_range(days[0], days[-1] + pd.Timedelta(hours=23), freq="h")
        d_idx = np.repeat(np.arange(n), 24)
        h = np.tile(np.arange(24), n)
        precip = np.where((h >= 14) & (h < 20), amount[d_idx] / 6.0, 0.0)
        diurnal = np.sin(2 * np.pi * (h - 9) / 24)
        frames.append(pd.DataFrame({
            "city": city,
            "time": hours,
            "precip_mm": precip,
            "temp_c": 20 - 1.5 * wet[d_idx] + 5 * diurnal + rng.normal(0, 0.5, len(hours)),
            "humidity_pct": np.clip(60 + 10 * wet[d_idx] - 8 * diurnal + rng.normal(0, 3, len(hours)), 0, 100),
            "pressure_hpa": 1012 - 1.0 * wet[d_idx] + rng.normal(0, 0.3, len(hours)),
            "wind_speed": 8 + np.abs(rng.normal(0, 2, len(hours))),
            "cloud_pct": np.clip(50 + 20 * wet[d_idx] + rng.normal(0, 8, len(hours)), 0, 100),
        }))
    return pd.concat(frames, ignore_index=True)


def to_api_payload(hourly_city: pd.DataFrame, latitude: float = -1.29, longitude: float = 36.82) -> dict[str, Any]:
    """Convert one city's hourly frame into an Open-Meteo-like JSON payload."""
    inv = {"precip_mm": "precipitation", "temp_c": "temperature_2m", "humidity_pct": "relative_humidity_2m",
           "pressure_hpa": "pressure_msl", "wind_speed": "wind_speed_10m", "cloud_pct": "cloud_cover"}
    hourly: dict[str, Any] = {"time": hourly_city["time"].dt.strftime("%Y-%m-%dT%H:%M").tolist()}
    for col, api in inv.items():
        hourly[api] = hourly_city[col].round(3).tolist()
    return {"latitude": latitude, "longitude": longitude, "timezone": "Africa/Nairobi", "hourly": hourly}
