"""Command-line entry points: ``python -m kenya_rain.cli <command>`` or ``kenya-rain <command>``."""

from __future__ import annotations

import argparse
import json
import logging
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import pandas as pd

from kenya_rain import config as C
from kenya_rain import fingerprint as fp
from kenya_rain import share, verify
from kenya_rain.data import clean, collect, validate
from kenya_rain.features.build import TARGET, add_features, feature_columns, selected_features
from kenya_rain.io import read_table, write_table
from kenya_rain.models import predict, train
from kenya_rain.visualization import plots

log = logging.getLogger("kenya_rain")


def cmd_collect(args, cfg) -> None:
    years = (args.start_year, args.end_year) if args.start_year and args.end_year else None
    paths = collect.collect_all(cfg, cities=args.cities, years=years, force=args.force)
    log.info("Raw files available: %d", len(paths))


def cmd_data(args, cfg) -> None:
    """Get the project data (snapshot and/or Open-Meteo), then check it. Safe to re-run."""
    from kenya_rain.data import access

    out = access.get_data(cfg, C.RAW_DIR, source=args.source, cities=args.cities)
    for action in out["actions"]:
        print(f"- {action}")
    print(verify.format_report(None, out["report"]))
    if out["report"]["problems"]:
        raise SystemExit(1)
    if args.build:
        cmd_build(argparse.Namespace(cities=args.cities, force=False), cfg)


def _build_from_hourly(hourly: pd.DataFrame, cfg, interim: Path, processed: Path) -> pd.DataFrame:
    report = validate.quality_report(hourly, cfg["data"]["quality"]["ranges"])
    for line in validate.report_problems(report):
        log.warning("quality: %s", line)
    interim.mkdir(parents=True, exist_ok=True)
    (interim / "quality_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_table(hourly, interim / "hourly.parquet")
    daily = clean.aggregate_daily(hourly, cfg["data"]["quality"]["min_hours_per_day"])
    write_table(daily, processed / "daily.parquet", also_csv=True)
    mcfg = cfg["model"]["features"]
    start = f"{cfg['data']['period']['start_year']}-01-01"
    table = add_features(daily, mcfg["precip_lags"], tuple(mcfg["rolling_windows"]),
                         cfg["data"]["target"]["rain_threshold_mm"], start_date=start)
    write_table(table, processed / "features.parquet", also_csv=True)
    log.info("daily rows: %d | modelling rows: %d | rain rate: %.3f",
             len(daily), len(table), table[TARGET].mean())
    return table


def _table_exists(path: Path) -> list[Path]:
    """Output group: the parquet file or its CSV fallback, whichever was written."""
    return [path if path.exists() else path.with_suffix(".csv")]


def _build_fingerprint(cfg, cities) -> str:
    mcfg = cfg["model"]["features"]
    settings = {"cities": cfg["cities"], "data": cfg["data"],
                # `drop` only changes the model inputs, not the table, so it must not trigger a rebuild
                "features": {k: v for k, v in mcfg.items() if k != "drop"},
                # the feature list itself: adding or renaming a feature in code rebuilds the table
                "feature_columns": feature_columns(mcfg["precip_lags"], tuple(mcfg["rolling_windows"])),
                "selected": sorted(cities or [])}
    return fp.combine(fp.object_fingerprint(settings), fp.raw_fingerprint(C.RAW_DIR, cities))


def cmd_build(args, cfg) -> None:
    stamp = C.PROCESSED_DIR / ".build_fingerprint.json"
    current = _build_fingerprint(cfg, args.cities)
    outputs = _table_exists(C.PROCESSED_DIR / "features.parquet") + _table_exists(
        C.PROCESSED_DIR / "daily.parquet")
    if not args.force and fp.is_current(stamp, current, outputs):
        log.info("build: inputs and settings unchanged, skipping (use --force to rebuild)")
        return
    hourly = clean.load_raw_hourly(cfg["data"]["hourly_variables"], cities=args.cities)
    _build_from_hourly(hourly, cfg, C.INTERIM_DIR, C.PROCESSED_DIR)
    fp.write_stamp(stamp, current)


def cmd_train(args, cfg) -> None:
    stamp = C.MODELS_DIR / ".train_fingerprint.json"
    build_stamp = fp.read_stamp(C.PROCESSED_DIR / ".build_fingerprint.json") or {}
    current = fp.combine(fp.object_fingerprint(cfg["model"]), build_stamp.get("fingerprint", "none"))
    outputs = [C.MODELS_DIR / "rain_model.joblib", C.TABLES_DIR / "model_comparison.csv"]
    if not args.force and fp.is_current(stamp, current, outputs):
        log.info("train: data and model settings unchanged, skipping (use --force to retrain)")
        return
    table = read_table(C.PROCESSED_DIR / "features.parquet")
    out = train.run_training(table, cfg, C.MODELS_DIR, C.TABLES_DIR)
    fp.write_stamp(stamp, current)
    cols = ["model", "split", "pr_auc", "roc_auc", "brier", "f1", "recall", "precision"]
    print(out["results"].query("split == 'test'")[cols].round(3).to_string(index=False))
    print(f"\nBest model (validation {cfg['model']['selection']['metric']}): {out['metadata']['model_name']}")


def cmd_report(args, cfg) -> None:
    import matplotlib

    matplotlib.use("Agg")  # headless: write PNGs only
    table = read_table(C.PROCESSED_DIR / "features.parquet")
    daily = read_table(C.PROCESSED_DIR / "daily.parquet")
    mcfg = cfg["model"]["features"]
    feats = selected_features(mcfg)
    F = C.FIGURES_DIR
    plots.save(plots.monthly_rainfall_by_city(daily), F / "monthly_rainfall_by_city.png")
    plots.save(plots.rainy_day_frequency_by_season(table), F / "rainy_day_frequency_by_season.png")
    plots.save(plots.correlation_heatmap(table, feats), F / "correlation_heatmap.png")
    preds_path = C.TABLES_DIR / "test_predictions.csv"
    if preds_path.exists():
        preds = pd.read_csv(preds_path)
        curves = {"best model": (preds[TARGET], preds["p_rain"])}
        plots.save(plots.roc_plot(curves), F / "roc_curve.png")
        plots.save(plots.calibration_plot(curves), F / "calibration.png")
        meta = json.loads((C.MODELS_DIR / "model_metadata.json").read_text())
        m = meta["test_metrics"]
        plots.save(plots.confusion_matrix_plot(m["tp"], m["fp"], m["tn"], m["fn"]), F / "confusion_matrix.png")
        bundle = predict.load_bundle()
        sample = table[table["date"] == table["date"].max()].head(1)
        plots.save(plots.feature_importance_chart(predict.top_factors(bundle, sample, k=15)),
                   F / "feature_importance.png")
    # committed copies for the README (reports/figures/ itself is not tracked)
    import shutil

    img = C.PROJECT_ROOT / "docs" / "images"
    img.mkdir(parents=True, exist_ok=True)
    for name in ("monthly_rainfall_by_city", "calibration", "roc_curve", "feature_importance"):
        if (F / f"{name}.png").exists():
            shutil.copy(F / f"{name}.png", img / f"{name}.png")
    log.info("Figures written to %s (README copies in %s)", F, img)


def cmd_geocode(args, cfg) -> None:
    import requests

    for key, info in cfg["cities"].items():
        r = requests.get(cfg["data"]["api"]["geocoding_url"],
                         params={"name": info["name"], "count": 5, "country_code": "KE"}, timeout=30)
        hit = (r.json().get("results") or [{}])[0]
        print(f"{key:8s} config=({info['latitude']}, {info['longitude']})  "
              f"geocoder=({hit.get('latitude')}, {hit.get('longitude')})")


def cmd_check(args, cfg) -> None:
    """Environment and/or raw-data checks; exit code 1 if any problem is found."""
    env = verify.environment_report(C.PROJECT_ROOT / "requirements-lock.txt") \
        if args.what in ("env", "all") else None
    data = verify.data_report(cfg, C.RAW_DIR, cities=args.cities) \
        if args.what in ("data", "all") else None
    print(verify.format_report(env, data))
    if (env and env["problems"]) or (data and data["problems"]):
        raise SystemExit(1)


def cmd_pack(args, cfg) -> None:
    out = Path(args.out) if args.out else C.DATA_DIR / f"kenya_rain_raw_data_{datetime.now():%Y-%m-%d}.zip"
    info = share.pack_raw(C.RAW_DIR, out)
    print(f"Wrote {out}  ({info['files']} files, {info['zip_bytes'] / 1e6:.1f} MB)")
    print("Share it as a GitHub Release asset (direct link) or on Drive and put the link in the README.")
    print("Nobody needs it: `kenya-rain data` rebuilds the same dataset from Open-Meteo.")


def cmd_unpack(args, cfg) -> None:
    info = share.unpack_raw(Path(args.zip), C.RAW_DIR, force=args.force)
    print(f"Extracted {info['extracted']} files, kept {info['skipped_existing']} existing -> {C.RAW_DIR}")
    print("Now run: kenya-rain check data   (passing that check is what counts)")


def cmd_all(args, cfg) -> None:
    """collect -> build -> train -> report. Steps whose inputs are unchanged are skipped.

    ``--force`` applies to build and train only; raw downloads are never re-fetched here
    (use ``kenya-rain collect --force`` deliberately).
    """
    cmd_collect(argparse.Namespace(cities=args.cities, start_year=None, end_year=None, force=False), cfg)
    cmd_build(argparse.Namespace(cities=args.cities, force=args.force), cfg)
    cmd_train(argparse.Namespace(force=args.force), cfg)
    cmd_report(argparse.Namespace(), cfg)


def cmd_lock(args, cfg) -> None:
    from kenya_rain.make_lock import write_lock

    print(f"Wrote {write_lock(C.PROJECT_ROOT)}")


def cmd_demo(args, cfg) -> None:
    """Offline smoke run on synthetic data in a temp directory. Does not touch data/ or models/."""
    from kenya_rain.synthetic import make_synthetic_hourly

    cfg = json.loads(json.dumps(cfg))  # deep copy
    cfg["data"]["period"]["start_year"] = 2016
    cfg["model"]["split"] = {"train_years": [2016, 2017], "validation_years": [2018, 2018],
                             "test_years": [2019, 2019]}
    cfg["model"]["models"] = {"logistic_regression": {"grid": {"C": [0.1, 1.0]}},
                              "random_forest": {"grid": {"n_estimators": [100], "max_depth": [6],
                                                         "min_samples_leaf": [10]}}}
    hourly = make_synthetic_hourly(start="2015-12-25", end="2019-12-31")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        table = _build_from_hourly(hourly, cfg, tmp / "interim", tmp / "processed")
        out = train.run_training(table, cfg, tmp / "models", tmp / "tables")
        cols = ["model", "split", "pr_auc", "roc_auc", "brier", "f1"]
        print(out["results"].query("split == 'test'")[cols].round(3).to_string(index=False))
    print("\nDemo finished: synthetic data, nothing written to data/ or models/.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="kenya-rain", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("collect", help="download raw JSON from Open-Meteo")
    p.add_argument("--cities", nargs="*", help="subset of city keys, e.g. nairobi")
    p.add_argument("--start-year", type=int)
    p.add_argument("--end-year", type=int)
    p.add_argument("--force", action="store_true", help="re-download existing files")
    p.set_defaults(func=cmd_collect)
    p = sub.add_parser("build", help="raw JSON -> hourly -> daily -> features")
    p.add_argument("--cities", nargs="*")
    p.add_argument("--force", action="store_true", help="rebuild even if nothing changed")
    p.set_defaults(func=cmd_build)
    p = sub.add_parser("train", help="tune, evaluate and save models")
    p.add_argument("--force", action="store_true", help="retrain even if nothing changed")
    p.set_defaults(func=cmd_train)
    sub.add_parser("report", help="write figures to reports/figures").set_defaults(func=cmd_report)
    sub.add_parser("geocode", help="compare configured coordinates with the Geocoding API").set_defaults(func=cmd_geocode)
    p = sub.add_parser("all", help="collect -> build -> train -> report (skips unchanged steps)")
    p.add_argument("--cities", nargs="*")
    p.add_argument("--force", action="store_true", help="force build and train")
    p.set_defaults(func=cmd_all)
    p = sub.add_parser("data", help="get the project data (snapshot and/or Open-Meteo) and check it")
    p.add_argument("--from", dest="source", help="snapshot to start from: .zip, folder or direct URL (optional)")
    p.add_argument("--cities", nargs="*", help="subset of city keys, e.g. nairobi")
    p.add_argument("--build", action="store_true", help="also run `build` afterwards")
    p.set_defaults(func=cmd_data)
    p = sub.add_parser("check", help="verify the environment and the raw data (pass/fail)")
    p.add_argument("what", nargs="?", choices=["env", "data", "all"], default="all")
    p.add_argument("--cities", nargs="*")
    p.set_defaults(func=cmd_check)
    p = sub.add_parser("pack", help="zip the raw JSON for sharing (e.g. Google Drive)")
    p.add_argument("--out", help="output .zip path (default: data/kenya_rain_raw_data_<date>.zip)")
    p.set_defaults(func=cmd_pack)
    p = sub.add_parser("unpack", help="extract a shared raw-data zip into data/raw/open_meteo/")
    p.add_argument("zip", help="path to the downloaded .zip (or a folder of city JSON files)")
    p.add_argument("--force", action="store_true", help="overwrite existing files")
    p.set_defaults(func=cmd_unpack)
    sub.add_parser("lock", help="write requirements-lock.txt from this environment").set_defaults(func=cmd_lock)
    sub.add_parser("demo", help="offline end-to-end run on synthetic data").set_defaults(func=cmd_demo)

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    args.func(args, C.load_config())
    return 0


if __name__ == "__main__":
    sys.exit(main())
