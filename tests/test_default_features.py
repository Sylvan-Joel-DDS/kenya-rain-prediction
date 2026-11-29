from kenya_rain.config import load_config
from kenya_rain.features.build import feature_columns, selected_features


def test_default_model_inputs_are_the_27_studied_in_the_eda():
    cfg = load_config()["model"]["features"]
    chosen = selected_features(cfg)
    assert len(chosen) == 27
    assert "humidity_anomaly" not in chosen
    assert cfg["drop"] == ["humidity_anomaly"]          # documented in data_dictionary.md and doc 10


def test_humidity_anomaly_is_still_built_so_it_can_be_switched_on():
    cfg = load_config()["model"]["features"]
    assert "humidity_anomaly" in feature_columns(cfg["precip_lags"], tuple(cfg["rolling_windows"]))
    assert "humidity_anomaly" in selected_features({**cfg, "drop": []})
