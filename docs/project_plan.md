# Project plan

## Day 1: align environments and confirm the data (everyone)
- [ ] Clone, create the environment, `pip install -e .`, run `kenya-rain demo`
- [ ] Run `pre-commit install` (blocks commits made directly on `main`)
- [ ] `kenya-rain check env`: post the **environment fingerprint** in the group chat; all must match
- [ ] Collect your share of cities (`kenya-rain collect --cities ...`), then exchange raw folders
- [ ] `kenya-rain check data`: expect 50 of 50 files, zero problems; post the **data fingerprint**; all must match
- [ ] Host runs `kenya-rain pack`, uploads the zip to Drive, adds the link + data fingerprint to the README
- [ ] Teammates run `kenya-rain unpack <zip>` and `kenya-rain check data` (fingerprints match)
- [ ] `kenya-rain build`: row counts match across the team
- [ ] Host runs `kenya-rain lock` and commits `requirements-lock.txt`; others reinstall from it if their fingerprint differed

## MVP (one week): Nairobi only
- [ ] Collect 5 years of hourly Nairobi data (`kenya-rain collect --cities nairobi --start-year 2016 --end-year 2020`)
- [ ] Aggregate to daily, build lag features (`kenya-rain build --cities nairobi`)
- [ ] Logistic regression vs always-dry and persistence baselines (notebook 04)

## Full project
- [ ] Week 1: literature review, confirm APIs/terms/coordinates (see `data_sources.md`)
- [ ] Collect all 5 cities × 10 years; quality report reviewed
- [ ] EDA (notebook 02): descriptive statistics, rainy-day frequency per city, seasonality
- [ ] Features (notebook 03), baselines + models (notebooks 04–05), evaluation (notebook 06)
- [ ] Streamlit app deployed; attribution and disclaimers verified
- [ ] Final notebook, README results table, slide deck in `reports/slides/`

## Stretch goals
- [ ] City-specific vs combined models
- [ ] Tuned gradient boosting and calibration (isotonic/Platt)
- [ ] Rainfall-amount regression
- [ ] Historical Forecast API benchmark; CHIRPS and NASA POWER cross-checks (notebook 07)
