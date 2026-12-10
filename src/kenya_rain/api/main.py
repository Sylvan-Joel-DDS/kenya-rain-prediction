"""Production entry point:  uvicorn kenya_rain.api.main:app --host 0.0.0.0 --port $PORT"""

from __future__ import annotations

import os

from kenya_rain.api.app import create_app
from kenya_rain.config import PROJECT_ROOT, load_config
from kenya_rain.service.forecast import ForecastService
from kenya_rain.service.refresh import Refresher
from kenya_rain.service.store import Store

store = Store()
store.init()
service = ForecastService(
    cfg=load_config(),
    on_forecast=lambda f: store.log_forecast(f["town"], f["target_date"], f["chance"], f["alert"], f["model_version"]),
    persist=store.save_forecast_cache,
)
service.load_saved(store.load_forecast_cache())  # a restart keeps the last good forecasts
if os.environ.get("REFRESH_ENABLED", "1") != "0":
    Refresher(service, interval_seconds=float(os.environ.get("REFRESH_INTERVAL_SECONDS", 7200))).start()
app = create_app(service, store, web_dir=PROJECT_ROOT / "web")
