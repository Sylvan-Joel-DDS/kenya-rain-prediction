import numpy as np

from helpers import small_daily
from kenya_rain.evaluation.calibration import calibration_table, expected_calibration_error
from kenya_rain.evaluation.metrics import (
    best_threshold,
    brier_skill_score,
    evaluate,
    threshold_metrics,
)
from kenya_rain.features.build import TARGET, add_features
from kenya_rain.models.baselines import AlwaysDry, Climatology, Persistence


def _table():
    return add_features(small_daily(end="2017-12-31"), start_date="2016-01-01")


def test_baselines_output_valid_probabilities():
    t = _table()
    for model in (AlwaysDry(), Persistence(), Climatology()):
        p = model.fit(t, t[TARGET]).predict_proba(t)
        assert p.shape == (len(t), 2) and np.allclose(p.sum(axis=1), 1) and (p >= 0).all()


def test_persistence_copies_today_and_climatology_matches_city_month_rate():
    t = _table()
    assert (Persistence().predict_proba(t)[:, 1] == t["rainy_today"].to_numpy()).all()
    c = Climatology().fit(t, t[TARGET])
    row = t.iloc[0]
    expected = t[(t["city"] == row["city"]) & (t["month_tomorrow"] == row["month_tomorrow"])][TARGET].mean()
    assert abs(c.predict_proba(t.iloc[[0]])[0, 1] - expected) < 1e-12


def test_threshold_metrics_confusion_counts():
    y = np.array([1, 1, 0, 0, 1, 0])
    p = np.array([0.9, 0.4, 0.6, 0.1, 0.8, 0.2])
    m = threshold_metrics(y, p, 0.5)
    assert (m["tp"], m["fp"], m["tn"], m["fn"]) == (2, 1, 2, 1)
    assert abs(m["precision"] - 2 / 3) < 1e-9 and abs(m["recall"] - 2 / 3) < 1e-9


def test_best_threshold_prefers_separating_point_and_handles_single_class():
    y = np.array([0] * 50 + [1] * 50)
    p = np.concatenate([np.linspace(0.0, 0.4, 50), np.linspace(0.6, 1.0, 50)])
    assert 0.4 <= best_threshold(y, p) <= 0.6
    out = evaluate(np.zeros(10), np.full(10, 0.1), 0.5)
    assert np.isnan(out["roc_auc"]) and out["brier"] > 0


def test_brier_skill_and_calibration():
    assert brier_skill_score(0.1, 0.2) == 0.5
    rng = np.random.default_rng(0)
    p = rng.uniform(0, 1, 5000)
    y = (rng.uniform(0, 1, 5000) < p).astype(int)  # perfectly calibrated by construction
    assert expected_calibration_error(y, p) < 0.05
    assert {"mean_predicted", "observed_rate", "n"} <= set(calibration_table(y, p).columns)
