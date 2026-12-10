# Deployment guide

The deployed product is one container: a FastAPI service that serves the forecast API and the mobile web
app (an installable PWA in `web/`). Anonymous feedback goes to a database, and a nightly job records what
actually happened so the team can see whether the percentages are honest.

```
phone browser / installed PWA  ->  FastAPI (kenya_rain.api)  ->  model (models/rain_model.joblib)
                                         |                     ->  Open-Meteo forecast API (live inputs)
                                         +-> database (SQLite locally, Postgres in production)
nightly job (kenya_rain.service.nightly) -> forecasts + observed rain -> same database
```

## Run it locally

```bash
pip install -r requirements-api.txt && pip install -e .
make api                      # http://localhost:8080  (uses data/app.sqlite3)
```

Or in Docker (no Python needed):

```bash
docker build -t kenya-rain .
docker run --rm -p 8080:8080 -e ADMIN_TOKEN=change-me kenya-rain
```

Open `http://localhost:8080` on a computer, or the same address on a phone on the same network. The
team console is at `/admin.html` (it asks for `ADMIN_TOKEN`).

## Settings (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | 8080 | Set by Render, Heroku and Cloud Run |
| `DATABASE_URL` | `sqlite:///data/app.sqlite3` | Use a `postgresql://...` URL in production. SQLite files vanish when a container is replaced |
| `ADMIN_TOKEN` | empty | Turns on `/api/admin/*` and the console. Leave empty to switch them off |
| `FORECAST_TTL_SECONDS` | 10800 | How long a saved forecast counts as fresh (3 h). |
| `REFRESH_ENABLED` | 1 | Set to 0 to stop the background refresh (one town every ~20 s, each town every 2 h). |
| `REFRESH_INTERVAL_SECONDS` | 7200 | How often each live town is refreshed in the background. |
| `MODEL_VERSION` | 1.0 | Shown in the app and stored with every forecast; change it when you ship a new model |

## Endpoints

| Method and path | Purpose |
|---|---|
| `GET /api/health` | Liveness check and model facts |
| `GET /api/towns` | Live towns and the towns coming next |
| `GET /api/forecast/{town}` | Chance of rain tomorrow, alert, model range, main factors, track record. 409 if the town is not live, 503 if the weather source is down |
| `GET /api/checkin/{town}` | Yesterday's forecast, so the app can ask "did it rain?" |
| `POST /api/feedback/outcome` | `{town, target_date, outcome: yes/no/unsure}` |
| `POST /api/feedback/rating` | `{town, target_date, stars: 1-5, tag?}` |
| `POST /api/feedback/question` | `{town?, text}` |
| `GET /api/faq` | Answered questions, shown in the app |
| `GET /api/admin/summary` | Per-town monitoring and gate status (header `X-Admin-Token`) |
| `GET /api/admin/questions`, `POST /api/admin/questions/{id}/answer` | The question inbox |

Interactive docs are at `/api/docs`. Feedback endpoints are rate limited (20 a minute per caller).

## Deploy

All three routes use the same `Dockerfile`, so switching host is a settings change.

**Render** (simplest for the team): commit `render.yaml`, then New > Blueprint and pick the repo. It
creates the web service, a Postgres database and the nightly cron job. Copy the generated `ADMIN_TOKEN`
from the dashboard. For a private repo, give Render's GitHub app access to it. The free plans are for
testing only (the web service sleeps when idle, and free databases expire): raise the plans for real use.

**Google Cloud Run** (scales to zero):

```bash
gcloud run deploy kenya-rain --source . --region europe-west1 --allow-unauthenticated \
  --set-env-vars MODEL_VERSION=1.0,ADMIN_TOKEN=<long random string>,DATABASE_URL=<postgres url>
```

Run the nightly job as a Cloud Run job with Cloud Scheduler: command `python -m kenya_rain.service.nightly`.

**Heroku**: see the comments at the top of `heroku.yml`.

Pick a region close to Kenya if the host offers one. Any host needs outbound access to
`api.open-meteo.com`.

## The nightly job

`python -m kenya_rain.service.nightly [--snapshot web/forecasts.json]` does three things:

1. warms and logs tomorrow's forecast for every live town (the first forecast per town and day is kept);
2. records the rain that fell on the last finished days (from the same weather system the app uses, so it
   is a model analysis of the weather, not a station reading);
3. optionally writes all forecasts to a JSON file, a static fallback.

It exits non-zero only if every town failed. Schedule it once a day, shortly after midnight East Africa Time.

## Adding a town (rollout gates)

A town is served only when it is listed as `live` in `configs/towns.yaml`. The committed model has seen
five cities. It would still produce a number for an unseen town (the city input is ignored when unknown),
so a number alone proves nothing: each new town passes four gates first.

1. **History:** at least 3 years of daily weather for the town.
2. **Beats the best simple rule** on a held-out year, after the model is re-trained with the town.
3. **Honest percentages:** the average stated chance is within 5 points of how often it rained over at
   least 30 matched days (measured by the nightly job; visible in the console).
4. **User reports:** at least 100 "did it rain?" reports.

Steps: add the candidate to `configs/towns.yaml`; run `kenya-rain geocode` and check its coordinates; add it
to `configs/cities.yaml`; collect its data, re-train, evaluate, and update `models/` and
`models/MODEL_CARD.md`; record the gates you checked by hand in `gates_passed`; watch gates 3 and 4 in the
console; then move the town to the `live` list in a reviewed pull request. The coordinates of the four
candidates in `towns.yaml` are approximate and must be checked first.

## Privacy and honesty

- No accounts, cookies, names, phone numbers or locations are collected. A report is a town, a date and a
  choice. The rate limiter keeps only a salted hash of the caller in memory for one minute.
- Free-text questions can contain whatever people type; the form asks them not to include personal details.
  Review and delete anything personal from the `questions` table.
- The app always says the forecast is a guide, not an official one, and credits Open-Meteo (CC BY 4.0).
- The "model range" is how much the forest's trees disagree. It is not a statistical prediction interval.

## What has and has not been tested

The container was built and run locally, and the service is deployed on Render with PostgreSQL. The forecast, towns, health and feedback endpoints were checked against the live site, and the app was opened on a real Android phone (layout, town switching, About sheet, feedback screens). Still to check as data accumulates: the nightly job's outcome matching and the honesty-gap figures, offline behaviour and Add to Home Screen on iPhone, and the Postgres plan, because the free database is temporary.

## Suggested CI step

```yaml
      - run: pip install -r requirements-dev.txt && pip install -e .
      - run: pytest
      - run: docker build -t kenya-rain .
```
