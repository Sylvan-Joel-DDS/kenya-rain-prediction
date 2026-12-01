"""Streamlit app: tomorrow's rain probability for a chosen Kenyan city.

Run locally:  streamlit run app/streamlit_app.py
No user accounts, locations or personal data are collected; the only input is a city name.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# The package lives in src/. Add it to the path so the app also runs where the package is not
# installed (for example on Streamlit Community Cloud, which only installs the requirements file).
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kenya_rain.config import load_config  # noqa: E402
from kenya_rain.live import fetch_recent_hourly, latest_feature_row  # noqa: E402
from kenya_rain.models.predict import (  # noqa: E402
    load_bundle,
    predict_rain_probability,
    top_factors,
)

st.set_page_config(page_title="Kenya rain outlook", page_icon="🌧️", layout="centered")


@st.cache_resource
def _load():
    return load_config(), load_bundle()


@st.cache_data(ttl=3600, show_spinner="Fetching the last days of readings...")
def _recent(city_key: str):
    cfg, _ = _load()
    return fetch_recent_hourly(city_key, cfg)


cfg, bundle = _load()
meta = bundle["metadata"]

st.title("🌧️ Will it rain tomorrow?")
st.caption("A simple rain-probability model built from the past week of weather readings. "
           "**Not an official forecast.**")

labels = {k: v["name"] for k, v in cfg["cities"].items()}
city_key = st.selectbox("City", list(labels), format_func=labels.get)
st.caption(cfg["cities"][city_key]["setting"])

try:
    row = latest_feature_row(_recent(city_key), cfg)
except Exception as exc:  # network or data problem: fail gracefully
    st.error("Could not load recent readings right now. Please try again later.")
    with st.expander("Technical details"):
        st.code(f"{type(exc).__name__}: {exc}")
    st.stop()

p = float(predict_rain_probability(bundle, row)[0])
rain_mm = meta["rain_threshold_mm"]
col1, col2 = st.columns(2)
col1.metric(f"Chance of ≥ {rain_mm:g} mm rain tomorrow", f"{p:.0%}")
col2.metric("Alert threshold", f"{meta['threshold']:.0%}",
            help="Chosen on validation data to balance missed rain and false alarms.")
st.caption("Approximate: treat this as a guide to how likely rain is, not an exact figure.")
st.progress(min(max(p, 0.0), 1.0))
st.write("**Rain alert**" if p >= meta["threshold"] else "No rain alert")

factors = top_factors(bundle, row, k=5)
is_global = factors["kind"].iloc[0] == "global importance"
st.subheader("What the model relies on most" if is_global else "Main factors for this forecast")
st.table(factors.set_index("feature")[["effect"]].rename(columns={"effect": "weight"}))
st.caption(
    "The same ranking applies every day: it shows what the model uses most overall, "
    "not why today's figure is high or low."
    if is_global
    else "Positive weights push towards rain, negative towards dry."
)
st.caption(f"Based on data up to {row['date'].iloc[0]:%d %b %Y} (local time); "
           "the later hours of today are forecasts, not observations.")

with st.expander("About this model and its limits"):
    tm = meta["test_metrics"]
    st.markdown(
        f"- Model: **{meta['model_name']}**, trained on {meta['train_period'][0]} to {meta['train_period'][1]}.\n"
        f"- Held-out test ({meta['test_period'][0]} to {meta['test_period'][1]}): "
        f"PR-AUC {tm['pr_auc']:.2f}, Brier {tm['brier']:.3f}.\n"
        "- Trained on **reanalysis** (grid-cell averages), not station readings.\n"
        "- The live inputs come from a forecast system, not the reanalysis the model was trained on. "
        "In a check on the same test days (notebook 07), PR-AUC fell from about 0.84 to about 0.78 "
        "and the model gave rain about 5 points too little on average, so read the percentage as "
        "approximate.\n"
        "- **Do not use for severe weather or safety decisions.** Follow the "
        "[Kenya Meteorological Department](https://meteo.go.ke/)."
    )

st.divider()
st.caption("Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). Contains modified "
           "Copernicus Climate Change Service information.")
