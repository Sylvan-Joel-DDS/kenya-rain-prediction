# Predicting Tomorrow's Rain in Kenyan Cities

[![CI](https://github.com/Sylvan-Joel-DDS/kenya-rain-prediction/actions/workflows/ci.yml/badge.svg)](https://github.com/Sylvan-Joel-DDS/kenya-rain-prediction/actions)
![Python](https://img.shields.io/badge/python-3.10--3.12-blue)
![License](https://img.shields.io/badge/code-MIT-green)

> **Not an official forecast.** Trained on reanalysis data, not station readings. Do not use for
> severe weather or safety decisions; follow the [Kenya Meteorological Department](https://meteo.go.ke/).

## Executive Summary

Rain affects farming, transport, construction and everyday plans, yet easy local forecasts are not
available to everyone. This project builds a time-aware classifier that predicts whether it will
rain **tomorrow** in Nairobi, Eldoret, Kisumu, Mombasa and Nakuru from the previous days of weather
readings, and checks whether its probabilities can be trusted. On the 2024-2025 test years the random forest reaches a PR-AUC of 0.841, 0.15 above the "tomorrow = today" baseline (0.691) and 0.10 above monthly climatology (0.745), with an expected calibration error of 0.025, so its percentages track how often it really rains. Fed with the forecast-system data the app uses instead of the reanalysis it was trained on, PR-AUC falls to 0.778, so the app's percentages are approximate.

## The Data

- **Source:** [Open-Meteo](https://open-meteo.com/) Historical Weather API, pinned to the ERA5
  reanalysis (0.25° grid, about 25-30 km), pulled as JSON for 5 cities × 10 years (2016-2025).
  Public, secondary data; no personal data.
- **Contents:** hourly temperature, relative humidity, precipitation, sea-level pressure, wind speed
  and cloud cover, aggregated to one row per city per local day.
- **Size:** 439,200 hourly rows (8 columns) → 18,300 daily rows → a modelling table of 18,260 rows with
  27 numeric features + city (the 7 buffer days before 1 Jan 2016 and each city's last day have no row).
- **Target:** `rain_tomorrow` = 1 if tomorrow's total rainfall ≥ 1 mm (most days are dry, so the
  target is imbalanced).
- **Attribution:** Weather data by Open-Meteo.com (CC BY 4.0), containing modified Copernicus Climate
  Change Service information. Free tier is non-commercial. See [`ATTRIBUTION.md`](ATTRIBUTION.md);
  column meanings are in [`docs/data_dictionary.md`](docs/data_dictionary.md).

### Getting the data (anyone, any time)

Raw data is not stored in Git, and you do not need anyone's copy. One command rebuilds the dataset from
the public source and checks it (about 50 requests, a few minutes, no account or API key):

```bash
git clone https://github.com/Sylvan-Joel-DDS/kenya-rain-prediction.git && cd kenya-rain-prediction
pip install -r requirements.txt && pip install -e .
kenya-rain data --build      # fetch what is missing, check it, then build the daily and feature tables
```

It is safe to re-run: it only fetches what is missing or damaged. A good run ends with `files: 50 of 50`
and `RESULT: all checks passed`; that check, not a hash, is what makes two copies equivalent.

| | |
|---|---|
| **Source** | Open-Meteo Historical Weather API, `models=era5`, timezone `Africa/Nairobi` (pinned in `configs/data.yaml`) |
| **Team download** | 13 Nov 2026 (UTC): 50 JSON files, 439,200 hourly rows, no missing values |
| **Snapshot** (optional, skips the downloads) | `kenya-rain pack` makes a zip; it is attached to the v1.0 release. Use it with `kenya-rain data --from <zip or direct link>` |

More routes, adding cities or years, and troubleshooting: [`docs/data_access.md`](docs/data_access.md).
Data credit: Open-Meteo.com (CC BY 4.0), see [`ATTRIBUTION.md`](ATTRIBUTION.md).

## Methodology & Tools

**Workflow:** API collection → Cleaning & quality checks → Hourly-to-daily aggregation → Feature
engineering (no future leakage) → Time-ordered split → Baselines → Logistic Regression / Random
Forest / Gradient Boosting → Threshold & calibration analysis → Streamlit app.

- **Validation:** train 2016-2022, validate 2023, test 2024-2025; never shuffled. Hyperparameters and
  the decision threshold are chosen on 2023 only.
- **Baselines:** always dry, persistence ("tomorrow = today"), monthly climatology.
- **Metrics:** F1, precision, recall, ROC-AUC, PR-AUC, Brier score, calibration; per city and season.
- **Tools:** Python, requests, pandas, NumPy, PyArrow, scikit-learn, LightGBM, matplotlib/seaborn,
  Streamlit, pytest, ruff, GitHub Actions.

Details: [`docs/methodology.md`](docs/methodology.md).

## Key Insights & Business Value

Test years 2024-2025, measured on data the model never saw (tables in `reports/tables/`).

- **How much better than the baselines?** The random forest beats "tomorrow = today" and monthly
  climatology on every score: PR-AUC 0.841 against 0.691 and 0.745, Brier score
  0.158 against 0.252 and 0.204. The three trained models are within about 0.01 PR-AUC of
  each other, so the choice between them matters less than the features and the time-ordered split.
- **Which signals matter most, and do they differ by region?** Today's rainfall (`precip_mm`) is the
  strongest input in all five cities, followed overall by recent rain (`rainy_today`, `rain_days_3d`,
  `rain_days_7d`) and humidity. Below first place the ranking differs between cities and is not firm
  with one year of validation data (notebook 05).
- **Can the probabilities be trusted?** Yes, on the reanalysis inputs it was trained on: expected calibration
  error 0.025, and the average predicted rain rate (50.5%) is close to the observed one (50.8%).
- **Impact:** a simple local rain alert for small-scale farmers, event organisers, construction and
  transport planners that supplements official forecasts, plus insight into patterns that precede rain.
  The live app uses forecast-system inputs, where PR-AUC is lower (0.778, notebook 07), so it is a guide,
  not an exact figure.

| Model | PR-AUC | ROC-AUC | F1 (rain) | Brier |
|---|---|---|---|---|
| Always dry | 0.508 | 0.500 | 0.000 | 0.508 |
| Persistence | 0.691 | 0.748 | 0.752 | 0.252 |
| Climatology | 0.745 | 0.753 | 0.731 | 0.204 |
| Logistic regression | 0.834 | 0.840 | 0.777 | 0.163 |
| Random forest | 0.841 | 0.849 | 0.787 | 0.158 |
| Gradient boosting | 0.846 | 0.851 | 0.794 | 0.158 |

**Limits:** reanalysis grid cells ≠ weather stations · reanalysis drizzles too often (threshold tested
at 0.5 / 1 / 5 mm) · the app is fed forecast-system data while the model trained on reanalysis ·
not a replacement for KMD. See [`docs/limitations_and_ethics.md`](docs/limitations_and_ethics.md).

## How To Run This Project

1. Clone the repository: `git clone https://github.com/Sylvan-Joel-DDS/kenya-rain-prediction.git`
2. Run `pip install -r requirements.txt` and `pip install -e .`
   (or `conda env create -f environment.yml`). To reproduce the reported results exactly, use `pip install -r requirements-lock.txt` instead.
3. Run `kenya-rain data --build` to get and check the data, then `kenya-rain all` (collect → build → train →
   report; or `make all`), then open the notebooks in `notebooks/` in order, starting with
   `01_data_collection_check.ipynb`.

More commands:

```bash
make demo      # whole pipeline offline on synthetic data (no network)
kenya-rain data    # get or repair the raw data from Open-Meteo (or --from a snapshot), then check it
kenya-rain check   # pass/fail checks of the environment and the raw data
kenya-rain pack    # zip data/raw as a snapshot; kenya-rain unpack <zip> loads one
make app       # Streamlit app
make test      # unit tests
make lock      # record exact package versions after the final run (or: kenya-rain lock)
```

`build` and `train` skip themselves when their inputs and settings are unchanged (add `--force` to
override). Raw downloads are cached and never re-fetched unless you run `kenya-rain collect --force`.
MVP first: `kenya-rain collect --cities nairobi --start-year 2016 --end-year 2020`, then
`kenya-rain build --cities nairobi`. Plan: [`docs/project_plan.md`](docs/project_plan.md).

**Contributing:** every card gets a pull request that a teammate reviews and approves before merging. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Project Structure

`[auto]` = created by the pipeline, safe to delete and rebuild · `[committed]` = tracked in Git ·
`[not committed]` = ignored by Git

```text
kenya-rain-prediction/
├── README.md                    this file                                    [committed]
├── LICENSE                      MIT, code only                               [committed]
├── ATTRIBUTION.md              data licences and required credits           [committed]
├── CITATION.cff                 how to cite this project                     [committed]
├── requirements.txt             loose runtime deps (the deployed app uses app/requirements.txt)
├── requirements-dev.txt         + Jupyter, pytest, ruff, pre-commit
├── requirements-lock.txt        exact versions the results came from        [auto: run `kenya-rain lock`, then commit]
├── environment.yml              conda environment wrapping requirements.txt
├── pyproject.toml               package metadata, pytest and ruff settings
├── Makefile                     one-word commands: all, collect, build, train, ...
├── .gitignore  .env.example  .pre-commit-config.yaml
├── .github/workflows/ci.yml     lint + tests on every push
├── .github/pull_request_template.md   checklist shown on every pull request
├── CONTRIBUTING.md              branch names, review rota, Definition of Done  [committed]
│
├── configs/                     every parameter lives here                   [committed]
│   ├── cities.yaml              the five cities and coordinates
│   ├── data.yaml                API settings, period, variables, QC ranges, rain threshold
│   └── model.yaml               split years, lags, model grids, selection metric
│
├── data/                        see data/README.md                           [not committed]
│   ├── raw/open_meteo/<city>/   unchanged API JSON + manifest.jsonl
│   ├── interim/                 hourly table, quality_report.json            [auto]
│   ├── processed/               daily + feature tables, build cache stamp    [auto]
│   └── external/                CHIRPS, NASA POWER, historical forecast, KMD (stretch)
│
├── notebooks/                   the analysis, in order
│   ├── 01_data_collection_check.ipynb      confirm API, variables, coordinates
│   ├── 02_eda.ipynb                        statistics, rainy-day frequency, seasonality
│   ├── 03_feature_engineering.ipynb        features, leakage check, threshold sensitivity
│   ├── 04_baselines_and_mvp.ipynb          Nairobi MVP vs baselines
│   ├── 05_modeling.ipynb                   all-city models, tuning, importance
│   ├── 06_evaluation_and_calibration.ipynb test-set metrics, calibration, per city/season
│   └── 07_stretch_validation.ipynb         CHIRPS / NASA POWER / forecast-shift checks
│
├── src/kenya_rain/              reusable code imported by notebooks and app  [committed]
│   ├── config.py                paths and YAML loading
│   ├── fingerprint.py           cache fingerprints: skip unchanged steps
│   ├── io.py                    Parquet/CSV read-write
│   ├── seasons.py               long rains / short rains / dry calendar
│   ├── live.py                  last-days readings for the app
│   ├── synthetic.py             offline fake data for tests and `make demo`
│   ├── verify.py                `kenya-rain check`: pass/fail checks of environment and raw data
│   ├── notebook_trace.py        per-cell 'Pipeline interactions' panel with source (docs/notebook_tracing.md)
│   ├── share.py                 `kenya-rain pack|unpack`: snapshot zips (also folders and links)
│   ├── make_lock.py             writes requirements-lock.txt
│   ├── cli.py                   `kenya-rain data|collect|build|train|report|all|check|pack|unpack|lock|demo`
│   ├── data/                    access.py (get + repair data)  collect.py  clean.py  validate.py
│   ├── features/                build.py    lags, rolling, target, leakage rules
│   ├── models/                  baselines.py  train.py  predict.py
│   ├── evaluation/              splits.py  metrics.py  calibration.py
│   └── visualization/           plots.py
│
├── app/                         Streamlit app, deploy notes, pinned requirements [committed]
├── models/                      rain_model.joblib + metadata + MODEL_CARD.md [auto; model committed]
├── tests/                       unit tests, no network needed                [committed]
├── reports/                     figures/ tables/ (auto), slides/             [auto / committed]
└── docs/                        data dictionary, sources, methodology, ethics, plan, proposal/
    └── images/                  figures embedded in this README                  [committed]
```

## Sample Output

*Figures appear here after `make report` (it copies them to `docs/images/`; commit them so GitHub
displays them).*

| Monthly rainfall by city | Calibration of predicted probabilities |
|---|---|
| ![Monthly rainfall by city](docs/images/monthly_rainfall_by_city.png) | ![Calibration plot](docs/images/calibration.png) |
| **ROC curve** | **Top factors** |
| ![ROC curve](docs/images/roc_curve.png) | ![Feature importance](docs/images/feature_importance.png) |

## Project links

| | |
|---|---|
| 🌧️ [Streamlit App](https://kenya-rain-prediction-iccdfxmmtmwbybp3ijunpc.streamlit.app/) | Pick a city and see tomorrow's chance of rain |
| 📊 [Tableau Dashboard](https://public.tableau.com/views/Kenya-City_rain_prediction_dashboard/Willitraintomorrow) | Explore results by city, year and alert level |
| 📄 [Model card](MODEL_CARD.md) | What the model does, how it was tested, and its limits |

## Author

**Team:** [Sylvan-Joel-DDS](https://github.com/Sylvan-Joel-DDS) · [Clement1-lang](https://github.com/Clement1-lang) · [githatunelius](https://github.com/githatunelius) · [tiffany-4](https://github.com/tiffany-4)

Moringa School capstone project, 2026. Original proposal in [`docs/proposal/`](docs/proposal/).
Code licensed MIT; data licences in [`ATTRIBUTION.md`](ATTRIBUTION.md).
