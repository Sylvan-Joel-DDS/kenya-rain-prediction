 # Project Goals, Objectives, and Scope

## 1. Goal

Predict whether it will rain tomorrow (`rain_tomorrow`: next local day's rainfall >= 1 mm) across five Kenyan cities from recent historical weather readings.

## 2. Objectives (SMART)

| # | Objective | Status |
| :--- | :--- | :--- |
| **1** | **Data Collection & Verification:** Collect and verify 10 years (2016-2025) of hourly weather data from the Open-Meteo Historical Weather API (`models=era5`) across 5 Kenyan cities (Nairobi, Eldoret, Kisumu, Mombasa, and Nakuru), with zero missing values. | **DONE** — 50 of 50 files verified, 439,200 hourly rows (87,840 per city), 0 nulls, fingerprint `58f76b85d0c5`. |
| **2** | **Leakage-Free Feature Engineering & Target:** Build leakage-free daily features using only information available on or before the prediction day and define the binary target `rain_tomorrow` (next local day's rainfall >= 1 mm), partitioned chronologically into train (2016-2022), validation (2023), and test (2024-2025). | **Planned** (not yet started). |
| **3** | **Baseline Comparison:** Beat the naive persistence baseline ("tomorrow = today") and monthly climatology on the 2024-2025 test years using PR-AUC and Brier score. | **Pending** (no model results exist yet). |
| **4** | **Disaggregated Evaluation & Calibration:** Report model performance disaggregated per city and per season, and verify that predicted rain probabilities are well-calibrated. | **Pending** (no model results exist yet). |
| **5** | **Reproducible Repository & Application:** Deliver a documented, reproducible code repository and an interactive Streamlit web application with clear scope and spatial-resolution disclaimers. | **In Progress** (repository structure and documentation underway). |

## 3. Scope & Spatial Caveats

### Spatial Representation
* **Regional Grid Cells:** Data is sourced from ERA5 reanalysis at a 0.25-degree grid resolution (approximately 25-30 km), meaning predictions describe regional grid cells rather than point weather stations.
* **Grid Cell Centres:**
  * **Nairobi:** `(-1.25, 36.75)`
  * **Eldoret:** `(0.5, 35.25)`
  * **Kisumu:** `(0.0, 34.75)` — located near the Lake Victoria shore, so the cell likely mixes land and water surfaces (to be confirmed on a map).
  * **Mombasa:** `(-4.0, 39.5)` — located roughly 19 km inland from the coast.
  * **Nakuru:** `(-0.25, 36.0)`

### Out of Scope
* **Severe-weather warnings:** Does not issue official storm, flood, or extreme-weather alerts (supplements, rather than replaces, Kenya Meteorological Department forecasts).
* **Rainfall amounts:** Predicts binary rain occurrence (>= 1 mm) rather than continuous millimeter volume.
* **Hourly or multi-day forecasts:** Restricted to next-day (`rain_tomorrow`) binary prediction; does not provide sub-daily hourly trajectories or multi-day outlook horizons.
* **Station-level accuracy:** Reflects 0.25-degree ERA5 regional cells rather than localized rain-gauge measurements.
* **Commercial use:** Built on the non-commercial tier of Open-Meteo ERA5 data; commercial deployment is excluded.

## 4. Deliverables

1. **Repository:** Documented, version-controlled, reproducible GitHub repository (`Sylvan-Joel-DDS/kenya-rain-prediction`).
2. **Notebooks:** Seven structured Jupyter notebooks covering data collection/verification, exploratory data analysis, feature engineering, baseline modeling, model training/tuning, evaluation/calibration analysis, and final evaluation.
3. **Model Card:** Standardized model documentation detailing intended use, data provenance, evaluation metrics, calibration, and limitations.
4. **App:** Interactive Streamlit web application incorporating clear methodological and spatial-resolution disclaimers.
5. **Slide Deck:** Executive capstone presentation summarizing problem framing, methodology, findings, and limitations.