"""Baselines the learned models must beat.

All expose ``fit(X, y)`` and ``predict_proba(X)`` (n x 2) so they plug into the same
evaluation code as scikit-learn models.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def _two_column(p_rain: np.ndarray) -> np.ndarray:
    p_rain = np.asarray(p_rain, dtype=float)
    return np.column_stack([1 - p_rain, p_rain])


class AlwaysDry:
    """Majority-class predictor: never forecasts rain."""

    name = "baseline_always_dry"

    def fit(self, X: pd.DataFrame, y) -> AlwaysDry:
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return _two_column(np.zeros(len(X)))


class Persistence:
    """'Tomorrow will be like today': predicts rain if today was a rainy day."""

    name = "baseline_persistence"

    def fit(self, X: pd.DataFrame, y) -> Persistence:
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return _two_column(X["rainy_today"].to_numpy())


class Climatology:
    """Historical share of rainy days for each city and calendar month (training data only).

    Uses the month of the *forecast* day (``month_tomorrow``) so the boundary day is handled.
    """

    name = "baseline_climatology"

    def fit(self, X: pd.DataFrame, y) -> Climatology:
        frame = pd.DataFrame(
            {"city": X["city"].to_numpy(), "month": X["month_tomorrow"].to_numpy(),
             "y": np.asarray(y)}
        )
        self.global_rate_ = float(frame["y"].mean())
        self.table_ = frame.groupby(["city", "month"])["y"].mean().to_dict()
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        keys = zip(X["city"], X["month_tomorrow"], strict=True)
        return _two_column(np.array([self.table_.get(k, self.global_rate_) for k in keys]))


def all_baselines() -> list:
    return [AlwaysDry(), Persistence(), Climatology()]
