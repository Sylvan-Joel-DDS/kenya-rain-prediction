"""Collect raw hourly data from the Open-Meteo Historical Weather API.

Design rules (from the proposal):
* one request per city and year (5 cities x 10 years = about 50 requests);
* every response is saved *unchanged* as JSON;
* a manifest records the request parameters, URL, checksum and download time;
* existing files are skipped, so an interrupted run can simply be restarted (files are written
  atomically, so a stopped run never leaves a half-written file behind).
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import requests

from kenya_rain.config import RAW_DIR

log = logging.getLogger(__name__)
MANIFEST_NAME = "manifest.jsonl"


@dataclass(frozen=True)
class RequestSpec:
    city: str
    latitude: float
    longitude: float
    start_date: date
    end_date: date

    @property
    def filename(self) -> str:
        return f"{self.city}_{self.start_date:%Y%m%d}_{self.end_date:%Y%m%d}.json"


def plan_requests(
    cities: dict[str, dict[str, Any]],
    start_year: int,
    end_year: int,
    buffer_days: int = 7,
) -> list[RequestSpec]:
    """One spec per city-year. The first year starts ``buffer_days`` early for lag features."""
    specs: list[RequestSpec] = []
    for key, info in cities.items():
        for year in range(start_year, end_year + 1):
            start = date(year, 1, 1)
            if year == start_year:
                start -= timedelta(days=buffer_days)
            specs.append(
                RequestSpec(key, info["latitude"], info["longitude"], start, date(year, 12, 31))
            )
    return specs


def build_params(spec: RequestSpec, data_cfg: dict[str, Any]) -> dict[str, Any]:
    api = data_cfg["api"]
    params: dict[str, Any] = {
        "latitude": spec.latitude,
        "longitude": spec.longitude,
        "start_date": spec.start_date.isoformat(),
        "end_date": spec.end_date.isoformat(),
        "hourly": ",".join(data_cfg["hourly_variables"].keys()),
        "timezone": api["timezone"],
    }
    if api.get("reanalysis_model"):
        params["models"] = api["reanalysis_model"]
    params.update(api.get("extra_params") or {})
    return params


def fetch_json(
    session: requests.Session, url: str, params: dict[str, Any], api_cfg: dict[str, Any]
) -> tuple[dict[str, Any], str, int]:
    """GET with retries and exponential backoff. Returns (payload, final_url, status)."""
    last_exc: Exception | None = None
    for attempt in range(1, api_cfg["max_retries"] + 1):
        try:
            resp = session.get(url, params=params, timeout=api_cfg["timeout_seconds"])
            if resp.status_code == 429 or resp.status_code >= 500:
                raise requests.HTTPError(f"HTTP {resp.status_code}: {resp.text[:200]}")
            resp.raise_for_status()
            return resp.json(), resp.url, resp.status_code
        except (requests.RequestException, ValueError) as exc:
            last_exc = exc
            wait = api_cfg["backoff_seconds"] * 2 ** (attempt - 1)
            log.warning("Attempt %d failed (%s); retrying in %.0fs", attempt, exc, wait)
            time.sleep(wait)
    raise RuntimeError(f"Request failed after {api_cfg['max_retries']} attempts") from last_exc


def collect_all(
    cfg: dict[str, Any],
    cities: list[str] | None = None,
    years: tuple[int, int] | None = None,
    force: bool = False,
    session: requests.Session | None = None,
    raw_dir: Path | None = None,
) -> list[Path]:
    """Download every planned city-year. Returns the list of JSON files now on disk."""
    raw_dir = raw_dir or RAW_DIR
    data_cfg = cfg["data"]
    selected = {k: v for k, v in cfg["cities"].items() if cities is None or k in cities}
    if not selected:
        raise ValueError(f"No matching cities in {cities}; choose from {list(cfg['cities'])}")
    start_year, end_year = years or (data_cfg["period"]["start_year"], data_cfg["period"]["end_year"])
    specs = plan_requests(selected, start_year, end_year, data_cfg["period"]["buffer_days"])

    session = session or requests.Session()
    paths: list[Path] = []
    for i, spec in enumerate(specs, 1):
        out = raw_dir / spec.city / spec.filename
        paths.append(out)
        if out.exists() and not force:
            log.info("[%d/%d] cached: %s", i, len(specs), out.name)
            continue
        params = build_params(spec, data_cfg)
        log.info("[%d/%d] downloading %s", i, len(specs), out.name)
        payload, url, status = fetch_json(session, data_cfg["api"]["archive_url"], params,
                                          data_cfg["api"])
        out.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(payload)
        part = out.with_name(out.name + ".part")   # write then rename: an interrupted run never
        part.write_text(text, encoding="utf-8")    # leaves a half-written file that looks cached
        part.replace(out)
        _append_manifest(raw_dir, out, spec, params, url, status, text)
        time.sleep(data_cfg["api"]["sleep_seconds"])
    return paths


def _append_manifest(raw_dir, out, spec, params, url, status, text) -> None:
    record = {
        "file": str(out.relative_to(raw_dir)),
        "city": spec.city,
        "params": params,
        "url": url,
        "status_code": status,
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    with open(raw_dir / MANIFEST_NAME, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")
