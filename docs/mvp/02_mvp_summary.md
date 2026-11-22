# MVP summary and decision (Nairobi)

*One page: what the MVP found, and what the team does next. Numbers are copied from notebooks 03 and 04, run on the author's machine.*

## What the MVP was
The proposal's MVP: collect hourly data for Nairobi, aggregate to days and build lag features, train a logistic regression, and compare it with the majority-class ("always dry") and persistence ("tomorrow = today") baselines. A monthly-climatology baseline was added.

- **Target:** `rain_tomorrow` = next local day's rainfall of at least 1 mm. Features use information up to today only.
- **Split (time-ordered, never shuffled):** train 2016-2022, validation 2023, test 2024-2025. The decision threshold is chosen on the validation year only.
- **Data:** Open-Meteo ERA5, 50 of 50 files, 439,200 hourly rows, 0 nulls.

## Checks before trusting the scores
| Check | Result |
|---|---|
| Nairobi row counts (notebook 03) | hourly 87,840; daily 3,660; modelling rows 3,652 (the 7 buffer days and the last day have no row), as expected from the date range |
| Target by hand vs `rain_tomorrow` (notebook 03) | 3,652 rows compared, 0 differ |
| Leakage check (notebook 03) | Weather columns after 28 Jan 2017 replaced with 999; features up to that date unchanged. **`No future leakage: True`** |

The scores below are therefore reported as results. The data check is `kenya-rain check data` (all files present, expected row counts, no missing values). A differing data code on one machine (`4e20e3358300`, issue #29) was compared and made no significant difference, so the code is informational and not a gate. Anyone can regenerate the dataset with `kenya-rain data` (see `docs/data_access.md`).

## Results (Nairobi, notebook 04)
Test years 2024-2025 (730 days), threshold chosen on 2023:

| Model | PR-AUC | ROC-AUC | Brier (lower is better) | F1 | Precision | Recall |
|---|---|---|---|---|---|---|
| Always dry | 0.338 | 0.500 | 0.338 | 0.000 | 0.000 | 0.000 |
| Persistence | 0.531 | 0.728 | 0.244 | 0.640 | 0.640 | 0.640 |
| Climatology (monthly) | 0.557 | 0.674 | 0.197 | 0.527 | 0.621 | 0.457 |
| **Logistic regression** (C = 1.0, threshold 0.58) | **0.770** | **0.844** | **0.154** | **0.685** | **0.712** | **0.660** |

Validation year 2023, for comparison: logistic regression PR-AUC 0.749, ROC-AUC 0.863, Brier 0.133, F1 0.706.

## Does logistic regression beat persistence and climatology?
**Yes, on the test years, on every metric in the table.**

| On the test years | vs persistence | vs climatology |
|---|---|---|
| PR-AUC | +0.239 | +0.213 |
| ROC-AUC | +0.116 | +0.170 |
| Brier (lower is better) | -0.090 | -0.043 |
| F1 | +0.045 | +0.158 |

The gap is smallest on F1 against persistence (+0.045): persistence is a hard baseline for the yes/no call, and the model's larger gains are in the ranking and probability scores (PR-AUC, Brier).

## Decision
**Proceed to the stretch steps:** run `kenya-rain train` for all five cities, then notebook 05 (model tuning) and notebook 06 (evaluation, calibration, per-city and per-season results). The simple model clearly beats both baselines, so there is no sign that leakage, the threshold or a weak signal needs investigating first.

What we will watch as we proceed:
- Eldoret and Kisumu rain on most days (55% and 68% of days) and Eldoret's season does not follow the shared season labels (notebook 02), so they may score differently from Nairobi.
- Calibration has not been checked yet; it is part of notebook 06.

## Limits
- **One city.** Only Nairobi; nothing here says the result holds for the other four cities.
- **Reanalysis grid cell.** ERA5 on a 0.25 degree grid (about 25-30 km); values describe the cell around Nairobi, not a station.
- **No tuning.** Logistic regression with the default `C = 1.0`; the other models and settings are not tried yet.
- **10 years instead of 5.** The proposal assumed 5 years of Nairobi data; the data was already collected, so the full 2016-2025 is used.
- **One test period.** 730 days, with a different rain rate from the validation year (always-dry Brier 0.338 on test vs 0.268 on validation), so the gaps are indicative, not a guarantee.
- **Persistence comparison.** Persistence gives only 0/1 scores, so its PR-AUC and ROC-AUC are not directly comparable with a probability model's; Brier and F1 are the fairer comparison.

*Weather data by Open-Meteo.com (CC BY 4.0), ERA5 reanalysis.*
