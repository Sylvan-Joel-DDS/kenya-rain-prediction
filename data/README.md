# Data folder

Nothing in here is committed except this file and `.gitkeep` placeholders. Everything is
reproducible with `kenya-rain data --build`.

| Folder | Contents | Produced by |
|---|---|---|
| `raw/open_meteo/<city>/` | One **unchanged** JSON per city-year from the Open-Meteo archive API, plus `manifest.jsonl` (request parameters, URL, SHA-256, download time) | `make collect` |
| `interim/` | `hourly.parquet` (all cities, flattened, local time) and `quality_report.json` | `make build` |
| `processed/` | `daily.parquet/.csv` (one row per city-day) and `features.parquet/.csv` (modelling table with `rain_tomorrow`) | `make build` |
| `external/` | Stretch-goal cross-checks: CHIRPS, NASA POWER, Open-Meteo Historical Forecast, KMD station data (if granted). Git-ignored: never commit downloads or licensed station data | notebook 07 and the follow-up stretch tasks |
| `app.sqlite3` | Local feedback and forecast log made by the web app when run with `make api` (production uses PostgreSQL). Git-ignored, can contain free-text questions | `make api` |

Rules: never edit raw files by hand; record the download date; keep every licence/attribution
requirement in `../ATTRIBUTION.md`. Column meanings are in `../docs/data_dictionary.md`.

**Build cache.** `processed/.build_fingerprint.json` stores a hash of the raw-file inventory and the
settings that affect the tables. `kenya-rain build` skips when it still matches and the outputs exist; change a
config or add raw files and it rebuilds. `kenya-rain train` does the same using `models/.train_fingerprint.json`.
Delete the file or pass `--force` to rebuild. This is an internal cache: nobody has to compare these values.

**Getting the raw data.** Run `kenya-rain data` (add `--build` to also build the tables). It makes
`raw/open_meteo/` complete from the public Open-Meteo archive, fetching only what is missing or damaged, and ends
with the same pass/fail check as `kenya-rain check data`. To skip the downloads start from a snapshot:
`kenya-rain data --from <zip, folder or direct link>`. A snapshot is made with `kenya-rain pack`. Never commit the
zip: `*.zip` and `data/` are git-ignored. Details, other cities and years: `../docs/data_access.md`.
