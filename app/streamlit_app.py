"""Streamlit app: tomorrow's rain probability for a chosen Kenyan city.

Run locally:  streamlit run app/streamlit_app.py
No user accounts, locations or personal data are collected; the only input is a city name.
"""

from __future__ import annotations

import streamlit as st

from kenya_rain.config import load_config
from kenya_rain.live import fetch_recent_hourly, latest_feature_row
from kenya_rain.models.predict import load_bundle, predict_rain_probability, top_factors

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
    st.error(f"Could not load recent readings right now ({exc}). Please try again later.")
    st.stop()

p = float(predict_rain_probability(bundle, row)[0])
rain_mm = meta["rain_threshold_mm"]
col1, col2 = st.columns(2)
col1.metric(f"Chance of ≥ {rain_mm:g} mm rain tomorrow", f"{p:.0%}")
col2.metric("Alert threshold", f"{meta['threshold']:.0%}",
            help="Chosen on validation data to balance missed rain and false alarms.")
st.progress(min(max(p, 0.0), 1.0))
st.write("**Rain alert**" if p >= meta["threshold"] else "No rain alert")

st.subheader("Main factors")
factors = top_factors(bundle, row, k=5)
st.dataframe(factors.rename(columns={"effect": "weight"}), hide_index=True, use_container_width=True)
st.caption(f"Based on data up to {row['date'].iloc[0]:%d %b %Y} (local time).")

with st.expander("About this model and its limits"):
    tm = meta["test_metrics"]
    st.markdown(
        f"- Model: **{meta['model_name']}**, trained on {meta['train_period'][0]} to {meta['train_period'][1]}.\n"
        f"- Held-out test ({meta['test_period'][0]} to {meta['test_period'][1]}): "
        f"PR-AUC {tm['pr_auc']:.2f}, Brier {tm['brier']:.3f}.\n"
        "- Trained on **reanalysis** (grid-cell averages), not station readings.\n"
        "- Today's later hours come from a forecast model, which can differ from training data.\n"
        "- **Do not use for severe weather or safety decisions.** Follow the "
        "[Kenya Meteorological Department](https://meteo.go.ke/)."
    )

st.divider()
st.caption("Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). Contains modified "
           "Copernicus Climate Change Service information.")
