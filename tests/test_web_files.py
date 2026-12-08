"""The mobile web app files: manifest, icons, no inline code (our Content-Security-Policy forbids it)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[1] / "web"


def test_manifest_is_installable():
    m = json.loads((WEB / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert m["display"] == "standalone" and m["start_url"] == "/"
    sizes = {i["sizes"] for i in m["icons"]}
    assert {"192x192", "512x512"} <= sizes
    for icon in m["icons"]:
        assert (WEB / icon["src"].lstrip("/")).is_file(), icon["src"]
    assert any(i.get("purpose") == "maskable" for i in m["icons"])


@pytest.mark.parametrize("page", ["index.html", "admin.html"])
def test_pages_have_no_inline_scripts_or_styles(page):
    html = (WEB / page).read_text(encoding="utf-8")
    assert not re.search(r"<script(?![^>]*\bsrc=)", html), "inline <script> would be blocked by the CSP"
    assert " style=" not in html and "<style" not in html
    assert not re.search(r"\son[a-z]+=", html), "inline event handlers would be blocked by the CSP"
    for ref in re.findall(r'(?:src|href)="(/[^"]+)"', html):
        assert (WEB / ref.lstrip("/")).is_file(), f"missing file for {ref}"


def test_every_id_used_by_the_script_exists():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    js = (WEB / "app.js").read_text(encoding="utf-8")
    ids = set(re.findall(r'\$\("([\w-]+)"\)', js)) | {"view-" + v for v in ("forecast", "feedback", "towns")}
    ids -= {"view-"}
    missing = [i for i in sorted(ids) if f'id="{i}"' not in html]
    assert not missing, f"ids used in app.js but not in index.html: {missing}"


def test_admin_script_ids_exist():
    html = (WEB / "admin.html").read_text(encoding="utf-8")
    js = (WEB / "admin.js").read_text(encoding="utf-8")
    missing = [i for i in sorted(set(re.findall(r'\$\("([\w-]+)"\)', js))) if f'id="{i}"' not in html]
    assert not missing, missing


def test_script_writes_text_safely():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    # innerHTML is only used for the fixed star icon, never with data from the server
    uses = re.findall(r"innerHTML\s*=\s*(.+)", js)
    assert len(uses) == 1 and uses[0].lstrip().startswith("'<svg")


def test_service_worker_never_touches_the_api():
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    assert '"/api/"' in sw and 'req.method !== "GET"' in sw


def test_app_shell_has_tab_bar_town_chips_and_sheet():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert html.count('data-view="') == 3                      # Today, Towns, Feedback tabs
    assert 'id="chips"' in html and '<dialog id="sheet"' in html
    assert "Not an official forecast" in html and "CC BY 4.0" in html   # required wording stays
    assert (WEB / "sw.js").read_text(encoding="utf-8").count("rain-shell-v") == 1
