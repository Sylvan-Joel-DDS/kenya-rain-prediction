"""Project paths and YAML configuration loading."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(os.environ.get("KENYA_RAIN_ROOT", Path(__file__).resolve().parents[2]))
CONFIG_DIR = PROJECT_ROOT / "configs"
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw" / "open_meteo"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
TABLES_DIR = REPORTS_DIR / "tables"


def load_yaml(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_config(config_dir: Path | None = None) -> dict[str, Any]:
    """Return one dict with the keys ``cities``, ``data`` and ``model``."""
    config_dir = config_dir or CONFIG_DIR
    return {
        "cities": load_yaml(config_dir / "cities.yaml")["cities"],
        "data": load_yaml(config_dir / "data.yaml"),
        "model": load_yaml(config_dir / "model.yaml"),
    }
