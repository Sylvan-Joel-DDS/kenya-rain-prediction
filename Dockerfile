# Kenya rain outlook: API + mobile web app in one container.
#   docker build -t kenya-rain .
#   docker run --rm -p 8080:8080 -e ADMIN_TOKEN=change-me kenya-rain      -> http://localhost:8080
# Python 3.11 matches the model's training environment (see requirements-api.txt).
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src \
    PORT=8080

WORKDIR /app

COPY requirements-api.txt .
RUN pip install -r requirements-api.txt

COPY src ./src
COPY configs ./configs
COPY models/rain_model.joblib models/model_metadata.json ./models/
COPY web ./web

# Unprivileged user; /app/data holds the SQLite file when DATABASE_URL is not set (use Postgres in production).
RUN useradd --create-home --uid 10001 app && mkdir -p /app/data && chown -R app:app /app/data
USER app

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD python -c "import os,urllib.request;urllib.request.urlopen('http://127.0.0.1:%s/api/health' % os.environ.get('PORT','8080'),timeout=4)" || exit 1

# Shell form so $PORT (set by Render, Heroku, Cloud Run) is expanded.
CMD uvicorn kenya_rain.api.main:app --host 0.0.0.0 --port ${PORT}
