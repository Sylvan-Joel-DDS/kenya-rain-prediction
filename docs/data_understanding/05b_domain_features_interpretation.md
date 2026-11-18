# Domain knowledge: feature engineering and interpreting results

Status: draft for review. Everything about *why* a signal should matter is a **hypothesis**, not a fact, and no model results exist yet. Feature names are the ones in `src/kenya_rain/features/build.py`. Every feature on a row uses information up to the end of that day only, and the target `rain_tomorrow` (next local day's rainfall of at least 1 mm) is built from the next day.

## 1. Hypotheses: from domain knowledge to features

| Signal | Why it should precede rain (hypothesis) | Feature name in the repo | Expected link to `rain_tomorrow` | How notebook 03 will test it |
|---|---|---|---|---|
| Rain in recent days | Rainy weather tends to come in spells, so recent rain may make rain tomorrow more likely | `precip_lag_1` (yesterday), `rainy_today`, `rain_days_3d`, `rain_days_7d` | Positive | The `rain_tomorrow` row in the correlation heatmap ("Feature correlation (incl. target)") |
| Moist air | Cloud and rain need moist air, and several humid days in a row may mean a wet air mass | `humidity_mean`, `humidity_mean_roll3`, `humidity_mean_roll7` | Positive | Same heatmap row |
| Cloud cover | Thick cloud is part of how rain forms, so a cloudy day may come before a rainy one | `cloud_mean` | Positive | Same heatmap row |
| Falling pressure | A fall in pressure often goes with unsettled weather moving in | `pressure_change_24h` (today's mean pressure minus yesterday's) | Negative (a fall is a negative number) | Same heatmap row |
| Temperature | Rainy periods tend to be cloudier and cooler, so a cooling trend or a lower daily maximum may come before rain. This is a weak hypothesis and may differ by city | `temp_mean`, `temp_max`, `temp_mean_change_1d`, `temp_mean_roll3`, `temp_mean_roll7` | Unclear, probably weak | Same heatmap row |
| Wind | A change in wind may mark a weather system, or a lake or sea breeze, moving in. This is a weak hypothesis | `wind_mean`, `wind_max` | Unclear, probably weak | Same heatmap row |
| Time of year | Kenya has two rainy seasons: the long rains (March to May) and the short rains (October to December). The month is encoded as a circle so December sits next to January | `month_sin`, `month_cos` | Seasonal pattern | Heatmap, with a caution: a straight-line correlation can miss a pattern with two peaks a year, so also read the monthly rainfall plot in notebook 02 |
| Place | The five cities have different climates, so the same weather may mean different things in each | `city` (added to the model as a category) | Differs by city | The threshold table in notebook 03 (share of rainy days per city at 0.5, 1 and 5 mm) |

**Applies to every row:** the leakage check in notebook 03 changes all data after a cut-off date and checks that the features before it do not move. It prints `No future leakage: True` when the features are safe.

**Reading the heatmap:** a clear positive or negative value in the `rain_tomorrow` row supports a hypothesis. A value near zero does not prove a feature is useless, because the models can use patterns that a straight-line correlation misses. A correlation is not a cause. The stronger test comes later, from the feature importance in notebook 05.

## 2. Interpreting results in plain words

**Why accuracy misleads.** Accuracy is the share of days the model gets right. If one outcome is much more common, a lazy guess scores high. In our quality output, the share of days with at least 1 mm of rain is 30.2% in Nairobi and 31.7% in Nakuru (NOTES table, quality check). Predicting "dry" every day would be right on about 70% of Nairobi days and would never catch a single rainy day. In Kisumu, 68.4% of days are rainy, so predicting "rain" every day would be right about 68% of the time. Overall, `kenya-rain build` printed a rain rate of 0.470, so the target is not mostly dry across all five cities. In some of them it is. Accuracy therefore tells us little, and the project reports the measures below.

**PR-AUC.** Two questions matter for a rain alert. When the model says "rain", how often is it right (precision)? Of the days that really were rainy, how many did it catch (recall)? Moving the cut-off changes both, and the PR curve shows that trade-off. PR-AUC is the area under that curve: 1 is perfect, and a model with no skill scores about the share of rainy days. We pick the best model on 2023 with PR-AUC.

**Brier score.** For each day, take the predicted probability, subtract what happened (1 for rain, 0 for dry), square the gap, and average over all days. 0 is perfect and lower is better. Saying "50%" every day scores 0.25. A Brier score only means something compared with the baselines, especially the monthly average (climatology).

**Calibration.** If the model says 70%, it should rain on about 7 of every 10 such days. The project sorts the predictions into 10 groups and compares the average predicted probability in each group with how often it really rained (`calibration_table` in `src/kenya_rain/evaluation/calibration.py`). Points on the diagonal of the calibration plot in notebook 06 mean the probabilities are trustworthy. Points above it mean rain happens more often than the model says, and points below it mean the model is over-confident.

**How we will decide.** A model counts as better only if its PR-AUC is higher and its Brier score is lower than "tomorrow = today" and the monthly average on the 2024-2025 test years, and we also look city by city and season by season. No results exist yet, so this file claims none.

## 3. Caveats per city

| City | ERA5 cell centre | Setting (`configs/cities.yaml`) | Caveat |
|---|---|---|---|
| Nairobi | (-1.25, 36.75) | Central highlands; two rainy seasons | The cell covers a regional area, not the city point |
| Eldoret | (0.5, 35.25) | Western highlands; wetter, with rain in most months | Same |
| Kisumu | (0.0, 34.75) | Lake Victoria basin; strong lake influence on rainfall | The centre is near the lake shore, so the cell probably mixes land and lake water (to be confirmed on a map) |
| Mombasa | (-4.0, 39.5) | Indian Ocean coast; humid, with a coastal rain pattern | The centre is about 19 km inland, so it may describe the coast only partly |
| Nakuru | (-0.25, 36.0) | Rift Valley floor; drier and more variable | The cell covers a regional area, not the city point |

**Grid cell versus city.** ERA5 has a 0.25 degree grid (about 25-30 km), so every result describes a regional cell, not the city point.

**Reanalysis versus stations.** ERA5 blends observations with a weather model. No rain-gauge or station data was compared, and reanalysis tends to produce light rain too often. In the quality NOTES table, Nairobi has rain of at least 0.1 mm on 64.1% of days but at least 1 mm on only 30.2%.

## 4. Which cities and seasons may be hardest (hypotheses)

Share of days (%) with at least 1 mm of rain, per city and season, 2016-2025 (output of `season_check.py`; the 7 buffer days are left out). Seasons follow `src/kenya_rain/seasons.py`: long rains = March to May, short rains = October to December, dry = all other months.

| city | dry | long rains | short rains |
|---|---|---|---|
| eldoret | 60.5 | 56.0 | 41.7 |
| kisumu | 58.8 | 80.1 | 75.5 |
| mombasa | 38.9 | 63.5 | 58.8 |
| nairobi | 17.6 | 51.0 | 34.6 |
| nakuru | 28.7 | 35.0 | 34.3 |

These are hypotheses to test in notebook 06, which breaks results down by city and season.

- **Kisumu.** Rain is common in every season group (80.1% of days in the long rains, 75.5% in the short rains and 58.8% in the dry months), so weather signals may separate rainy from dry days less clearly. The lake and land mix in its cell may also add local rain that a regional cell does not capture.
- **Mombasa.** The inland cell may describe the coastal rain pattern only partly, so predictions may be less reliable there.
- **Nakuru.** The share of rainy days barely changes between season groups (long rains 35.0%, short rains 34.3%, dry 28.7%), so the monthly average says little and the model must rely on day-to-day signals. Rainy days are also fewer, so PR-AUC should be compared with Nakuru's own baseline, not with other cities.
- **The "dry" months.** In Nairobi they have rain on only 17.6% of days, so any rainy day is a surprise and recall may suffer. In Eldoret the "dry" months are rainier (60.5% of days) than both the long rains (56.0%) and the short rains (41.7%), and in Kisumu 58.8% of "dry"-month days are rainy. "Dry" here only means "outside March to May and October to December", so the season breakdown will treat those cities differently from Nairobi.