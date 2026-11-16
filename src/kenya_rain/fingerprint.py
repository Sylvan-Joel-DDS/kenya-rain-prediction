"""Cache fingerprints: skip a pipeline step when neither inputs nor settings changed.

A step's fingerprint is a SHA-256 over (a) the configuration it depends on and
(b) its input data. The stamp is stored next to the step's outputs; if the stamp matches
and the outputs exist, the step is skipped (use ``--force`` to rebuild anyway).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def object_fingerprint(obj: Any) -> str:
    """Stable hash of any JSON-serialisable object (key order and YAML comments don't matter)."""
    text = json.dumps(obj, sort_keys=True, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def raw_fingerprint(
    raw_dir: Path, cities: list[str] | None = None, include_manifest: bool = True
) -> str:
    """Hash of the raw JSON inventory: relative path + size for each file, plus the manifest.

    Pass ``include_manifest=False`` to compare data across machines (manifests differ by machine).
    """
    entries: list[tuple[str, int]] = []
    if raw_dir.exists():
        for path in sorted(raw_dir.rglob("*.json")):
            rel = path.relative_to(raw_dir)
            if cities and rel.parts[0] not in cities:
                continue
            entries.append((str(rel), path.stat().st_size))
    manifest = raw_dir / "manifest.jsonl"
    manifest_hash = (
        hashlib.sha256(manifest.read_bytes()).hexdigest()
        if include_manifest and manifest.exists()
        else ""
    )
    return object_fingerprint({"files": entries, "manifest": manifest_hash})


def combine(*parts: str) -> str:
    return object_fingerprint(list(parts))


def read_stamp(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return None


def write_stamp(path: Path, fingerprint: str, **extra: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"fingerprint": fingerprint, **extra}, indent=2), encoding="utf-8")


def is_current(stamp_path: Path, fingerprint: str, outputs: list[Path]) -> bool:
    """True if the stored stamp matches the fingerprint and every listed output exists."""
    stamp = read_stamp(stamp_path)
    return bool(stamp and stamp.get("fingerprint") == fingerprint and all(p.exists() for p in outputs))
