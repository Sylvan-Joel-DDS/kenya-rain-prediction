"""Table I/O: Parquet when pyarrow is available, CSV otherwise."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)


def write_table(df: pd.DataFrame, path: Path, also_csv: bool = False) -> Path:
    """Write ``df`` to ``path`` (.parquet). Falls back to .csv if pyarrow is missing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        df.to_parquet(path, index=False)
        written = path
    except ImportError:
        written = path.with_suffix(".csv")
        log.warning("pyarrow not installed; writing %s instead", written.name)
        df.to_csv(written, index=False)
        return written
    if also_csv:
        df.to_csv(path.with_suffix(".csv"), index=False)
    return written


def read_table(path: Path) -> pd.DataFrame:
    """Read a table written by :func:`write_table`, whichever format exists."""
    if path.exists() and path.suffix == ".parquet":
        return pd.read_parquet(path)
    csv = path.with_suffix(".csv")
    if csv.exists():
        return pd.read_csv(csv, parse_dates=[c for c in ("time", "date") if c in _header(csv)])
    raise FileNotFoundError(f"Neither {path} nor {csv} exists. Run the earlier pipeline step.")


def _header(csv: Path) -> list[str]:
    return list(pd.read_csv(csv, nrows=0).columns)
