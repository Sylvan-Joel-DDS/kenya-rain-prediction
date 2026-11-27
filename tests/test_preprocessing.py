import numpy as np
import pandas as pd
import pytest

from helpers import small_daily, small_hourly
from kenya_rain.data.clean import aggregate_daily
from kenya_rain.evaluation.splits import time_split
from kenya_rain.features.build import TARGET, add_features, feature_columns, selected_features
from kenya_rain.models.train import make_pipeline


def test_selected_features_default():
    """All 28 numeric features should be selected by default."""
    cfg = {
        "precip_lags": 7,
        "rolling_windows": [3, 7],
        "drop": [],
    }

    assert selected_features(cfg) == feature_columns()
    assert len(selected_features(cfg)) == 28


def test_selected_features_drops_requested_features():
    """Only the requested features should be removed."""
    cfg = {
        "precip_lags": 7,
        "rolling_windows": [3, 7],
        "drop": ["temp_mean", "humidity_mean"],
    }

    features = selected_features(cfg)

    assert len(features) == 26
    assert "temp_mean" not in features
    assert "humidity_mean" not in features


def test_selected_features_rejects_unknown_feature():
    """Unknown feature names should raise an error."""
    cfg = {
        "precip_lags": 7,
        "rolling_windows": [3, 7],
        "drop": ["unknown_feature"],
    }

    with pytest.raises(ValueError, match="Unknown features"):
        selected_features(cfg)


def test_time_split_is_chronological_and_has_no_overlap():
    """Training, validation and test data should follow chronological order."""
    daily = small_daily(start="2015-12-25", end="2019-12-31")

    cfg = {
        "train_years": [2016, 2017],
        "validation_years": [2018, 2018],
        "test_years": [2019, 2019],
    }

    parts = time_split(daily, cfg)

    train = parts["train"]
    valid = parts["valid"]
    test = parts["test"]

    assert train["date"].max() < valid["date"].min()
    assert valid["date"].max() < test["date"].min()

    assert train["date"].dt.year.isin([2016, 2017]).all()
    assert valid["date"].dt.year.eq(2018).all()
    assert test["date"].dt.year.eq(2019).all()

    expected_rows = daily[daily["date"].dt.year.between(2016, 2019)]

    # No row should appear in more than one split.
    split_indices = pd.concat([train, valid, test]).index
    assert split_indices.is_unique

    # The splits should cover all expected rows.
    assert set(split_indices) == set(expected_rows.index)

def test_time_split_returns_independent_copies():
    """Changing a split should not change the original dataset."""
    daily = small_daily(start="2015-12-25", end="2019-12-31")

    cfg = {
        "train_years": [2016, 2017],
        "validation_years": [2018, 2018],
        "test_years": [2019, 2019],
    }

    parts = time_split(daily, cfg)

    original_value = daily.loc[parts["train"].index[0], "precip_mm"]

    parts["train"].loc[parts["train"].index[0], "precip_mm"] = -999

    assert daily.loc[parts["train"].index[0], "precip_mm"] == original_value

def test_features_and_target_have_no_missing_or_infinite_values():
    """Model features and target should be finite in every data split."""
    hourly = small_hourly(
        start="2015-12-25",
        end="2019-12-31",
    )

    daily = aggregate_daily(hourly)
    table = add_features(daily, start_date="2016-01-01")

    cfg = {
        "train_years": [2016, 2017],
        "validation_years": [2018, 2018],
        "test_years": [2019, 2019],
    }

    parts = time_split(table, cfg)

    columns = feature_columns() + [TARGET]

    for split_name, split_data in parts.items():
        values = split_data[columns].to_numpy()

        assert np.isfinite(values).all(), (
            f"Missing or infinite values found in {split_name} split."
        )
def test_city_encoding_handles_unseen_cities():
    """City encoding should handle known and unseen cities correctly."""
    hourly = small_hourly(
        cities=("nairobi", "mombasa"),
        start="2015-12-25",
        end="2017-06-30",
    )

    daily = aggregate_daily(hourly)
    table = add_features(daily, start_date="2016-01-01")

    features = feature_columns()
    columns = ["city", *features]

    pipe = make_pipeline(
        "logistic_regression",
        features,
        {"C": 1.0},
        seed=42,
    )

    pipe.fit(table[columns], table[TARGET])

    encoder = pipe.named_steps["pre"].named_transformers_["city"]


    # The preprocessor should create one column for each training city.
    feature_names = pipe.named_steps["pre"].get_feature_names_out()

    assert "city__city_mombasa" in feature_names
    assert "city__city_nairobi" in feature_names

    # An unseen city should produce zeros in the city-encoding columns.
    unseen_city = encoder.transform(pd.DataFrame({"city": ["kisumu"]}))

    assert unseen_city.toarray().sum() == 0

    # The complete pipeline should also accept the unseen city.
    unseen_row = table[columns].iloc[[0]].copy()
    unseen_row["city"] = "kisumu"

    prediction = pipe.predict_proba(unseen_row)

    assert prediction.shape == (1, 2)
def test_preprocessing_columns_are_consistent_across_splits():
    """Training, validation and test data should produce identical columns."""
    hourly = small_hourly(
        cities=("nairobi", "mombasa"),
        start="2015-12-25",
        end="2019-12-31",
    )

    daily = aggregate_daily(hourly)
    table = add_features(daily, start_date="2016-01-01")

    cfg = {
        "train_years": [2016, 2017],
        "validation_years": [2018, 2018],
        "test_years": [2019, 2019],
    }

    parts = time_split(table, cfg)
    features = feature_columns()
    columns = ["city", *features]

    pipe = make_pipeline(
        "logistic_regression",
        features,
        {"C": 1.0},
        seed=42,
    )

    pipe.fit(parts["train"][columns], parts["train"][TARGET])

    preprocessor = pipe.named_steps["pre"]

    # Transform all three splits using the fitted preprocessor.
    train_transformed = preprocessor.transform(parts["train"][columns])
    valid_transformed = preprocessor.transform(parts["valid"][columns])
    test_transformed = preprocessor.transform(parts["test"][columns])

    output_columns = preprocessor.get_feature_names_out()
    # All splits should use the same fitted output column names.
    assert len(output_columns) == len(set(output_columns))
    assert "city__city_mombasa" in output_columns
    assert "city__city_nairobi" in output_columns

    # Check that all splits have the same number of columns.
    assert train_transformed.shape[1] == 30
    assert valid_transformed.shape[1] == 30
    assert test_transformed.shape[1] == 30
    assert len(output_columns) == 30

    # Check that changing input column order does not change predictions.
    normal_predictions = pipe.predict_proba(
        parts["valid"][columns]
    )[:, 1]

    reordered_predictions = pipe.predict_proba(
        parts["valid"][columns[::-1]]
    )[:, 1]

    np.testing.assert_allclose(
        normal_predictions,
        reordered_predictions,
    )
def test_scaler_is_fitted_on_training_data_only():
    """Scaler statistics should be learned from training data only."""
    hourly = small_hourly(
        start="2015-12-25",
        end="2019-12-31",
    )

    daily = aggregate_daily(hourly)
    table = add_features(daily, start_date="2016-01-01")

    cfg = {
        "train_years": [2016, 2017],
        "validation_years": [2018, 2018],
        "test_years": [2019, 2019],
    }

    parts = time_split(table, cfg)
    train = parts["train"]
    valid = parts["valid"]

    features = feature_columns()

    pipe = make_pipeline(
        "logistic_regression",
        features,
        {"C": 1.0},
        seed=42,
    )

    pipe.fit(train[["city", *features]], train[TARGET])

    scaler = pipe.named_steps["pre"].named_transformers_["num"]

    # The scaler must have seen only training rows.
    assert scaler.n_samples_seen_ == len(train)
    # The scaler means should match the training data means.
    np.testing.assert_allclose(
    scaler.mean_,
    train[features].mean().to_numpy(),
)

    # Training and validation means should differ.
    assert not np.allclose(
        scaler.mean_,
        valid[features].mean().to_numpy(),
    )
def test_pipeline_works_with_dropped_features():
    """The pipeline should work when two numeric features are dropped."""
    hourly = small_hourly(
        start="2015-12-25",
        end="2017-06-30",
    )

    daily = aggregate_daily(hourly)
    table = add_features(daily, start_date="2016-01-01")

    features_cfg = {
        "precip_lags": 7,
        "rolling_windows": [3, 7],
        "drop": ["temp_mean", "humidity_mean"],
    }

    features = selected_features(features_cfg)

    assert len(features) == 26

    pipe = make_pipeline(
        "logistic_regression",
        features,
        {"C": 1.0},
        seed=42,
    )

    columns = ["city", *features]

    pipe.fit(table[columns], table[TARGET])

    predictions = pipe.predict_proba(table[columns])

    assert predictions.shape == (len(table), 2)
