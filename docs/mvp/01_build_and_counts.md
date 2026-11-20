# MVP step 1: tables built and Nairobi counts confirmed

Source: `kenya-rain build` and the Nairobi counts script, run on each machine, posted as comments on issue #46. Fill every `[ ]` from the real comments; do not estimate.

## 1. Result

Sylvan-Joel-DDS's machine matches every expected figure (hourly 87,840; daily 3,660; modelling 3,652; `check data` passes with fingerprint `58f76b85d0c5`). *[Add one sentence once Clement1-lang's and githatunelius's columns are filled in: identical, or where and why they differ.]*

## 2. Expected counts (computed from the date range)

| Table | Expected Nairobi rows | Why |
|---|---|---|
| Raw files | 10 | one per year, 2016-2025 |
| Hourly | 87,840 | 3,660 days x 24 hours (3,653 days plus 7 buffer days from 25 Dec 2015) |
| Daily | 3,660 | one per local day, buffer days included |
| Modelling | 3,652 | the 7 buffer days and the last day (no "tomorrow") have no row |

## 3. Counts per machine

| Measure | Sylvan-Joel-DDS | Clement1-lang | githatunelius | Match? |
|---|---|---|---|---|
| Raw files (Nairobi) | 10 | [ ] | [ ] | [ ] |
| Raw bytes (Nairobi) | 4,613,728 | [ ] | [ ] | [ ] |
| Hourly rows | 87,840 | [ ] | [ ] | [ ] |
| Daily rows | 3,660 | [ ] | [ ] | [ ] |
| Modelling rows | 3,652 | [ ] | [ ] | [ ] |
| Modelling first / last date | 2016-01-01 / 2025-12-30 | [ ] | [ ] | [ ] |
| `rain_tomorrow` rate | 0.3028 | [ ] | [ ] | [ ] |
| Rainy days (target = 1) | 1,106 | [ ] | [ ] | [ ] |
| Daily rain total (mm) | 6,247.1 | [ ] | [ ] | [ ] |
| `kenya-rain check data`: Nairobi files / rows | 10 / 87,840 | [ ] | [ ] | [ ] |
| `kenya-rain check data`: data fingerprint | `58f76b85d0c5` | [ ] | [ ] | [ ] |

## 4. Per-city raw files (locates the open fingerprint mismatch)

Command: `for c in eldoret kisumu mombasa nairobi nakuru; do echo "$c $(ls data/raw/open_meteo/$c/*.json | wc -l) files, $(cat data/raw/open_meteo/$c/*.json | wc -c) bytes"; done`

| City | Sylvan-Joel-DDS | Clement1-lang | githatunelius | Match? |
|---|---|---|---|---|
| Eldoret | 10 files, 4,586,533 bytes | [ ] | [ ] | [ ] |
| Kisumu | 10 files, 4,584,318 bytes | [ ] | [ ] | [ ] |
| Mombasa | 10 files, 4,631,934 bytes | [ ] | [ ] | [ ] |
| Nairobi | 10 files, 4,613,728 bytes | [ ] | [ ] | [ ] |
| Nakuru | 10 files, 4,585,173 bytes | [ ] | [ ] | [ ] |

## 5. Differences and causes

| Difference | Machine | Cause | Fix | Status |
|---|---|---|---|---|
| *[none found / describe]* | | | | |

## 6. Does the open fingerprint mismatch (`4e20e3358300`) affect Nairobi?

*[Answer from section 4: "No, Nairobi's file count and bytes are identical on all machines; the difference is in <city>", or "Yes, because ...". Link issue #29.]*

## 7. Commands used

```bash
kenya-rain build
kenya-rain check data
python nairobi_counts.py      # prints the Nairobi counts in section 3
```
