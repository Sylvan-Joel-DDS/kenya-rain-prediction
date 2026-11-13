"""Live inputs for the web app: last days of readings from the Open-Meteo Forecast API."""

from __future__ import annotations

from typing import Any

import pandas as pd
import requests

from kenya_rain.data.clean import aggregate_daily, flatten_response
from kenya_rain.features.build import add_features


def fetch_recent_hourly(
    city_key: str, cfg: dict[str, Any], past_days: int = 8, session: requests.Session | None = None
) -> pd.DataFrame:
    """Hourly readings for the last ``past_days`` days plus today's full local day.

    Parameter names (``past_days``, ``forecast_days``) are to be confirmed against the
    Forecast API docs. Note: hours after 'now' are model forecasts, not observations;
    this training/serving shift is a known risk (see docs/limitations_and_ethics.md).
    """
    info = cfg["cities"][city_key]
    api = cfg["data"]["api"]
    params = {
        "latitude": info["latitude"],
        "longitude": info["longitude"],
        "hourly": ",".join(cfg["data"]["hourly_variables"].keys()),
        "timezone": api["timezone"],
        "past_days": past_days,
        "forecast_days": 1,
        **(api.get("extra_params") or {}),
    }
    resp = (session or requests).get(api["forecast_url"], params=params, timeout=api["timeout_seconds"])
    resp.raise_for_status()
    return flatten_response(resp.json(), city_key, cfg["data"]["hourly_variables"])


def latest_feature_row(hourly: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    """Features for the most recent complete day, built exactly as in training."""
    daily = aggregate_daily(hourly, cfg["data"]["quality"]["min_hours_per_day"])
    feats = add_features(
        daily,
        precip_lags=cfg["model"]["features"]["precip_lags"],
        rolling_windows=tuple(cfg["model"]["features"]["rolling_windows"]),
        threshold_mm=cfg["data"]["target"]["rain_threshold_mm"],
        with_target=False,
    )
    if feats.empty:
        raise ValueError("Not enough complete days to build features (need 8).")
    return feats.tail(1)
