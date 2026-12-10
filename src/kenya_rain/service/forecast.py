"""Live forecast for one town: fetch recent readings, score them, add context.

Nothing here knows about the web framework. ``fetch`` is injectable so tests need no network.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from typing import Any

import numpy as np
import pandas as pd
import requests

from kenya_rain.config import load_config
from kenya_rain.live import fetch_recent_hourly, latest_feature_row
from kenya_rain.models.predict import load_bundle, predict_rain_probability, top_factors
from kenya_rain.service.towns import Town, load_towns

log = logging.getLogger("kenya_rain.forecast")
EAT = timezone(timedelta(hours=3))        # East Africa Time; Kenya has no daylight saving
RETRY_PAUSE_SECONDS = 60                   # after a failed fetch, wait this long before asking the source again
MAX_STALE_SECONDS = 12 * 3600              # a saved forecast older than this is not shown as a fallback

# Plain-language names for the model inputs shown in the app.
FRIENDLY = {
    "precip_mm": "Rain today",
    "rainy_today": "Whether it rained today",
    "rain_days_3d": "Rainy days in the last 3",
    "rain_days_7d": "Rainy days this week",
    "humidity_mean": "Humidity today",
    "humidity_mean_roll3": "Humidity over 3 days",
    "humidity_mean_roll7": "Humidity this week",
    "precip_lag_1": "Rain yesterday",
    "precip_lag_2": "Rain 2 days ago",
    "precip_lag_3": "Rain 3 days ago",
    "cloud_mean": "Cloud cover",
    "wind_mean": "Wind",
    "wind_max": "Strongest wind",
    "temp_mean": "Temperature",
    "pressure_mean": "Air pressure",
}

CAVEAT = (
    "A guide, not an official forecast. The live inputs come from a forecast system, which is a little "
    "less sharp than the data the model was tested on, so read the percentage as approximate."
)


class TownNotFound(Exception):
    """The town key is not known at all."""


class TownNotLive(Exception):
    """The town exists but has not passed the rollout gates yet."""

    def __init__(self, town: Town):
        super().__init__(f"{town.name} is not live yet ({town.status})")
        self.town = town


class UpstreamUnavailable(Exception):
    """The weather source could not be read right now."""


def strength(weight: float, top: float) -> str:
    """Label a factor relative to the strongest one."""
    share = weight / top if top > 0 else 0.0
    if share >= 0.6:
        return "Strong"
    if share >= 0.25:
        return "Medium"
    return "Some"


def tree_spread(bundle: dict[str, Any], row: pd.DataFrame) -> tuple[float, float] | None:
    """10th and 90th percentile of the individual trees' chances (random forests only).

    This is how much the trees disagree. It is NOT a statistical prediction interval, and the app
    says "model range" for it.
    """
    pipe = bundle["pipeline"]
    clf = pipe.named_steps["clf"]
    if not hasattr(clf, "estimators_") or not hasattr(clf, "n_estimators"):
        return None
    feats = bundle["metadata"]["features"]
    X = pipe.named_steps["pre"].transform(row[["city", *feats]])
    try:
        votes = np.array([float(e.predict_proba(X)[0, 1]) for e in clf.estimators_])
    except (AttributeError, IndexError, ValueError):
        return None
    lo, hi = np.percentile(votes, [10, 90])
    return float(lo), float(hi)


class ForecastService:
    def __init__(
        self,
        cfg: dict[str, Any] | None = None,
        bundle: dict[str, Any] | None = None,
        towns: dict[str, Town] | None = None,
        fetch: Callable[..., pd.DataFrame] = fetch_recent_hourly,
        ttl_seconds: float | None = None,
        clock: Callable[[], float] = time.time,
        on_forecast: Callable[[dict[str, Any]], None] | None = None,
        persist: Callable[[str, dict[str, Any]], None] | None = None,
    ) -> None:
        self.cfg = cfg or load_config()
        self.bundle = bundle or load_bundle()
        self.towns = towns if towns is not None else load_towns(self.cfg)
        self._fetch = fetch
        self.ttl = float(os.environ.get("FORECAST_TTL_SECONDS", 10800)) if ttl_seconds is None else ttl_seconds
        self._clock = clock
        self._cache: dict[str, tuple[float, dict[str, Any]]] = {}
        self._retry_after: dict[str, float] = {}
        self._lock = threading.Lock()
        self._on_forecast = on_forecast
        self._persist = persist
        # True once a background refresher keeps forecasts fresh: requests then answer from what is
        # saved at once, instead of waiting on the weather source.
        self.serve_saved_first = False
        self.model_version = os.environ.get("MODEL_VERSION", "1.0")

    # -- model facts -------------------------------------------------------------------------
    @property
    def threshold(self) -> float:
        return float(self.bundle["metadata"]["threshold"])

    def model_info(self) -> dict[str, Any]:
        meta = self.bundle["metadata"]
        return {
            "name": meta["model_name"],
            "version": self.model_version,
            "alert_level": round(self.threshold, 2),
            "test_pr_auc": round(float(meta["test_metrics"]["pr_auc"]), 3),
            "trained_at_utc": meta.get("trained_at_utc"),
        }

    # -- towns -------------------------------------------------------------------------------
    def get_town(self, key: str) -> Town:
        town = self.towns.get(key)
        if town is None:
            raise TownNotFound(key)
        return town

    # -- forecast ----------------------------------------------------------------------------
    def forecast(self, key: str) -> dict[str, Any]:
        town = self.get_town(key)
        if not town.is_live:
            raise TownNotLive(town)
        now = self._clock()
        with self._lock:
            hit = self._cache.get(key)
            if hit and now - hit[0] < self.ttl:
                return hit[1]
            backing_off = self._retry_after.get(key, 0.0) > now
        if self.serve_saved_first:
            saved = self._stale_copy(key, now)
            if saved is not None:
                return saved
        if backing_off:                                   # the weather source failed a moment ago: do not hammer it
            stale = self._stale_copy(key, now)
            if stale is not None:
                return stale
            raise UpstreamUnavailable("weather source failed recently; waiting before retrying")
        try:
            result = self._compute(town)
        except UpstreamUnavailable as exc:
            with self._lock:
                self._retry_after[key] = now + RETRY_PAUSE_SECONDS
            stale = self._stale_copy(key, now)
            if stale is None:
                raise
            log.warning("serving the saved forecast for %s because the weather source failed: %s", key, exc)
            return stale
        self._remember(key, now, result)
        return result

    def _remember(self, key: str, now: float, result: dict[str, Any]) -> None:
        with self._lock:
            self._cache[key] = (now, result)
            self._retry_after.pop(key, None)
        for hook, args in ((self._on_forecast, (result,)), (self._persist, (key, result))):
            if hook is None:
                continue
            try:
                hook(*args)
            except Exception as exc:  # storage trouble must never take the forecast down
                log.warning("could not store the forecast for %s: %s", key, exc)

    def refresh(self, key: str) -> dict[str, Any]:
        """Ask the weather source now and keep the answer. Raises ``UpstreamUnavailable`` on failure."""
        town = self.get_town(key)
        if not town.is_live:
            raise TownNotLive(town)
        result = self._compute(town)
        self._remember(key, self._clock(), result)
        return result

    def cache_age(self, key: str) -> float | None:
        """Seconds since the saved forecast for a town was made, or None if there is none."""
        with self._lock:
            hit = self._cache.get(key)
        return None if hit is None else max(0.0, self._clock() - hit[0])

    def load_saved(self, saved: dict[str, tuple[str, dict[str, Any]]]) -> int:
        """Start from forecasts kept in the database. Returns how many were taken."""
        taken = 0
        for key, (saved_at, payload) in saved.items():
            if key not in self.towns or not self.towns[key].is_live:
                continue
            try:
                when = datetime.fromisoformat(saved_at).timestamp()
                date.fromisoformat(payload["target_date"])
            except (ValueError, KeyError, TypeError):
                continue
            with self._lock:
                self._cache[key] = (when, {k: v for k, v in payload.items() if k != "stale"})
            taken += 1
        return taken

    def _stale_copy(self, key: str, now: float) -> dict[str, Any] | None:
        """The last good forecast, marked ``stale``, if it is recent and still about a coming day."""
        with self._lock:
            hit = self._cache.get(key)
        if hit is None or now - hit[0] > MAX_STALE_SECONDS:
            return None
        today = datetime.fromtimestamp(now, EAT).date()
        if date.fromisoformat(hit[1]["target_date"]) < today:
            return None
        return {**hit[1], "stale": True}

    def _compute(self, town: Town) -> dict[str, Any]:
        last: Exception | None = None
        for attempt in range(3):
            try:
                hourly = self._fetch(town.key, self.cfg)
                row = latest_feature_row(hourly, self.cfg)
                break
            except (requests.RequestException, ValueError, KeyError) as exc:
                last = exc
                if attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
        else:
            raise UpstreamUnavailable(f"{type(last).__name__}: {last}") from last

        chance = float(predict_rain_probability(self.bundle, row)[0])
        data_through = pd.Timestamp(row["date"].iloc[0]).date()
        target = data_through + timedelta(days=1)
        spread = tree_spread(self.bundle, row)

        factors = top_factors(self.bundle, row, k=3)
        top = float(factors["effect"].abs().max()) if len(factors) else 0.0
        why = [
            {
                "feature": f,
                "label": FRIENDLY.get(f, f.replace("_", " ")),
                "strength": strength(abs(float(w)), top),
            }
            for f, w in zip(factors["feature"], factors["effect"], strict=True)
        ]
        return {
            "town": town.key,
            "name": town.name,
            "setting": town.setting,
            "target_date": target.isoformat(),
            "data_through": data_through.isoformat(),
            "chance": round(chance, 3),
            "alert": chance >= self.threshold,
            "alert_level": round(self.threshold, 2),
            "model_range": None if spread is None else [round(spread[0], 3), round(spread[1], 3)],
            "why": why,
            "test_pr_auc": town.test_pr_auc,
            "model_version": self.model_version,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "caveat": CAVEAT,
        }
