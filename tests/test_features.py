import numpy as np

from helpers import small_daily
from kenya_rain.features.build import TARGET, add_features, feature_columns


def test_target_is_tomorrows_rain_and_last_day_dropped():
    daily = small_daily()
    t = add_features(daily, threshold_mm=1.0, start_date="2016-01-01")
    d = daily.set_index("date")["precip_mm"]
    for _, row in t.sample(30, random_state=0).iterrows():
        assert row[TARGET] == int(d.loc[row["date"] + np.timedelta64(1, "D")] >= 1.0)
    assert t["date"].max() == daily["date"].max() - np.timedelta64(1, "D")


def test_no_future_leakage_features_ignore_tomorrow_onwards():
    daily = small_daily()
    cut = daily["date"].iloc[300]
    base = add_features(daily, with_target=False)
    altered = daily.copy()
    altered.loc[altered["date"] > cut, ["precip_mm", "humidity_mean", "temp_mean", "pressure_mean"]] = 999.0
    new = add_features(altered, with_target=False)
    cols = feature_columns()
    a = base[base["date"] <= cut].set_index("date")[cols]
    b = new[new["date"] <= cut].set_index("date")[cols]
    assert a.equals(b)


def test_start_date_removes_buffer_rows_and_features_complete():
    t = add_features(small_daily(), start_date="2016-01-01")
    assert t["date"].min() >= np.datetime64("2016-01-01")
    assert not t[feature_columns()].isna().any().any()


def test_cities_never_mix():
    from helpers import small_hourly
    from kenya_rain.data.clean import aggregate_daily

    daily = aggregate_daily(small_hourly(cities=("nairobi", "mombasa")))
    t = add_features(daily, start_date="2016-01-01")
    a = t[t["city"] == "nairobi"]
    solo = add_features(daily[daily["city"] == "nairobi"], start_date="2016-01-01")
    assert a.reset_index(drop=True)[feature_columns()].equals(solo.reset_index(drop=True)[feature_columns()])


def test_month_encoding_is_cyclic():
    t = add_features(small_daily(), start_date="2016-01-01")
    assert np.allclose(t["month_sin"] ** 2 + t["month_cos"] ** 2, 1.0)

def test_humidity_anomaly_no_future_leakage():
    daily = small_daily()
    cut = daily["date"].iloc[300]
    base = add_features(daily, with_target=False)
    altered = daily.copy()
    altered.loc[altered["date"] > cut, ["humidity_mean", "precip_mm", "temp_mean", "pressure_mean"]] = 999.0
    new = add_features(altered, with_target=False)
    a = base.loc[base["date"] <= cut, ["date", "humidity_anomaly"]].set_index("date")
    b = new.loc[new["date"] <= cut, ["date", "humidity_anomaly"]].set_index("date")
    assert a.equals(b)


def test_humidity_anomaly_equals_difference():
    t = add_features(small_daily(), rolling_windows=(3, 7), start_date="2016-01-01")
    expected = t["humidity_mean"] - t["humidity_mean_roll7"]
    assert np.allclose(t["humidity_anomaly"], expected)
