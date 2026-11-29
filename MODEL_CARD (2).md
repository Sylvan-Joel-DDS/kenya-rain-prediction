# Model card: next-day rain classifier

*Fill in the bracketed values from `models/model_metadata.json` after `make train`.*

- **Task:** binary classification, `rain_tomorrow` = local-day total precipitation ≥ 1 mm.
- **Model:** random forest, parameters {"n_estimators": 300, "max_depth": 12, "min_samples_leaf": 20}; decision threshold 0.40 (chosen on 2023).
- **Training data:** Open-Meteo, pinned to ERA5 reanalysis (0.25° grid), 5 Kenyan cities, 2016-01-01 to 2022-12-31.
- **Test data:** 2024-01-01 to 2025-12-30 (never used for tuning).
- **Inputs:** past rainfall, rolling humidity/temperature, pressure change, cloud, wind, month, city.
- **Results (test):** PR-AUC 0.842, ROC-AUC 0.849, F1 0.784, Brier 0.158 vs climatology Brier 0.250; ECE 0.022 (10 bins).
- **Per city / season:** see `reports/tables/best_model_by_city.csv` and `..._by_season.csv`.
- **Intended use:** decision support for planning; supplements official forecasts.
- **Out of scope:** severe weather, warnings, safety-critical decisions, commercial use without
  a paid Open-Meteo plan.
- **Known limits:** reanalysis not station data; light-rain bias; training/serving shift; weaker
  where rain is more variable (see per-city results).
- **Attribution:** Weather data by Open-Meteo.com (CC BY 4.0); contains modified Copernicus
  Climate Change Service information.
