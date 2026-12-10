# Predicting Tomorrow's Rain in Kenyan Cities

[![CI](https://github.com/Sylvan-Joel-DDS/kenya-rain-prediction/actions/workflows/ci.yml/badge.svg)](https://github.com/Sylvan-Joel-DDS/kenya-rain-prediction/actions)
![Python](https://img.shields.io/badge/python-3.10--3.12-blue)
![License](https://img.shields.io/badge/code-MIT-green)

> **Not an official forecast.** Trained on reanalysis data, not station readings. Do not use for
> severe weather or safety decisions; follow the [Kenya Meteorological Department](https://meteo.go.ke/).

## Project links

| Link | What it is |
|---|---|
| 📱 [Rain tomorrow web app](https://kenya-rain.onrender.com) | The production-style mobile web app: five live towns, feedback and ratings, installable from the phone browser (the first load can take up to a minute while the free host wakes up) |
| 🌧️ [Streamlit App](https://kenya-rain-prediction-iccdfxmmtmwbybp3ijunpc.streamlit.app/) | The research demo: pick a city and see tomorrow's chance of rain |
| 📊 [Tableau Dashboard](https://public.tableau.com/views/Kenya-City_rain_prediction_dashboard/Willitraintomorrow) | Explore results by city, year and alert level |
| 🎞️ [Slides](reports/slides/kenya_rain_prediction_slides.pdf) | The stakeholder presentation (PDF) |
| 📑 [Stakeholder report](reports/Kenya-City_Rain_Prediction_Stakeholder_Report.pdf) | The full CRISP-DM report (PDF) |
| 🔬 [Stretch results](docs/stretch/crosscheck.md) | Cross-check of our rain labels against NASA POWER ([`crosscheck.md`](docs/stretch/crosscheck.md)) and a first rainfall-amount model ([`rainfall_amount.md`](docs/stretch/rainfall_amount.md)) |
| 📄 [Model card](models/MODEL_CARD.md) | What the model does, how it was tested, and its limits |
| 🚀 [Deployment guide](docs/deployment.md) | How the web app, API, database and nightly job are run and how a new town goes live |
| 📚 [Methodology](docs/methodology.md) · [Limitations and ethics](docs/limitations_and_ethics.md) | How it was built, and where it should not be used |

## Executive Summary

Rain affects farming, transport, construction and everyday plans, yet easy local forecasts are not
available to everyone. This project builds a time-aware classifier that predicts whether it will
rain **tomorrow** in Nairobi, Eldoret, Kisumu, Mombasa and Nakuru from the previous days of weather
readings, and checks whether its probabilities can be trusted. On the 2024-2025 test years the random forest reaches a PR-AUC of 0.841, 0.15 above the "tomorrow = today" baseline (0.691) and 0.10 above monthly climatology (0.745), with an expected calibration error of 0.025, so its percentages track how often it really rains. At its 37% alert level it catches 88% of rainy days (1,633 of 1,853) and 71% of its rain alerts are real. Fed with the forecast-system data the app uses instead of the reanalysis it was trained on, PR-AUC falls to 0.778, so the app's percentages are approximate. The model is served by a [web app](https://kenya-rain.onrender.com) with anonymous feedback and ratings, so its probabilities can be checked against real days as data grows. Two stretch checks followed: NASA POWER agrees with our rain/no-rain labels on 74.5% of days, so the labels are a good signal but not ground truth, and a first rainfall-amount model has a typical miss of 2.54 mm a day against 3.28 mm for the monthly-average rule (research result, not in the app).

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
  Streamlit, FastAPI, SQLite/PostgreSQL, Docker, Render, pytest, ruff, GitHub Actions.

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
- **What does the alert level do?** The app shows a "rain alert" when the chance is at least 37%, a level
  picked on the 2023 validation year. On the test years that catches 88% of rainy days (recall 0.881) and
  71% of alerts are real (precision 0.710), so about 29 in 100 alerts are false alarms. A higher level
  gives fewer false alarms but misses more rain.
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

The random forest was chosen on the 2023 validation year, where it scored highest (PR-AUC 0.855, against
0.853 for gradient boosting). On the test years gradient boosting is 0.005 higher, which is within noise;
the choice was not reopened, so the test years remain a fair exam.

**Limits:** reanalysis grid cells ≠ weather stations · reanalysis drizzles too often (threshold tested
at 0.5 / 1 / 5 mm) · the app is fed forecast-system data while the model trained on reanalysis ·
not a replacement for KMD. See [`docs/limitations_and_ethics.md`](docs/limitations_and_ethics.md).

## Scope: MVP and stretch goals

| | Status |
|---|---|
| **MVP:** Nairobi, 5 years of data, baselines and a first classifier | Done, then widened to all five cities and ten years ([`docs/mvp/`](docs/mvp/02_mvp_summary.md)) |
| **Stretch:** compare with archived forecasts (training versus app inputs) | Done: PR-AUC 0.841 → 0.778 (notebook 07) |
| **Stretch:** NASA POWER cross-check of the rain labels | Done: they agree on 74.5% of days, daily totals correlate at 0.48, and POWER gives +1.3 mm more rain a day ([`docs/stretch/crosscheck.md`](docs/stretch/crosscheck.md), notebook 08) |
| **Stretch:** CHIRPS satellite cross-check | Not done: the full dataset is about 13 GB, too large to download and analyse in the project time, so NASA POWER was used instead. A small sample (2016 and 2024) is the practical next step (see the same write-up) |
| **Stretch:** KMD station data | Not done: no station data available yet; it would be the only true gauge check |
| **Stretch:** rainfall-amount regression | Done as a research result: on 2024-2025 the best models miss by about 2.54 mm a day (monthly-average rule 3.28 mm), but catch only 10-29% of heavy days over 10 mm. Not in the app ([`docs/stretch/rainfall_amount.md`](docs/stretch/rainfall_amount.md), notebook 09) |
| **Beyond the brief:** production-style web app with feedback, ratings and a nightly outcome check | Done: [web app](https://kenya-rain.onrender.com), [`docs/deployment.md`](docs/deployment.md) |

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
make api       # web app + API at http://localhost:8080 (first: pip install -r requirements-api.txt)
make nightly   # warm forecasts, record outcomes for the monitoring checks
make docker    # build the container image
make test      # unit tests
make lock      # record exact package versions after the final run (or: kenya-rain lock)
```

`build` and `train` skip themselves when their inputs and settings are unchanged (add `--force` to
override). Raw downloads are cached and never re-fetched unless you run `kenya-rain collect --force`.
MVP first: `kenya-rain collect --cities nairobi --start-year 2016 --end-year 2020`, then
`kenya-rain build --cities nairobi`. Plan: [`docs/project_plan.md`](docs/project_plan.md).

**Contributing:** every card gets a pull request that a teammate reviews and approves before merging. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## The production app (web app and API)

Alongside the Streamlit demo, the same random forest is served by a small web app that anyone can open on a
phone: <https://kenya-rain.onrender.com>.

- **What it does:** shows tomorrow's chance of rain for Nairobi, Eldoret, Kisumu, Mombasa and Nakuru as a weather
  scene, with the rain alert at the 37% level, the three main reasons, and a "How reliable is it?" note.
  It can be added to the home screen, and shows the last saved forecast, clearly marked, when offline.
- **Feedback loop:** people can answer "did it rain yesterday?", rate the forecast (1 to 5 stars and a tag) and
  ask questions. Nothing personal is collected: no accounts, no cookies, no location. A report is a town, a
  date and a choice.
- **Checking the percentages:** a nightly job stores each forecast, fetches what actually happened, and
  compares the average stated chance with how often it rained (the "honesty gap").
- **Adding towns:** a town goes live only after four checks (3+ years of history, beats the simple baseline,
  honest percentages over at least 30 matched days, and at least 100 user reports). Candidate towns are listed
  in `configs/towns.yaml` as testing or collecting.
- **Team console:** `/admin.html` shows monitoring, the rollout gates and a question inbox. It needs an
  `ADMIN_TOKEN` that is set in the hosting dashboard and never committed.
- **Parts:** `src/kenya_rain/service/` (forecast, storage, monitoring, nightly job, rate limit),
  `src/kenya_rain/api/` (FastAPI), `web/` (the app and console), a `Dockerfile`, and `render.yaml`
  (web service, PostgreSQL and the nightly job).

```bash
pip install -r requirements-api.txt && pip install -e .
make api                       # open http://localhost:8080 (data kept in data/app.sqlite3, not committed)
ADMIN_TOKEN=change-me make api # also turns on /admin.html
docker build --load -t kenya-rain . && docker run --rm -p 8080:8080 -e ADMIN_TOKEN=change-me kenya-rain
```

Hosting, settings, endpoints and the rollout steps are in [`docs/deployment.md`](docs/deployment.md). The live
site runs on small test plans: the free web service sleeps when idle and the free database is temporary, so
raise the plans before real use. Like the Streamlit app, it is a guide and not an official forecast.

## Project Structure

`[auto]` = created by the pipeline, safe to delete and rebuild · `[committed]` = tracked in Git ·
`[not committed]` = ignored by Git

```text
kenya-rain-prediction/
├── README.md                    this file                                    [committed]
├── LICENSE                      MIT, code only                               [committed]
├── ATTRIBUTION.md              data licences and required credits           [committed]
├── CITATION.cff                 how to cite this project                     [committed]
├── requirements.txt             loose runtime deps (the Streamlit app uses app/requirements.txt)
├── requirements-api.txt         pinned deps for the web API and container
├── requirements-dev.txt         + Jupyter, pytest, ruff, pre-commit
├── requirements-lock.txt        exact versions the results came from        [auto: run `kenya-rain lock`, then commit]
├── environment.yml              conda environment wrapping requirements.txt
├── pyproject.toml               package metadata, pytest and ruff settings
├── Makefile                     one-word commands: all, collect, build, train, ...
├── Dockerfile  .dockerignore    container image for the web API and nightly job [committed]
├── render.yaml  heroku.yml      hosting settings (Render Blueprint, Heroku container) [committed]
├── .gitignore  .env.example  .pre-commit-config.yaml
├── .github/workflows/ci.yml     lint + tests on every push
├── .github/pull_request_template.md   checklist shown on every pull request
├── CONTRIBUTING.md              branch names, review rota, Definition of Done  [committed]
│
├── configs/                     every parameter lives here                   [committed]
│   ├── cities.yaml              the five cities and coordinates
│   ├── data.yaml                API settings, period, variables, QC ranges, rain threshold
│   ├── model.yaml               split years, lags, model grids, selection metric
│   └── towns.yaml               live and candidate towns, rollout gates for the web app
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
│   ├── 07_stretch_validation.ipynb         forecast-shift check (training vs app inputs)
│   ├── 08_crosscheck.ipynb                 NASA POWER vs our rain labels (CHIRPS not run)
│   └── 09_rainfall_amount.ipynb            how much rain: regression vs baselines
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
│   ├── service/                 web app logic: forecast, store, monitor, ratelimit, nightly job, towns
│   ├── api/                     FastAPI app, request schemas, entry point
│   ├── data/                    access.py (get + repair data)  collect.py  clean.py  validate.py
│   ├── features/                build.py    lags, rolling, target, leakage rules
│   ├── models/                  baselines.py  train.py  predict.py
│   ├── evaluation/              splits.py  metrics.py  calibration.py
│   └── visualization/           plots.py
│
├── app/                         Streamlit app, deploy notes, pinned requirements [committed]
├── web/                         mobile web app (installable), team console, service worker [committed]
├── models/                      rain_model.joblib + metadata + MODEL_CARD.md [auto; model committed]
├── tests/                       unit tests, no network needed                [committed]
├── reports/                     figures/ tables/ (auto); slides/ and the stakeholder report [committed]
└── docs/                        data dictionary, sources, methodology, ethics, deployment guide, plan, proposal/
    ├── stretch/                 write-ups for the stretch goals (cross-check, rainfall amount) [committed]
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

### The apps

<table align="center">
  <tr>
    <td align="center" valign="top">
      <img src="docs/images/app_screenshot.png" alt="Streamlit app showing a 66% chance of rain in Nairobi against a 37% alert level" height="460"><br>
      <sub>Streamlit demo</sub>
    </td>
    <td align="center" valign="top">
      <img src="docs/images/web_app_screenshot.png" alt="The web app on a phone showing tomorrow's chance of rain for a town as a weather scene" height="460"><br>
      <sub>Web app</sub>
    </td>
  </tr>
</table>

**Streamlit demo.** Choose a city to see tomorrow's chance of rain next to the 37% alert level, a "Rain alert" or
"No rain alert", and what the model relies on most. Run it yourself with `make app`, or use the
[hosted app](https://kenya-rain-prediction-iccdfxmmtmwbybp3ijunpc.streamlit.app/).

**Web app.** The [production-style web app](https://kenya-rain.onrender.com) shows the same forecast as a weather scene
that changes with the result (a storm cloud and "Take an umbrella tomorrow" on alert days, sun and sky on dry days),
with town chips, a bottom tab bar, an "About this forecast" sheet, and the feedback and rating screens.
Both apps use live forecast-system inputs, so read the percentage as a guide.

## Author

**Team:** [Sylvan-Joel-DDS](https://github.com/Sylvan-Joel-DDS) · [Clement1-lang](https://github.com/Clement1-lang) · [githatunelius](https://github.com/githatunelius) · [tiffany-4](https://github.com/tiffany-4)

Moringa School capstone project, 2026. Original proposal in [`docs/proposal/`](docs/proposal/).
Code licensed MIT; data licences in [`ATTRIBUTION.md`](ATTRIBUTION.md).
