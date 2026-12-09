"""NASA POWER helper: parsing and the download-once behaviour, with no network."""
import pandas as pd
import pytest

from kenya_rain.data import power

PAYLOAD = {"properties": {"parameter": {"PRECTOTCORR": {"20160101": 0.0, "20160102": 3.25, "20160103": -999.0}}}}
CITIES = {"nairobi": {"latitude": -1.29, "longitude": 36.82}, "eldoret": {"latitude": 0.51, "longitude": 35.27}}


class FakeResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return PAYLOAD


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append(params)
        return FakeResponse()


def test_parse_marks_missing_days_and_keeps_columns():
    df = power.parse_power(PAYLOAD, "nairobi")
    assert list(df.columns) == ["date", "power_mm", "city"]
    assert df["date"].tolist() == list(pd.to_datetime(["2016-01-01", "2016-01-02", "2016-01-03"]))
    assert df["power_mm"].iloc[1] == 3.25 and pd.isna(df["power_mm"].iloc[2])


def test_parse_rejects_unexpected_response():
    with pytest.raises(ValueError):
        power.parse_power({"messages": ["bad request"]}, "nairobi")


def test_download_once_then_reuse(tmp_path):
    path = tmp_path / "crosscheck" / "power_all_towns.csv"
    s = FakeSession()
    first = power.ensure_power_csv(path, CITIES, 2016, 2016, session=s)
    assert path.exists() and len(s.calls) == 2 and set(first["city"]) == {"nairobi", "eldoret"}
    assert s.calls[0]["parameters"] == "PRECTOTCORR" and s.calls[0]["start"] == "20160101"
    again = power.ensure_power_csv(path, CITIES, 2016, 2016, session=s)
    assert len(s.calls) == 2 and len(again) == len(first)          # no second download
    saved = pd.read_csv(path)
    assert list(saved.columns) == ["date", "power_mm", "city"]


def test_fetch_gives_up_after_retries(monkeypatch):
    monkeypatch.setattr(power.time, "sleep", lambda s: None)

    class Broken:
        def get(self, *a, **k):
            raise power.requests.ConnectionError("down")

    with pytest.raises(RuntimeError):
        power.fetch_point(0.0, 0.0, 2016, 2016, retries=2, session=Broken())
