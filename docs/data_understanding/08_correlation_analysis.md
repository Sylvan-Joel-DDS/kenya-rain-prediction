# 08. Correlation analysis

**Question.** How do the 27 numeric model inputs relate to each other and to tomorrow's rain (`rain_tomorrow`: the next local day has at least 1 mm), and what does that mean for the feature list, the risk factors, new features and the model?

**Scope and rules.** Training years 2016-2022 only (12,785 city-days, five cities). Validation (2023) and test (2024-2025) were not used for any choice here. Spearman (rank) correlation is the main measure, with Pearson as a check, because rainfall and several features are skewed. All pooled numbers are **city-adjusted**: each feature has its own city's mean subtracted first. Without that step the numbers mostly measure *which city a row is from*: Nairobi is cooler and has lower pressure than Mombasa, so pooled `temp_mean` against tomorrow's rain is 0.000, yet inside the cities it averages -0.23. Notebook 03 already shows a Nairobi-only heatmap; this document covers all five cities.

## 7.1 Relationship of each feature with tomorrow's rain

Strongest city-adjusted Spearman correlations with `rain_tomorrow` (range across the five cities in the last two columns, in absolute value):

| Feature | All cities | Weakest city | Strongest city |
|---|---|---|---|
| `humidity_mean` | +0.458 | 0.405 | 0.598 |
| `rain_days_3d` | +0.438 | 0.369 | 0.565 |
| `rain_days_7d` | +0.421 | 0.330 | 0.539 |
| `humidity_mean_roll3` | +0.399 | 0.367 | 0.550 |
| `precip_mm` | +0.391 | 0.408 | 0.604 |
| `rainy_today` | +0.378 | 0.360 | 0.565 |
| `humidity_mean_roll7` | +0.350 | 0.297 | 0.507 |
| `cloud_mean` | +0.297 | 0.195 | 0.390 |
| `temp_max` | -0.282 | 0.120 | 0.508 |
| `precip_lag_1` | +0.282 | 0.308 | 0.485 |

What this says:

- **Moisture and recent rain lead.** Humidity today, the number of rainy days in the last 3 and 7, and rain today are all around 0.4. Each of them is related to rain tomorrow in every city (weakest city still above 0.3).
- **Hot days are drier.** `temp_max` is -0.28 overall: a hotter day is followed by less rain (a likely reason is that hot days are clearer, which this analysis does not test).
- **Eldoret is the most predictable by these features** (0.5 to 0.6), **Kisumu the least** (0.33 to 0.41). The model should not be expected to do equally well everywhere.
- **Pearson and Spearman agree** to within about 0.05 for these features, so the links are not driven by a few extreme days. `precip_mm` is the exception (Pearson 0.335, Spearman 0.391): large rainfall totals are a poor guide, while "did it rain" is a good one.
- **Weak features:** `pressure_change_24h` (0.042), `month_sin` (0.047), `pressure_mean` (0.106) and `temp_min` (0.126) have little straight-line relation with tomorrow's rain.
- **Signs mostly agree across cities.** A few features change sign in one city, but nearly all of those are near zero where they flip (`temp_mean` +0.013 in Nairobi, `wind_mean` +0.014 in Mombasa). The genuine mild exception is `pressure_mean`: positive in four cities, -0.122 in Nairobi. Wind has a strong effect in Eldoret and Nakuru (-0.50 and -0.46) and almost none in Mombasa, so one wind coefficient for all cities is a simplification.

**Why the adjustment matters.** The raw pooled numbers over-state rain history and hide temperature: `precip_mm` was 0.569 raw against 0.391 adjusted, and `temp_max` was -0.144 raw against -0.282 adjusted. The raw figures were partly describing wet cities versus dry cities.

## 7.2 Relationships between the features

Ten feature pairs have |rho| of 0.80 or more (city-adjusted):

| Pair | rho |
|---|---|
| `temp_mean_roll3` and `temp_mean_roll7` | 0.955 |
| `temp_mean_roll3` and `temp_mean` | 0.947 |
| `temp_mean` and `temp_max` | 0.923 |
| `humidity_mean_roll3` and `humidity_mean_roll7` | 0.917 |
| `humidity_mean_roll3` and `humidity_mean` | 0.916 |
| `temp_mean_roll7` and `temp_mean` | 0.891 |
| `temp_mean_roll3` and `temp_max` | 0.857 |
| `wind_mean` and `wind_max` | 0.854 |
| `rain_days_3d` and `rain_days_7d` | 0.825 |
| `humidity_mean_roll7` and `humidity_mean` | 0.818 |

Reading the heatmap in blocks: temperature features form one tight block (a rolling mean is built from the very column it sits next to), humidity and its rolling means form a second, wind a third, and rain history a fourth. Season (`month_sin`, `month_cos`) and the pressure features are close to independent of the rest, so they carry information nobody else carries.

## 7.3 Redundancy (variance inflation)

| Feature | VIF |
|---|---|
| `temp_mean_roll3` | 106 |
| `temp_mean` | 88 |
| `humidity_mean_roll3` | 40 |
| `temp_mean_roll7` | 28 |
| `humidity_mean_roll7` | 21 |
| `humidity_mean` | 20 |
| `temp_max` | 16 |
| `rain_days_3d` | 8 |

Values above 10 mean a feature is mostly explained by the others. The temperature block is the clearest case (three of its five features are above 25), then the humidity block. Rain history is far less redundant.

## 7.4 Feature selection: a shortlist to test

Rule: go through features from the strongest to the weakest relation with the target, and keep one unless it has |rho| of 0.80 or more with a feature already kept.

- **Keep (21):** `humidity_mean`, `rain_days_3d`, `precip_mm`, `rainy_today`, `cloud_mean`, `temp_max`, `precip_lag_1` to `precip_lag_7`, `wind_mean`, `temp_mean_roll7`, `month_cos`, `month_sin`, `temp_min`, `temp_mean_change_1d`, `pressure_mean`, `pressure_change_24h`.
- **Drop as redundant (6):**

| Dropped | Redundant with | Its |rho| with target |
|---|---|---|
| `rain_days_7d` | `rain_days_3d` | 0.421 |
| `humidity_mean_roll3` | `humidity_mean` | 0.399 |
| `humidity_mean_roll7` | `humidity_mean` | 0.350 |
| `wind_max` | `wind_mean` | 0.236 |
| `temp_mean` | `temp_max` | 0.216 |
| `temp_mean_roll3` | `temp_max` | 0.182 |

**This is a candidate for the notebook 05 comparison, not a final cut.** A redundant feature can still help a tree model, and the shortlist loses some of the strongest signals (`rain_days_7d` and `humidity_mean_roll3` each relate to the target at about 0.40). The time-ordered test in the part 3 draft (section 8.5, folds inside 2016-2022) found that every reduced set scored slightly lower than all 27 features in all four folds (about 0.01 in PR-AUC), so keeping all 27 is defensible and a reduction should be justified by simplicity, not by "no loss".

## 7.5 Risk factors

How much more likely is rain tomorrow when a feature is in its **top quartile for its own city**? Lift 1.0 means no change; 1.85 means the chance is 85% higher than the city's average.

| Feature | Average lift | Highest city | Lowest city |
|---|---|---|---|
| `precip_mm` | 1.85 | 2.37 (Nairobi) | 1.30 (Kisumu) |
| `humidity_mean` | 1.76 | 2.14 (Nairobi) | 1.31 (Kisumu) |
| `rainy_today` | 1.69 | 2.23 (Nairobi) | 1.17 (Kisumu) |
| `humidity_mean_roll3` | 1.65 | 1.97 (Nairobi) | 1.30 (Kisumu) |
| `rain_days_3d` | 1.65 | 2.08 (Nairobi) | 1.23 (Kisumu) |
| `precip_lag_1` | 1.63 | 2.04 (Nairobi) | 1.26 (Kisumu) |

The main risk factors are **wet ground and wet air**: a heavy rain day, high humidity, or several rainy days in a row. The effect is largest in Nairobi (about double) and smallest in Kisumu, where it already rains on two days in three, so there is less room for a signal to raise the chance.

## 7.6 Feature engineering

Mutual information catches curves and thresholds that a straight-line correlation misses. Its ranking is similar to the correlation ranking, with two differences:

- `precip_mm` and `rainy_today` rank higher by mutual information than by correlation (0.19 and 0.16). Whether it rained, and how heavily, matters in a non-straight-line way.
- `temp_max` (0.113) and `wind_max` (0.088) rank higher by mutual information than their correlations suggest, so they may contain threshold effects that a linear model underuses.

Ideas to test (separate PR if one helps):

1. **Humidity anomaly** (`humidity_mean` minus `humidity_mean_roll7`): today's moisture against the last week. Not strongly tied to any existing feature in the draft test.
2. **3-day pressure change**: the 24-hour change is weak (0.042), but a falling trend over several days may carry more. Early test: its own correlation is only 0.037, so it is a low priority.
3. **Daily temperature range** (`temp_max` minus `temp_min`): looked useful (0.36) but is 0.83 correlated with `temp_max` after city adjustment, so it adds little.
4. **A threshold on `temp_max`** or interactions for tree models (hot and humid): to check in notebook 05.

## 7.7 Findings

1. Moisture and recent rain are the strongest signals: `humidity_mean` (+0.458), `rain_days_3d` (+0.438) and `precip_mm` (+0.391), each positive in all five cities.
2. Hot days are followed by less rain (`temp_max` -0.282), a link that pooled correlation hid because cities differ in temperature.
3. Ten feature pairs are correlated at 0.80 or more, in four clusters: temperature, humidity, wind and rain-day counts. `temp_mean_roll3` has a variance inflation of 106.
4. The same feature is not equally useful everywhere: Eldoret is about 0.5 to 0.6, Kisumu 0.3 to 0.4, and wind matters in Eldoret and Nakuru but hardly in Mombasa.
5. Season (`month_sin/cos`) and pressure features are nearly independent of the rest and individually weak, but they are the only carriers of that information.

## 7.8 Decisions this supports

| Decision | Evidence | Where it goes next |
|---|---|---|
| Core features to keep | Humidity, rain-day counts, rain today, cloud, `temp_max`, `precip_lag_1` to `_3` (7.1, 7.4) | Notebook 05 |
| Features to test for removal | `rain_days_7d`, `humidity_mean_roll3/7`, `wind_max`, `temp_mean`, `temp_mean_roll3` (7.3, 7.4) | Notebook 05 comparison on the 2023 validation year |
| One model for all cities, or one per city | Signs agree for the main features, but strength differs by city (7.1) | Start with one model plus city; check per-city scores |
| New features to build | Humidity anomaly first (7.6) | Separate PR in `features/build.py`, with a leakage test |
| Cautions for the model card | See the limits below | Model card |

## Limits

- Correlation is not cause: humid air does not "cause" rain tomorrow, it is part of the same weather.
- The target is 0/1, so Pearson here is the point-biserial correlation; Spearman is the safer summary.
- Consecutive days are not independent (a wet spell is one long event), so the effective number of observations is smaller than 12,785 and small differences between features should not be over-read.
- The values are ERA5 model estimates on a grid, not gauge readings.
- Choices were made on 2016-2022 only; they may not hold in 2023-2025, and notebook 05 tests them there.
