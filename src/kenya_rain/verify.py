"""Checks that the environment and the raw data are complete and consistent.

``kenya-rain check data`` is the data gate: every planned city-year file must exist, be readable,
have the expected number of hourly rows and variables, and match the pinned timezone and model.
Any machine that passes holds equivalent data, however it was obtained. The short codes printed
next to it are informational only (a re-download can change metadata such as
``generationtime_ms`` without changing a single weather value), so nobody has to match them.
"""

from __future__ import annotations

import hashlib
import json
import platform
from importlib import metadata
from pathlib import Path
from typing import Any

from kenya_rain import fingerprint as fp
from kenya_rain.data.collect import MANIFEST_NAME, plan_requests

KEY_PACKAGES = ["numpy", "pandas", "scikit-learn", "pyarrow", "lightgbm", "matplotlib",
                "seaborn", "requests", "PyYAML", "joblib", "streamlit"]
REQUIRED = {"numpy", "pandas", "scikit-learn", "matplotlib", "requests", "PyYAML", "joblib"}


def environment_report(lock_file: Path | None = None) -> dict[str, Any]:
    """Python and key package versions, a short fingerprint, and lock-file mismatches."""
    packages: dict[str, str | None] = {}
    for name in KEY_PACKAGES:
        try:
            packages[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            packages[name] = None
    problems = [f"required package missing: {n}" for n, v in packages.items()
                if v is None and n in REQUIRED]
    try:
        kenya_rain_version = metadata.version("kenya-rain")
    except metadata.PackageNotFoundError:
        kenya_rain_version = None
        problems.append("kenya-rain is not installed (run `pip install -e .`)")
    major_minor = ".".join(platform.python_version().split(".")[:2])
    digest_input = json.dumps({"python": major_minor, "packages": packages}, sort_keys=True)
    report: dict[str, Any] = {
        "python": platform.python_version(),
        "platform": platform.system(),
        "kenya_rain": kenya_rain_version,
        "packages": packages,
        "fingerprint": hashlib.sha256(digest_input.encode()).hexdigest()[:12],
        "problems": problems,
    }
    if lock_file is not None and lock_file.exists():
        pins = {}
        for line in lock_file.read_text(encoding="utf-8").splitlines():
            if "==" in line and not line.startswith("#"):
                n, v = line.split("==", 1)
                pins[n.strip().lower().replace("_", "-")] = v.strip()
        mismatches = []
        for name, installed in packages.items():
            key = name.lower().replace("_", "-")
            if installed and key in pins and pins[key] != installed:
                mismatches.append(f"{name}: installed {installed}, lock file has {pins[key]}")
        report["lock_mismatches"] = mismatches
        report["problems"] += [f"differs from requirements-lock.txt: {m}" for m in mismatches]
    return report


def data_report(
    cfg: dict[str, Any],
    raw_dir: Path,
    cities: list[str] | None = None,
    years: tuple[int, int] | None = None,
) -> dict[str, Any]:
    """Check that every planned city-year file exists and is complete."""
    data_cfg = cfg["data"]
    selected = {k: v for k, v in cfg["cities"].items() if cities is None or k in cities}
    y0, y1 = years or (data_cfg["period"]["start_year"], data_cfg["period"]["end_year"])
    specs = plan_requests(selected, y0, y1, data_cfg["period"]["buffer_days"])
    variables = list(data_cfg["hourly_variables"])

    problems: list[str] = []
    missing_files: list[str] = []   # not on disk: fetching them again fixes it
    bad_files: list[str] = []       # on disk but unreadable or truncated: delete and fetch again
    per_city: dict[str, dict[str, Any]] = {
        c: {"files": 0, "expected_files": 0, "hourly_rows": 0, "nulls": 0, "grid": None}
        for c in selected
    }
    for spec in specs:
        entry = per_city[spec.city]
        entry["expected_files"] += 1
        path = raw_dir / spec.city / spec.filename
        rel = f"{spec.city}/{spec.filename}"
        if not path.exists():
            problems.append(f"missing file: {rel}")
            missing_files.append(rel)
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            hourly = payload["hourly"]
        except (ValueError, KeyError):
            problems.append(f"unreadable or malformed JSON: {rel}")
            bad_files.append(rel)
            continue
        entry["files"] += 1
        expected_hours = ((spec.end_date - spec.start_date).days + 1) * 24
        n = len(hourly.get("time", []))
        entry["hourly_rows"] += n
        if n != expected_hours:
            problems.append(f"{spec.filename}: {n} hourly rows, expected {expected_hours}")
            bad_files.append(rel)
        for var in variables:
            if var not in hourly:
                problems.append(f"{spec.filename}: variable missing: {var}")
                bad_files.append(rel)
                continue
            nulls = sum(v is None for v in hourly[var])
            entry["nulls"] += nulls
            if nulls:
                problems.append(f"{spec.filename}: {nulls} null values in {var}")
        if payload.get("timezone") != data_cfg["api"]["timezone"]:
            problems.append(f"{spec.filename}: timezone is {payload.get('timezone')}")
        entry["grid"] = (payload.get("latitude"), payload.get("longitude"))

    manifest = raw_dir / MANIFEST_NAME
    models_seen: set[str] = set()
    if manifest.exists():
        for line in manifest.read_text(encoding="utf-8").splitlines():
            models_seen.add(str(json.loads(line).get("params", {}).get("models")))
    pinned = data_cfg["api"].get("reanalysis_model")
    if pinned and models_seen and models_seen != {pinned}:
        problems.append(f"manifest shows models={sorted(models_seen)}, config pins '{pinned}'")

    return {
        "expected_files": sum(c["expected_files"] for c in per_city.values()),
        "found_files": sum(c["files"] for c in per_city.values()),
        "total_hourly_rows": sum(c["hourly_rows"] for c in per_city.values()),
        "cities": per_city,
        "manifest_models": sorted(models_seen),
        "fingerprint": fp.raw_fingerprint(raw_dir, cities, include_manifest=False)[:12],  # informational
        "missing_files": missing_files,
        "bad_files": sorted(set(bad_files)),
        "problems": problems,
    }


def format_report(env: dict | None, data: dict | None) -> str:
    lines: list[str] = []
    if env:
        lines += ["ENVIRONMENT", f"  python {env['python']} on {env['platform']}",
                  f"  kenya-rain installed: {env['kenya_rain']}"]
        lines += [f"  {n:13s} {v or 'not installed'}" for n, v in env["packages"].items()]
        lines.append(f"  environment code (informational): {env['fingerprint']}")
    if data:
        lines += ["", "DATA",
                  f"  files: {data['found_files']} of {data['expected_files']}",
                  f"  hourly rows: {data['total_hourly_rows']:,}",
                  f"  manifest models: {data['manifest_models'] or 'no manifest here'}"]
        for city, c in data["cities"].items():
            grid = f"grid=({c['grid'][0]}, {c['grid'][1]})" if c["grid"] else "grid=n/a"
            lines.append(f"  {city:8s} files {c['files']}/{c['expected_files']}  "
                         f"rows {c['hourly_rows']:,}  nulls {c['nulls']}  {grid}")
        lines.append(f"  data code (informational, may differ between downloads): {data['fingerprint']}")
    problems = (env or {}).get("problems", []) + (data or {}).get("problems", [])
    lines += ["", "RESULT: " + ("all checks passed" if not problems else f"{len(problems)} problem(s)")]
    lines += [f"  - {p}" for p in problems[:40]]
    if len(problems) > 40:
        lines.append(f"  ... and {len(problems) - 40} more")
    return "\n".join(lines)
