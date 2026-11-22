import json
import tempfile
from pathlib import Path

import pytest

from kenya_rain import share, verify
from kenya_rain.config import load_config
from kenya_rain.data import access, collect
from kenya_rain.synthetic import make_synthetic_hourly, to_api_payload
from test_collect import FakeSession


def _cfg():
    cfg = load_config()
    cfg["data"]["api"]["sleep_seconds"] = 0
    cfg["data"]["period"]["start_year"] = cfg["data"]["period"]["end_year"] = 2016
    return cfg


def _payload():
    return to_api_payload(make_synthetic_hourly(cities=("nairobi",), start="2015-12-25", end="2016-12-31", seed=1))


def test_complete_data_needs_no_requests():
    cfg, payload = _cfg(), _payload()
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp)
        collect.collect_all(cfg, cities=["nairobi"], session=FakeSession(payload), raw_dir=raw)
        s = FakeSession(payload)
        out = access.get_data(cfg, raw, cities=["nairobi"], session=s)
        assert s.calls == 0 and not out["report"]["problems"]
        assert out["actions"] == ["data already complete, nothing to do"]


def test_missing_data_is_fetched_from_the_source_and_checked():
    cfg, s = _cfg(), FakeSession(_payload())
    with tempfile.TemporaryDirectory() as tmp:
        out = access.get_data(cfg, Path(tmp), cities=["nairobi"], session=s)
        assert s.calls == 1 and out["report"]["problems"] == []
        assert not list(Path(tmp).rglob("*.part"))  # atomic write leaves no half files


def test_damaged_file_is_removed_and_fetched_again():
    cfg, payload = _cfg(), _payload()
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp)
        collect.collect_all(cfg, cities=["nairobi"], session=FakeSession(payload), raw_dir=raw)
        victim = next((raw / "nairobi").glob("*.json"))
        victim.write_text(victim.read_text()[:500])           # truncated, unreadable
        assert verify.data_report(cfg, raw, cities=["nairobi"])["bad_files"]
        s = FakeSession(payload)
        out = access.get_data(cfg, raw, cities=["nairobi"], session=s)
        assert s.calls == 1 and out["report"]["problems"] == []
        assert json.loads(victim.read_text()) == payload


def test_snapshot_zip_or_folder_fills_the_data_without_any_request():
    cfg, payload = _cfg(), _payload()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        src = tmp / "src"
        collect.collect_all(cfg, cities=["nairobi"], session=FakeSession(payload), raw_dir=src)
        share.pack_raw(src, tmp / "snap.zip")
        for source in (str(tmp / "snap.zip"), str(src)):
            raw = tmp / ("dst_" + Path(source).suffix.strip("."))
            s = FakeSession(payload)
            out = access.get_data(cfg, raw, source=source, cities=["nairobi"], session=s)
            assert s.calls == 0 and out["report"]["problems"] == []


def test_unknown_snapshot_path_is_a_clear_error():
    with pytest.raises(FileNotFoundError):
        share.fetch_source("/no/such/snapshot.zip", Path("."))
