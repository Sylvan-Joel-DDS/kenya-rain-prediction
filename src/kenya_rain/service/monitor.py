"""Town monitoring and the rollout gates (see configs/towns.yaml)."""

from __future__ import annotations

from typing import Any

from kenya_rain.service.store import Store
from kenya_rain.service.towns import GATES, Town


def honesty(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """How well the stated chances match what happened, for forecasts with a known outcome.

    ``gap`` is |average stated chance - share of days it rained|, a coarse check: an average can look
    right while single days are not. ``brier`` is the mean squared error of the chances (lower is better).
    """
    n = len(rows)
    if n == 0:
        return {"days": 0, "avg_chance": None, "rain_rate": None, "gap": None, "brier": None,
                "alerts": 0, "alerts_right": 0, "rainy_days": 0, "rainy_days_caught": 0}
    avg = sum(r["chance"] for r in rows) / n
    rate = sum(r["rained"] for r in rows) / n
    brier = sum((r["chance"] - r["rained"]) ** 2 for r in rows) / n
    alerts = [r for r in rows if r["alert"]]
    rainy = [r for r in rows if r["rained"]]
    return {
        "days": n,
        "avg_chance": round(avg, 3),
        "rain_rate": round(rate, 3),
        "gap": round(abs(avg - rate), 3),
        "brier": round(brier, 3),
        "alerts": len(alerts),
        "alerts_right": sum(1 for r in alerts if r["rained"]),
        "rainy_days": len(rainy),
        "rainy_days_caught": sum(1 for r in rainy if r["alert"]),
    }


def evaluate_gates(town: Town, stats: dict[str, Any], gates_cfg: dict[str, Any]) -> dict[str, bool]:
    """Pass/fail for each of the four rollout gates.

    ``history`` and ``beats_baseline`` are checked offline by the team and recorded in towns.yaml;
    the other two are measured here from live reports and outcomes.
    """
    h = stats["honesty"]
    enough_days = h["days"] >= gates_cfg["honesty_min_days"]
    return {
        "history": "history" in town.gates_passed,
        "beats_baseline": "beats_baseline" in town.gates_passed,
        "honest_percentages": bool(enough_days and h["gap"] is not None and h["gap"] <= gates_cfg["honesty_max_gap"]),
        "user_reports": stats["reports"] >= gates_cfg["min_user_reports"],
    }


def town_summary(store: Store, towns: dict[str, Town], gates_cfg: dict[str, Any]) -> list[dict[str, Any]]:
    counts = store.counts()
    out = []
    for key, town in towns.items():
        c = counts.get(key, {"forecasts": 0, "reports": 0, "reports_yes": 0, "ratings": 0, "avg_rating": None})
        stats = {**c, "honesty": honesty(store.matched(key))}
        gates = evaluate_gates(town, stats, gates_cfg)
        out.append(
            {
                "town": key,
                "name": town.name,
                "status": town.status,
                **stats,
                "gates": gates,
                "gates_passed": sum(gates.values()),
                "gates_total": len(GATES),
            }
        )
    return out
