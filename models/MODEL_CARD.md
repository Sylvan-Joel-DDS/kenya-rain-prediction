# Model card: next-day rain classifier

**What it is.** A random forest that gives the probability that tomorrow's local-day rainfall will be at least
1 mm in one of five Kenyan cities (Nairobi, Eldoret, Kisumu, Mombasa, Nakuru), from the past week of weather readings.
It supplements official forecasts and does not replace the Kenya Meteorological Department (KMD).

## Intended use
- Decision support for everyday planning (farming tasks, outdoor work, events, commuting), shown as a probability.
- **Out of scope:** severe weather or warnings, safety-critical decisions, rain amounts or timing within the day,
  forecasts beyond one day, other places, and commercial use without a paid Open-Meteo plan.

## Data
- **Source:** Open-Meteo Historical Weather API, pinned to ERA5 reanalysis (0.25° grid, about 25-30 km), hourly values
  for 2016-2025 aggregated to local days (`Africa/Nairobi`). Each city is represented by its nearest grid cell.
- **Target:** `rain_tomorrow` = next local day's rainfall >= 1 mm.
- **Split (time-ordered, never shuffled):** train 2016-2022, validation 2023, test 2024-01-01 to 2025-12-30
  (3,650 days, 730 per city). The test years were never used for any choice.
- **Rain rate:** 46.0% of days in training, 50.8% in the test years.

## Model
- Random forest, 300 trees, `max_depth` 12, `min_samples_leaf` 20. Chosen on validation PR-AUC (0.855); the three
  models tried (random forest, gradient boosting, logistic regression) were within about 0.008 of each other.
- **Inputs (27 daily features plus the city):** recent rainfall and rain-day counts, humidity and temperature
  averages, pressure change, cloud, wind, and month. `humidity_anomaly` is built in the table but not used (no
  validation gain).
- **Alert threshold:** 0.37, chosen on the 2023 validation year to balance missed rain and false alarms.
- Trained 2026-11-30 with Python 3.11.18, scikit-learn 1.9.1, LightGBM 4.7.0 available (not needed to run it).
  Exact versions are in `models/model_metadata.json` and `requirements-lock.txt`.

## Results on the test years (2024-2025, ERA5 inputs)
| | Random forest | Persistence ("tomorrow = today") | Climatology (city and month) |
|---|---|---|---|
| PR-AUC | 0.841 | 0.691 | 0.745 |
| ROC-AUC | 0.849 | 0.748 | 0.753 |
| Brier score (lower is better) | 0.158 | 0.252 | 0.204 |
| F1 | 0.787 | 0.752 | 0.731 |

- At the 0.37 threshold the model finds 1,633 of 1,853 rainy days (recall 0.881) with 666 false alarms and
  220 missed rain days (precision 0.710, accuracy 0.757).
- **Calibration:** expected calibration error 0.025. Average predicted rain rate 50.5% against 50.8% observed.
  Slightly under-confident: low forecasts (below about 15%) are a little too high, high forecasts a little too low.
  Every group of days was within about 5 points.
- **By city and season** (full tables in notebook 06): weakest by PR-AUC and F1 in Nairobi (0.744, 0.677) and Nakuru
  (0.768, 0.704), mostly because it rains there least often (33.8% and 35.1% of test days); Mombasa has the highest
  Brier score (0.189). The short rains are the hardest season (PR-AUC 0.795) and the long rains the easiest (0.883).

## Limits
- **Reanalysis, not stations.** Values describe 25-30 km grid cells, not the city points. The Mombasa cell lies
  about 19 km inland and the Kisumu cell is near the Lake Victoria shore, so those two cities need extra caution.
- **The app uses different data from training.** The live app builds its inputs from a forecast system, where the later
  hours of today are themselves forecasts. On the same test days, scoring the model on archived forecast-system inputs
  (notebook 07) lowered PR-AUC from 0.841 to 0.778 (95% interval for the change -0.090 to -0.042), raised Brier from
  0.158 to 0.192, and made the model give rain about 5 points too little on average (calibration error 0.055). The two
  sources agreed on the next-day rain label on only 65-82% of days, depending on the city. This check is a best case
  for the app and cannot show which source is closer to the truth. **Read the app's percentages as approximate.**
- **Light-rain bias.** Reanalysis tends to produce drizzle too often, so the 1 mm threshold matters.
- **Short test period.** Two years only. The model's own score on ERA5 inputs also falls over the test years
  (PR-AUC 0.863 in 2024-H1, 0.805 in 2025-H2).
- **Five cities and ten years.** Do not assume it holds for rural areas or other regions.
- **Not a warning system.** No safety-critical use.

## Ethics and licences
- No personal data: no accounts and no location capture; the only input is a city name.
- Weather data by Open-Meteo.com (CC BY 4.0, free tier is non-commercial, call limits apply). Contains modified
  Copernicus Climate Change Service information.
- More detail: `docs/limitations_and_ethics.md`.
