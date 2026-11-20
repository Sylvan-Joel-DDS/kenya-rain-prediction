# MVP step 1: tables built and Nairobi counts confirmed

Source: `kenya-rain build` and the Nairobi counts script, run on each machine, posted as comments on issue #46. Fill every `[ ]` from the real comments; do not estimate.

## 1. Result

*[One sentence after the table below is complete, for example: "All three machines produce identical Nairobi tables" or "Nairobi differs on machine X because ...".]*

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
| Raw files (Nairobi) | [ ] | [ ] | [ ] | [ ] |
| Raw bytes (Nairobi) | [ ] | [ ] | [ ] | [ ] |
| Hourly rows | [ ] | [ ] | [ ] | [ ] |
| Daily rows | [ ] | [ ] | [ ] | [ ] |
| Modelling rows | [ ] | [ ] | [ ] | [ ] |
| Modelling first / last date | [ ] | [ ] | [ ] | [ ] |
| `rain_tomorrow` rate | [ ] | [ ] | [ ] | [ ] |
| Rainy days (target = 1) | [ ] | [ ] | [ ] | [ ] |
| Daily rain total (mm) | [ ] | [ ] | [ ] | [ ] |
| `kenya-rain check data`: Nairobi files / rows | [ ] | [ ] | [ ] | [ ] |
| `kenya-rain check data`: data fingerprint | [ ] | [ ] | [ ] | [ ] |

## 4. Per-city raw files (locates the open fingerprint mismatch)

Command: `for c in eldoret kisumu mombasa nairobi nakuru; do echo "$c $(ls data/raw/open_meteo/$c/*.json | wc -l) files, $(cat data/raw/open_meteo/$c/*.json | wc -c) bytes"; done`

| City | Sylvan-Joel-DDS | Clement1-lang | githatunelius | Match? |
|---|---|---|---|---|
| Eldoret | [ ] | [ ] | [ ] | [ ] |
| Kisumu | [ ] | [ ] | [ ] | [ ] |
| Mombasa | [ ] | [ ] | [ ] | [ ] |
| Nairobi | [ ] | [ ] | [ ] | [ ] |
| Nakuru | [ ] | [ ] | [ ] | [ ] |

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
