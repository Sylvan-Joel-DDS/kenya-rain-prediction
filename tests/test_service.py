"""Tests for the service layer: forecast, store, monitor, rate limit, nightly job. No network."""

from __future__ import annotations

from datetime import date, datetime, timezone

import pytest
import requests

from kenya_rain.config import load_config
from kenya_rain.service import monitor, nightly
from kenya_rain.service.forecast import (
    ForecastService,
    TownNotFound,
    TownNotLive,
    UpstreamUnavailable,
    strength,
)
from kenya_rain.service.ratelimit import RateLimiter
from kenya_rain.service.store import Store
from kenya_rain.service.towns import load_towns, load_towns_config
from kenya_rain.synthetic import make_synthetic_hourly


def fake_fetch(city_key, cfg, past_days=8, session=None):
    return make_synthetic_hourly(cities=(city_key,), start="2026-11-01", end="2026-11-20", seed=4)


@pytest.fixture(scope="module")
def cfg():
    return load_config()


@pytest.fixture()
def service(cfg):
    return ForecastService(cfg=cfg, fetch=fake_fetch, ttl_seconds=3600)


@pytest.fixture()
def store():
    s = Store("sqlite:///:memory:")
    s.init()
    return s


# -- towns ----------------------------------------------------------------------------------------
def test_towns_live_come_from_cities_and_candidates_are_not_live(cfg):
    towns = load_towns(cfg, load_towns_config())
    live = {k for k, t in towns.items() if t.is_live}
    assert live == set(cfg["cities"])
    assert towns["nairobi"].test_pr_auc == pytest.approx(0.744)
    assert not towns["nyeri"].is_live and towns["nyeri"].status == "testing"


def test_candidate_cannot_claim_live_status(cfg):
    bad = {"live": {}, "candidates": {"x": {"name": "X", "latitude": 0, "longitude": 0, "status": "live"}}}
    with pytest.raises(ValueError):
        load_towns(cfg, bad)


# -- forecast -------------------------------------------------------------------------------------
def test_forecast_shape_and_values(service):
    f = service.forecast("nairobi")
    assert 0.0 <= f["chance"] <= 1.0
    assert f["alert"] == (f["chance"] >= f["alert_level"])
    assert f["alert_level"] == pytest.approx(0.37)
    assert f["target_date"] > f["data_through"]
    lo, hi = f["model_range"]
    assert 0.0 <= lo <= hi <= 1.0
    assert len(f["why"]) == 3 and {w["strength"] for w in f["why"]} <= {"Strong", "Medium", "Some"}
    assert "not an official forecast" in f["caveat"]


def test_forecast_is_cached_and_logs_once(cfg):
    calls, logged = [], []

    def counting_fetch(*a, **k):
        calls.append(a[0])
        return fake_fetch(*a, **k)

    now = [1000.0]
    svc = ForecastService(cfg=cfg, fetch=counting_fetch, ttl_seconds=60, clock=lambda: now[0],
                          on_forecast=logged.append)
    svc.forecast("nairobi")
    svc.forecast("nairobi")
    assert len(calls) == 1 and len(logged) == 1
    now[0] += 61
    svc.forecast("nairobi")
    assert len(calls) == 2


def test_unknown_and_not_live_towns_are_refused(service):
    with pytest.raises(TownNotFound):
        service.forecast("atlantis")
    with pytest.raises(TownNotLive):
        service.forecast("nyeri")


def test_upstream_failure_becomes_unavailable(cfg):
    import requests

    def boom(*a, **k):
        raise requests.ConnectionError("down")

    with pytest.raises(UpstreamUnavailable):
        ForecastService(cfg=cfg, fetch=boom).forecast("nairobi")


def test_strength_labels():
    assert strength(1.0, 1.0) == "Strong"
    assert strength(0.3, 1.0) == "Medium"
    assert strength(0.1, 1.0) == "Some"
    assert strength(0.0, 0.0) == "Some"


# -- store ----------------------------------------------------------------------------------------
def test_store_logs_first_forecast_only(store):
    store.log_forecast("nairobi", "2026-12-08", 0.66, True, "1.0")
    store.log_forecast("nairobi", "2026-12-08", 0.10, False, "1.0")
    store.record_observed("nairobi", "2026-12-08", 3.2, 1.0)
    rows = store.matched("nairobi")
    assert len(rows) == 1 and rows[0]["chance"] == pytest.approx(0.66) and rows[0]["rained"] == 1


def test_store_reports_ratings_questions(store):
    store.add_outcome("nairobi", "2026-12-07", "yes")
    store.add_outcome("nairobi", "2026-12-07", "no")
    store.add_rating("nairobi", "2026-12-07", 4, "spot")
    store.add_rating("nairobi", "2026-12-07", 2, None)
    store.add_question("nairobi", "  Why 66%?  ")
    c = store.counts()["nairobi"]
    assert c["reports"] == 2 and c["reports_yes"] == 1 and c["ratings"] == 2 and c["avg_rating"] == 3.0
    q = store.questions("new")
    assert len(q) == 1 and q[0]["text"] == "Why 66%?"
    assert store.answer_question(q[0]["id"], "It rained on about 2 in 3 similar days.")
    assert store.questions("new") == [] and store.questions("answered")[0]["answer"].startswith("It rained")
    assert not store.answer_question(999, "x")


def test_store_validation(store):
    with pytest.raises(ValueError):
        store.add_outcome("nairobi", "2026-12-07", "maybe")
    with pytest.raises(ValueError):
        store.add_rating("nairobi", "2026-12-07", 6, None)
    with pytest.raises(ValueError):
        store.add_question(None, "   ")


def test_store_file_database(tmp_path):
    s = Store(f"sqlite:///{tmp_path / 'sub' / 'a.sqlite3'}")
    s.init()
    s.add_question(None, "hello")
    assert len(s.questions()) == 1


# -- monitor --------------------------------------------------------------------------------------
def test_honesty_numbers():
    rows = [
        {"chance": 0.8, "alert": 1, "rained": 1},
        {"chance": 0.6, "alert": 1, "rained": 0},
        {"chance": 0.2, "alert": 0, "rained": 0},
        {"chance": 0.4, "alert": 1, "rained": 1},
    ]
    h = monitor.honesty(rows)
    assert h["days"] == 4 and h["avg_chance"] == 0.5 and h["rain_rate"] == 0.5 and h["gap"] == 0.0
    assert h["alerts"] == 3 and h["alerts_right"] == 2 and h["rainy_days"] == 2 and h["rainy_days_caught"] == 2
    assert monitor.honesty([])["gap"] is None


def test_gates(cfg):
    towns = load_towns(cfg, load_towns_config())
    gates_cfg = load_towns_config()["gates"]
    good = {"reports": 120, "honesty": {"days": 40, "gap": 0.03}}
    g = monitor.evaluate_gates(towns["nyeri"], good, gates_cfg)
    assert all(g.values())
    thin = {"reports": 10, "honesty": {"days": 5, "gap": 0.0}}
    g = monitor.evaluate_gates(towns["thika"], thin, gates_cfg)
    assert g == {"history": True, "beats_baseline": False, "honest_percentages": False, "user_reports": False}


def test_town_summary_lists_every_town(store, cfg):
    towns = load_towns(cfg, load_towns_config())
    out = monitor.town_summary(store, towns, load_towns_config()["gates"])
    assert {r["town"] for r in out} == set(towns)
    assert all(r["gates_total"] == 4 for r in out)


# -- rate limit -----------------------------------------------------------------------------------
def test_rate_limiter_window():
    t = [0.0]
    rl = RateLimiter(limit=2, window_seconds=10, clock=lambda: t[0])
    assert rl.allow("a") and rl.allow("a") and not rl.allow("a")
    assert rl.allow("b")
    t[0] = 11
    assert rl.allow("a")


# -- nightly --------------------------------------------------------------------------------------
def test_nightly_records_outcomes_and_snapshot(cfg, store, tmp_path):
    logged = []
    svc = ForecastService(
        cfg=cfg, fetch=fake_fetch,
        on_forecast=lambda f: store.log_forecast(f["town"], f["target_date"], f["chance"], f["alert"], f["model_version"]),
    )
    snap = tmp_path / "forecasts.json"
    res = nightly.run(svc, store, today=date(2026, 11, 20), snapshot=snap, fetch=fake_fetch)
    assert res["forecasts"] == 5 and res["failed"] == [] and res["outcomes_written"] > 0
    assert snap.exists()
    # the forecast made for the day after the last data day has no outcome yet; earlier days do
    assert store.counts()["nairobi"]["forecasts"] == 1
    # outcomes never include today or later
    assert all(r["target_date"] < "2026-11-20" for r in store.matched())  # none matched yet: forecasts are for 11-20
    assert logged == []


def test_nightly_survives_a_failing_town(cfg, store):
    import requests

    def flaky(city_key, cfg_, past_days=8, session=None):
        if city_key == "kisumu":
            raise requests.ConnectionError("down")
        return fake_fetch(city_key, cfg_)

    svc = ForecastService(cfg=cfg, fetch=flaky)
    res = nightly.run(svc, store, today=date(2026, 11, 20), fetch=flaky)
    assert res["failed"] == ["kisumu"] and res["forecasts"] == 4


# -- when the weather source fails -----------------------------------------------------------------
class Flaky:
    """Works until ``down`` is set, like a weather source that goes away."""

    def __init__(self):
        self.down = False
        self.calls = 0

    def __call__(self, city_key, cfg, past_days=8, session=None):
        self.calls += 1
        if self.down:
            raise requests.ConnectionError("source down")
        return fake_fetch(city_key, cfg)


def _flaky_service(cfg, start):
    clock = [datetime(*start, tzinfo=timezone.utc).timestamp()]
    flaky = Flaky()
    svc = ForecastService(cfg=cfg, fetch=flaky, ttl_seconds=3600, clock=lambda: clock[0])
    return svc, flaky, clock


def test_saved_forecast_is_served_when_the_source_fails(cfg, monkeypatch):
    monkeypatch.setattr("kenya_rain.service.forecast.time.sleep", lambda s: None)
    svc, flaky, clock = _flaky_service(cfg, (2026, 11, 20, 9))
    first = svc.forecast("nairobi")
    assert "stale" not in first
    flaky.down = True
    clock[0] += 2 * 3600                                  # past the cache time, so a fresh fetch is tried
    again = svc.forecast("nairobi")
    assert again["stale"] is True and again["chance"] == first["chance"]


def test_failed_source_is_not_hammered(cfg, monkeypatch):
    monkeypatch.setattr("kenya_rain.service.forecast.time.sleep", lambda s: None)
    svc, flaky, clock = _flaky_service(cfg, (2026, 11, 20, 9))
    svc.forecast("nairobi")
    flaky.down = True
    clock[0] += 2 * 3600
    svc.forecast("nairobi")
    calls = flaky.calls
    svc.forecast("nairobi")                               # within the pause: no new request
    assert flaky.calls == calls


def test_no_saved_forecast_means_an_error(cfg, monkeypatch):
    monkeypatch.setattr("kenya_rain.service.forecast.time.sleep", lambda s: None)
    svc, flaky, _ = _flaky_service(cfg, (2026, 11, 20, 9))
    flaky.down = True
    with pytest.raises(UpstreamUnavailable):
        svc.forecast("nairobi")


def test_an_old_saved_forecast_is_not_shown(cfg, monkeypatch):
    monkeypatch.setattr("kenya_rain.service.forecast.time.sleep", lambda s: None)
    svc, flaky, clock = _flaky_service(cfg, (2026, 11, 20, 9))
    svc.forecast("nairobi")
    flaky.down = True
    clock[0] += 13 * 3600                                 # older than the 12 hour limit
    with pytest.raises(UpstreamUnavailable):
        svc.forecast("nairobi")


# -- background refresh and saved forecasts -------------------------------------------------------
def test_store_keeps_and_returns_saved_forecasts(store):
    store.save_forecast_cache("nairobi", {"town": "nairobi", "target_date": "2026-11-21", "chance": 0.4})
    store.save_forecast_cache("nairobi", {"town": "nairobi", "target_date": "2026-11-21", "chance": 0.5})
    saved = store.load_forecast_cache()
    assert list(saved) == ["nairobi"] and saved["nairobi"][1]["chance"] == 0.5


def test_refresh_saves_and_a_restart_can_load_it(cfg, store):
    svc = ForecastService(cfg=cfg, fetch=fake_fetch, persist=store.save_forecast_cache)
    first = svc.refresh("nairobi")
    fresh = ForecastService(cfg=cfg, fetch=fail_fetch)
    assert fresh.load_saved(store.load_forecast_cache()) == 1
    fresh.serve_saved_first = True
    assert fresh.forecast("nairobi")["chance"] == first["chance"]  # no call to the weather source


def fail_fetch(*a, **k):
    raise requests.ConnectionError("down")


def test_refresher_backs_off_after_failure_and_recovers(cfg):
    from kenya_rain.service.refresh import Refresher

    now = [1000.0]
    calls = {"n": 0, "fail": True}

    def fetch(city_key, cfg_, past_days=8, session=None):
        calls["n"] += 1
        if calls["fail"]:
            raise requests.HTTPError("429 Too Many Requests")
        return fake_fetch(city_key, cfg_)

    svc = ForecastService(cfg=cfg, fetch=fetch, clock=lambda: now[0])
    r = Refresher(svc, interval_seconds=7200, spacing_seconds=0, retry_min_seconds=300, clock=lambda: now[0], sleep=lambda s: None)
    assert r.step() == []
    first_round = calls["n"]
    assert r.step() == [] and calls["n"] == first_round  # too soon: no new calls
    calls["fail"] = False
    now[0] += 301
    assert len(r.step()) == len([t for t in svc.towns.values() if t.is_live])
    before = calls["n"]
    now[0] += 60
    assert r.step() == [] and calls["n"] == before  # fresh: left alone until the interval
