"""Shared builders for tests (no network, no files outside temp dirs)."""

from kenya_rain.data.clean import aggregate_daily
from kenya_rain.synthetic import make_synthetic_hourly

VAR_MAP = {
    "precipitation": "precip_mm", "temperature_2m": "temp_c", "relative_humidity_2m": "humidity_pct",
    "pressure_msl": "pressure_hpa", "wind_speed_10m": "wind_speed", "cloud_cover": "cloud_pct",
}


def small_hourly(cities=("nairobi",), start="2015-12-25", end="2017-06-30", seed=1):
    return make_synthetic_hourly(cities=cities, start=start, end=end, seed=seed)


def small_daily(**kw):
    return aggregate_daily(small_hourly(**kw))
