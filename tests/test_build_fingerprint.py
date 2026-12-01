import copy

import pytest

from helpers import small_hourly
from kenya_rain import cli
from kenya_rain.config import load_config
from kenya_rain.data.clean import aggregate_daily
from kenya_rain.features.build import add_features, feature_columns, selected_features
from kenya_rain.models import train
from kenya_rain.synthetic import make_synthetic_hourly


def test_build_fingerprint_ignores_drop_but_tracks_the_feature_list(monkeypatch):
    cfg = load_config()
    base = cli._build_fingerprint(cfg, None)

    dropped = copy.deepcopy(cfg)
    dropped["model"]["features"]["drop"] = ["wind_max"]
    assert cli._build_fingerprint(dropped, None) == base      # drop changes inputs, not the table

    monkeypatch.setattr(cli, "feature_columns",
                        lambda *a, **k: [*feature_columns(*a, **k), "brand_new_feature"])
    assert cli._build_fingerprint(cfg, None) != base          # a new feature in code rebuilds the table


def test_empty_drop_in_yaml_means_no_drop():
    features_cfg = {**load_config()["model"]["features"], "drop": None}
    assert selected_features(features_cfg) == feature_columns(
        features_cfg["precip_lags"], tuple(features_cfg["rolling_windows"]))


def test_training_on_a_stale_table_fails_with_a_clear_message():
    import pandas as pd

    cfg = load_config()
    stale = pd.DataFrame({"city": ["nairobi"], "date": [pd.Timestamp("2016-01-01")]})
    with pytest.raises(ValueError, match="kenya-rain build --force"):
        train.run_training(stale, cfg, None, None)


def test_cmd_build_skips_when_unchanged_and_reruns_when_feature_added(monkeypatch, tmp_path):
    from kenya_rain import config as C
    from kenya_rain.io import write_table

    cfg = load_config()
    processed_dir = tmp_path / "processed"
    interim_dir = tmp_path / "interim"
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir(parents=True)

    hourly = small_hourly(cities=("nairobi",), start="2016-01-01", end="2016-01-10", seed=1)
    daily = aggregate_daily(hourly)
    feats = add_features(
        daily,
        precip_lags=cfg["model"]["features"]["precip_lags"],
        rolling_windows=tuple(cfg["model"]["features"]["rolling_windows"]),
        threshold_mm=cfg["data"]["target"]["rain_threshold_mm"],
        start_date="2016-01-01",
    )
    write_table(daily, processed_dir / "daily.parquet")
    write_table(feats, processed_dir / "features.parquet")

    calls = {"load_raw": 0}

    def _fake_load_raw(*args, **kwargs):
        calls["load_raw"] += 1
        return hourly

    monkeypatch.setattr(C, "PROCESSED_DIR", processed_dir)
    monkeypatch.setattr(C, "INTERIM_DIR", interim_dir)
    monkeypatch.setattr(C, "RAW_DIR", raw_dir)
    monkeypatch.setattr(cli.clean, "load_raw_hourly", _fake_load_raw)

    args = cli.argparse.Namespace(cities=["nairobi"], force=False)
    stamp_path = processed_dir / ".build_fingerprint.json"
    outputs = cli._table_exists(processed_dir / "features.parquet") + cli._table_exists(
        processed_dir / "daily.parquet"
    )
    cli.fp.write_stamp(stamp_path, cli._build_fingerprint(cfg, args.cities))

    cli.cmd_build(args, cfg)
    assert calls["load_raw"] == 0
    assert cli.fp.is_current(stamp_path, cli._build_fingerprint(cfg, args.cities), outputs)

    monkeypatch.setattr(
        cli,
        "feature_columns",
        lambda *a, **k: [*feature_columns(*a, **k), "extra_test_feature"],
    )
    cli.cmd_build(args, cfg)
    assert calls["load_raw"] == 1


def test_cmd_train_skips_when_unchanged_and_reruns_with_force(monkeypatch, tmp_path):
    from kenya_rain import config as C
    from kenya_rain.io import write_table

    cfg = copy.deepcopy(load_config())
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

    processed_dir = tmp_path / "processed"
    models_dir = tmp_path / "models"
    tables_dir = tmp_path / "tables"

    hourly = make_synthetic_hourly(cities=("nairobi",), start="2015-12-25", end="2019-12-31", seed=3)
    table = add_features(
        aggregate_daily(hourly, cfg["data"]["quality"]["min_hours_per_day"]),
        precip_lags=cfg["model"]["features"]["precip_lags"],
        rolling_windows=tuple(cfg["model"]["features"]["rolling_windows"]),
        threshold_mm=cfg["data"]["target"]["rain_threshold_mm"],
        start_date="2016-01-01",
    )
    write_table(table, processed_dir / "features.parquet")
    cli.fp.write_stamp(processed_dir / ".build_fingerprint.json", "build-fp-v1")

    monkeypatch.setattr(C, "PROCESSED_DIR", processed_dir)
    monkeypatch.setattr(C, "MODELS_DIR", models_dir)
    monkeypatch.setattr(C, "TABLES_DIR", tables_dir)

    train_calls = {"count": 0}
    orig_run_training = cli.train.run_training

    def _wrapped_run_training(*args, **kwargs):
        train_calls["count"] += 1
        return orig_run_training(*args, **kwargs)

    monkeypatch.setattr(cli.train, "run_training", _wrapped_run_training)

    # Initial train runs once
    cli.cmd_train(cli.argparse.Namespace(force=False), cfg)
    assert train_calls["count"] == 1

    # Unchanged inputs & settings -> skips
    cli.cmd_train(cli.argparse.Namespace(force=False), cfg)
    assert train_calls["count"] == 1

    # Build fingerprint changes -> re-runs
    cli.fp.write_stamp(processed_dir / ".build_fingerprint.json", "build-fp-v2")
    cli.cmd_train(cli.argparse.Namespace(force=False), cfg)
    assert train_calls["count"] == 2

    # --force -> re-runs even when unchanged
    cli.cmd_train(cli.argparse.Namespace(force=True), cfg)
    assert train_calls["count"] == 3
