"""Get the project data, however you can: one command that always ends with a complete, checked copy.

    already complete      -> nothing to do
    --from <zip|folder|URL> -> take the files from a snapshot first (fast, no API calls)
    anything still missing or damaged -> download just those files from Open-Meteo

The Open-Meteo ERA5 archive is public and free for non-commercial use, so nobody needs the team's
Google Drive copy: ``kenya-rain data`` rebuilds the same dataset from the source. The snapshot route
only saves time (about 50 requests).
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from kenya_rain import share, verify
from kenya_rain.data import collect


def get_data(
    cfg: dict[str, Any],
    raw_dir: Path,
    source: str | None = None,
    cities: list[str] | None = None,
    session: Any = None,
) -> dict[str, Any]:
    """Make ``raw_dir`` complete. Returns ``{"actions": [...], "report": data_report}``."""
    actions: list[str] = []
    report = verify.data_report(cfg, raw_dir, cities=cities)
    if not report["problems"]:
        return {"actions": ["data already complete, nothing to do"], "report": report}

    if source:
        with tempfile.TemporaryDirectory() as tmp:
            local = share.fetch_source(source, Path(tmp))
            info = share.unpack_raw(local, raw_dir)
        actions.append(f"snapshot: copied {info['extracted']} files, kept {info['skipped_existing']} existing")
        report = verify.data_report(cfg, raw_dir, cities=cities)

    for rel in report["bad_files"]:
        (raw_dir / rel).unlink(missing_ok=True)
    if report["bad_files"]:
        actions.append(f"removed {len(report['bad_files'])} damaged file(s) to fetch them again")
    if report["bad_files"] or report["missing_files"]:
        before = report["found_files"] - len(report["bad_files"])
        collect.collect_all(cfg, cities=cities, session=session, raw_dir=raw_dir)
        report = verify.data_report(cfg, raw_dir, cities=cities)
        actions.append(f"Open-Meteo: fetched {report['found_files'] - before} missing file(s)")
    return {"actions": actions, "report": report}
