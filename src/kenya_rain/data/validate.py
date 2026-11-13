"""Data-quality checks for the hourly table."""

from __future__ import annotations

from typing import Any

import pandas as pd


def quality_report(hourly: pd.DataFrame, ranges: dict[str, list[float]]) -> dict[str, Any]:
    """Summarise gaps, duplicates, nulls and out-of-range values per city."""
    report: dict[str, Any] = {"cities": {}}
    for city, g in hourly.groupby("city"):
        g = g.sort_values("time")
        expected = pd.date_range(g["time"].min(), g["time"].max(), freq="h")
        out_of_range = {
            col: int(((g[col] < lo) | (g[col] > hi)).sum())
            for col, (lo, hi) in ranges.items()
            if col in g
        }
        report["cities"][city] = {
            "rows": len(g),
            "first": str(g["time"].min()),
            "last": str(g["time"].max()),
            "missing_hours": int(len(expected) - g["time"].nunique()),
            "duplicate_hours": int(g["time"].duplicated().sum()),
            "null_values": {c: int(g[c].isna().sum()) for c in ranges if c in g},
            "out_of_range": out_of_range,
        }
    return report


def report_problems(report: dict[str, Any]) -> list[str]:
    """Flatten a report into human-readable problem lines (empty list = clean)."""
    problems: list[str] = []
    for city, r in report["cities"].items():
        if r["missing_hours"]:
            problems.append(f"{city}: {r['missing_hours']} missing hours")
        if r["duplicate_hours"]:
            problems.append(f"{city}: {r['duplicate_hours']} duplicate hours")
        for col, n in r["null_values"].items():
            if n:
                problems.append(f"{city}: {n} null values in {col}")
        for col, n in r["out_of_range"].items():
            if n:
                problems.append(f"{city}: {n} out-of-range values in {col}")
    return problems
