"""Which towns exist and which of them may be served."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kenya_rain.config import CONFIG_DIR, load_yaml

GATES = ("history", "beats_baseline", "honest_percentages", "user_reports")


@dataclass(frozen=True)
class Town:
    key: str
    name: str
    setting: str
    latitude: float
    longitude: float
    status: str  # live | testing | collecting
    test_pr_auc: float | None = None
    gates_passed: tuple[str, ...] = field(default_factory=tuple)

    @property
    def is_live(self) -> bool:
        return self.status == "live"


def load_towns_config(config_dir: Path | None = None) -> dict[str, Any]:
    return load_yaml((config_dir or CONFIG_DIR) / "towns.yaml")


def load_towns(cfg: dict[str, Any], towns_cfg: dict[str, Any] | None = None) -> dict[str, Town]:
    """Merge ``cities.yaml`` (live towns) with the candidates in ``towns.yaml``."""
    towns_cfg = towns_cfg if towns_cfg is not None else load_towns_config()
    out: dict[str, Town] = {}
    for key, extra in (towns_cfg.get("live") or {}).items():
        info = cfg["cities"].get(key)
        if info is None:
            raise ValueError(f"Live town {key!r} is missing from configs/cities.yaml")
        out[key] = Town(
            key=key,
            name=info["name"],
            setting=info.get("setting", ""),
            latitude=float(info["latitude"]),
            longitude=float(info["longitude"]),
            status="live",
            test_pr_auc=(extra or {}).get("test_pr_auc"),
            gates_passed=GATES,
        )
    for key, info in (towns_cfg.get("candidates") or {}).items():
        if key in out:
            raise ValueError(f"{key!r} is both live and a candidate")
        status = info.get("status", "collecting")
        if status == "live":
            raise ValueError(f"{key!r}: move a town to the 'live' list instead of setting its status")
        out[key] = Town(
            key=key,
            name=info["name"],
            setting=info.get("setting", ""),
            latitude=float(info["latitude"]),
            longitude=float(info["longitude"]),
            status=status,
            gates_passed=tuple(info.get("gates_passed") or ()),
        )
    return out
