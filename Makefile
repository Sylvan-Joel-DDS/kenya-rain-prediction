.PHONY: help setup all collect build train report lock app api nightly docker demo test lint format clean

PY ?= python

help:           ## Show this help
	@grep -hE '^[a-z-]+:.*##' $(MAKEFILE_LIST)

setup:          ## Install dependencies and the package in editable mode
	$(PY) -m pip install -r requirements-dev.txt && $(PY) -m pip install -e .

all:            ## collect -> build -> train -> report (skips unchanged steps)
	$(PY) -m kenya_rain.cli all

collect:        ## Download raw hourly JSON from Open-Meteo (about 50 requests)
	$(PY) -m kenya_rain.cli collect

build:          ## Raw JSON -> hourly -> daily -> feature table (skips if unchanged)
	$(PY) -m kenya_rain.cli build

train:          ## Tune, evaluate baselines + models, save the best (skips if unchanged)
	$(PY) -m kenya_rain.cli train

report:         ## Regenerate figures and tables in reports/
	$(PY) -m kenya_rain.cli report

lock:           ## Write requirements-lock.txt (exact versions used for the results)
	$(PY) -m kenya_rain.cli lock

app:            ## Run the Streamlit app locally
	streamlit run app/streamlit_app.py

api:            ## Run the API + mobile web app locally (needs: pip install -r requirements-api.txt)
	PYTHONPATH=src uvicorn kenya_rain.api.main:app --reload --port 8080

nightly:        ## Warm forecasts, record outcomes, write web/forecasts.json
	PYTHONPATH=src $(PY) -m kenya_rain.service.nightly --snapshot web/forecasts.json

docker:         ## Build the container image
	docker build -t kenya-rain .

demo:           ## Offline end-to-end smoke run on synthetic data (no network)
	$(PY) -m kenya_rain.cli demo

test:           ## Run unit tests
	$(PY) -m pytest

lint:           ## Static checks
	ruff check src tests app

format:         ## Auto-format
	ruff format src tests app && ruff check --fix src tests app

clean:          ## Remove caches (never touches data/)
	find . -name __pycache__ -type d -prune -exec rm -rf {} + ; rm -rf .pytest_cache .ruff_cache
