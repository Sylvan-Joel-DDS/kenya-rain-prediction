"""HTTP tests for the API. Skipped when FastAPI / httpx are not installed (see requirements-api.txt)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from kenya_rain.api.app import create_app  # noqa: E402
from kenya_rain.config import load_config  # noqa: E402
from kenya_rain.service.forecast import ForecastService  # noqa: E402
from kenya_rain.service.ratelimit import RateLimiter  # noqa: E402
from kenya_rain.service.store import Store  # noqa: E402
from kenya_rain.synthetic import make_synthetic_hourly  # noqa: E402

TODAY = date.today().isoformat()


def fake_fetch(city_key, cfg, past_days=8, session=None):
    return make_synthetic_hourly(cities=(city_key,), start="2026-11-01", end="2026-11-20", seed=4)


def make_client(tmp_path, admin_token="s3cret", limit=100, fetch=fake_fetch):
    store = Store("sqlite:///:memory:")
    store.init()
    service = ForecastService(cfg=load_config(), fetch=fetch)
    web = tmp_path / "web"
    web.mkdir(exist_ok=True)
    (web / "index.html").write_text("<h1>hi</h1>", encoding="utf-8")
    (web / "sw.js").write_text("// sw", encoding="utf-8")
    app = create_app(service, store, web_dir=web, admin_token=admin_token, limiter=RateLimiter(limit, 60))
    return TestClient(app), store


def test_health_and_towns(tmp_path):
    c, _ = make_client(tmp_path)
    h = c.get("/api/health").json()
    assert h["status"] == "ok" and h["model"]["alert_level"] == 0.37
    towns = {t["key"]: t for t in c.get("/api/towns").json()["towns"]}
    assert towns["nairobi"]["status"] == "live" and towns["nyeri"]["status"] == "testing"
    assert towns["nyeri"]["team_checks_total"] == 2


def test_forecast_ok_and_refusals(tmp_path):
    c, _ = make_client(tmp_path)
    r = c.get("/api/forecast/nairobi")
    assert r.status_code == 200
    body = r.json()
    assert 0 <= body["chance"] <= 1 and "track_record" in body and body["track_record"]["enough_live_data"] is False
    assert c.get("/api/forecast/nyeri").status_code == 409
    assert c.get("/api/forecast/atlantis").status_code == 404


def test_forecast_upstream_down_is_503(tmp_path):
    import requests

    def boom(*a, **k):
        raise requests.ConnectionError("down")

    c, _ = make_client(tmp_path, fetch=boom)
    r = c.get("/api/forecast/nairobi")
    assert r.status_code == 503 and "error" in r.json()


def test_feedback_roundtrip(tmp_path):
    c, store = make_client(tmp_path)
    assert c.post("/api/feedback/outcome", json={"town": "nairobi", "target_date": TODAY, "outcome": "yes"}).status_code == 201
    assert c.post("/api/feedback/rating", json={"town": "nairobi", "target_date": TODAY, "stars": 4, "tag": "spot_on"}).status_code == 201
    assert c.post("/api/feedback/question", json={"town": "nairobi", "text": "Why 66%?"}).status_code == 201
    counts = store.counts()["nairobi"]
    assert counts["reports"] == 1 and counts["ratings"] == 1 and len(store.questions("new")) == 1


def test_feedback_validation(tmp_path):
    c, _ = make_client(tmp_path)
    assert c.post("/api/feedback/outcome", json={"town": "nairobi", "target_date": TODAY, "outcome": "maybe"}).status_code == 422
    assert c.post("/api/feedback/outcome", json={"town": "atlantis", "target_date": TODAY, "outcome": "yes"}).status_code == 404
    assert c.post("/api/feedback/rating", json={"town": "nairobi", "target_date": TODAY, "stars": 9}).status_code == 422
    assert c.post("/api/feedback/question", json={"text": "x" * 600}).status_code == 422


def test_rate_limit(tmp_path):
    c, _ = make_client(tmp_path, limit=2)
    body = {"town": "nairobi", "target_date": TODAY, "outcome": "no"}
    assert c.post("/api/feedback/outcome", json=body).status_code == 201
    assert c.post("/api/feedback/outcome", json=body).status_code == 201
    assert c.post("/api/feedback/outcome", json=body).status_code == 429


def test_checkin_uses_yesterdays_logged_forecast(tmp_path):
    c, store = make_client(tmp_path)
    assert c.get("/api/checkin/nairobi").json() == {"available": False}
    yesterday = (datetime.now(ZoneInfo("Africa/Nairobi")).date() - timedelta(days=1)).isoformat()
    store.log_forecast("nairobi", yesterday, 0.71, True, "1.0")
    j = c.get("/api/checkin/nairobi").json()
    assert j == {"available": True, "target_date": yesterday, "chance": 0.71}


def test_admin_access(tmp_path):
    c, store = make_client(tmp_path)
    assert c.get("/api/admin/summary").status_code == 401
    assert c.get("/api/admin/summary", headers={"X-Admin-Token": "wrong"}).status_code == 401
    ok = c.get("/api/admin/summary", headers={"X-Admin-Token": "s3cret"})
    assert ok.status_code == 200 and {t["town"] for t in ok.json()["towns"]} >= {"nairobi", "nyeri"}
    store.add_question("nairobi", "When is Nyeri live?")
    qid = c.get("/api/admin/questions", headers={"X-Admin-Token": "s3cret"}).json()["items"][0]["id"]
    r = c.post(f"/api/admin/questions/{qid}/answer", json={"answer": "Soon."}, headers={"X-Admin-Token": "s3cret"})
    assert r.status_code == 200
    assert c.get("/api/faq").json()["items"][0]["answer"] == "Soon."


def test_admin_disabled_without_token(tmp_path):
    c, _ = make_client(tmp_path, admin_token="")
    assert c.get("/api/admin/summary", headers={"X-Admin-Token": "anything"}).status_code == 404


def test_security_headers_and_static(tmp_path):
    c, _ = make_client(tmp_path)
    r = c.get("/")
    assert r.status_code == 200 and "hi" in r.text
    assert "default-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff"
    assert c.get("/api/health").headers["cache-control"] == "no-store"
    sw = c.get("/sw.js")
    assert sw.status_code == 200 and sw.headers["cache-control"] == "no-cache"
