# 01. Data sources and fitness for purpose

## 1.1 Sources

| Source | Role | Licence / terms | Key limitation | Quality check |
|---|---|---|---|---|
| Open-Meteo Historical Weather API, pinned to ERA5 (`models=era5`) | Core data: training, validation and test | CC BY 4.0; free tier is non-commercial, with call limits | 0.25° grid (about 25-30 km), reanalysis rather than station readings | `kenya-rain check data`: 50 of 50 files, 439,200 hourly rows, 0 nulls |
| Open-Meteo Forecast API | Last days of readings for the web app | Same | Forecast-system data differs from reanalysis (training/serving shift) | Compare in the stretch work (notebook 07) |
| Open-Meteo Geocoding API | Confirm city coordinates | Same | None material | `kenya-rain geocode`: all configured points within about 1.5 km |
| ERA5 (Copernicus / ECMWF) | The reanalysis behind the Open-Meteo values | Copernicus licence; attribution required | Tends to produce light drizzle too often | Rain threshold tested at 0.5, 1 and 5 mm |
| CHIRPS, NASA POWER (stretch) | Independent cross-checks of rainy-day counts | Open data; cite the source (licence to be confirmed) | Different resolution and method | Monthly rainy-day comparison |
| Kenya Meteorological Department | Domain knowledge and seasonal calendar; not a data source | Public website | No data used | Not applicable |

## 1.2 The dataset at a glance (verified)

| Item | Value |
|---|---|
| Source and model | Open-Meteo Historical Weather API, ERA5 (`models=era5` confirmed in the download log) |
| Period and cities | 2016-2025 (plus 7 buffer days from 25 Dec 2015), Nairobi, Eldoret, Kisumu, Mombasa, Nakuru |
| Files | 50 of 50 (one per city and year), saved unchanged as JSON |
| Hourly rows | 439,200 (87,840 per city) |
| Missing values | 0 in every city |
| Variables | Precipitation (mm), temperature at 2 m (°C), relative humidity (%), sea-level pressure (hPa), wind speed at 10 m (km/h), cloud cover (%) |
| Time | Local time, `Africa/Nairobi` (UTC+3) |
| Data fingerprint | `58f76b85d0c5` |
| Downloaded on | **[DOWNLOAD DATE: see 4.5]** |

## 1.3 Grid cells actually used

The API snaps each request to a grid cell and returns the cell's centre.

| City | Requested point | ERA5 cell centre | Offset (approx.) |
|---|---|---|---|
| Nairobi | -1.2921, 36.8219 | -1.25, 36.75 | about 9 km |
| Eldoret | 0.5143, 35.2698 | 0.5, 35.25 | about 3 km |
| Kisumu | -0.0917, 34.768 | 0.0, 34.75 | about 10 km |
| Mombasa | -4.0435, 39.6682 | -4.0, 39.5 | about 19 km, west (inland) |
| Nakuru | -0.3031, 36.08 | -0.25, 36.0 | about 11 km |

## 1.4 Fitness for purpose

The data is fit for the business question as framed (a next-day rain probability for a region around each city), with the limits below.

- **Complete and consistent.** All 50 files are present with the expected number of hourly rows and no missing values. Every file comes from one pinned source, ERA5, so no change of data product can occur between 2016 and 2025. The fixed fingerprint (`58f76b85d0c5`) shows that all team members work from identical files.
- **Relevant.** The six variables are the signals the proposal names as likely precursors of rain (humidity, pressure change, cloud, temperature, wind and recent rainfall), at a resolution (hourly, aggregated to local days) that matches a next-day question.
- **Regional, not city-level.** ERA5 cells are about 25-30 km wide, so each prediction describes the **region around** a city, not the city point. The Mombasa cell centre lies about 19 km inland of the configured point. Open-Meteo may prefer a land cell where the nearest cell is sea (to be confirmed in its documentation), and a coastal rain pattern shaped by the Indian Ocean may therefore be only partly captured. The Kisumu cell centre is near the Lake Victoria shore, so that cell probably mixes land and lake (to be confirmed on a map). Results for these two cities should be read with extra caution.
- **Reanalysis, not observations.** ERA5 blends observations with a weather model, and no station data was compared. It tends to produce drizzle too often, so the 1 mm rain threshold is tested against 0.5 and 5 mm.
- **Training versus live use.** The model is trained on reanalysis, but the planned web app is fed forecast-system data, and the later hours of "today" are forecasts. Any gap this causes is a known risk, to be checked in the stretch work.
- **Licence.** Free for non-commercial use with attribution. Any commercial use would need a paid Open-Meteo plan and validation against station data. No personal data is involved.

Net assessment: the dataset is fit for building and honestly testing a regional next-day rain classifier. It is not fit for city-point claims, severe-weather warnings or commercial use without further validation.

## 1.5 Reproducibility

Run `kenya-rain check data` and confirm `files: 50 of 50`, `RESULT: all checks passed` and `data fingerprint: 58f76b85d0c5`. The download date comes from the download log:

```bash
python - <<'PY'
import json
rows = [json.loads(l) for l in open("data/raw/open_meteo/manifest.jsonl")]
print(min(r["downloaded_at_utc"] for r in rows), "to", max(r["downloaded_at_utc"] for r in rows))
PY
```
Replace the placeholder in 4.2 with that date. The same files are shared with the team on Google Drive (see the README).

## 1.6 Attribution

Weather data by Open-Meteo.com (CC BY 4.0). Contains modified Copernicus Climate Change Service information. Neither the European Commission nor ECMWF is responsible for any use that may be made of the information it contains.
