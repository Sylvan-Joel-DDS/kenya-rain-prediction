# Data folder

Nothing in here is committed except this file and `.gitkeep` placeholders. Everything is
reproducible with `make collect build`.

| Folder | Contents | Produced by |
|---|---|---|
| `raw/open_meteo/<city>/` | One **unchanged** JSON per city-year from the Open-Meteo archive API, plus `manifest.jsonl` (request parameters, URL, SHA-256, download time) | `make collect` |
| `interim/` | `hourly.parquet` (all cities, flattened, local time) and `quality_report.json` | `make build` |
| `processed/` | `daily.parquet/.csv` (one row per city-day) and `features.parquet/.csv` (modelling table with `rain_tomorrow`) | `make build` |
| `external/` | Stretch-goal cross-checks: CHIRPS, NASA POWER, Open-Meteo Historical Forecast, KMD station data (if granted) | notebook 07 |

Rules: never edit raw files by hand; record the download date; keep every licence/attribution
requirement in `../ATTRIBUTION.md`. Column meanings are in `../docs/data_dictionary.md`.

**Fingerprints.** `processed/.build_fingerprint.json` stores a hash of the raw-file inventory
and the settings that affect the tables. `make build` skips when it still matches and the
outputs exist; change a config or add raw files and it rebuilds. `make train` does the same
using `models/.train_fingerprint.json`. Delete the file or pass `--force` to rebuild.

**Sharing the raw data.** After `kenya-rain check data` passes (50 of 50 files), one person runs
`kenya-rain pack`, uploads the zip to the team's Google Drive folder and puts the link and the
printed data fingerprint in the main README. Everyone else downloads it and runs
`kenya-rain unpack <zip>`, which puts every file in `raw/open_meteo/<city>/`. Existing files are
kept unless you pass `--force`. Never commit the zip: `*.zip` and `data/` are git-ignored.
