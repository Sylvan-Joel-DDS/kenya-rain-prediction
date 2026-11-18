# Domain knowledge: data cleaning and preprocessing decisions

Every cleaning and preprocessing decision, with its domain reason, where it lives in the code, and the finding in `docs/data_understanding/04_quality_observations.md` that backs it up. No model results exist yet, so none are claimed.

**Data:** Open-Meteo Historical Weather API, pinned to ERA5 (`models=era5`), 5 cities × 2016-2025, local time `Africa/Nairobi`. Cell centres: Nairobi (-1.25, 36.75), Eldoret (0.5, 35.25), Kisumu (0.0, 34.75), Mombasa (-4.0, 39.5), Nakuru (-0.25, 36.0).

**Where the numbers come from:** the SCORECARD, EXPECTED VERSUS ACTUAL DAYS, OUTLIERS and NOTES tables in `04_quality_observations.md`; the `kenya-rain build` log line (`daily rows: 18300 | modelling rows: 18260 | rain rate: 0.470`); and a small script that read the time zone and units written in all 50 raw files (output in section 3).

## 1. Decisions

| Decision | Domain reason | Where it lives in the code | Finding in `04_quality_observations.md` |
|---|---|---|---|
| **Local time.** Request data in `Africa/Nairobi` and group hours into local days | People plan by the Kenyan day. Kenya is UTC+3 with no daylight saving, so a UTC day would start at 03:00 local time and put some rain on the wrong day | `timezone` under `api` in `configs/data.yaml`; sent in `build_params` (`src/kenya_rain/data/collect.py`); checked in `src/kenya_rain/verify.py`; days made in `aggregate_daily` (`src/kenya_rain/data/clean.py`) | Expected versus actual days: 3,660 days per city, 2015-12-25 to 2025-12-31. NOTES: the data ends at 23:00 local time on 2025-12-31 |
| **Drop incomplete days.** A day needs all 24 hours | A daily rainfall total from fewer hours would undercount rain and could turn a rainy day into a dry one | `min_hours_per_day: 24` in `configs/data.yaml`; applied in `aggregate_daily` (`src/kenya_rain/data/clean.py`) | Scorecard: `missing hours` = 0 and `days dropped` = 0 for every city, so the rule never had to act |
| **No interpolation.** Missing values stay missing | Rain is patchy, so a guessed value would invent weather. A day with a missing hour gets an empty rainfall total, not a smaller one | `aggregate_daily` sums rain with `min_count`; `add_features` (`src/kenya_rain/features/build.py`) drops rows that still have missing values | Scorecard: `missing hours` = 0 and `nulls` = 0 for every city, so there was nothing to fill |
| **Rain threshold 1 mm**, with 0.5 and 5 mm as sensitivity checks | ERA5 is reanalysis and tends to produce light rain too often. A 1 mm rule separates meaningful rain from trace amounts, and the other two thresholds show how much the answer depends on that choice | `rain_threshold_mm: 1.0` and `sensitivity_thresholds_mm: [0.5, 1.0, 5.0]` under `target` in `configs/data.yaml`; used in `add_features`; the threshold table in notebook 03 | NOTES: days with 0.1 mm or more versus 1 mm or more: Nairobi 64.1% and 30.2%, Mombasa 82.9% and 50.0% |
| **Units checked.** Keep the units as delivered and check the ranges | Mixing units (for example m/s and km/h) would quietly distort features. The raw files declare mm, °C, %, hPa, km/h and %, and `extra_params` is empty, so no unit was changed | `hourly_variables` and `quality.ranges` in `configs/data.yaml`; `quality_report` (`src/kenya_rain/data/validate.py`) | Scorecard: `out-of-range values` = 0 and `min/mean/max order` = 0. Units output in section 3 |
| **Extreme rainfall kept unless shown impossible** | Heavy-rain days are real events and the days a rain alert matters most. Removing them would teach the model that heavy rain never happens. A value is only a problem if it is physically impossible | Hourly limit `precip_mm: [0, 200]` under `quality.ranges` in `configs/data.yaml`. No code removes or caps daily rainfall | Outliers: the largest is Mombasa 2017-05-09 at 271.9 mm, with 100% cloud and 94.7% humidity. All ten days have at least 97.4% cloud and 83.2% humidity, and `out-of-range values` = 0 |
| **Remove repeated hours.** Keep the last copy | The same hour counted twice would double-count its rain | `load_raw_hourly` (`src/kenya_rain/data/clean.py`) | Scorecard: `duplicates` = 0 for every city |
| **Buffer days.** Fetch 7 extra days before 1 Jan 2016, then drop them from the modelling table | The first days of 2016 need the previous days to fill the "last 7 days" features | `buffer_days: 7` in `configs/data.yaml`; `start_date` in `add_features`, passed from `_build_from_hourly` in `src/kenya_rain/cli.py` | Expected versus actual days: 3,660 = 7 buffer days + 3,653 days of 2016-2025. `kenya-rain build`: 18,300 daily rows and 18,260 modelling rows, which is 5 cities × (7 buffer days + the last day, which has no "tomorrow") |

## 2. What was deliberately NOT done, and why

- **No filling of gaps.** Interpolation would mix invented values with real weather, and the quality check found no gaps to fill (Scorecard: `missing hours` = 0, `nulls` = 0).
- **No outlier removal or capping.** Heavy rain is the event we want to warn about, and all ten largest days have cloud and humidity that fit a very wet day (Outliers table). Only an impossible value would be removed, and none was found.
- **No unit conversion.** The units already match what the project expects, and `extra_params` in `configs/data.yaml` is empty (Scorecard: `out-of-range values` = 0).
- **No correction of ERA5 values.** No rain-gauge or station data was compared, so there is nothing to correct against. The drizzle problem is handled by testing the rain threshold at 0.5, 1 and 5 mm, not by changing the data (NOTES table).

## 3. Time zone and units written in the raw files

- timezone: Africa/Nairobi | offset (seconds): 10800
- units: {"cloud_cover": "%", "precipitation": "mm", "pressure_msl": "hPa", "relative_humidity_2m": "%", "temperature_2m": "\u00b0C", "time": "iso8601", "wind_speed_10m": "km/h"}

All 50 files declare the same time zone (`Africa/Nairobi`, UTC+3) and the same units, so no unit conversion was needed.

## 4. Other preprocessing before and during modelling

These steps do not come from a quality finding, but they are decisions that shape the data the models see.

- **Missing-value rows are dropped, not filled:** `add_features` removes rows that have any missing feature or target.
- **City is one-hot encoded:** `make_pipeline` in `src/kenya_rain/models/train.py` gives each city its own 0/1 column.
- **Scaling for logistic regression only:** `StandardScaler` is applied to the numeric features only for logistic regression, and not for the tree-based models.