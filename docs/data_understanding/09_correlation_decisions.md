# 09. Correlation Heatmap Reading, Redundancy Clusters, and Feature Decisions

All correlations in this document are city-adjusted (subtracting each city's own mean on the 2016–2022 training rows) because pooled cross-city correlations distort physical relationships—for example, pooled `temp_mean` vs. next-day rain is `0.000`, whereas within cities it is `-0.23`.

## 8.1 Correlation Heatmap & Feature-Group Block Summary

| Group | Rainfall | Atmosphere | Temperature | Season |
| :--- | :---: | :---: | :---: | :---: |
| **Rainfall** | 0.47 | 0.32 | 0.23 | 0.11 |
| **Atmosphere** | 0.32 | 0.35 | 0.32 | 0.21 |
| **Temperature** | 0.23 | 0.32 | 0.52 | 0.37 |
| **Season** | 0.11 | 0.21 | 0.37 | 0.00 |

Within individual groups, temperature is the most tightly bound block (mean $|\rho| = 0.52$), largely because rolling averages and summary metrics sit right next to the base temperature series they are built from (for example, `temp_mean_roll3` and `temp_mean_roll7` at $|\rho| = 0.955$, and `temp_mean_roll3` with `temp_mean` at $|\rho| = 0.947$). Across groups, temperature and season show the strongest average connection (mean $|\rho| = 0.37$), reflecting seasonal climate shifts alongside physical links with atmospheric variables such as humidity (`humidity_mean_roll3` and `humidity_mean_roll7` at $|\rho| = 0.917$). Meanwhile, season has weak average links with rainfall ($|\rho| = 0.11$) and atmosphere ($|\rho| = 0.21$), showing those groups carry distinct day-to-day information. Strong pairs tied to rainfall persistence, moisture, and temperature—such as `humidity_mean_roll3` with `humidity_mean` ($|\rho| = 0.916$), `temp_mean` with `temp_max` ($|\rho| = 0.923$), `wind_mean` with `wind_max` ($|\rho| = 0.854$), and `rain_days_3d` with `rain_days_7d` ($|\rho| = 0.825$)—move closely together and should not be double-counted without validation.

## 8.2 Redundancy Clusters (Cut at Distance 0.30)

Cutting the hierarchical clustering dendrogram at distance `0.30` (mean intra-cluster $|\rho| \ge 0.70$) groups the 27 input features into **17 clusters**, of which **4 multi-feature clusters** contain more than one feature and 13 remain singletons.

| Cluster | Name | Size | Representative | $|\rho|$ with Target (Rep) | Members |
| :---: | :--- | :---: | :--- | :---: | :--- |
| **4** | Temperature level (with mean pressure) | 5 | `temp_max` | 0.282 | `pressure_mean`, `temp_mean_roll3`, `temp_mean_roll7`, `temp_mean`, `temp_max` |
| **14** | Humidity and multi-day rain history | 5 | `humidity_mean` | 0.458 | `humidity_mean`, `humidity_mean_roll3`, `humidity_mean_roll7`, `rain_days_3d`, `rain_days_7d` |
| **13** | Same-day rainfall occurrence and amount | 2 | `precip_mm` | 0.391 | `precip_mm`, `rainy_today` |
| **3** | Wind speed intensity | 2 | `wind_mean` | 0.243 | `wind_mean`, `wind_max` |
| **17** | Cloud cover | 1 | `cloud_mean` | 0.297 | `cloud_mean` |
| **15** | 1-day lagged precipitation | 1 | `precip_lag_1` | 0.282 | `precip_lag_1` |
| **16** | 2-day lagged precipitation | 1 | `precip_lag_2` | 0.227 | `precip_lag_2` |
| **11** | 3-day lagged precipitation | 1 | `precip_lag_3` | 0.190 | `precip_lag_3` |
| **12** | 4-day lagged precipitation | 1 | `precip_lag_4` | 0.175 | `precip_lag_4` |
| **8** | 5-day lagged precipitation | 1 | `precip_lag_5` | 0.155 | `precip_lag_5` |
| **9** | 6-day lagged precipitation | 1 | `precip_lag_6` | 0.143 | `precip_lag_6` |
| **7** | Cosine seasonal encoding | 1 | `month_cos` | 0.135 | `month_cos` |
| **10** | 7-day lagged precipitation | 1 | `precip_lag_7` | 0.132 | `precip_lag_7` |
| **6** | Minimum temperature | 1 | `temp_min` | 0.126 | `temp_min` |
| **1** | 1-day temperature change | 1 | `temp_mean_change_1d` | 0.110 | `temp_mean_change_1d` |
| **5** | Sine seasonal encoding | 1 | `month_sin` | 0.047 | `month_sin` |
| **2** | 24-hour pressure change | 1 | `pressure_change_24h` | 0.042 | `pressure_change_24h` |

Below the `0.30` cut line, four branches—wind speed, temperature with mean pressure, same-day rain, and humidity with multi-day rain counts—merge early, while multi-day precipitation lags, seasonal encodings, `temp_min`, `cloud_mean`, and `1d`/`24h` change features remain separate above the threshold.

### Semantic Review of Automatic Clusters
* **Cluster 14 (`humidity_mean`, `humidity_mean_roll3`, `humidity_mean_roll7`, `rain_days_3d`, `rain_days_7d`):** The automatic cut merges physically different phenomena—atmospheric moisture (`humidity_*`) and multi-day rainfall persistence (`rain_days_*`). These should be split into **14a: Atmospheric humidity** (`humidity_mean`, `humidity_mean_roll3`, `humidity_mean_roll7`) and **14b: Multi-day rain-day counts** (`rain_days_3d`, `rain_days_7d`).
* **Cluster 4 (`pressure_mean`, `temp_mean_roll3`, `temp_mean_roll7`, `temp_mean`, `temp_max`):** Surface barometric pressure (`pressure_mean`) joins the daytime temperature branch just below `0.30` due to thermal co-variation, even though pressure and temperature measure distinct physical properties. It should be split into **4a: Daytime temperature level** (`temp_max`, `temp_mean`, `temp_mean_roll3`, `temp_mean_roll7`) and **4b: Mean barometric pressure** (`pressure_mean`).

## 8.3 Retain, Combine, and Exclude Decisions

Exclusions listed below are **candidates only** and will not be permanently removed until time-ordered cross-validation in **EDA3 (docs 10)** confirms that dropping them does not reduce predictive performance.

| Cluster | Feature(s) | Decision | Status | Reason |
| :--- | :--- | :--- | :--- | :--- |
| **4: Temperature level (with mean pressure)** | `temp_max` | **Retain** | Final | Strongest target correlation in the temperature cluster ($|\rho| = 0.282$) and captures peak daytime heating. |
| **4: Temperature level (with mean pressure)** | `pressure_mean` | **Retain** | Final (split 4b) | Represents barometric pressure, which is physically distinct from temperature despite merging near `0.30`. |
| **4: Temperature level (with mean pressure)** | `temp_max` & `temp_min` | **Combine** | Candidate (test in docs 10) | Combining daytime high (`temp_max`) and nighttime low (`temp_min`) into diurnal temperature range captures daily thermal swing cleanly. |
| **4: Temperature level (with mean pressure)** | `temp_mean`, `temp_mean_roll3`, `temp_mean_roll7` | **Exclude** | Candidate (test in docs 10) | Highly collinear with `temp_max` ($|\rho| = 0.857$–$0.955$) and adds redundant daytime temperature level information. |
| **14: Humidity and multi-day rain history** | `humidity_mean` | **Retain** | Final (split 14a) | Highest target correlation across all 27 features ($|\rho| = 0.458$) and directly measures same-day atmospheric moisture. |
| **14: Humidity and multi-day rain history** | `rain_days_3d` (or `rain_days_7d`) | **Retain** | Final (split 14b) | Preserves multi-day rainfall persistence signal once split from the humidity sub-cluster. |
| **14: Humidity and multi-day rain history** | `humidity_mean_roll3`, `humidity_mean_roll7`, `rain_days_7d` | **Exclude** | Candidate (test in docs 10) | Rolling humidity windows overlap heavily with `humidity_mean` ($|\rho| = 0.818$–$0.916$), and `rain_days_7d` overlaps strongly with `rain_days_3d` ($|\rho| = 0.825$). |
| **13: Same-day rainfall occurrence and amount** | `precip_mm` | **Retain** | Final | Strongest feature in its cluster ($|\rho| = 0.391$ with target) and preserves continuous rainfall intensity rather than a binary threshold. |
| **13: Same-day rainfall occurrence and amount** | `rainy_today` | **Exclude** | Candidate (test in docs 10) | Binary indicator derived directly from `precip_mm`, making it redundant once continuous precipitation is retained. |
| **3: Wind speed intensity** | `wind_mean` | **Retain** | Final | Stronger target correlation in the wind cluster ($|\rho| = 0.243$) and reflects sustained daily wind flow. |
| **3: Wind speed intensity** | `wind_max` | **Exclude** | Candidate (test in docs 10) | Strongly collinear with `wind_mean` ($|\rho| = 0.854$) and captures the same wind-intensity regime. |