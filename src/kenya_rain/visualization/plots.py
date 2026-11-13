"""Plotting helpers. Every function returns a Matplotlib Figure; use :func:`save` to write it."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg", force=False)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import roc_curve  # noqa: E402

from kenya_rain.evaluation.calibration import calibration_table  # noqa: E402
from kenya_rain.seasons import add_season  # noqa: E402

ATTRIBUTION = "Weather data: Open-Meteo.com (CC BY 4.0); ERA5 reanalysis"


def save(fig: plt.Figure, path: Path, dpi: int = 150) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return path


def monthly_rainfall_by_city(daily: pd.DataFrame) -> plt.Figure:
    d = daily.assign(month=pd.to_datetime(daily["date"]).dt.month,
                     year=pd.to_datetime(daily["date"]).dt.year)
    totals = d.groupby(["city", "year", "month"])["precip_mm"].sum().reset_index()
    clim = totals.groupby(["city", "month"])["precip_mm"].mean().unstack(0)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    clim.plot(ax=ax, marker="o")
    ax.set(xlabel="Month", ylabel="Mean monthly rainfall (mm)", title="Monthly rainfall by city")
    ax.set_xticks(range(1, 13))
    fig.text(0.01, -0.02, ATTRIBUTION, fontsize=7)
    return fig


def rainy_day_frequency_by_season(table: pd.DataFrame) -> plt.Figure:
    d = add_season(table)
    freq = d.groupby(["city", "season"])["rainy_today"].mean().unstack("season")
    order = [c for c in ("long_rains", "short_rains", "dry") if c in freq]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    freq[order].plot.bar(ax=ax)
    ax.set(ylabel="Share of rainy days", xlabel="", title="Rainy-day frequency by season")
    ax.tick_params(axis="x", rotation=0)
    return fig


def correlation_heatmap(table: pd.DataFrame, features: list[str]) -> plt.Figure:
    import seaborn as sns

    corr = table[[*features, "rain_tomorrow"]].corr()
    fig, ax = plt.subplots(figsize=(11, 9))
    sns.heatmap(corr, cmap="coolwarm", center=0, ax=ax, cbar_kws={"shrink": 0.7})
    ax.set_title("Feature correlation (incl. target)")
    return fig


def feature_importance_chart(factors: pd.DataFrame, title: str = "Feature importance") -> plt.Figure:
    f = factors.sort_values("effect", key=lambda s: s.abs())
    fig, ax = plt.subplots(figsize=(7, 0.4 * len(f) + 1.5))
    ax.barh(f["feature"], f["effect"])
    ax.set_title(title)
    return fig


def confusion_matrix_plot(tp: int, fp: int, tn: int, fn: int, title: str = "Confusion matrix") -> plt.Figure:
    m = np.array([[tn, fp], [fn, tp]])
    fig, ax = plt.subplots(figsize=(4, 3.6))
    ax.imshow(m, cmap="Blues")
    for (i, j), v in np.ndenumerate(m):
        ax.text(j, i, f"{v:,}", ha="center", va="center")
    ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["Dry", "Rain"], yticklabels=["Dry", "Rain"],
           xlabel="Predicted", ylabel="Actual", title=title)
    return fig


def roc_plot(curves: dict[str, tuple[np.ndarray, np.ndarray]]) -> plt.Figure:
    """``curves`` maps model name -> (y_true, p_rain)."""
    fig, ax = plt.subplots(figsize=(5.5, 5))
    for name, (y, p) in curves.items():
        fpr, tpr, _ = roc_curve(y, p)
        ax.plot(fpr, tpr, label=name)
    ax.plot([0, 1], [0, 1], "k--", lw=0.8)
    ax.set(xlabel="False positive rate", ylabel="True positive rate", title="ROC curve")
    ax.legend(fontsize=8)
    return fig


def calibration_plot(curves: dict[str, tuple[np.ndarray, np.ndarray]], n_bins: int = 10) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(5.5, 5))
    for name, (y, p) in curves.items():
        t = calibration_table(y, p, n_bins=n_bins)
        ax.plot(t["mean_predicted"], t["observed_rate"], marker="o", label=name)
    ax.plot([0, 1], [0, 1], "k--", lw=0.8, label="perfect")
    ax.set(xlabel="Mean predicted probability", ylabel="Observed rain frequency",
           title="Calibration (reliability) plot")
    ax.legend(fontsize=8)
    return fig
