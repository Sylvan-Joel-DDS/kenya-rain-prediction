"""FastAPI app: forecasts, anonymous feedback, admin summary, and the mobile web app (``web/``).

``create_app`` takes its pieces as arguments so tests can pass fakes. ``kenya_rain.api.main`` builds the
real one. Privacy: no accounts, no cookies, no IP storage; the rate limiter keeps a salted hash in
memory only.
"""

from __future__ import annotations

import hmac
import logging
import os
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from kenya_rain.api.schemas import AnswerIn, OutcomeIn, QuestionIn, RatingIn
from kenya_rain.service import monitor
from kenya_rain.service.forecast import (
    ForecastService,
    TownNotFound,
    TownNotLive,
    UpstreamUnavailable,
)
from kenya_rain.service.ratelimit import RateLimiter
from kenya_rain.service.store import Store
from kenya_rain.service.towns import load_towns_config

log = logging.getLogger("kenya_rain.api")

CSP = (
    "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
    "connect-src 'self'; manifest-src 'self'; worker-src 'self'; base-uri 'none'; frame-ancestors 'none'"
)


def _client_key(request: Request) -> str:
    """Caller identity for rate limiting only (never stored).

    Behind one proxy (Render, Heroku, Cloud Run) the proxy appends the real client address, so the LAST
    ``X-Forwarded-For`` entry is the one a caller cannot forge. Behind two proxies (for example a CDN in
    front) everyone shares the CDN's address, which only makes the limit stricter.
    """
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[-1].strip() or (request.client.host if request.client else "unknown")


def create_app(
    service: ForecastService,
    store: Store,
    web_dir: Path | None = None,
    admin_token: str | None = None,
    limiter: RateLimiter | None = None,
    gates_cfg: dict[str, Any] | None = None,
) -> FastAPI:
    admin_token = admin_token if admin_token is not None else os.environ.get("ADMIN_TOKEN", "")
    limiter = limiter or RateLimiter(limit=20, window_seconds=60)
    gates_cfg = gates_cfg or load_towns_config()["gates"]
    app = FastAPI(title="Kenya rain outlook API", version=service.model_version, docs_url="/api/docs",
                  openapi_url="/api/openapi.json", redoc_url=None)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        if not request.url.path.startswith("/api/docs") and not request.url.path.startswith("/api/openapi"):
            response.headers.setdefault("Content-Security-Policy", CSP)
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    def rate_limit(request: Request) -> None:
        if not limiter.allow(_client_key(request)):
            raise HTTPException(429, "Too many requests. Please wait a minute and try again.")

    def admin(x_admin_token: str | None = Header(default=None)) -> None:
        if not admin_token:
            raise HTTPException(404, "Not found")  # admin disabled when no token is configured
        if not x_admin_token or not hmac.compare_digest(x_admin_token, admin_token):
            raise HTTPException(401, "Admin token required")

    def known_town(key: str) -> None:
        if key not in service.towns:
            raise HTTPException(404, f"Unknown town: {key}")

    # -- public ----------------------------------------------------------------------------------
    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "model": service.model_info()}

    @app.get("/api/towns")
    def towns() -> dict[str, Any]:
        return {
            "towns": [
                {"key": t.key, "name": t.name, "status": t.status, "setting": t.setting,
                 "team_checks_done": None if t.is_live else len({"history", "beats_baseline"} & set(t.gates_passed)),
                 "team_checks_total": None if t.is_live else 2}
                for t in service.towns.values()
            ]
        }

    @app.get("/api/forecast/{town}")
    def forecast(town: str) -> dict[str, Any]:
        try:
            result = service.forecast(town)
        except TownNotFound:
            raise HTTPException(404, f"Unknown town: {town}") from None
        except TownNotLive as exc:
            raise HTTPException(409, f"{exc}. Pick one of the live towns.") from None
        except UpstreamUnavailable as exc:
            log.warning("upstream unavailable for %s: %s", town, exc)
            raise HTTPException(503, "The weather source is not reachable right now. Please try again later.") from None
        matched = monitor.honesty(store.matched(town))
        gate_days = gates_cfg["honesty_min_days"]
        track = {"live_days": matched["days"], "live_rain_rate": matched["rain_rate"],
                 "live_avg_chance": matched["avg_chance"], "enough_live_data": matched["days"] >= gate_days}
        return {**result, "track_record": track}

    @app.get("/api/faq")
    def faq() -> dict[str, Any]:
        rows = store.questions("answered", limit=20)
        return {"items": [{"question": r["text"], "answer": r["answer"], "town": r["town"]} for r in rows]}

    @app.get("/api/checkin/{town}")
    def checkin(town: str) -> dict[str, Any]:
        """Yesterday's forecast for a town, so the app can ask 'did it rain?'."""
        known_town(town)
        tz = ZoneInfo(service.cfg["data"]["api"]["timezone"])
        yesterday = (datetime.now(tz).date() - timedelta(days=1)).isoformat()
        row = store.get_forecast(town, yesterday)
        if not row:
            return {"available": False}
        return {"available": True, "target_date": yesterday, "chance": round(float(row["chance"]), 3)}

    # -- anonymous feedback ----------------------------------------------------------------------
    @app.post("/api/feedback/outcome", status_code=201, dependencies=[Depends(rate_limit)])
    def outcome(body: OutcomeIn) -> dict[str, str]:
        known_town(body.town)
        store.add_outcome(body.town, body.target_date.isoformat(), body.outcome)
        return {"status": "recorded"}

    @app.post("/api/feedback/rating", status_code=201, dependencies=[Depends(rate_limit)])
    def rating(body: RatingIn) -> dict[str, str]:
        known_town(body.town)
        store.add_rating(body.town, body.target_date.isoformat(), body.stars, body.tag)
        return {"status": "recorded"}

    @app.post("/api/feedback/question", status_code=201, dependencies=[Depends(rate_limit)])
    def question(body: QuestionIn) -> dict[str, str]:
        if body.town is not None:
            known_town(body.town)
        store.add_question(body.town, body.text)
        return {"status": "received"}

    # -- admin (X-Admin-Token) -------------------------------------------------------------------
    @app.get("/api/admin/summary", dependencies=[Depends(admin)])
    def summary() -> dict[str, Any]:
        rows = monitor.town_summary(store, service.towns, gates_cfg)
        return {"generated_on": date.today().isoformat(), "towns": rows,
                "totals": {"reports": sum(r["reports"] for r in rows), "ratings": sum(r["ratings"] for r in rows),
                           "forecasts": sum(r["forecasts"] for r in rows)}}

    @app.get("/api/admin/questions", dependencies=[Depends(admin)])
    def admin_questions(status: str = Query("new", pattern="^(new|answered)$")) -> dict[str, Any]:
        return {"items": store.questions(status)}

    @app.post("/api/admin/questions/{question_id}/answer", dependencies=[Depends(admin)])
    def answer(question_id: int, body: AnswerIn) -> dict[str, str]:
        if not store.answer_question(question_id, body.answer):
            raise HTTPException(404, "No such question")
        return {"status": "answered"}

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException):
        return JSONResponse({"error": exc.detail}, status_code=exc.status_code, headers=exc.headers)

    # -- the mobile web app ----------------------------------------------------------------------
    if web_dir and web_dir.is_dir():
        @app.get("/sw.js", include_in_schema=False)
        def service_worker() -> FileResponse:
            # served from the root so it can control the whole site; never cached by the browser
            return FileResponse(web_dir / "sw.js", media_type="text/javascript", headers={"Cache-Control": "no-cache"})

        app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")
    return app
