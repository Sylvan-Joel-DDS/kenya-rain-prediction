"""Pack and unpack the raw data so it can be shared (e.g. through Google Drive).

The zip holds ``<city>/<file>.json`` entries plus ``PACK_INFO.json`` (file count, fingerprint,
creation time, source manifest). ``unpack`` only extracts ``<city>/<file>.json`` entries into the
right folder, whatever top-level folder name the zip was made with, and ignores anything else.
"""

from __future__ import annotations

import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from kenya_rain import fingerprint as fp

INFO_NAME = "PACK_INFO.json"


def data_fingerprint(raw_dir: Path) -> str:
    return fp.raw_fingerprint(raw_dir, None, include_manifest=False)[:12]


def pack_raw(raw_dir: Path, out_zip: Path) -> dict[str, Any]:
    """Zip every raw JSON under ``raw_dir/<city>/`` (not the machine-specific manifest)."""
    files = sorted(p for p in raw_dir.glob("*/*.json"))
    if not files:
        raise FileNotFoundError(f"No raw JSON files in {raw_dir}. Run `kenya-rain collect` first.")
    info = {
        "files": len(files),
        "cities": sorted({p.parent.name for p in files}),
        "fingerprint": data_fingerprint(raw_dir),
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "note": "Open-Meteo Historical Weather API data (CC BY 4.0). See ATTRIBUTION.md.",
    }
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            zf.write(path, f"{path.parent.name}/{path.name}")
        manifest = raw_dir / "manifest.jsonl"
        if manifest.exists():
            zf.write(manifest, "manifest_source.jsonl")
        zf.writestr(INFO_NAME, json.dumps(info, indent=2))
    info["zip_bytes"] = out_zip.stat().st_size
    return info


def unpack_raw(zip_path: Path, raw_dir: Path, force: bool = False) -> dict[str, Any]:
    """Extract ``<city>/<file>.json`` entries into ``raw_dir``. Existing files are kept unless forced."""
    extracted = skipped = 0
    expected: dict[str, Any] = {}
    with zipfile.ZipFile(zip_path) as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            parts = PurePosixPath(member.filename.replace("\\", "/")).parts
            if parts and parts[-1] == INFO_NAME:
                expected = json.loads(zf.read(member))
                continue
            if len(parts) < 2 or ".." in parts or not parts[-1].endswith(".json"):
                continue  # ignore manifests, README files, anything unexpected
            target = raw_dir / parts[-2] / parts[-1]  # last two parts: tolerate a wrapper folder
            if target.exists() and not force:
                skipped += 1
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(member))
            extracted += 1
    actual = data_fingerprint(raw_dir)
    return {
        "extracted": extracted,
        "skipped_existing": skipped,
        "expected_fingerprint": expected.get("fingerprint"),
        "fingerprint": actual,
        "matches_pack": (expected.get("fingerprint") == actual) if expected else None,
    }
