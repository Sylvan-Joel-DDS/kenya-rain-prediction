# Notebook 02, sections 1-2: environment and data source confirmed

Evidence for this file: notebook 02 run on the host machine (Sylvan-Joel-DDS) and `kenya-rain check data`. The data fingerprint is no longer a team gate (see section 8 and `docs/data_access.md`).

## 1. Alignment status

What counts is that `kenya-rain check data` passes (50 of 50 files, expected row counts, no missing values). The short codes the commands print are informational: a differing code was compared (issue #29) and made no significant difference, so nobody has to match one.

| Team member | Python | `check data` | Status |
|---|---|---|---|
| Sylvan-Joel-DDS (host) | 3.11.18 | 50 of 50 files, all checks passed | Confirmed |

## 2. Environment (host machine)

Python 3.11.18. Environment code `3572623e0d59`, informational (from `kenya-rain check env`, also printed by notebook 02 section 1).

| Package | Version |
|---|---|
| numpy | 2.4.6 |
| pandas | 3.1.1 |
| scikit-learn | 1.9.1 |
| pyarrow | 26.0.1 |
| lightgbm | 4.7.0 |
| matplotlib | 3.11.2 |
| seaborn | 0.13.2 |
| requests | 2.34.2 |
| PyYAML | 6.0.3 |
| joblib | 1.6.0 |
| streamlit | 1.67.0 |

Why alignment matters: the gradient-boosting model uses LightGBM when it is installed and falls back to scikit-learn's `HistGradientBoostingClassifier` when it is not, so two machines can train different models. Package versions can also change numerical results slightly. `requirements-lock.txt` (made with `kenya-rain lock` after the final run) will record the exact versions.

## 3. Data properties (verified)

| Property | Value |
|---|---|
| Provider | Open-Meteo Historical Weather API (CC BY 4.0), pinned to ERA5 (`models=era5`) |
| Nature | Reanalysis on a 0.25 degree grid (about 25-30 km), not station readings |
| Period | 2016-2025 hourly, plus 7 buffer days from 25 Dec 2015 |
| Cities | Nairobi, Eldoret, Kisumu, Mombasa, Nakuru |
| Variables | precipitation, temperature (2 m), relative humidity, sea-level pressure, wind speed (10 m), cloud cover |
| Time | Local time, `Africa/Nairobi`, UTC+3 (`utc_offset_seconds` 10800) |
| Files | 50 of 50, one per city and year, saved unchanged as JSON |
| Hourly rows | 439,200 (87,840 per city) |
| Missing values | 0 in every city; 0 problems reported by `check data` |

## 4. Structure of one raw JSON file

Example: `eldoret_20151225_20161231.json`.

- Top-level keys: `latitude`, `longitude`, `generationtime_ms`, `utc_offset_seconds`, `timezone`, `timezone_abbreviation`, `elevation`, `hourly_units`, `hourly`.
- Returned point: latitude 0.5, longitude 35.25 (the ERA5 cell centre, not the requested point), elevation 2058.0 m, timezone `Africa/Nairobi`.

| Variable (API name) | Unit |
|---|---|
| time | iso8601 (local time) |
| precipitation | mm |
| temperature_2m | °C |
| relative_humidity_2m | % |
| pressure_msl | hPa |
| wind_speed_10m | **km/h** |
| cloud_cover | % |

## 5. Raw data inventory (`verify.data_report`)

| City | Files | Hourly rows | Nulls | Grid cell centre |
|---|---|---|---|---|
| Nairobi | 10 / 10 | 87,840 | 0 | (-1.25, 36.75) |
| Eldoret | 10 / 10 | 87,840 | 0 | (0.5, 35.25) |
| Kisumu | 10 / 10 | 87,840 | 0 | (0.0, 34.75) |
| Mombasa | 10 / 10 | 87,840 | 0 | (-4.0, 39.5) |
| Nakuru | 10 / 10 | 87,840 | 0 | (-0.25, 36.0) |
| **Total** | **50 / 50** | **439,200** | **0** | |

## 6. Grid cells: requested point versus cell used

| City | Requested point | Cell centre | Offset |
|---|---|---|---|
| Nairobi | -1.2921, 36.8219 | -1.25, 36.75 | 9.3 km |
| Eldoret | 0.5143, 35.2698 | 0.5, 35.25 | 2.7 km |
| Kisumu | -0.0917, 34.768 | 0.0, 34.75 | 10.4 km |
| Mombasa | -4.0435, 39.6682 | -4.0, 39.5 | **19.3 km**, west (inland) |
| Nakuru | -0.3031, 36.08 | -0.25, 36.0 | 10.7 km |

Notes: Mombasa's cell centre lies about 19 km inland of the configured point, so a coastal rain pattern may be only partly captured. Kisumu's centre is near the Lake Victoria shore, so that cell probably mixes land and lake (to be confirmed on a map). Elevation was checked only for the Eldoret cell (2058 m). All values describe regional cells, not the city points.

## 7. Pipeline tracing check

Notebook 02 ran with `notebook_trace.enable()`. The saved outputs show it works in the notebook: `notebook_trace.show_source(read_table)` displayed the function's source; the raw-data inventory cell showed "Pipeline interactions: 1 function(s) called" with `kenya_rain.verify.data_report` (`src/kenya_rain/verify.py:66`, 1 call); and cells that call no pipeline code (the cities table and the raw-file sample) correctly reported none.

## 8. Mismatches and decisions

| Item | Found | Resolution | Status |
|---|---|---|---|
| A teammate's `check data` printed a different code (`4e20e3358300`) | Notebook 01 review | Compared: no significant difference. The code is informational and no longer a gate; the pass/fail check decides (`docs/data_access.md`) | **Closed** |
| Environment codes of teammates | Not posted | Informational; versions are pinned by `requirements-lock.txt` | **Closed** |

## 9. How these checks were run

```bash
kenya-rain check env      # package versions (informational code) and problems
kenya-rain check data     # 50 of 50 files, hourly rows, nulls, pass/fail
```
Notebook 02, sections 1 and 2, runs the same checks and shows them in tables.
