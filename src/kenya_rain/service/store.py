"""Anonymous feedback and monitoring storage (SQLite for development, Postgres in production).

No accounts, names, IP addresses or locations are stored. A report is a town, a date and a choice.
Set ``DATABASE_URL`` to ``postgresql://...`` for Postgres (needs the optional ``psycopg`` package);
anything else, including ``sqlite:///path``, uses SQLite.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

OUTCOMES = ("yes", "no", "unsure")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ddl(pg: bool) -> list[str]:
    pk = "BIGSERIAL PRIMARY KEY" if pg else "INTEGER PRIMARY KEY AUTOINCREMENT"
    return [
        """CREATE TABLE IF NOT EXISTS forecast_log (
            town TEXT NOT NULL, target_date TEXT NOT NULL, chance REAL NOT NULL, alert INTEGER NOT NULL,
            model_version TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY (town, target_date))""",
        f"""CREATE TABLE IF NOT EXISTS outcome_reports (
            id {pk}, town TEXT NOT NULL, target_date TEXT NOT NULL, outcome TEXT NOT NULL,
            created_at TEXT NOT NULL)""",
        f"""CREATE TABLE IF NOT EXISTS ratings (
            id {pk}, town TEXT NOT NULL, target_date TEXT NOT NULL, stars INTEGER NOT NULL,
            tag TEXT, created_at TEXT NOT NULL)""",
        f"""CREATE TABLE IF NOT EXISTS questions (
            id {pk}, town TEXT, text TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'new',
            answer TEXT, created_at TEXT NOT NULL, answered_at TEXT)""",
        """CREATE TABLE IF NOT EXISTS forecast_cache (
            town TEXT PRIMARY KEY, payload TEXT NOT NULL, saved_at TEXT NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS observed (
            town TEXT NOT NULL, target_date TEXT NOT NULL, precip_mm REAL NOT NULL, rained INTEGER NOT NULL,
            PRIMARY KEY (town, target_date))""",
    ]


class Store:
    def __init__(self, url: str | None = None) -> None:
        url = url or os.environ.get("DATABASE_URL") or "sqlite:///data/app.sqlite3"
        self.pg = url.startswith(("postgres://", "postgresql://"))
        self.url = url
        self._lock = threading.Lock()
        self._memory_conn: sqlite3.Connection | None = None
        if not self.pg:
            path = url.removeprefix("sqlite:///") if url.startswith("sqlite:///") else url
            self.path = path
            if path != ":memory:":
                Path(path).parent.mkdir(parents=True, exist_ok=True)

    # -- connection plumbing -------------------------------------------------------------------
    @contextmanager
    def _conn(self):
        if self.pg:
            import psycopg  # optional dependency, installed in the Docker image
            from psycopg.rows import dict_row

            with psycopg.connect(self.url, row_factory=dict_row) as conn:
                yield conn
            return
        with self._lock:
            if self.path == ":memory:":
                if self._memory_conn is None:
                    self._memory_conn = sqlite3.connect(":memory:", check_same_thread=False)
                    self._memory_conn.row_factory = sqlite3.Row
                conn = self._memory_conn
                yield conn
                conn.commit()
                return
            conn = sqlite3.connect(self.path, timeout=10)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
                conn.commit()
            finally:
                conn.close()

    def _sql(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.pg else sql

    def _run(self, sql: str, params: tuple = ()) -> None:
        with self._conn() as conn:
            conn.execute(self._sql(sql), params)

    def _all(self, sql: str, params: tuple = ()) -> list[dict[str, Any]]:
        with self._conn() as conn:
            cur = conn.execute(self._sql(sql), params)
            return [dict(r) for r in cur.fetchall()]

    def init(self) -> None:
        with self._conn() as conn:
            for stmt in _ddl(self.pg):
                conn.execute(stmt)

    # -- writes --------------------------------------------------------------------------------
    def log_forecast(self, town: str, target_date: str, chance: float, alert: bool, model_version: str) -> None:
        """Keep the first forecast served for a town and day (the one made the day before)."""
        self._run(
            "INSERT INTO forecast_log (town, target_date, chance, alert, model_version, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (town, target_date) DO NOTHING",
            (town, target_date, float(chance), int(alert), model_version, _now()),
        )

    def add_outcome(self, town: str, target_date: str, outcome: str) -> None:
        if outcome not in OUTCOMES:
            raise ValueError(f"outcome must be one of {OUTCOMES}")
        self._run(
            "INSERT INTO outcome_reports (town, target_date, outcome, created_at) VALUES (?, ?, ?, ?)",
            (town, target_date, outcome, _now()),
        )

    def add_rating(self, town: str, target_date: str, stars: int, tag: str | None) -> None:
        if not 1 <= stars <= 5:
            raise ValueError("stars must be 1 to 5")
        self._run(
            "INSERT INTO ratings (town, target_date, stars, tag, created_at) VALUES (?, ?, ?, ?, ?)",
            (town, target_date, int(stars), tag, _now()),
        )

    def add_question(self, town: str | None, text: str) -> None:
        text = text.strip()
        if not text:
            raise ValueError("question is empty")
        self._run("INSERT INTO questions (town, text, created_at) VALUES (?, ?, ?)", (town, text[:500], _now()))

    def answer_question(self, question_id: int, answer: str) -> bool:
        before = self._all("SELECT id FROM questions WHERE id = ?", (question_id,))
        if not before:
            return False
        self._run(
            "UPDATE questions SET answer = ?, status = 'answered', answered_at = ? WHERE id = ?",
            (answer.strip()[:1000], _now(), question_id),
        )
        return True

    def record_observed(self, town: str, target_date: str, precip_mm: float, rain_threshold_mm: float) -> None:
        self._run(
            "INSERT INTO observed (town, target_date, precip_mm, rained) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (town, target_date) DO UPDATE SET precip_mm = excluded.precip_mm, "
            "rained = excluded.rained",
            (town, target_date, float(precip_mm), int(precip_mm >= rain_threshold_mm)),
        )

    def save_forecast_cache(self, town: str, payload: dict[str, Any]) -> None:
        """Keep the latest good forecast for a town, so a restart does not lose it."""
        self._run(
            "INSERT INTO forecast_cache (town, payload, saved_at) VALUES (?, ?, ?) "
            "ON CONFLICT (town) DO UPDATE SET payload = excluded.payload, saved_at = excluded.saved_at",
            (town, json.dumps(payload), _now()),
        )

    # -- reads ---------------------------------------------------------------------------------
    def load_forecast_cache(self) -> dict[str, tuple[str, dict[str, Any]]]:
        """Saved forecasts as ``{town: (saved_at ISO time, forecast)}``."""
        out: dict[str, tuple[str, dict[str, Any]]] = {}
        for r in self._all("SELECT town, payload, saved_at FROM forecast_cache"):
            try:
                out[r["town"]] = (r["saved_at"], json.loads(r["payload"]))
            except (TypeError, ValueError):
                continue  # a damaged row is skipped, never fatal
        return out

    def questions(self, status: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        if status:
            return self._all(
                "SELECT id, town, text, status, answer, created_at, answered_at FROM questions "
                "WHERE status = ? ORDER BY id DESC LIMIT ?",
                (status, int(limit)),
            )
        return self._all(
            "SELECT id, town, text, status, answer, created_at, answered_at FROM questions "
            "ORDER BY id DESC LIMIT ?",
            (int(limit),),
        )

    def get_forecast(self, town: str, target_date: str) -> dict[str, Any] | None:
        rows = self._all(
            "SELECT town, target_date, chance, alert FROM forecast_log WHERE town = ? AND target_date = ?",
            (town, target_date),
        )
        return rows[0] if rows else None

    def matched(self, town: str | None = None) -> list[dict[str, Any]]:
        """Forecasts that now have an observed outcome."""
        sql = (
            "SELECT f.town AS town, f.target_date AS target_date, f.chance AS chance, f.alert AS alert, "
            "o.rained AS rained FROM forecast_log f JOIN observed o "
            "ON o.town = f.town AND o.target_date = f.target_date"
        )
        if town:
            return self._all(sql + " WHERE f.town = ? ORDER BY f.target_date", (town,))
        return self._all(sql + " ORDER BY f.town, f.target_date")

    def counts(self) -> dict[str, dict[str, Any]]:
        """Per-town counts of forecasts, reports and ratings."""
        out: dict[str, dict[str, Any]] = {}

        def slot(t: str) -> dict[str, Any]:
            return out.setdefault(t, {"forecasts": 0, "reports": 0, "reports_yes": 0, "ratings": 0, "avg_rating": None})

        for r in self._all("SELECT town, COUNT(*) AS n FROM forecast_log GROUP BY town"):
            slot(r["town"])["forecasts"] = r["n"]
        for r in self._all(
            "SELECT town, COUNT(*) AS n, SUM(CASE WHEN outcome = 'yes' THEN 1 ELSE 0 END) AS y "
            "FROM outcome_reports GROUP BY town"
        ):
            s = slot(r["town"])
            s["reports"], s["reports_yes"] = r["n"], int(r["y"] or 0)
        for r in self._all("SELECT town, COUNT(*) AS n, AVG(stars) AS a FROM ratings GROUP BY town"):
            s = slot(r["town"])
            s["ratings"], s["avg_rating"] = r["n"], None if r["a"] is None else round(float(r["a"]), 2)
        return out
