# Feature Dictionary and Event Information

## 1. Event Information

| Item | Definition |
| :--- | :--- |
| **Event (target)** | `rain_tomorrow` = 1 when the **next local day** has total rainfall of at least 1.0 mm, same city |
| **Unit of observation** | one city on one local day (Africa/Nairobi, UTC+3), built from 24 hourly ERA5 values |
| **Cities** | eldoret, kisumu, mombasa, nairobi, nakuru |
| **Period** | 01 Jan 2016 to 30 Dec 2025 (features), split by time: train 2016-2022, validate 2023, test 2024-2025 |
| **Source** | Open-Meteo ERA5 reanalysis, about 25-30 km grid cells, so values are area averages, not station readings |
| **Timing rule** | every feature on day t uses information up to the end of day t; the target looks at day t+1 only |
| **Base rate** | eldoret 55%, kisumu 68%, mombasa 50%, nairobi 30%, nakuru 32% |

---

## 2. Key Feature Dictionary

All 27 numeric model inputs returned by `feature_columns()` are documented below in model order.

| Feature | Group | Unit | Definition | Why it may help |
| :--- | :--- | :--- | :--- | :--- |
| `precip_mm` | Rainfall today | mm/day | Sum of the 24 hourly precipitation values of day t | Wet ground and wet air today; strongest candidate predictor |
| `rainy_today` | Rainfall today | 0/1 | 1 when precip_mm >= threshold; also the persistence baseline | Simple yes/no memory of today |
| `precip_lag_1` | Rainfall history | mm/day | Rainfall 1 day(s) before day t | Short memory of the weather pattern |
| `precip_lag_2` | Rainfall history | mm/day | Rainfall 2 day(s) before day t | Short memory of the weather pattern |
| `precip_lag_3` | Rainfall history | mm/day | Rainfall 3 day(s) before day t | Short memory of the weather pattern |
| `precip_lag_4` | Rainfall history | mm/day | Rainfall 4 day(s) before day t | Longer memory; usually weaker |
| `precip_lag_5` | Rainfall history | mm/day | Rainfall 5 day(s) before day t | Longer memory; usually weaker |
| `precip_lag_6` | Rainfall history | mm/day | Rainfall 6 day(s) before day t | Longer memory; usually weaker |
| `precip_lag_7` | Rainfall history | mm/day | Rainfall 7 day(s) before day t | Longer memory; usually weaker |
| `rain_days_3d` | Rainfall history | days (0-3) | Rainy days among the last 3, including today | Smooths a single odd day |
| `rain_days_7d` | Rainfall history | days (0-7) | Rainy days among the last 7, including today | Tells wet spells from dry spells |
| `humidity_mean_roll3` | Atmosphere trend | % | 3-day rolling mean of humidity_mean | Moisture building up over days |
| `humidity_mean_roll7` | Atmosphere trend | % | 7-day rolling mean of humidity_mean | Seasonal wetness level |
| `temp_mean_roll3` | Temperature | deg C | 3-day rolling mean of temp_mean | Short thermal regime |
| `temp_mean_roll7` | Temperature | deg C | 7-day rolling mean of temp_mean | Seasonal thermal regime |
| `temp_mean` | Temperature | deg C | Mean of hourly 2 m temperature | Warm days feed afternoon convection |
| `temp_min` | Temperature | deg C | Lowest hourly temperature | Night warmth under cloud |
| `temp_max` | Temperature | deg C | Highest hourly temperature | Daytime heating |
| `temp_mean_change_1d` | Temperature | deg C | temp_mean today minus yesterday | Cooling after rain, warming before |
| `humidity_mean` | Atmosphere today | % | Mean of hourly relative humidity | Moist air is needed for rain |
| `pressure_mean` | Atmosphere today | hPa | Mean of hourly mean-sea-level pressure | Low pressure favours rain; level differs by city altitude |
| `pressure_change_24h` | Atmosphere trend | hPa | pressure_mean today minus yesterday | Falling pressure often signals an incoming system |
| `wind_mean` | Atmosphere today | km/h | Mean of hourly 10 m wind speed | Wind shifts accompany monsoon and storm changes |
| `wind_max` | Atmosphere today | km/h | Highest hourly wind speed of the day | Gusts mark storm days |
| `cloud_mean` | Atmosphere today | % | Mean of hourly cloud cover | Cloud precedes and accompanies rain |
| `month_sin` | Season | -1 to 1 | sin(2 pi month / 12) | Cyclical month: December sits next to January |
| `month_cos` | Season | -1 to 1 | cos(2 pi month / 12) | Pairs with month_sin to place the month on a circle |

---

## 3. Other Columns

| Column | Role | Note |
| :--- | :--- | :--- |
| `city` | Model input (one-hot inside the pipeline) | Cities differ in altitude and climate, so the model must know which one it is looking at |
| `rain_tomorrow` | Target | Never used as an input; built from day t+1 |
| `month`, `month_tomorrow` | Metadata | Used by the climatology baseline, **not** model inputs |

---

## 4. Training Set Feature Profile (2016–2022)

| Feature | Group | Unit | Missing % | Min | Median | Max | Skew | Distinct |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `precip_mm` | Rainfall today | mm/day | 0.000 | 0.000 | 0.700 | 271.900 | 9.403 | 644 |
| `rainy_today` | Rainfall today | 0/1 | 0.000 | 0.000 | 0.000 | 1.000 | 0.160 | 2 |
| `precip_lag_1` | Rainfall history | mm/day | 0.000 | 0.000 | 0.700 | 271.900 | 9.402 | 644 |
| `precip_lag_2` | Rainfall history | mm/day | 0.000 | 0.000 | 0.700 | 271.900 | 9.403 | 644 |
| `precip_lag_3` | Rainfall history | mm/day | 0.000 | 0.000 | 0.700 | 271.900 | 9.402 | 644 |
| `precip_lag_4` | Rainfall history | mm/day | 0.000 | 0.000 | 0.700 | 271.900 | 9.402 | 644 |
| `precip_lag_5` | Rainfall history | mm/day | 0.000 | 0.000 | 0.700 | 271.900 | 9.406 | 644 |
| `precip_lag_6` | Rainfall history | mm/day | 0.000 | 0.000 | 0.700 | 271.900 | 9.406 | 644 |
| `precip_lag_7` | Rainfall history | mm/day | 0.000 | 0.000 | 0.700 | 271.900 | 9.404 | 644 |
| `rain_days_3d` | Rainfall history | days (0-3) | 0.000 | 0.000 | 1.000 | 3.000 | 0.142 | 4 |
| `rain_days_7d` | Rainfall history | days (0-7) | 0.000 | 0.000 | 3.000 | 7.000 | 0.122 | 8 |
| `humidity_mean_roll3` | Atmosphere trend | % | 0.000 | 30.750 | 74.278 | 94.250 | -0.810 | 8143 |
| `humidity_mean_roll7` | Atmosphere trend | % | 0.000 | 35.738 | 74.190 | 91.851 | -0.825 | 6891 |
| `temp_mean_roll3` | Temperature | deg C | 0.000 | 14.940 | 20.765 | 31.137 | 0.511 | 8346 |
| `temp_mean_roll7` | Temperature | deg C | 0.000 | 15.055 | 20.717 | 30.942 | 0.522 | 10178 |
| `temp_mean` | Temperature | deg C | 0.000 | 14.258 | 20.792 | 31.404 | 0.497 | 3428 |
| `temp_min` | Temperature | deg C | 0.000 | 7.800 | 16.000 | 28.300 | 0.539 | 189 |
| `temp_max` | Temperature | deg C | 0.000 | 16.200 | 26.500 | 36.600 | 0.240 | 194 |
| `temp_mean_change_1d` | Temperature | deg C | 0.000 | -3.108 | 0.025 | 2.679 | -0.259 | 2137 |
| `humidity_mean` | Atmosphere today | % | 0.000 | 26.708 | 74.208 | 97.500 | -0.749 | 1370 |
| `pressure_mean` | Atmosphere today | hPa | 0.000 | 1007.375 | 1014.796 | 1021.850 | -0.188 | 2497 |
| `pressure_change_24h` | Atmosphere trend | hPa | 0.000 | -3.117 | -0.012 | 4.583 | 0.149 | 2478 |
| `wind_mean` | Atmosphere today | km/h | 0.000 | 1.154 | 6.688 | 25.183 | 1.053 | 3565 |
| `wind_max` | Atmosphere today | km/h | 0.000 | 2.200 | 12.600 | 32.400 | 0.458 | 267 |
| `cloud_mean` | Atmosphere today | % | 0.000 | 0.000 | 65.167 | 100.000 | -0.294 | 2172 |
| `month_sin` | Season | -1 to 1 | 0.000 | -1.000 | -0.000 | 1.000 | 0.010 | 11 |
| `month_cos` | Season | -1 to 1 | 0.000 | -1.000 | -0.000 | 1.000 | 0.009 | 11 |

---

## 5. Findings

All 27 numeric features have `0.000%` missing values in the 2016–2022 training split. Precipitation totals and lags (`precip_mm` and `precip_lag_1` through `precip_lag_7`) are heavily right-skewed (`skew` `9.402` to `9.406`, `median` `0.700` mm/day vs. `max` `271.900` mm/day), while `wind_mean` shows moderate right skew (`1.053`) and humidity features show mild left skew (`-0.749` to `-0.825`). Three features are discrete rather than continuous: `rainy_today` is binary (`2` distinct values, `0` or `1`), and `rain_days_3d` and `rain_days_7d` are integer counts (`4` and `8` distinct values). Baseline levels differ by city due to altitude and coastal versus inland climate (for example, `pressure_mean` spans `1007.375`–`1021.850` hPa and rain base rates range from `50%` in Mombasa to `68%` in Kisumu), while units span binary indicators (`0`–`1`), cyclical coordinates (`-1` to `1`), percentages (`0`–`100%`), temperatures (`7.800`–`36.600` deg C), and daily rainfall (`0`–`271.900` mm/day). Because feature magnitudes and distributions differ sharply across variables, standardizing continuous inputs (and considering transforms or regularized linear/tree-compatible preprocessing) in notebook 04 is essential so large-scale features like `pressure_mean` and extreme `precip_mm` spikes do not dominate scale-sensitive models.