import json
import tempfile
from datetime import date
from pathlib import Path

from helpers import small_hourly
from kenya_rain.config import load_config
from kenya_rain.data import collect
from kenya_rain.synthetic import to_api_payload


def test_plan_is_one_request_per_city_year_with_buffer():
    cfg = load_config()
    specs = collect.plan_requests(cfg["cities"], 2016, 2025, buffer_days=7)
    assert len(specs) == 50
    first = [s for s in specs if s.city == "nairobi"][0]
    assert first.start_date == date(2015, 12, 25)
    assert first.end_date == date(2016, 12, 31)
    later = [s for s in specs if s.city == "nairobi"][1]
    assert later.start_date == date(2017, 1, 1)
    assert all(s.end_date.month == 12 and s.end_date.day == 31 for s in specs)


def test_params_use_local_timezone_and_all_variables():
    cfg = load_config()
    spec = collect.plan_requests(cfg["cities"], 2016, 2016)[0]
    params = collect.build_params(spec, cfg["data"])
    assert params["timezone"] == "Africa/Nairobi"
    assert set(params["hourly"].split(",")) == set(cfg["data"]["hourly_variables"])
    assert params["models"] == "era5"  # pinned in configs/data.yaml
    cfg["data"]["api"]["reanalysis_model"] = None
    assert "models" not in collect.build_params(spec, cfg["data"])  # only sent when set


class FakeResponse:
    status_code = 200
    url = "https://example.test/archive?x=1"

    def __init__(self, payload):
        self._p = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._p


class FakeSession:
    def __init__(self, payload):
        self.payload, self.calls = payload, 0

    def get(self, url, params=None, timeout=None):
        self.calls += 1
        return FakeResponse(self.payload)


def test_collect_saves_raw_json_unchanged_writes_manifest_and_skips_cached():
    cfg = load_config()
    cfg["data"]["api"]["sleep_seconds"] = 0
    payload = to_api_payload(small_hourly(end="2016-01-31"))
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp)
        s = FakeSession(payload)
        paths = collect.collect_all(cfg, cities=["nairobi"], years=(2016, 2017), session=s, raw_dir=raw)
        assert s.calls == 2 and all(p.exists() for p in paths)
        assert json.loads(paths[0].read_text()) == payload
        manifest = [json.loads(line) for line in (raw / "manifest.jsonl").read_text().splitlines()]
        assert len(manifest) == 2 and {"params", "sha256", "downloaded_at_utc"} <= set(manifest[0])
        collect.collect_all(cfg, cities=["nairobi"], years=(2016, 2017), session=s, raw_dir=raw)
        assert s.calls == 2  # cached, no new requests
