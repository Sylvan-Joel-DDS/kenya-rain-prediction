"""Model construction, time-ordered tuning, evaluation and persistence."""

from __future__ import annotations

import importlib.metadata
import json
import logging
import platform
from datetime import datetime, timezone
from itertools import product
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from kenya_rain.evaluation.calibration import expected_calibration_error
from kenya_rain.evaluation.metrics import (
    best_threshold,
    breakdown,
    brier_skill_score,
    evaluate,
    probability_metrics,
)
from kenya_rain.evaluation.splits import time_split
from kenya_rain.features.build import TARGET, selected_features
from kenya_rain.models.baselines import all_baselines

log = logging.getLogger(__name__)


def _has_lightgbm() -> bool:
    try:
        import lightgbm  # noqa: F401

        return True
    except ImportError:
        return False


def _runtime_environment() -> dict[str, str | None]:
    has_lgb = _has_lightgbm()
    lgb_version = importlib.metadata.version("lightgbm") if has_lgb else None
    return {
        "python": platform.python_version(),
        "scikit-learn": importlib.metadata.version("scikit-learn"),
        "pandas": pd.__version__,
        "numpy": np.__version__,
        "joblib": importlib.metadata.version("joblib"),
        "lightgbm": lgb_version,
        "gradient_boosting_backend": "lightgbm" if has_lgb else "sklearn_hgb",
    }


def _gradient_boosting(params: dict[str, Any], seed: int):
    try:
        from lightgbm import LGBMClassifier

        return LGBMClassifier(random_state=seed, verbose=-1, **params)
    except ImportError:
        log.warning("lightgbm not installed; using sklearn HistGradientBoostingClassifier")
        mapped = {
            "learning_rate": params.get("learning_rate", 0.1),
            "max_depth": params.get("max_depth"),
            "max_iter": params.get("n_estimators", 200),
        }
        return HistGradientBoostingClassifier(random_state=seed, **mapped)


def make_pipeline(name: str, features: list[str], params: dict[str, Any], seed: int) -> Pipeline:
    """Preprocessing + estimator. City is one-hot encoded; numeric scaling only for logistic."""
    scale = StandardScaler() if name == "logistic_regression" else "passthrough"
    pre = ColumnTransformer(
        [("city", OneHotEncoder(handle_unknown="ignore"), ["city"]), ("num", scale, features)]
    )
    if name == "logistic_regression":
        clf = LogisticRegression(
            max_iter=2000, class_weight="balanced", random_state=seed, **params
        )
    elif name == "random_forest":
        clf = RandomForestClassifier(
            class_weight="balanced_subsample", n_jobs=-1, random_state=seed, **params
        )
    elif name == "gradient_boosting":
        clf = _gradient_boosting(params, seed)
    else:
        raise ValueError(f"Unknown model '{name}'")
    return Pipeline([("pre", pre), ("clf", clf)])


def expand_grid(grid: dict[str, list]) -> list[dict[str, Any]]:
    keys = list(grid)
    return [dict(zip(keys, combo, strict=True)) for combo in product(*(grid[k] for k in keys))]


def tune(name, grid, train, valid, features, seed, metric="pr_auc") -> tuple[dict, pd.DataFrame]:
    """Pick hyperparameters on the validation year only (no shuffled cross-validation)."""
    rows = []
    for params in expand_grid(grid):
        pipe = make_pipeline(name, features, params, seed).fit(
            train[["city", *features]], train[TARGET]
        )
        p = pipe.predict_proba(valid[["city", *features]])[:, 1]
        rows.append(
            {"model": name, "params": json.dumps(params), **probability_metrics(valid[TARGET], p)}
        )
    results = pd.DataFrame(rows)
    best = results.sort_values(metric, ascending=(metric == "brier")).iloc[0]
    return json.loads(best["params"]), results


def run_training(
    table: pd.DataFrame, cfg: dict[str, Any], model_dir: Path, tables_dir: Path
) -> dict:
    """Full experiment: baselines, tuned models, thresholds on validation, test evaluation."""
    mcfg = cfg["model"]
    seed = mcfg["seed"]
    feats = selected_features(mcfg["features"])
    missing = [c for c in ["city", *feats] if c not in table.columns]
    if missing:
        raise ValueError(
            f"The feature table is out of date (missing {missing}). Rebuild it: kenya-rain build --force"
        )
    parts = time_split(table, mcfg["split"])
    train, valid, test = parts["train"], parts["valid"], parts["test"]
    cols = ["city", *feats]
    metric = mcfg["selection"]["metric"]

    scored: dict[str, dict[str, np.ndarray]] = {}  # name -> {"valid": p, "test": p}
    fitted: dict[str, Any] = {}
    tuning_frames = []

    extra_cols = ["city", "month_tomorrow", "rainy_today"]
    for base in all_baselines():
        base.fit(train[list({*cols, *extra_cols})], train[TARGET])
        X_v, X_t = valid[list({*cols, *extra_cols})], test[list({*cols, *extra_cols})]
        scored[base.name] = {
            "valid": base.predict_proba(X_v)[:, 1],
            "test": base.predict_proba(X_t)[:, 1],
        }

    for name, spec in mcfg["models"].items():
        params, tuning = tune(name, spec["grid"], train, valid, feats, seed, metric)
        tuning_frames.append(tuning)
        pipe = make_pipeline(name, feats, params, seed).fit(train[cols], train[TARGET])
        fitted[name] = (pipe, params)
        scored[name] = {
            "valid": pipe.predict_proba(valid[cols])[:, 1],
            "test": pipe.predict_proba(test[cols])[:, 1],
        }

    rows = []
    for name, p in scored.items():
        thr = best_threshold(valid[TARGET], p["valid"])
        for split_name, frame in (("valid", valid), ("test", test)):
            rows.append(
                {"model": name, "split": split_name, **evaluate(frame[TARGET], p[split_name], thr)}
            )
    results = pd.DataFrame(rows)

    clim_brier_by_split = results.loc[results["model"] == "baseline_climatology"].set_index(
        "split"
    )["brier"]
    split_clim_brier = results["split"].map(clim_brier_by_split)
    results["brier_skill_vs_climatology"] = [
        brier_skill_score(b, c) for b, c in zip(results["brier"], split_clim_brier, strict=True)
    ]

    learned = [n for n in fitted]
    val_scores = results[(results["split"] == "valid") & results["model"].isin(learned)]
    best_name = val_scores.sort_values(metric, ascending=(metric == "brier")).iloc[0]["model"]
    best_pipe, best_params = fitted[best_name]
    best_thr = float(results.query("model == @best_name and split == 'valid'")["threshold"].iloc[0])

    test_scored = test.assign(p_rain=scored[best_name]["test"])
    by_city = breakdown(test_scored, "p_rain", best_thr, "city")
    by_season = breakdown(test_scored, "p_rain", best_thr, "season")
    ece = expected_calibration_error(test[TARGET], scored[best_name]["test"])

    tables_dir.mkdir(parents=True, exist_ok=True)
    results.to_csv(tables_dir / "model_comparison.csv", index=False)
    pd.concat(tuning_frames).to_csv(tables_dir / "tuning_results.csv", index=False)
    by_city.to_csv(tables_dir / "best_model_by_city.csv", index=False)
    by_season.to_csv(tables_dir / "best_model_by_season.csv", index=False)
    test_scored[["city", "date", TARGET, "p_rain"]].to_csv(
        tables_dir / "test_predictions.csv", index=False
    )

    metadata = {
        "model_name": best_name,
        "params": best_params,
        "threshold": best_thr,
        "features": feats,
        "target": TARGET,
        "rain_threshold_mm": cfg["data"]["target"]["rain_threshold_mm"],
        "train_period": [str(train["date"].min().date()), str(train["date"].max().date())],
        "test_period": [str(test["date"].min().date()), str(test["date"].max().date())],
        "test_metrics": results.query("model == @best_name and split == 'test'").iloc[0].to_dict(),
        "test_expected_calibration_error": ece,
        "environment": _runtime_environment(),
        "trained_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    save_bundle(best_pipe, metadata, cfg, model_dir)
    return {"results": results, "metadata": metadata, "by_city": by_city, "by_season": by_season}


def save_bundle(pipe: Pipeline, metadata: dict, cfg: dict, model_dir: Path) -> None:
    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"pipeline": pipe, "metadata": metadata},
        model_dir / Path(cfg["model"]["artifacts"]["model_path"]).name,
    )
    (model_dir / Path(cfg["model"]["artifacts"]["metadata_path"]).name).write_text(
        json.dumps(metadata, indent=2, default=str), encoding="utf-8"
    )
