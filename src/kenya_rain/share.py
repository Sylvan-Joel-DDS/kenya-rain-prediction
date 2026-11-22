"""Pack and unpack the raw data so it can be shared (e.g. through Google Drive).

The zip holds ``<city>/<file>.json`` entries plus ``PACK_INFO.json`` (file count, creation time,
informational content code, source manifest). ``unpack`` only extracts ``<city>/<file>.json`` entries into the
right folder, whatever top-level folder name the zip was made with, and ignores anything else.
"""

from __future__ import annotations

import json
import re
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from kenya_rain import fingerprint as fp

INFO_NAME = "PACK_INFO.json"
RAW_NAME = re.compile(r"^(?P<city>[a-z]+)_\d{8}_\d{8}\.json$")


def fetch_source(source: str, workdir: Path, timeout: int = 120) -> Path:
    """Return a local path for a data snapshot: a zip, a folder, or an http(s) URL to a zip."""
    if source.lower().startswith(("http://", "https://")):
        import requests

        workdir.mkdir(parents=True, exist_ok=True)
        dest = workdir / "snapshot.zip"
        with requests.get(source, stream=True, timeout=timeout) as resp:
            resp.raise_for_status()
            with open(dest, "wb") as fh:
                for chunk in resp.iter_content(chunk_size=1 << 20):
                    fh.write(chunk)
        if not zipfile.is_zipfile(dest):
            raise ValueError(
                "The link did not return a zip file. Google Drive share links often return a web "
                "page instead; use a direct-download link such as a GitHub Release asset."
            )
        return dest
    path = Path(source).expanduser()
    if not path.exists():
        raise FileNotFoundError(f"Data snapshot not found: {path}")
    return path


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


def _unpack_folder(folder: Path, raw_dir: Path, force: bool) -> tuple[int, int]:
    extracted = skipped = 0
    for path in sorted(folder.rglob("*.json")):
        m = RAW_NAME.match(path.name)
        if not m:
            continue  # manifests, reports and anything else are ignored
        target = raw_dir / m["city"] / path.name
        if target.exists() and not force:
            skipped += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        extracted += 1
    return extracted, skipped


def unpack_raw(zip_path: Path, raw_dir: Path, force: bool = False) -> dict[str, Any]:
    """Extract ``<city>/<file>.json`` entries into ``raw_dir``. Existing files are kept unless forced.

    ``zip_path`` may also be a folder that holds the city JSON files.
    """
    extracted = skipped = 0
    expected: dict[str, Any] = {}
    if Path(zip_path).is_dir():
        extracted, skipped = _unpack_folder(Path(zip_path), raw_dir, force)
        return {"extracted": extracted, "skipped_existing": skipped, "expected_fingerprint": None,
                "fingerprint": data_fingerprint(raw_dir), "matches_pack": None}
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
