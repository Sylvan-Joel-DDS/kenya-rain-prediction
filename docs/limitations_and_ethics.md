# Limitations, ethics and compliance

## Limitations
- **Reanalysis, not stations.** The data is pinned to ERA5, whose grid is 0.25° (about 25–30 km).
  Each city's values describe a large grid cell, not the city itself, and blend observations with
  a weather model; they can differ from what people experience. Cities near Lake Victoria
  (Kisumu) or the coast (Mombasa) may fall in cells that mix land and water.
- **Light-rain bias.** Reanalysis tends to produce drizzle too often; the 1 mm threshold is
  tested against 0.5 and 5 mm.
- **Imbalanced target.** Most days are dry; accuracy alone is misleading, so PR-AUC, F1 and
  calibration are reported.
- **Training/serving shift.** The model is trained on reanalysis but the app is fed
  forecast-system data (and today's later hours are forecasts). Checked in the stretch work.
- **Not a substitute for KMD.** Not for severe weather or safety-critical decisions.

## Compliance
| Framework | Handling |
|---|---|
| Open-Meteo terms, CC BY 4.0 | Credit in app, notebooks and report; keep non-commercial or move to a paid plan; respect call limits; cache every response |
| ERA5 / Copernicus licence | Add the Copernicus attribution; describe values as reanalysis |
| KMD role | State clearly the app is not an official forecast or warning |
| Kenya Data Protection Act, 2019 | No personal data: no accounts, no location capture; only a city name is used |
| CHIRPS / NASA POWER | Record and respect each licence before use; cite in the report |

## Responsible use
Report performance per city, season and rainfall intensity; show probabilities with their
limits rather than a bare yes/no; state plainly that the data is reanalysis. Confirm all terms
against the providers' current pages before the app is made public.
