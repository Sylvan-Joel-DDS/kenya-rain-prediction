"""NASA POWER daily rainfall, for the CHIRPS / NASA POWER cross-check (notebook 08).

The public API needs no account or key. ``ensure_power_csv`` downloads one point per town the first time
and writes ``date, power_mm, city``; after that it reuses the file. The file lives in the git-ignored
``data/external/`` folder, so every teammate fetches it themselves instead of passing copies around.

Source: NASA POWER (MERRA-2 based), parameter PRECTOTCORR (corrected precipitation, mm per day).
Credit NASA POWER whenever results from it are shown.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pandas as pd
import requests

POWER_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMETER = "PRECTOTCORR"
FILL_BELOW = -990.0          # POWER marks missing days with -999


def parse_power(payload: dict[str, Any], city: str) -> pd.DataFrame:
    """Turn one API response into a table with columns ``date``, ``power_mm``, ``city``."""
    try:
        series = payload["properties"]["parameter"][PARAMETER]
    except (KeyError, TypeError) as exc:
        raise ValueError(f"unexpected NASA POWER response for {city}: no {PARAMETER} series") from exc
    df = pd.DataFrame({"date": list(series.keys()), "power_mm": list(series.values())})
    df["date"] = pd.to_datetime(df["date"], format="%Y%m%d")
    df["power_mm"] = pd.to_numeric(df["power_mm"], errors="coerce")
    df.loc[df["power_mm"] <= FILL_BELOW, "power_mm"] = float("nan")
    df["city"] = city
    return df[["date", "power_mm", "city"]]


def fetch_point(latitude: float, longitude: float, start_year: int, end_year: int,
                retries: int = 3, timeout: int = 120, session: requests.Session | None = None) -> dict[str, Any]:
    """Ask the API for one point. Retries a few times, because the service is sometimes busy."""
    params = {
        "parameters": PARAMETER, "community": "RE", "format": "JSON",
        "latitude": latitude, "longitude": longitude,
        "start": f"{start_year}0101", "end": f"{end_year}1231",
    }
    getter = (session or requests).get
    last: Exception | None = None
    for attempt in range(retries):
        try:
            resp = getter(POWER_URL, params=params, timeout=timeout)
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as exc:
            last = exc
            if attempt < retries - 1:
                time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"NASA POWER request failed after {retries} tries: {last}") from last


def ensure_power_csv(path: Path, cities: dict[str, dict[str, Any]], start_year: int, end_year: int,
                     force: bool = False, session: requests.Session | None = None) -> pd.DataFrame:
    """Return the NASA POWER table, downloading and saving it first if the file is missing."""
    path = Path(path)
    if path.exists() and not force:
        return pd.read_csv(path, parse_dates=["date"])
    frames = []
    for key, c in cities.items():
        payload = fetch_point(c["latitude"], c["longitude"], start_year, end_year, session=session)
        frames.append(parse_power(payload, key))
        print(f"NASA POWER: fetched {key}")
    out = pd.concat(frames, ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False, date_format="%Y-%m-%d")
    return out
