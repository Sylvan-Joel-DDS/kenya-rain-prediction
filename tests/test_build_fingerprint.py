import copy

import pytest

from kenya_rain import cli
from kenya_rain.config import load_config
from kenya_rain.features.build import feature_columns, selected_features
from kenya_rain.models import train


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
