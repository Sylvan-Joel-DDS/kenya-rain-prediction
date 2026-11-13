import pytest

from helpers import small_daily
from kenya_rain.evaluation.splits import time_split
from kenya_rain.features.build import add_features


def test_time_split_is_ordered_and_disjoint():
    t = add_features(small_daily(end="2019-12-31"), start_date="2016-01-01")
    parts = time_split(t, {"train_years": [2016, 2017], "validation_years": [2018, 2018], "test_years": [2019, 2019]})
    assert parts["train"]["date"].max() < parts["valid"]["date"].min()
    assert parts["valid"]["date"].max() < parts["test"]["date"].min()
    assert sum(len(p) for p in parts.values()) == len(t)


def test_empty_split_raises():
    t = add_features(small_daily(), start_date="2016-01-01")
    with pytest.raises(ValueError):
        time_split(t, {"train_years": [2016, 2016], "validation_years": [2017, 2017], "test_years": [2030, 2031]})
