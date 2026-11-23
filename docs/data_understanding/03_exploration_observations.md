# Initial Exploration Observations

## 1. Key Dataset Shapes and Tables
From our initial data load (`hourly`, `daily`, and `features` tables), we observe the following dimensions:
* **Table Shapes (from `hourly.head()` and table load):** 
  * `hourly`: 439,200 rows, 8 columns
  * `daily`: 18,300 rows, 12 columns
  * `features`: 18,260 rows, 33 columns

* **Rainy-Day Share, Daily Rainfall, and Target Rates per City (from `summary` and `rain_tomorrow` tables):**
  * **Eldoret:** 3,660 days, rainy-day share of 54.6%, mean daily rainfall of 5.22 mm, max daily rainfall of 58.1 mm, and a next-day rain rate of 54.6% ($n = 3,652$).
  * **Kisumu:** 3,660 days, rainy-day share of 68.3%, mean daily rainfall of 5.36 mm, max daily rainfall of 75.3 mm, and a next-day rain rate of 68.4% ($n = 3,652$).
  * **Mombasa:** 3,660 days, rainy-day share of 50.0%, mean daily rainfall of 2.43 mm, max daily rainfall of 271.9 mm, and a next-day rain rate of 50.1% ($n = 3,652$).
  * **Nairobi:** 3,660 days, rainy-day share of 30.2%, mean daily rainfall of 1.71 mm, max daily rainfall of 42.1 mm, and a next-day rain rate of 30.3% ($n = 3,652$).
  * **Nakuru:** 3,660 days, rainy-day share of 31.6%, mean daily rainfall of 2.06 mm, max daily rainfall of 73.3 mm, and a next-day rain rate of 31.7% ($n = 3,652$).

---

## 2. Key Findings

1. **City Differences & Rainfall Frequency:** 
   * **Source:** `summary` table and rainy-day frequency charts.
   * **Observation:** Kisumu and Eldoret are the wettest cities, with rain occurring on over 54% to 68% of days. Mombasa has a 50% rainy-day share, while Nairobi and Nakuru are much drier, seeing rain on roughly 30% of days. Interestingly, while Mombasa records fewer total rainy days than Kisumu or Eldoret, it experiences massive extreme downpours, reaching a maximum daily rainfall of 271.9 mm.

2. **Seasonal Patterns & Rainy Seasons:**
   * **Source:** `plots.monthly_rainfall_by_city(daily)` and `plots.rainy_day_frequency_by_season(table)`.
   * **Observation:** The monthly charts clearly show two distinct rainy seasons across the cities corresponding to the long rains (peaking around April–May) and short rains (peaking around November). Seasonal frequency charts confirm that long rains and short rains dominate the share of rainy days compared to dry periods.

3. **Heavy Skewness of Rainfall:**
   * **Source:** Daily rainfall histogram (`daily.loc[daily["precip_mm"] >= thr]`).
   * **Observation:** The histogram on a logarithmic scale proves that rainfall is heavily skewed. The vast majority of rainy days record low precipitation amounts (clustered tightly near the 1 mm threshold), while extreme heavy downpours are rare outliers.

4. **Environmental Variables Variation:**
   * **Source:** Daily boxplots for temperature, humidity, and pressure (`daily.boxplot`).
   * **Observation:** 
     * **Temperature (°C):** Highest median temperatures are found in Mombasa and Kisumu (around 25°C–27°C), while Nairobi and Eldoret are cooler (median temperatures around 17°C–20°C).
     * **Humidity (%):** Nairobi exhibits lower median humidity levels compared to the humid coastal environment of Mombasa and lakeside Kisumu.
     * **Pressure (hPa):** Varies consistently across regions based on altitude, showing steady distributions without extreme outliers.

---

## 3. Implications for Modelling
When predicting whether it will rain tomorrow (`rain_tomorrow`), we must address class imbalance and the 1 mm precipitation threshold (`precip_mm >= thr`). Cities like Nairobi and Nakuru have dry-day classes making up nearly 70% of observations, while Kisumu faces the reverse. Models will need proper handling for this imbalance (such as appropriate evaluation metrics and threshold tuning) to avoid simply guessing the majority class, while taking advantage of local seasonal and environmental patterns.