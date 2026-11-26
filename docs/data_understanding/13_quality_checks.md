# 13. Data Quality Checks: Missing Values, Categories, Consistency, and Plausible Ranges

All checks below were rerun directly against the project Parquet tables (`daily` and `features`) so the modelling inputs are verified as complete, consistently labelled, and numerically valid.

## 10.1 Missing Values

Across all nine raw daily weather variables (`precip_mm`, `temp_mean`, `temp_min`, `temp_max`, `humidity_mean`, `pressure_mean`, `wind_mean`, `wind_max`, and `cloud_mean`), `0` missing values were found, and the assertion confirmed `0` missing values reach the model in either the features or the target. We enforce a strict policy of never imputing missing weather readings and instead dropping incomplete rows so synthetic rain values are never invented. Because the raw pull had `0` missing entries, `0` rows had to be removed for missing weather values.

| Variable | Missing in `daily` (raw) |
| --- | ---: |
| `precip_mm` | 0 |
| `temp_mean` | 0 |
| `temp_min` | 0 |
| `temp_max` | 0 |
| `humidity_mean` | 0 |
| `pressure_mean` | 0 |
| `wind_mean` | 0 |
| `wind_max` | 0 |
| `cloud_mean` | 0 |
| **Total** | **0** |

## 10.2 Categorical Labels

Both `daily` and `features` use clean, whitespace-free lowercase city keys (`eldoret`, `kisumu`, `mombasa`, `nairobi`, and `nakuru`) that match the project config (`3,652` rows per city in the feature table) alongside clean season labels (`dry`, `long_rains`, `short_rains`). `city` is one-hot encoded inside the model pipeline (`OneHotEncoder(handle_unknown="ignore")`) so no ordinal relationship is implied between cities. `month` is retained strictly as metadata while cyclical transforms (`month_sin` and `month_cos`) carry seasonal timing into the model.

| City | Feature Table Rows | Clean Lowercase | Matches Config |
| --- | ---: | :---: | :---: |
| `eldoret` | 3,652 | True | True |
| `kisumu` | 3,652 | True | True |
| `mombasa` | 3,652 | True | True |
| `nairobi` | 3,652 | True | True |
| `nakuru` | 3,652 | True | True |

## 10.3 Ten Numerical Consistency Rules

Running the strict consistency suite directly on the Parquet files yielded `0` violations across all ten rules (`all rules hold: True`). Because Parquet preserves full floating-point precision (unlike rounded CSV exports, which can shift boundary days near `1.0 mm`), no threshold mismatches occurred on `rainy_today` or the next-day target.

| Consistency Rule | Violations | Status |
| --- | ---: | :---: |
| `rainfall is never negative` | 0 | True |
| `humidity within 0-100 %` | 0 | True |
| `cloud within 0-100 %` | 0 | True |
| `temp_min <= temp_mean <= temp_max` | 0 | True |
| `wind_mean <= wind_max` | 0 | True |
| `24 hours in every day` | 0 | True |
| `one row per city and day` | 0 | True |
| `rainy_today agrees with precip_mm >= threshold` | 0 | True |
| `precip_lag_1 equals yesterday's precip_mm` | 0 | True |
| `target equals (tomorrow's rain >= threshold)` | 0 | True |

## 10.3b Plausible Ranges per City

Per-city distributions across rainfall (`precip_mm`), temperature (`temp_mean`), humidity (`humidity_mean`), sea-level pressure (`pressure_mean`), and peak wind (`wind_max`) align with each city's geography—from cooler, higher-altitude Eldoret (median `17.787 °C`) to warmer, humid coastal Mombasa (median `27.238 °C`, median humidity `78.708%`). The single notable extreme is Mombasa's maximum daily rainfall of `271.900 mm` (followed by `75.300 mm` in Kisumu and `73.300 mm` in Nakuru), which is an odd-but-valid heavy coastal storm event retained in the dataset rather than clipped.

| City | `precip_mm` (min / med / max) | `temp_mean` °C (min / med / max) | `humidity_mean` % (min / med / max) | `pressure_mean` hPa (min / med / max) | `wind_max` km/h (min / med / max) |
| --- | --- | --- | --- | --- | --- |
| `eldoret` | 0.000 / 1.400 / 58.100 | 14.258 / 17.787 / 22.342 | 27.417 / 75.167 / 97.500 | 1010.200 / 1015.581 / 1020.579 | 2.200 / 9.200 / 25.500 |
| `kisumu` | 0.000 / 2.700 / 75.300 | 19.408 / 23.242 / 27.537 | 37.042 / 74.625 / 90.583 | 1007.962 / 1013.327 / 1018.117 | 5.000 / 11.400 / 26.900 |
| `mombasa` | 0.000 / 1.000 / 271.900 | 23.033 / 27.238 / 31.404 | 61.833 / 78.708 / 94.875 | 1007.350 / 1013.062 / 1020.575 | 7.300 / 17.900 / 32.400 |
| `nairobi` | 0.000 / 0.300 / 42.100 | 15.450 / 19.775 / 23.958 | 34.917 / 70.083 / 93.667 | 1010.200 / 1015.758 / 1022.554 | 4.800 / 14.300 / 26.300 |
| `nakuru` | 0.000 / 0.100 / 73.300 | 16.079 / 19.938 / 24.921 | 26.708 / 65.396 / 93.250 | 1009.954 / 1015.435 / 1020.962 | 3.900 / 10.200 / 20.200 |