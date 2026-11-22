# Project plan

## Day 1: align environments and confirm the data (everyone)
- [ ] Clone, create the environment, `pip install -e .`, run `kenya-rain demo`
- [ ] Run `pre-commit install` (blocks commits made directly on `main`)
- [ ] `kenya-rain check env`: no problems reported (the printed versions are informational; `requirements-lock.txt` pins them)
- [ ] `kenya-rain data` (or `kenya-rain data --from <snapshot>`): ends with `files: 50 of 50` and `RESULT: all checks passed`
- [ ] `kenya-rain build`: Nairobi counts as expected (hourly 87,840; daily 3,660; modelling 3,652)
- [ ] Host runs `kenya-rain lock` and commits `requirements-lock.txt`; others reinstall from it if their versions differ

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
