# Data dictionary

## Hourly table (`data/interim/hourly.parquet`)

| Column | Type | API field | Unit (confirm in docs) |
|---|---|---|---|
| `city` | categorical | request parameter (key in `configs/cities.yaml`) | |
| `time` | datetime, local (Africa/Nairobi, UTC+3), tz-naive | `hourly.time` | |
| `precip_mm` | float | `precipitation` | mm per hour (confirmed) |
| `temp_c` | float | `temperature_2m` | °C |
| `humidity_pct` | float | `relative_humidity_2m` | % |
| `pressure_hpa` | float | `pressure_msl` | hPa |
| `wind_speed` | float | `wind_speed_10m` | km/h (confirmed from the API response) |
| `cloud_pct` | float | `cloud_cover` | % |

## Daily table (`data/processed/daily.parquet`): one row per city and local day

| Column | Type | Derivation |
|---|---|---|
| `city`, `date` | categorical, date | local day |
| `n_hours` | int | hourly rows in the day (days below 24 are dropped) |
| `precip_mm` | float | **sum** of hourly precipitation |
| `temp_mean`, `temp_min`, `temp_max` | float | mean / min / max of `temp_c` |
| `humidity_mean` | float | mean of `humidity_pct` |
| `pressure_mean` | float | mean of `pressure_hpa` |
| `wind_mean`, `wind_max` | float | mean / max of `wind_speed` |
| `cloud_mean` | float | mean of `cloud_pct` |

## Modelling table (`data/processed/features.parquet`)

Every feature on row *t* uses information up to the end of day *t* only.

| Column(s) | Type | Definition |
|---|---|---|
| `rain_tomorrow` | binary **target** | 1 if `precip_mm` on day *t+1* ≥ `rain_threshold_mm` (default 1.0), same city |
| `rainy_today` | binary | `precip_mm` today ≥ threshold (also drives the persistence baseline) |
| `precip_mm`, `precip_lag_1` … `precip_lag_7` | float | rainfall today and each of the previous 7 days |
| `rain_days_3d`, `rain_days_7d` | int | rainy days in the last 3 / 7 days, including today |
| `humidity_mean_roll3/7`, `temp_mean_roll3/7` | float | rolling means over 3 / 7 days |
| `humidity_anomaly` | float | `humidity_mean` minus 7-day rolling mean of `humidity_mean` (day *t* and earlier only). Built into the table but **not a model input by default** (see `features.drop` below) |
| `temp_mean`, `temp_min`, `temp_max`, `temp_mean_change_1d` | float | today's temperature and its change from yesterday |
| `humidity_mean`, `cloud_mean`, `wind_mean`, `wind_max` | float | today's atmosphere |
| `pressure_mean`, `pressure_change_24h` | float | today's pressure and its change from yesterday's daily mean |
| `month_sin`, `month_cos` | float | cyclical encoding of the month |
| `city` | categorical | one-hot encoded inside the model pipeline |
| `month`, `month_tomorrow` | int | metadata (used by the climatology baseline, **not** model inputs) |

The last day of each city has no tomorrow and is dropped. The first 7 buffer days (from
25 Dec 2015) exist only so the first lag features are complete and are dropped.

Expected size: about 18,250 daily rows (5 cities × ~3,650 days) from about 438,000 hourly rows.



## Configurable Model Features

The model features can be controlled through the `features` section in `configs/model.yaml`.

The `drop` option allows selected numeric features to be excluded from model inputs without removing them from the modelling table.

By default, `drop` is `[humidity_anomaly]`, so the model uses the 27 numeric features studied in the EDA and the 28th, `humidity_anomaly`, stays in the table only. On the validation year it changed PR-AUC by at most 0.0004 for logistic regression, random forest and gradient boosting, so it earned no place (doc 10). Set `drop: []` to include it, for example in the notebook 05 comparison.

To exclude features, add their exact column names to the `drop` list:

```yaml
features:
  precip_lags: 7
  rolling_windows: [3, 7]
  drop: []
```

Feature names listed under `drop` must match existing model feature columns. Unknown feature names raise a `ValueError`.

The selected features are used consistently during model training and reporting. The saved model metadata also records the features used during training.

Changing the `drop` list changes the training fingerprint. Therefore, running `kenya-rain train` after changing this configuration triggers a new training run.
