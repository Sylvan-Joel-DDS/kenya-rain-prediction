import tempfile
from pathlib import Path

from helpers import small_hourly
from kenya_rain.config import load_config
from kenya_rain.data.clean import aggregate_daily
from kenya_rain.features.build import add_features
from kenya_rain.models import predict, train
from kenya_rain.synthetic import make_synthetic_hourly


def _cfg():
    cfg = load_config()
    cfg["model"]["split"] = {"train_years": [2016, 2017], "validation_years": [2018, 2018], "test_years": [2019, 2019]}
    cfg["model"]["models"] = {"logistic_regression": {"grid": {"C": [1.0]}},
                              "random_forest": {"grid": {"n_estimators": [30], "max_depth": [4], "min_samples_leaf": [10]}}}
    return cfg


def test_end_to_end_train_save_load_predict_and_explain():
    cfg = _cfg()
    hourly = make_synthetic_hourly(start="2015-12-25", end="2019-12-31", seed=3)
    table = add_features(aggregate_daily(hourly), start_date="2016-01-01")
    with tempfile.TemporaryDirectory() as tmp:
        out = train.run_training(table, cfg, Path(tmp) / "models", Path(tmp) / "tables")
        res = out["results"]
        assert {"baseline_always_dry", "baseline_persistence", "baseline_climatology",
                "logistic_regression", "random_forest"} <= set(res["model"])
        assert (Path(tmp) / "tables" / "model_comparison.csv").exists()
        test = res[res["split"] == "test"].set_index("model")
        assert test.loc[out["metadata"]["model_name"], "roc_auc"] > test.loc["baseline_always_dry", "roc_auc"]

        bundle = predict.load_bundle(Path(tmp) / "models" / "rain_model.joblib")
        rows = table.tail(5)
        p = predict.predict_rain_probability(bundle, rows)
        assert p.shape == (5,) and ((p >= 0) & (p <= 1)).all()
        factors = predict.top_factors(bundle, rows.tail(1), k=3)
        assert len(factors) == 3 and {"feature", "effect", "kind"} <= set(factors.columns)


def test_live_feature_row_matches_training_features():
    from kenya_rain.live import latest_feature_row

    cfg = load_config()
    hourly = small_hourly(end="2016-03-10")
    row = latest_feature_row(hourly, cfg)
    assert len(row) == 1 and row["date"].iloc[0] == hourly["time"].max().normalize()
