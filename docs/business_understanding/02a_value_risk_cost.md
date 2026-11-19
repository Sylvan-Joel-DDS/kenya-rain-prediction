# Business Value: Risk Mitigation and Cost Optimisation

## 1. Risk Mitigation

* **Mechanism:** People and operations exposed to weather risk—such as smallholder crops, outdoor work, logistics, and public events—can take preventive action *before* rain arrives (defined as `rain_tomorrow`: next local day's rainfall $\ge 1\text{ mm}$).
* **Measure:** Recall of rainy days at the chosen decision threshold and probability calibration (evaluated via Brier score on the 2024–2025 test set; no model results exist yet).
* **Who Benefits:** Farmers, outdoor workers, commuters, logistics operators, and event planners across five Kenyan cities: Nairobi, Eldoret, Kisumu, Mombasa, and Nakuru.
* **Caveat:** Predictions describe regional reanalysis grid cells and supplement, rather than replace, official Kenya Meteorological Department (KMD) forecasts.

### Project Risk Register

| Risk | Potential Impact | Built-in Repository Mitigation |
| :--- | :--- | :--- |
| **Data leakage** | Future rainfall or target information leaks into features, inflating validation metrics. | Strict chronological split (train 2016–2022, validate 2023, test 2024–2025) and automated leakage tests in `tests/`. |
| **Licence limits** | Violating Open-Meteo's non-commercial free-tier terms (CC BY 4.0) or missing required attribution. | Non-commercial scope documented in project guidelines and full data credits maintained in `ATTRIBUTION.md`. |
| **Reanalysis vs. stations** | ERA5 $0.25^\circ$ (~25–30 km) grid cells smooth out localized microclimates (e.g., Mombasa's cell centre at $(-4.0, 39.5)$ is roughly 19 km inland; Kisumu's at $(0.0, 34.75)$ is near the Lake Victoria shore, likely mixing land and water). | Documented as a core limitation; evaluated as regional cell behaviour rather than claiming point-station accuracy. |
| **Over-trust in output** | Users treat probabilistic experimental outputs as official severe-weather warnings. | Explicit user disclaimers in the repository and Streamlit app stating the tool supplements KMD forecasts. |
| **False alarms vs. missed rain** | Uncalibrated cutoff probabilities cause either unnecessary cancellations or unprepared rain exposure. | The decision threshold is chosen on the 2023 validation year (by F1), not fixed at 0.50. Reporting expected cost for different cost ratios is planned and is not in the code yet. |

---

## 2. Cost Optimisation

* **Mechanism:** Actionable next-day rain probabilities help users avoid wasted inputs and costly rework—such as postponing agricultural spraying or fertilizer application before wash-off, rescheduling outdoor labour, or delaying weather-sensitive events when rain is likely.
* **Measure & Cost-Ratio Assumption:** To make cost savings measurable, we define a simple cost ratio where **one missed rainy day costs 1 time, 3 times or 5 times as much as a false alarm** . Reporting expected cost across each ratio directly informs the decision threshold: higher missed-rain penalties lower the probability threshold needed to trigger an early warning.
* **Caveat:** Predictions describe regional reanalysis grid cells and supplement, rather than replace, official Kenya Meteorological Department (KMD) forecasts.

### Project's Own Operational Cost
* **Data Cost:** Zero (uses the free non-commercial tier of the Open-Meteo Historical Weather API pinned to `models=era5`, verified at 50 of 50 files, 439,200 hourly rows [87,840 per city], 0 nulls, fingerprint `58f76b85d0c5`).
* **Tooling & Privacy Cost:** Zero licensing fees (built entirely with open-source tools) and zero personal or sensitive data collected.