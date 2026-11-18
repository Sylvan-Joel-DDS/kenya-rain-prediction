# Domain Context and Stakeholder Communication

## 1. Seasonal Calendar and Regional Contrast
Kenya experiences two main rainfall seasons driven primarily by the southward and northward migration of the Intertropical Convergence Zone (ITCZ):
* **The Long Rains (March to May):** Typically serves as the primary agricultural season across many regions. 
* **The Short Rains (October to December):** A secondary but critical rainfall window.

According to official climate reports from the **Kenya Meteorological Department (KMD)**, rainfall distribution varies significantly across the country:
* **Highlands West of the Rift Valley & Lake Victoria Basin (Eldoret, Kisumu, Nakuru):** High frequency of rainy days and substantial totals.
* **Highlands East of the Rift Valley (Nairobi):** Moderate rainfall regimes with distinct seasonal peaks.
* **The Coast (Mombasa):** Distinct coastal rainfall dynamics peaking around May, contrasted by high maximum downpour intensities.

*Official Sources & References:*
* [Kenya Meteorological Department (KMD) Seasonal Forecasts](https://meteo.go.ke/our-products/seasonal-forecast/)
* [KMD Monthly Weather Forecasts and Technical Statements](https://meteo.go.ke/)

---

## 2. In Our Data: Context and Interpretation
* **Does the monthly rainfall plot show two peaks?** Yes, our monthly rainfall plot (`plots.monthly_rainfall_by_city`) clearly reflects the bimodal rainfall pattern in Kenya, showing two major wet periods corresponding to the long rains (March–May) and short rains (October–December).
* **Do the cities differ as expected?** Yes. Western and highland locations like Kisumu and Eldoret show higher overall wet-day frequencies, whereas Nairobi and Nakuru show drier baseline profiles, aligning with known geographical expectations.

---

## 3. Stakeholder Communication and Interpretations

### For a Small-Scale Farmer:
> "Based on historical weather patterns , there is roughly a 30% to 70% chance of recording at least 1 mm of rain tomorrow. Always combine this forecast with local observations and official advisories before planting or harvesting."

### For the Kenya Meteorological Department (KMD):
> "This machine learning model output supplements, and does not replace, official meteorological forecasts and early-warning advisories issued by KMD."

### For a Project Reviewer:
> "The data describes simulated reanalysis grid cells around each city, not exact station point measurements. While it captures regional trends and seasonality effectively, users must account for data uncertainty, class imbalance on dry days, and the 1 mm threshold limit when evaluating performance."