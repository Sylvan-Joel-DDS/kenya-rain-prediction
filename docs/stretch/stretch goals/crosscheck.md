# Stretch cross-check: CHIRPS / NASA POWER vs ERA5 rain labels
 
Branch: `stretch-crosscheck`  


Does our ERA5 rain/no-rain label agree with other rainfall datasets?

## What I did

Compared ERA5 (our labels) against NASA POWER (complete) and CHIRPS (download still running).

- Period: 2016-01-01 to 2025-12-30
- Towns: Nairobi, Eldoret, Kisumu, Mombasa, Nakuru
- Rainy-day rule (same as the project): daily total ≥ 1 mm = rain day
- Matched each source to ERA5 on town × date, then computed per town per season:
  - agreement (both say rain or both say dry)
  - rain-day frequency per source
  - bias in mm/day (source − ERA5)
  - correlation of daily totals

## Data sources

| Source | What it is | Grid | Used |
|---|---|---|---|
| ERA5 (via Open-Meteo) | Reanalysis behind our labels | ~0.25° (~25–30 km) | Reference |
| NASA POWER (PRECTOTCORR) | MERRA-2 reanalysis | ~0.5° × 0.625° (~55 × 70 km) | Complete |
| CHIRPS v2 | Satellite + stations | 0.05° (~5 km) | Sample (2016 + 2024) — downloading |

Seasons: long rains = Mar–May, short rains = Oct–Dec, dry = everything else.

## Results: ERA5 vs NASA POWER

Overall, agreement on rain/no-rain is **74.5%**, correlation of daily totals is **0.48**, and POWER overestimates ERA5 by **+1.26 mm/day** (POWER calls 55.8% of days rainy vs ERA5's 47%).

Per town × season:

| Town | Season | Agreement | ERA5 rain rate | POWER rain rate | Bias (mm/day) | Corr |
|---|---|---|---|---|---|---|
| Eldoret | dry | 0.816 | 0.605 | 0.698 | +1.10 | 0.52 |
| Eldoret | long rains | 0.749 | 0.560 | 0.737 | +2.56 | 0.54 |
| Eldoret | short rains | 0.715 | 0.417 | 0.632 | +1.32 | 0.57 |
| Kisumu | dry | 0.716 | 0.588 | 0.699 | +2.12 | 0.36 |
| Kisumu | long rains | 0.816 | 0.801 | 0.793 | +2.52 | 0.39 |
| Kisumu | short rains | 0.769 | 0.755 | 0.707 | +0.73 | 0.47 |
| Mombasa | dry | 0.733 | 0.389 | 0.286 | +0.43 | 0.36 |
| Mombasa | long rains | 0.778 | 0.635 | 0.615 | +1.41 | 0.34 |
| Mombasa | short rains | 0.737 | 0.589 | 0.486 | +0.26 | 0.54 |
| Nairobi | dry | 0.847 | 0.176 | 0.162 | −0.18 | 0.49 |
| Nairobi | long rains | 0.760 | 0.510 | 0.459 | −0.68 | 0.42 |
| Nairobi | short rains | 0.752 | 0.346 | 0.448 | +0.01 | 0.50 |
| Nakuru | dry | 0.678 | 0.287 | 0.584 | +1.53 | 0.34 |
| Nakuru | long rains | 0.615 | 0.350 | 0.733 | +4.22 | 0.49 |
| Nakuru | short rains | 0.630 | 0.344 | 0.683 | +2.86 | 0.45 |

Full table: `data/external/crosscheck/agreement_power.csv` (git-ignored, not committed).  
Figure: `docs/stretch/stretch goals/figures_agreement_power.png`.

I also shifted POWER by ±1 day — agreement barely changes (~0.71), so the gap isn't a calendar/clock issue.

## Grid size matters

ERA5 puts each town in a ~25–30 km cell, CHIRPS in a ~5 km cell, and NASA POWER in a ~55 × 70 km cell. A 5 km cell and a 55 km cell can legitimately disagree on which day it rained. CHIRPS daily is also built by splitting 5-day totals into days, so it's better on totals than on the exact day. That's why correlation is only moderate (~0.3–0.5) even where agreement looks decent.

## Does the ERA5 label look trustworthy?

Broadly yes as a signal, not as ground truth. ERA5 and POWER agree about 3 in 4 days, and correlation is positive everywhere — so the ERA5 rain/no-rain labels are usable for a rain-or-no-rain classifier. But they're not precise: POWER calls more days rainy than ERA5 (+1.3 mm/day overall, up to +4.2 mm/day in Nakuru long rains), daily totals correlate only moderately (~0.5), and disagreement is biggest in Nakuru and in wet seasons.

The 1 mm threshold and exact rain-day frequency depend somewhat on the source. Treat the labels as a best estimate; keep telling users the probabilities are approximate.

## Caveats

- ERA5 and POWER (MERRA-2) are both models, so they're not fully independent.
- CHIRPS is satellite + stations (closer to ground truth) but daily values are disaggregated 5-day totals.
- No KMD station data was used (none available).
- Nothing downloaded has been committed.

## Files

- `notebooks/stretch/stretch goals/08_crosscheck.ipynb` — the analysis (NASA POWER done; CHIRPS pending).
- `docs/stretch/stretch goals/crosscheck.md` — this write-up.
- `docs/stretch/stretch goals/figures_agreement_power.png` — agreement/bias figure.
- Raw downloads live in `data/external/crosscheck/` (git-ignored, never committed).

Next: open a PR for review by someone other than me. Don't edit the README scope table (one person updates it after PRs merge).
