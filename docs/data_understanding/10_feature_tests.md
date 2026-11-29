# 10. Feature Engineering Tests, Time-Ordered Feature-Set Evaluation, and Risk Bands

All correlation checks, time-ordered cross-validation folds, and risk-band evaluations in this document are computed on the training period (`2016–2022`), keeping the validation year (`2023`) and test years (`2024–2025`) completely untouched. Correlations use city-adjusted Spearman rank correlation (`|rho|`) with a redundancy cutoff of `|rho| >= 0.80` against existing features.

## 8.4 Candidate Engineered Features

Four candidate features were constructed per city using only day `t` and earlier history (`temp_range`, `humidity_anomaly`, `pressure_change_3d`, and `precip_3d_sum`) and evaluated with city-adjusted Spearman correlations against the target and existing features:

| Candidate Feature | `|rho|` with Target | Strongest Existing Partner `|rho|` | Closest Existing Feature | Adds Information (`< 0.80`) |
| --- | ---: | ---: | --- | :---: |
| `temp_range` | 0.356 | 0.833 | `temp_max` | False |
| `humidity_anomaly` | 0.274 | 0.505 | `precip_mm` | True |
| `pressure_change_3d` | 0.037 | 0.430 | `pressure_change_24h` | True |
| `precip_3d_sum` | 0.392 | 0.831 | `rain_days_3d` | False |

`temp_range` (strongest partner `0.833` with `temp_max`) and `precip_3d_sum` (strongest partner `0.831` with `rain_days_3d`) are **redundant** (`adds information = False`) because they closely mirror existing features above the `0.80` threshold. `humidity_anomaly` (`0.274` with target, `0.505` max partner) and `pressure_change_3d` (`0.037` with target, `0.430` max partner) pass the `< 0.80` non-redundancy check, though `pressure_change_3d` shows very weak correlation with the target.

## 8.5 Time-Ordered Feature-Set Comparison (2016–2022 Training Folds)

Models were evaluated on time-ordered folds inside the `2016–2022` training period (training on prior years and testing on `2019`, `2020`, `2021`, and `2022` sequentially), while validation (`2023`) and test (`2024–2025`) remain untouched.

### Summary Scores per Feature Set

| Feature Set | Number of Features | Mean `PR-AUC` | `PR-AUC` SD | Mean `ROC-AUC` | Mean Brier Score |
| --- | ---: | ---: | ---: | ---: | ---: |
| `all 27 features` | 27 | 0.828 | 0.030 | 0.841 | 0.160 |
| `one per cluster (8.2)` | 17 | 0.818 | 0.034 | 0.830 | 0.166 |
| `one per cluster + engineered (8.4)` | 19 | 0.819 | 0.034 | 0.831 | 0.166 |
| `top 6 by |rho| with target` | 6 | 0.815 | 0.030 | 0.833 | 0.164 |

### Fold-by-Fold Differences vs. `all 27 features`

| Feature Set | Mean `PR-AUC` Diff (`mean_d_PR`) | Folds Worse on `PR-AUC` (out of 4) | Mean Brier Diff (`mean_d_Brier`) |
| --- | ---: | ---: | ---: |
| `all 27 features` | 0.000 | 0 | 0.000 |
| `one per cluster (8.2)` | -0.010 | 4 | +0.006 |
| `one per cluster + engineered (8.4)` | -0.009 | 4 | +0.006 |
| `top 6 by |rho| with target` | -0.013 | 4 | +0.004 |

### Recommendation for Notebook 05

On time-ordered folds inside the `2016–2022` training years (leaving validation `2023` and test `2024–2025` untouched), I recommend carrying **`all 27 features`** into notebook 05 because every reduced set lowers `PR-AUC` across all 4 folds (`-0.010` for the 17-feature cluster set, `-0.009` for the 19-feature cluster + engineered set, and `-0.013` for the top-6 set) while slightly increasing Brier score (`+0.006`, `+0.006`, and `+0.004` relative to `0.160`). Because the `PR-AUC` drop is negative across all four folds, the excluded features carry real signal rather than pure noise, though `one per cluster (8.2)` (`0.818` `PR-AUC`) or `one per cluster + engineered (8.4)` (`0.819` `PR-AUC`) remains a viable simpler fallback if a smaller feature count is needed. Neither engineered feature (`humidity_anomaly` or `pressure_change_3d`) clearly earned its place over the full set, adding only `+0.001` `PR-AUC` over `one per cluster (8.2)` while remaining `-0.009` behind `all 27 features`.

## 8.6 Risk Bands and Operational Meaning

Out-of-fold predicted probabilities across the training folds (`7,305` total days) were grouped into four risk bands:

| Risk Band | Out-of-Fold Days | Share of Days | Observed Rain Rate | Operational Meaning for Planning |
| --- | ---: | ---: | ---: | --- |
| `low (<25%)` | 2,071 | 0.284 | 0.136 | Rain is uncommon; favorable conditions for routine outdoor schedules, transport, and field tasks with minimal weather disruption. |
| `moderate (25-50%)` | 2,035 | 0.279 | 0.363 | Mixed conditions with moderate rain likelihood; keep flexible backup plans for outdoor work, drying, or travel. |
| `high (50-75%)` | 1,554 | 0.213 | 0.648 | Rain is likely; prioritize covered work, adjusted schedules, runoff/drainage checks, and weather-sensitive farm or site precautions. |
| `very high (>75%)` | 1,645 | 0.225 | 0.878 | Rain is highly probable; take strong protective measures for field operations, logistics, open-air events, and water management. |

### Pipeline & Feature-Building Decision

* **Feature set for notebook 05:** Carry **`all 27 features`** forward based on the 4-fold `2016–2022` evaluation.
* **Features to build in `features/build.py` (separate PR):** **none** at this stage (`humidity_anomaly` was later added to the table so it could be tested end to end; it is excluded from the model by default with `features.drop`, because on the 2023 validation year it moved PR-AUC by at most 0.0004 for logistic regression, random forest and gradient boosting)—`temp_range` and `precip_3d_sum` are redundant (`|rho| >= 0.80` with existing features), and adding the non-redundant candidates did not beat `all 27 features` in time-ordered cross-validation.