# MVP step 1: tables built and Nairobi counts confirmed

Source: `kenya-rain build` and the Nairobi counts script (`nairobi_counts.py`), run on the host machine
(Sylvan-Joel-DDS). Any machine where `kenya-rain check data` passes should reproduce the counts below.

## 1. Result

The host machine matches every expected figure (hourly 87,840; daily 3,660; modelling 3,652) and
`kenya-rain check data` passes (50 of 50 files, no missing values). The data fingerprint is no longer a team
gate: a differing code on one machine was compared (issue #29) and made no significant difference, so the
pass/fail check decides. Anyone can regenerate the same dataset with `kenya-rain data`
(`docs/data_access.md`).

## 2. Expected counts (computed from the date range) and the host machine

| Measure | Expected Nairobi | Host machine | Why |
|---|---|---|---|
| Raw files | 10 | 10 | one per year, 2016-2025 |
| Hourly rows | 87,840 | 87,840 | 3,660 days x 24 hours (3,653 days plus 7 buffer days from 25 Dec 2015) |
| Daily rows | 3,660 | 3,660 | one per local day, buffer days included |
| Modelling rows | 3,652 | 3,652 | the 7 buffer days and the last day (no "tomorrow") have no row |
| Modelling first / last date | 2016-01-01 / 2025-12-30 | 2016-01-01 / 2025-12-30 | |
| `rain_tomorrow` rate | not predictable from the calendar | 0.3028 | |
| Rainy days (target = 1) | | 1,106 | |
| Daily rain total (mm) | | 6,247.1 | |
| Raw bytes (Nairobi) | | 4,613,728 | differs slightly between downloads (metadata such as `generationtime_ms`) |

## 3. Per-city raw files (host machine)

| City | Files | Bytes |
|---|---|---|
| Eldoret | 10 | 4,586,533 |
| Kisumu | 10 | 4,584,318 |
| Mombasa | 10 | 4,631,934 |
| Nairobi | 10 | 4,613,728 |
| Nakuru | 10 | 4,585,173 |

## 4. How another machine verifies

```bash
kenya-rain data --build       # get the data if needed, check it, build the tables
python nairobi_counts.py      # prints the Nairobi counts in section 2
```
Pass means `RESULT: all checks passed` and the counts in section 2. Byte counts and the informational data code may
differ between machines and downloads; that is not a problem.
