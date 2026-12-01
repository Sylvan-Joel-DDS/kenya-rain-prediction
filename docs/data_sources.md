# Data sources

Single source of truth for where data comes from. Machine-readable copy:
[`data_sources.csv`](data_sources.csv); original spreadsheet in [`proposal/`](proposal/).

| Source | Role | Status | Link |
|---|---|---|---|
| **Open-Meteo Historical Weather API** | Primary: all training, validation and test data | Core | <https://open-meteo.com/en/docs/historical-weather-api> |
| **Open-Meteo Forecast API** | Live last-days readings for the web app (`past_days`) | Core | <https://open-meteo.com/en/docs> |
| **Open-Meteo Geocoding API** | Confirm city coordinates (`kenya-rain geocode`) | Core | <https://open-meteo.com/en/docs/geocoding-api> |
| **ERA5 documentation** | Understand limits (grid size, light-rain bias) | Reference | <https://confluence.ecmwf.int/display/CKB/ERA5%3A+data+documentation> |
| **Open-Meteo Historical Forecast API** | Check app inputs vs training data; benchmark | Stretch | <https://open-meteo.com/en/docs/historical-forecast-api> |
| **CHIRPS** | Independent check of rainy-day counts | Stretch | <https://www.chc.ucsb.edu/data/chirps> |
| **NASA POWER API** | Second independent check; fallback source | Stretch | <https://power.larc.nasa.gov/docs/services/api/> |
| **Kenya Meteorological Department** | Domain knowledge, seasonal calendar, sense check | Reference | <https://meteo.go.ke/> |

Terms: <https://open-meteo.com/en/terms> (free tier: under 10,000 calls a day, 5,000 an hour, 600 a minute, 300,000 a month; non-commercial only;
checked 1 Dec 2026), pricing <https://open-meteo.com/en/pricing>. See `../ATTRIBUTION.md`.

**Week-1 confirmation checklist**

- [x] Open the Nairobi 2016 test request in a browser; confirm variable names and units (all six present; wind in km/h).
- [x] Run `kenya-rain geocode`; update `configs/cities.yaml` if coordinates differ (all within ~1.5 km; no change needed).
- [x] Decide whether to pin `reanalysis_model: era5` in `configs/data.yaml` (pinned; default can switch to a 9 km model from 2017).
- [x] Confirm current free-tier limits and attribution wording (limits above; CC BY 4.0 credit is in `ATTRIBUTION.md` and the app footer).
- [x] Confirm `past_days` / `forecast_days` limits on the Forecast API (used by the app): documented ranges are 0-92 and 0-16; the app asks for 8 and 1.
- [x] Check start dates of the Historical Forecast API before relying on it: all five cities returned hourly data for 18 Dec 2023 to 31 Dec 2025, the whole span notebook 07 uses; earlier years were not needed.

**Fallback:** if the API is unavailable or limits are hit, spread requests over several days
(re-running `make collect` skips files already downloaded), or request the same variables from
NASA POWER.

**Note on grid cells.** The API snaps each request to the nearest grid cell and returns the cell's
coordinates (Nairobi returned -1.3005, 36.8246 for a request at -1.2921, 36.8219). With ERA5 pinned,
the cell is about 25-30 km wide, so check the returned coordinates of each city after the first
download and note any city whose cell mixes land and water.
