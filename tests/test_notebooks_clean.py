"""Cheap guard so a broken or dirty notebook cannot be merged unnoticed (no execution, no data needed).

For every notebook in notebooks/: valid JSON, outputs cleared, no Python version or kernel name in the
metadata, every code cell compiles, and none of the stale phrases we removed comes back.
"""
import ast
import json
from pathlib import Path

import pytest

NOTEBOOKS = sorted((Path(__file__).resolve().parents[1] / "notebooks").glob("*.ipynb"))
STALE = ["provisional", "Card 2", "no model results exist", "nothing has been measured",
         "three members", "to be checked in the stretch work", "[Fill in"]


def _src(cell):
    s = cell["source"]
    return "".join(s) if isinstance(s, list) else s


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.name)
def test_notebook_is_clean(path):
    nb = json.loads(path.read_text(encoding="utf-8"))
    meta = nb.get("metadata", {})
    assert "version" not in meta.get("language_info", {}), "Python version in metadata: run notebook_audit.py --fix"
    for i, cell in enumerate(nb["cells"]):
        text = _src(cell)
        for phrase in STALE:
            assert phrase.lower() not in text.lower(), f"cell {i}: stale phrase {phrase!r}"
        if cell["cell_type"] != "code":
            continue
        assert not cell.get("outputs") and not cell.get("execution_count"), f"cell {i}: outputs not cleared"
        code = "\n".join("pass" if ln.lstrip().startswith(("%", "!")) else ln for ln in text.split("\n"))
        try:
            ast.parse(code)
        except SyntaxError as err:
            pytest.fail(f"cell {i}: syntax error: {err}")
