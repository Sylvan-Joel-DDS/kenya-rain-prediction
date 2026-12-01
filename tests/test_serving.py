"""Tests for live feature building, prediction/thresholding, and mocked live fetch."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pandas as pd
import pytest

from kenya_rain.config import load_config
from kenya_rain.data.clean import aggregate_daily
from kenya_rain.features.build import add_features, selected_features
from kenya_rain.live import fetch_recent_hourly, latest_feature_row
from kenya_rain.models import predict, train
from kenya_rain.synthetic import make_synthetic_hourly


def _toy_cfg() -> dict:
    cfg = json.loads(json.dumps(load_config()))
    cfg["data"]["period"]["start_year"] = 2016
    cfg["model"]["split"] = {
        "train_years": [2016, 2017],
        "validation_years": [2018, 2018],
        "test_years": [2019, 2019],
    }
    cfg["model"]["models"] = {
        "logistic_regression": {"grid": {"C": [1.0]}},
        "random_forest": {"grid": {"n_estimators": [20], "max_depth": [4], "min_samples_leaf": [5]}},
    }
    return cfg


def test_latest_feature_row_shape_columns_and_short_input():
    cfg = _toy_cfg()
    hourly = make_synthetic_hourly(cities=("nairobi",), start="2015-12-20", end="2016-02-05", seed=2)
    row = latest_feature_row(hourly, cfg)

    expected_feats = selected_features(cfg["model"]["features"])
    assert len(row) == 1
    assert set(expected_feats) <= set(row.columns)
    assert not row[expected_feats].isna().any().any()

    short_hourly = make_synthetic_hourly(cities=("nairobi",), start="2016-01-01", end="2016-01-03", seed=2)
    with pytest.raises(ValueError):
        latest_feature_row(short_hourly, cfg)


def test_predict_probabilities_threshold_and_dropped_feature_ignored():
    cfg = _toy_cfg()
    cfg["model"]["features"]["drop"] = ["wind_max"]
    hourly = make_synthetic_hourly(cities=("nairobi",), start="2015-12-25", end="2019-12-31", seed=3)
    table = add_features(
        aggregate_daily(hourly, cfg["data"]["quality"]["min_hours_per_day"]),
        precip_lags=cfg["model"]["features"]["precip_lags"],
        rolling_windows=tuple(cfg["model"]["features"]["rolling_windows"]),
        threshold_mm=cfg["data"]["target"]["rain_threshold_mm"],
        start_date="2016-01-01",
    )

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        train.run_training(table, cfg, tmp_path / "models", tmp_path / "tables")
        bundle = predict.load_bundle(tmp_path / "models" / "rain_model.joblib")

        sample = table.tail(4).copy()
        assert "wind_max" in sample.columns

        probs = predict.predict_rain_probability(bundle, sample)
        assert probs.shape == (4,)
        assert ((probs >= 0.0) & (probs <= 1.0)).all()

        threshold = float(bundle["metadata"]["threshold"])
        preds_yes_no = ["yes" if p >= threshold else "no" for p in probs]
        assert len(preds_yes_no) == 4
        assert set(preds_yes_no) <= {"yes", "no"}


def test_fetch_recent_hourly_uses_mock_response():
    cfg = load_config()
    city_key = next(iter(cfg["cities"]))
    hourly_keys = list(cfg["data"]["hourly_variables"].keys())

    times = pd.date_range("2026-01-01 00:00", periods=48, freq="h").strftime("%Y-%m-%dT%H:00").tolist()
    payload = {
        "hourly": {
            "time": times,
            **{k: [0.0 if i == 0 else 1.2 for i in range(len(times))] for k in hourly_keys},
        }
    }

    class _FakeResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return payload

    class _FakeSession:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict]] = []

        def get(self, url: str, params: dict | None = None, timeout: float | None = None) -> _FakeResp:
            self.calls.append((url, params or {}))
            return _FakeResp()

    session = _FakeSession()
    df = fetch_recent_hourly(city_key, cfg, past_days=2, session=session)

    assert len(session.calls) == 1
    assert session.calls[0][0] == cfg["data"]["api"]["forecast_url"]
    assert not df.empty
