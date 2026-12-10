"""Nightly job: warm today's forecasts, record what actually happened, write a static snapshot.

Run:  python -m kenya_rain.service.nightly [--snapshot web/forecasts.json]

Outcomes come from the same forecast-system API the app uses (days that have finished), so they are
a model analysis of the weather, not a station reading. Say so wherever the numbers are shown.
"""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd

from kenya_rain.config import load_config
from kenya_rain.data.clean import aggregate_daily
from kenya_rain.live import fetch_recent_hourly
from kenya_rain.service.forecast import ForecastService, TownNotLive, UpstreamUnavailable
from kenya_rain.service.store import Store

log = logging.getLogger("kenya_rain.nightly")


def record_outcomes(
    store: Store,
    cfg: dict[str, Any],
    town_keys: list[str],
    today: date,
    fetch: Callable[..., pd.DataFrame] = fetch_recent_hourly,
    past_days: int = 5,
) -> int:
    """Store observed rain for the last few finished days of each town. Returns rows written."""
    threshold = cfg["data"]["target"]["rain_threshold_mm"]
    written = 0
    for key in town_keys:
        hourly = fetch(key, cfg, past_days=past_days)
        daily = aggregate_daily(hourly, cfg["data"]["quality"]["min_hours_per_day"])
        for _, r in daily.iterrows():
            day = pd.Timestamp(r["date"]).date()
            if day >= today or pd.isna(r["precip_mm"]):
                continue  # only finished days
            store.record_observed(key, day.isoformat(), float(r["precip_mm"]), threshold)
            written += 1
    return written


def run(
    service: ForecastService,
    store: Store,
    today: date | None = None,
    snapshot: Path | None = None,
    fetch: Callable[..., pd.DataFrame] = fetch_recent_hourly,
) -> dict[str, Any]:
    today = today or datetime.now(ZoneInfo(service.cfg["data"]["api"]["timezone"])).date()
    live = [k for k, t in service.towns.items() if t.is_live]
    forecasts, failed = {}, []
    for key in live:
        try:
            forecasts[key] = service.forecast(key)
        except (UpstreamUnavailable, TownNotLive) as exc:
            log.warning("forecast failed for %s: %s", key, exc)
            failed.append(key)
    written = 0
    try:
        written = record_outcomes(store, service.cfg, live, today, fetch=fetch)
    except Exception as exc:  # keep the job alive: forecasts above are still useful
        log.warning("recording outcomes failed: %s", exc)
    if snapshot is not None and forecasts:
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_text(json.dumps({"forecasts": forecasts}, indent=2), encoding="utf-8")
    return {"forecasts": len(forecasts), "failed": failed, "outcomes_written": written}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--snapshot", type=Path, default=None, help="write all live forecasts to this JSON file")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    store = Store()
    store.init()
    service = ForecastService(
        cfg=load_config(),
        on_forecast=lambda f: store.log_forecast(f["town"], f["target_date"], f["chance"], f["alert"], f["model_version"]),
        persist=store.save_forecast_cache,
    )
    result = run(service, store, snapshot=args.snapshot)
    log.info("nightly done: %s", result)
    return 1 if result["failed"] and not result["forecasts"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
