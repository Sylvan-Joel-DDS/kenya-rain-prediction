import json
import tempfile
from pathlib import Path

from helpers import VAR_MAP, small_hourly
from kenya_rain.data.clean import aggregate_daily, flatten_response, load_raw_hourly
from kenya_rain.data.validate import quality_report, report_problems
from kenya_rain.synthetic import to_api_payload


def test_flatten_and_load_roundtrip():
    h = small_hourly(end="2016-01-10")
    flat = flatten_response(to_api_payload(h), "nairobi", VAR_MAP)
    assert len(flat) == len(h) and {"precip_mm", "temp_c", "cloud_pct"} <= set(flat.columns)
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "nairobi"
        d.mkdir()
        (d / "a.json").write_text(json.dumps(to_api_payload(h)))
        (d / "b.json").write_text(json.dumps(to_api_payload(h)))  # duplicate file -> deduplicated
        loaded = load_raw_hourly(VAR_MAP, raw_dir=Path(tmp))
        assert len(loaded) == len(h)


def test_daily_aggregation_sums_rain_and_drops_incomplete_days():
    h = small_hourly(end="2016-01-10")
    h = h.iloc[:-5]  # last day now has 19 hours
    daily = aggregate_daily(h)
    assert daily["n_hours"].eq(24).all()
    assert daily["date"].max() < h["time"].max().normalize()
    day = daily.iloc[3]
    mask = h["time"].dt.normalize() == day["date"]
    assert abs(day["precip_mm"] - h.loc[mask, "precip_mm"].sum()) < 1e-9
    assert day["temp_min"] <= day["temp_mean"] <= day["temp_max"]


def test_quality_report_flags_gaps_and_bad_values():
    h = small_hourly(end="2016-01-05").drop(index=[10, 11])
    h.loc[h.index[0], "humidity_pct"] = 140
    ranges = {"humidity_pct": [0, 100], "precip_mm": [0, 200]}
    problems = report_problems(quality_report(h, ranges))
    assert any("2 missing hours" in p for p in problems)
    assert any("out-of-range" in p and "humidity_pct" in p for p in problems)
