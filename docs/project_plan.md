# Project plan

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
