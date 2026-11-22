# Getting the project data

Anyone can get exactly the data this project used, at any time, without asking the team and without
an account or API key.

```bash
git clone https://github.com/Sylvan-Joel-DDS/kenya-rain-prediction.git && cd kenya-rain-prediction
pip install -r requirements.txt && pip install -e .
kenya-rain data --build
```

`kenya-rain data` makes `data/raw/open_meteo/` complete and then checks it. It is safe to run again and
again: if everything is already there it does nothing, and if files are missing or damaged it fetches
only those. A good run ends with `files: 50 of 50` and `RESULT: all checks passed`. `--build` then
turns the raw files into the daily and feature tables.

## Three ways to get the data

| Route | Command | When to use it |
|---|---|---|
| **Regenerate from the source** (default) | `kenya-rain data` | Always works. About 50 requests (one per city and year) to the public Open-Meteo archive, a few minutes. |
| **Start from a snapshot** | `kenya-rain data --from <zip, folder or direct link>` | Saves the downloads. Anything the snapshot lacks is still fetched from the source. |
| **Resume after a failure** | `kenya-rain data` | An interrupted run leaves only complete files behind (files are written then renamed), so the same command carries on. |

A snapshot is made with `kenya-rain pack` (it zips the raw JSON and a copy of the download log). For
use after the project, attach that zip to the **v1.0 GitHub Release** and, if the repository is made
public, optionally deposit it on Zenodo to get a permanent DOI. Use a **direct-download link**: Google
Drive share links often return a web page instead of the file, and `kenya-rain data` will say so.
Open-Meteo data is CC BY 4.0, so a snapshot may be shared with the credit in
[`ATTRIBUTION.md`](../ATTRIBUTION.md).

## What "the same data" means

We do not compare hashes. Two copies are equivalent when `kenya-rain check data` passes on both: every
planned city-year file is present and readable, has the expected number of hourly rows (for example
87,840 per city for 2015-12-25 to 2025-12-31), has all six variables with no missing values, and
carries the pinned timezone (`Africa/Nairobi`) and model (`era5`).

The short "code" that `check` prints is informational only. It can differ between downloads of the same
data, for example through metadata such as `generationtime_ms`, and between operating systems, without any
weather value changing. The team compared a differing copy (issue #29) and found no significant
difference, so nobody has to match a code. The `.build_fingerprint.json` and `.train_fingerprint.json`
files in `data/processed/` and `models/` are a different thing: an internal cache so `build` and `train`
skip work when nothing changed.

Reproducing exact versions of the *software* is the job of `requirements-lock.txt` (`kenya-rain lock`).

## Recorded provenance

Every download appends one line to `data/raw/open_meteo/manifest.jsonl`: the request parameters, the final
URL, the HTTP status, a SHA-256 of the saved file and the UTC download time. The settings that define the
dataset (API URL, `models=era5`, timezone, variables, period, buffer days) live in `configs/data.yaml` and
the cities in `configs/cities.yaml`, both under version control.

ERA5 is a fixed historical reanalysis, so a fresh download of 2016-2025 describes the same weather.
Reanalysis products can be reprocessed by their providers, so record the download date (the manifest does)
when quoting results.

## Scaling it

| I want to... | Do this |
|---|---|
| Add a city | Add an entry to `configs/cities.yaml` (name, setting, latitude, longitude; check with `kenya-rain geocode`), then `kenya-rain data --cities <key> --build`. File counts and checks adapt to the config. |
| Extend the years | Raise `period.end_year` in `configs/data.yaml` (ERA5 trails real time by a few days) and update the split years in `configs/model.yaml`; then `kenya-rain data`. Existing files are kept. |
| Use more weather variables | Add `api_name: column_name` pairs under `hourly_variables` in `configs/data.yaml`, then re-run `kenya-rain data --build` (files without the new variable are reported as damaged and fetched again). |
| Cover another country | Change cities and `api.timezone`. Two parts are Kenya-specific: the season calendar in `src/kenya_rain/seasons.py` and the `country_code` in `kenya-rain geocode`. |
| Download politely | `api.sleep_seconds`, `max_retries` and `backoff_seconds` in `configs/data.yaml` control pacing and retries. The free tier is rate limited and non-commercial; check Open-Meteo's current limits before a large run. |

## If something goes wrong

- **`kenya-rain data` reports problems after fetching.** Read the listed lines; `null values` cannot be fixed by
  downloading again and should be reported with the file name.
- **The snapshot link "did not return a zip file".** Use a direct-download link (GitHub Release asset), or download the
  zip in a browser and pass its path with `--from`.
- **Re-download everything.** Delete `data/raw/open_meteo/` (never edit raw files by hand) and run `kenya-rain data`.
