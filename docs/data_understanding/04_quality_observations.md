# Data quality observations

Run on 18 November 2026 by Clement. A local script (not committed to the repo) read the 50 raw files with the project's own functions `flatten_response` and `aggregate_daily` (`src/kenya_rain/data/clean.py`) and printed the SCORECARD, EXPECTED VERSUS ACTUAL DAYS, OUTLIERS and NOTES tables below.


## Scorecard

| city | hourly rows | missing hours | nulls | days dropped | duplicates | out-of-range values | min/mean/max order |
|---|---|---|---|---|---|---|---|
| eldoret | 87840 | 0 | 0 | 0 | 0 | 0 | 0 |
| kisumu | 87840 | 0 | 0 | 0 | 0 | 0 | 0 |
| mombasa | 87840 | 0 | 0 | 0 | 0 | 0 | 0 |
| nairobi | 87840 | 0 | 0 | 0 | 0 | 0 | 0 |
| nakuru | 87840 | 0 | 0 | 0 | 0 | 0 | 0 |

All six checks are 0 for every city. The 439,200 hourly rows are 5 cities × 87,840. The `min/mean/max order` check covers temperature (the daily lowest must not exceed the average, and the average must not exceed the highest).

## Expected versus actual days

| city | first day | last day | expected days | actual days | difference |
|---|---|---|---|---|---|
| eldoret | 2015-12-25 | 2025-12-31 | 3660 | 3660 | 0 |
| kisumu | 2015-12-25 | 2025-12-31 | 3660 | 3660 | 0 |
| mombasa | 2015-12-25 | 2025-12-31 | 3660 | 3660 | 0 |
| nairobi | 2015-12-25 | 2025-12-31 | 3660 | 3660 | 0 |
| nakuru | 2015-12-25 | 2025-12-31 | 3660 | 3660 | 0 |

Every city has 3,660 expected days and 3,660 actual days, so no days were lost. The first 7 days (25-31 Dec 2015) are buffer days for the first lag features.

## Outliers

The 10 largest daily rainfall totals, with the cloud and humidity that day.

| rank | city | date | rain that day (mm) | cloud (%) | humidity (%) | comment |
|---|---|---|---|---|---|---|
| 1 | mombasa | 2017-05-09 | 271.9 | 100.0 | 94.7 | Plausible: full cloud and very high humidity fit a very wet day. The total is far above rank 2 (154.8 mm), so treat it as an extreme value not yet confirmed by an independent source. |
| 2 | mombasa | 2019-05-23 | 154.8 | 100.0 | 89.4 | Plausible: full cloud and high humidity. |
| 3 | mombasa | 2016-04-28 | 120.7 | 99.9 | 91.4 | Plausible: almost full cloud and high humidity. |
| 4 | mombasa | 2025-10-30 | 86.0 | 99.3 | 90.9 | Plausible: almost full cloud and high humidity. Two days after rank 5, probably the same wet spell. |
| 5 | mombasa | 2025-10-28 | 85.9 | 99.1 | 89.5 | Plausible: almost full cloud and high humidity. Two days before rank 4. |
| 6 | kisumu | 2022-01-17 | 75.3 | 99.7 | 89.3 | Plausible by cloud and humidity, but January is outside the long rains (March to May) and short rains (October to December) used in this project, so it is unusual and worth a closer look. |
| 7 | nakuru | 2024-05-02 | 73.3 | 97.8 | 83.2 | Plausible: near-full cloud and high humidity (the lowest humidity of the ten, still high). In the long rains. |
| 8 | kisumu | 2025-12-28 | 63.5 | 99.7 | 90.1 | Plausible: almost full cloud and high humidity. Close to the end of the data. |
| 9 | eldoret | 2023-11-04 | 58.1 | 97.4 | 90.0 | Plausible: near-full cloud (the lowest of the ten) and high humidity. In the short rains. |
| 10 | mombasa | 2020-04-12 | 58.0 | 100.0 | 94.2 | Plausible: full cloud and very high humidity. |

**Summary:** Mombasa has six of the ten largest totals, Kisumu two, Nakuru and Eldoret one each, and Nairobi none. Five fall in March to May (long rains), four in October to December (short rains) and one in January. On all ten days cloud cover is at least 97.4% and humidity at least 83.2%, so none looks like a data error. This judgement rests on cloud and humidity only, because no rain-gauge data was compared.

## Notes

**Plausibility (reanalysis drizzle).** ERA5 is reanalysis, not rain-gauge readings, and it tends to produce light rain on too many days (see `docs/limitations_and_ethics.md`). In the NOTES table below, the share of days with at least 0.1 mm of rain is well above the share with at least 1 mm: Nairobi has 64.1% against 30.2%, and Mombasa 82.9% against 50.0%. This is why the rainy-day threshold is 1 mm and is tested at 0.5, 1 and 5 mm.

| city | data ends | days with 0.1 mm or more (%) | days with 1 mm or more (%) |
|---|---|---|---|
| eldoret | 2025-12-31 23:00:00 | 76.1 | 54.6 |
| kisumu | 2025-12-31 23:00:00 | 86.6 | 68.4 |
| mombasa | 2025-12-31 23:00:00 | 82.9 | 50.0 |
| nairobi | 2025-12-31 23:00:00 | 64.1 | 30.2 |
| nakuru | 2025-12-31 23:00:00 | 53.6 | 31.7 |

**Representativeness.** The ERA5 grid is 0.25 degrees (about 25-30 km), so the data describes regional cells, not the city points. Cell centres: Nairobi (-1.25, 36.75), Eldoret (0.5, 35.25), Kisumu (0.0, 34.75), Mombasa (-4.0, 39.5), Nakuru (-0.25, 36.0). Mombasa's centre is about 19 km inland, and Kisumu's probably mixes land and lake (to be confirmed on a map). Mombasa appears six times among the outliers, and the data alone does not explain why.

**Timeliness.** The data ends on 31 Dec 2025 (last hour 23:00 local time in every city). The web app will use forecast-system data from the last few days, which can differ from the reanalysis the model was trained on.

## Decisions

The issue found, the decision it leads to, and where it is handled in the code.

| Issue found | Decision | Where it is handled in the code |
|---|---|---|
| Missing hours or short days (none found) | Days with fewer than 24 hours are dropped, never interpolated | `aggregate_daily` in `src/kenya_rain/data/clean.py`; `min_hours_per_day` in `configs/data.yaml` |
| Duplicates (none found) | Keep the last copy of any repeated city-hour | `load_raw_hourly` in `src/kenya_rain/data/clean.py` |
| Nulls and out-of-range values (none found) | Reported, not silently fixed | `quality_report` and `report_problems` in `src/kenya_rain/data/validate.py`; limits in `configs/data.yaml` |
| Outliers: very large rainfall days, especially Mombasa 2017-05-09 (271.9 mm) | Keep all ten as real extreme days; do not remove or cap them, because cloud and humidity support each one and no value is out of range | `configs/data.yaml` (hourly rain limit); the code does not remove or cap daily rainfall |
| Reanalysis drizzle | Rainy day = at least 1 mm, tested at 0.5, 1 and 5 mm | `target` settings in `configs/data.yaml`; notebook 03 |
| Grid cells (Mombasa, Kisumu) | Describe results as regional cells, reported city by city | Documented in `docs/limitations_and_ethics.md`; not a code fix |
| Data ends 31 Dec 2025; app uses forecast data | Known mismatch, to be checked in the stretch work | `src/kenya_rain/live.py`; notebook 07 |