# Predicting Next-Day Rainfall Amount (`target_mm`)

**Author:** githatunelius  
**Notebook:** `notebooks/stretch/githatunelius/09_rainfall_amount.ipynb`  
**Branch:** `stretch-amount`

---

## 1. What I Did

The main project only predicts whether it will rain tomorrow (1.0 mm or more). For this stretch task, I tried to predict **how much rain falls tomorrow, in millimeters (`target_mm`)**. I used five Kenyan towns: Eldoret, Kisumu, Mombasa, Nairobi and Nakuru.

**Data split (in time order):**

* **Train:** 2016–2022
* **Validation:** 2023, used to pick and tune models
* **Test:** 2024–2025, untouched until the final check

**Avoiding data leakage:**

* The features come only from today's weather and past days (rolling and lagged values). I dropped `humidity_anomaly`, as set in `configs/data.yaml`.
* I shifted the target back by one day within each city, so no future data gets into the features.
* I set any negative prediction to 0 mm, since rain can't be negative.

---

## 2. Baselines and Models

**Baselines (simple guesses to beat):**

1. **Monthly average:** predicts the town's average daily rainfall for tomorrow's month, calculated from training data only.
2. **Tomorrow = today:** predicts that tomorrow's rain equals today's rain (`precip_mm`).

**Models:**

* **Model A (direct):** `HistGradientBoostingRegressor` and `RandomForestRegressor` predict `target_mm` straight from the weather features.
* **Model B (log):** trains on log(1 + rainfall) so a few very heavy rain days don't dominate, then converts predictions back.
* **Model C (two-step):** multiplies the chance of rain (from a `HistGradientBoostingClassifier`) by the expected amount on rainy days (from a model trained only on days with 1 mm or more).

---

## 3. Validation Results (2023)

Every ML model beat both baselines on overall MAE and RMSE.

| Model | MAE (mm) | RMSE (mm) | Rainy-Day MAE | Rainy-Day RMSE | Heavy Days Caught (>10 mm) | Heavy False Alarm % |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Monthly average | 3.287 | 5.775 | 4.500 | 7.840 | 0.0% | 0.0% |
| Tomorrow = today | 2.989 | 6.481 | 5.486 | 9.190 | 42.9% | 57.1% |
| **A: HistGB direct** | 2.617 | 5.072 | **4.137** | 7.110 | 30.4% | 49.6% |
| **A: RF direct** | 2.581 | **5.072** | 4.149 | **7.094** | **35.9%** | 51.5% |
| **B: HistGB log** | **2.374** | 5.311 | 4.336 | 7.660 | 9.2% | 32.0% |
| **B: RF log** | 2.401 | 5.383 | 4.382 | 7.770 | 4.9% | **30.8%** |
| **C: Two-step** | 2.401 | 5.218 | 4.213 | 7.451 | 15.8% | 39.6% |

---

## 4. Final Test Results (2024–2025)

I retrained on 2016–2023 (train + validation) and tested once on 2024–2025.

| Model | MAE (mm) | RMSE (mm) | Rainy-Day MAE | Rainy-Day RMSE | Heavy Days Caught (>10 mm) | Heavy False Alarm % |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Monthly average | 3.278 | 5.903 | 4.397 | 7.796 | 0.0% | 0.0% |
| Tomorrow = today | 3.056 | 6.296 | 5.003 | 8.416 | 45.0% | 54.7% |
| **A: HistGB direct** | 2.783 | **5.257** | **3.923** | **6.990** | **28.8%** | 44.4% |
| **B: HistGB log** | **2.540** | 5.461 | 4.236 | 7.530 | 10.4% | **30.6%** |
| **C: Two-step** | **2.540** | 5.310 | 4.077 | 7.250 | 14.5% | 39.4% |

### Results by Town (2024–2025)

| Town | Model | MAE (mm) | RMSE (mm) | Rainy-Day MAE | Heavy Days Caught (>10 mm) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Eldoret** | Monthly average | 4.440 | 6.109 | 5.169 | 0.0% |
| | A: direct | 3.647 | **5.354** | **4.559** | **31.5%** |
| | B: log | **3.517** | 5.648 | 5.066 | 9.7% |
| **Kisumu** | Monthly average | 4.704 | 7.039 | 4.750 | 0.0% |
| | A: direct | 3.961 | **6.340** | **4.343** | **33.3%** |
| | B: log | **3.830** | 6.635 | 4.658 | 16.3% |
| **Mombasa** | Monthly average | 2.580 | 6.756 | 3.392 | 0.0% |
| | A: direct | 2.400 | **6.412** | 3.285 | **25.6%** |
| | B: log | **2.037** | 6.443 | **3.226** | 2.6% |
| **Nairobi** | Monthly average | 1.978 | 3.619 | 3.596 | 0.0% |
| | A: direct | 1.634 | **2.892** | **2.890** | **11.1%** |
| | B: log | **1.369** | 3.059 | 3.197 | 5.6% |
| **Nakuru** | Monthly average | 2.686 | 5.349 | 4.700 | 0.0% |
| | A: direct | 2.271 | **4.458** | **3.975** | **22.7%** |
| | B: log | **1.948** | 4.722 | 4.533 | 6.8% |

---

## 5. What I Learned

* **All the models beat the baselines** on overall MAE and RMSE, both across the full test period and in every town.
* **Rainfall is hard to predict.** Most days have no rain, and a few days have very heavy rain. Models B and C get the lowest overall MAE (2.540 mm) because they avoid over-predicting on dry or drizzly days. The downside is that they squash big predictions, so they only catch 10.4%–14.5% of heavy storms (over 10 mm).
* **Model A is better for heavy rain.** It has the lowest RMSE (5.257 mm) and the lowest rainy-day MAE (3.923 mm), and it catches 28.8% of heavy storms.
* **Deployment (CRISP-DM):** If we add rainfall amounts to the app, I would pair the rain/no-rain classifier with **Model A** when users need warning about heavy downpours. I would use **Model C** when smooth, low-error everyday estimates matter more.