# Methodology

## Question
Can we predict whether it will rain tomorrow in a given Kenyan city from the previous several
days of readings, and how much better is that than simple baselines?

## Pipeline
1. **Collect**: 5 cities × 10 years (2016–2025), one hourly request per city-year, raw JSON saved
   unchanged with a manifest (`kenya_rain.data.collect`). The source model is pinned to ERA5
   (`models=era5`, 0.25° grid) so every year comes from the same product.
2. **Clean/validate**: flatten JSON, local time, check gaps, duplicates, nulls and impossible
   values (`data.clean`, `data.validate`).
3. **Aggregate** hourly → daily (rain summed; temperature mean/min/max; others mean/max).
4. **Features and target** (`features.build`): rain history (1–7 day lags, rainy-day counts),
   rolling humidity/temperature, pressure change, cloud, wind, cyclical month, city.
   Target `rain_tomorrow` = next local day's total ≥ 1 mm, per city.
5. **Split by time**: train 2016–2022, validate 2023, test 2024–2025. Never shuffled.
6. **Models**: baselines (always dry, persistence, climatology) → logistic regression →
   random forest → gradient boosting (LightGBM, or sklearn fallback).
7. **Tune** on the validation year only; select by validation PR-AUC; choose the decision
   threshold (max F1) on validation only; report test once.
8. **Evaluate**: F1, precision, recall, ROC-AUC, PR-AUC; Brier score and calibration vs
   climatology; breakdown by city and season (long rains Mar–May, short rains Oct–Dec, dry).
9. **Deploy**: Streamlit app fetching the last days of readings and building identical features.

## Success criterion
Beat the persistence and climatology baselines on the test years, with reasonably calibrated
probabilities.

## Sensitivity checks
- Rain threshold 0.5 / 1 / 5 mm (reanalysis produces light drizzle too often).
- City-specific vs combined model.
- Training/serving shift: reanalysis vs forecast-system inputs (Historical Forecast API).
- Rainy-day counts vs CHIRPS; temperature/humidity/rain patterns vs NASA POWER.

## Reproducibility
Fixed seed in `configs/model.yaml`; all parameters in `configs/`; raw data is cached with
checksums; `build`/`train` use input-and-settings fingerprints so stale results are never reused;
`requirements-lock.txt` (`make lock`) records exact package versions; `make demo` runs the whole pipeline offline on synthetic data; CI runs the tests.
