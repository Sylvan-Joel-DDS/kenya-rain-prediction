import json
import tempfile
from pathlib import Path

from kenya_rain import verify
from kenya_rain.config import load_config
from kenya_rain.synthetic import make_synthetic_hourly, to_api_payload


def _write_nairobi_2016(raw: Path, payload=None):
    cfg = load_config()
    h = make_synthetic_hourly(cities=("nairobi",), start="2015-12-25", end="2016-12-31", seed=1)
    payload = payload or to_api_payload(h)
    d = raw / "nairobi"
    d.mkdir(parents=True, exist_ok=True)
    (d / "nairobi_20151225_20161231.json").write_text(json.dumps(payload))
    return cfg, payload


def test_environment_report_has_fingerprint_and_core_packages():
    rep = verify.environment_report()
    assert len(rep["fingerprint"]) == 12
    assert rep["packages"]["numpy"] and rep["packages"]["pandas"]
    assert rep["fingerprint"] == verify.environment_report()["fingerprint"]  # stable


def test_complete_file_passes_and_missing_files_are_reported():
    with tempfile.TemporaryDirectory() as tmp:
        cfg, _ = _write_nairobi_2016(Path(tmp))
        rep = verify.data_report(cfg, Path(tmp), cities=["nairobi"], years=(2016, 2016))
        assert rep["found_files"] == 1
        assert rep["total_hourly_rows"] == (366 + 7) * 24  # 2016 is a leap year, plus 7 buffer days
        assert not [p for p in rep["problems"] if "missing file" in p]
        two_years = verify.data_report(cfg, Path(tmp), cities=["nairobi"], years=(2016, 2017))
        assert any("missing file" in p for p in two_years["problems"])


def test_nulls_missing_variables_and_short_files_are_caught():
    with tempfile.TemporaryDirectory() as tmp:
        cfg, payload = _write_nairobi_2016(Path(tmp))
        payload["hourly"]["precipitation"][5] = None
        del payload["hourly"]["cloud_cover"]
        for k in payload["hourly"]:
            payload["hourly"][k] = payload["hourly"][k][:-3]
        _write_nairobi_2016(Path(tmp), payload)
        problems = verify.data_report(cfg, Path(tmp), cities=["nairobi"], years=(2016, 2016))["problems"]
        text = " ".join(problems)
        assert "null values in precipitation" in text
        assert "variable missing: cloud_cover" in text
        assert "hourly rows, expected" in text


def test_data_fingerprint_ignores_manifest_and_changes_with_files():
    with tempfile.TemporaryDirectory() as tmp:
        cfg, _ = _write_nairobi_2016(Path(tmp))
        a = verify.data_report(cfg, Path(tmp), cities=["nairobi"], years=(2016, 2016))["fingerprint"]
        (Path(tmp) / "manifest.jsonl").write_text('{"params": {"models": "era5"}}\n')
        b = verify.data_report(cfg, Path(tmp), cities=["nairobi"], years=(2016, 2016))
        assert a == b["fingerprint"] and b["manifest_models"] == ["era5"]
