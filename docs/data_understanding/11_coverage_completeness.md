# 11. Data Coverage and Feature Completeness

## 9.1 Data Suitability: Coverage

### City & Date Coverage
All five target cities (**Eldoret**, **Kisumu**, **Mombasa**, **Nairobi**, and **Nakuru**) share identical daily coverage from **2015-12-25** through **2025-12-31**:

| City | First Day | Last Day | Days Present | Days Expected | Missing Days | Hours Below 24 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Eldoret | 2015-12-25 | 2025-12-31 | 3,660 | 3,660 | 0 | 0 |
| Kisumu | 2015-12-25 | 2025-12-31 | 3,660 | 3,660 | 0 | 0 |
| Mombasa | 2015-12-25 | 2025-12-31 | 3,660 | 3,660 | 0 | 0 |
| Nairobi | 2015-12-25 | 2025-12-31 | 3,660 | 3,660 | 0 | 0 |
| Nakuru | 2015-12-25 | 2025-12-31 | 3,660 | 3,660 | 0 | 0 |

### Rows per Year
* **2015 (`7` rows per city):** Represents the **7-day buffer** (`2015-12-25` to `2015-12-31`) prior to 2016 used to support lagged features—not a missing-data gap.
* **Leap years (`2016`, `2020`, `2024`):** `366` rows per city.
* **Standard years (`2017`, `2018`, `2019`, `2021`, `2022`, `2023`, `2025`):** `365` rows per city.

### Rainy Days by Season and City
Across the seasonal table (`1,813` dry days, `920` long rains days, and `919` short rains days per city), rainy day counts vary notably by city and season:

| City | Dry (`rainy_days`) | Long Rains (`rainy_days`) | Short Rains (`rainy_days`) |
| :--- | :---: | :---: | :---: |
| Eldoret | 1,101 | 515 | 380 |
| Kisumu | 1,068 | 738 | 692 |
| Mombasa | 704 | 586 | 540 |
| Nairobi | 320 | 469 | 317 |
| Nakuru | 520 | 322 | 316 |

* **Sparse / drier event cells:** **Nairobi** and **Nakuru** record the fewest rainy days overall, particularly in **short rains** (`317` in Nairobi; `316` in Nakuru) and the **dry** season (`320` in Nairobi).

## 9.2 Feature Completeness and Potential Gaps

### Missing Values & Feature Build Row Reduction
* **Missingness:** `0.00%` (`0.000`) missing values across all daily variables and all five cities.
* **Rows removed:** Each city drops from **3,660** daily rows to **3,652** modelling rows (**8 rows removed per city**): **7 buffer days** for initial lag features plus **1 final day** (`2025-12-31`) with no next-day target.
* **Constant features:** None (`[]`) across the feature set.

### Zero-Rain Days per City
* **Eldoret:** `0.239` (`23.9%`)
* **Kisumu:** `0.134` (`13.4%`)
* **Mombasa:** `0.171` (`17.1%`)
* **Nairobi:** `0.359` (`35.9%`)
* **Nakuru:** `0.464` (`46.4%`)

### Summary
The dataset covers five Kenyan cities across a full ten-year window (2016–2025, plus a seven-day late-December 2015 buffer) and all seasons with zero calendar gaps, zero short days, and zero missing values. After feature construction, each city retains 3,652 modelling rows (removing 7 lag-buffer days and the final day without a next-day target) and no constant features. However, drier city-season combinations—such as Nairobi and Nakuru during short rains and dry periods—have fewer rainy events, and because the data comes from gridded daily reanalyses rather than local rain gauges, fine-scale or sub-daily rainfall peaks are not directly observed.

### Potential Gaps
* **Not measured at all:** Variables and drivers outside our measured set—such as wind direction, upper-air moisture/humidity profiles, sea-surface temperatures (SST), and large-scale climate modes/cycles—are not directly captured.
* **Measured but too coarse:** Spatial resolution (~25–30 km grid cells) and daily aggregation smooth out localized microclimates and sub-daily/afternoon convective peaks.
* **Measured elsewhere:** Ground-based rain-gauge station observations (e.g., local meteorological stations) are external to this dataset and can differ from gridded estimates.