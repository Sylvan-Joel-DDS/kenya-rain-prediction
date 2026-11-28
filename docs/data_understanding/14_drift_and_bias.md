
# 10. Drift and Reporting Bias

## 10.4 Yearly Changes in Weather Measurements

### Purpose

This section examines how weather measurements have changed over time across the five cities. We calculate yearly averages for temperature, humidity, pressure, cloud cover and wind speed.

We exclude 2015 because it contains only seven buffer days. The analysis covers 2016–2025 and uses line graphs to compare yearly changes across the cities.

This helps identify whether weather measurements have remained stable, gradually increased or decreased, or experienced sudden changes that could affect the model.

### Analysis

**1. Yearly Weather Averages**

We calculate the yearly average of each weather variable for every city and visualise the results using five line graphs.

The graphs help identify long-term trends, yearly fluctuations and unusual changes in weather measurements across the five cities.

**Output: Yearly Average Weather Measurements (2016–2025)**

| Year | City | Temperature | Humidity | Pressure | Cloud cover | Wind speed |
|---|---|---:|---:|---:|---:|---:|
| 2016 | Eldoret | 17.86 | 71.65 | 1015.86 | 62.43 | 5.93 |
| 2016 | Kisumu | 23.67 | 71.47 | 1013.35 | 61.64 | 5.90 |
| 2016 | Mombasa | 27.23 | 77.86 | 1013.95 | 52.56 | 12.30 |
| 2016 | Nairobi | 19.62 | 69.80 | 1016.27 | 65.47 | 8.99 |
| 2016 | Nakuru | 19.94 | 64.56 | 1015.78 | 59.53 | 5.83 |
| 2017 | Eldoret | 18.02 | 68.74 | 1015.22 | 59.09 | 6.00 |
| 2017 | Kisumu | 23.58 | 70.91 | 1012.78 | 58.76 | 6.11 |
| 2017 | Mombasa | 27.02 | 80.19 | 1013.37 | 54.09 | 12.09 |
| 2017 | Nairobi | 20.16 | 65.02 | 1015.53 | 59.99 | 10.14 |
| 2017 | Nakuru | 20.25 | 60.84 | 1015.15 | 56.88 | 6.22 |
| 2018 | Eldoret | 17.40 | 73.94 | 1015.59 | 66.80 | 5.29 |
| 2018 | Kisumu | 23.01 | 73.76 | 1013.26 | 66.06 | 5.61 |
| 2018 | Mombasa | 26.71 | 81.02 | 1013.46 | 58.63 | 11.75 |
| 2018 | Nairobi | 19.22 | 72.60 | 1015.93 | 69.32 | 8.56 |
| 2018 | Nakuru | 19.59 | 65.85 | 1015.49 | 64.33 | 5.99 |
| 2019 | Eldoret | 18.00 | 71.72 | 1015.53 | 64.32 | 5.55 |
| 2019 | Kisumu | 23.37 | 73.86 | 1013.23 | 64.54 | 5.96 |
| 2019 | Mombasa | 27.24 | 81.32 | 1013.15 | 60.53 | 11.87 |
| 2019 | Nairobi | 20.15 | 70.04 | 1015.62 | 68.24 | 9.04 |
| 2019 | Nakuru | 20.21 | 64.62 | 1015.36 | 62.12 | 6.02 |
| 2020 | Eldoret | 17.37 | 78.41 | 1015.98 | 68.73 | 5.24 |
| 2020 | Kisumu | 23.02 | 76.17 | 1013.66 | 67.49 | 5.61 |
| 2020 | Mombasa | 27.18 | 81.11 | 1013.20 | 61.12 | 12.03 |
| 2020 | Nairobi | 19.39 | 75.65 | 1015.85 | 71.39 | 7.73 |
| 2020 | Nakuru | 19.41 | 71.38 | 1015.79 | 66.75 | 5.73 |
| 2021 | Eldoret | 17.78 | 71.79 | 1015.39 | 65.84 | 5.61 |
| 2021 | Kisumu | 23.14 | 74.50 | 1013.17 | 66.98 | 5.74 |
| 2021 | Mombasa | 27.18 | 77.12 | 1013.48 | 57.28 | 12.32 |
| 2021 | Nairobi | 19.64 | 69.54 | 1015.78 | 70.07 | 9.00 |
| 2021 | Nakuru | 19.96 | 64.25 | 1015.29 | 63.80 | 6.04 |
| 2022 | Eldoret | 17.92 | 71.84 | 1015.08 | 66.26 | 5.31 |
| 2022 | Kisumu | 23.09 | 75.08 | 1012.97 | 67.25 | 5.63 |
| 2022 | Mombasa | 26.97 | 77.56 | 1013.31 | 53.93 | 12.25 |
| 2022 | Nairobi | 19.64 | 66.94 | 1015.55 | 69.13 | 9.42 |
| 2022 | Nakuru | 20.28 | 60.85 | 1014.85 | 64.12 | 6.08 |
| 2023 | Eldoret | 18.13 | 71.72 | 1015.61 | 60.38 | 5.66 |
| 2023 | Kisumu | 23.58 | 73.39 | 1013.32 | 61.12 | 5.79 |
| 2023 | Mombasa | 27.14 | 79.39 | 1013.44 | 54.72 | 11.49 |
| 2023 | Nairobi | 19.80 | 67.96 | 1015.98 | 64.61 | 9.83 |
| 2023 | Nakuru | 20.41 | 61.44 | 1015.45 | 58.76 | 6.15 |
| 2024 | Eldoret | 18.10 | 75.66 | 1016.11 | 65.18 | 4.98 |
| 2024 | Kisumu | 23.59 | 75.37 | 1013.81 | 64.87 | 5.59 |
| 2024 | Mombasa | 27.59 | 77.22 | 1013.26 | 57.86 | 12.13 |
| 2024 | Nairobi | 19.95 | 70.47 | 1016.09 | 67.93 | 8.20 |
| 2024 | Nakuru | 20.16 | 66.90 | 1015.89 | 63.88 | 5.75 |
| 2025 | Eldoret | 17.81 | 71.78 | 1015.90 | 64.07 | 5.61 |
| 2025 | Kisumu | 23.44 | 72.00 | 1013.54 | 63.82 | 5.82 |
| 2025 | Mombasa | 27.04 | 77.40 | 1013.56 | 54.00 | 12.30 |
| 2025 | Nairobi | 19.76 | 67.18 | 1016.03 | 66.68 | 8.76 |
| 2025 | Nakuru | 20.01 | 63.25 | 1015.76 | 61.96 | 5.76 |

**2. Early-versus-Late Weather Comparison**

We compare average weather measurements between two periods:

- **Early period:** 2016–2019.
- **Late period:** 2022–2025.

We calculate the difference between the two period averages and divide it by the standard deviation of each weather variable across the full analysis period.

This standardises the differences and helps identify meaningful shifts relative to the usual variation within each city.

We flag a city when the absolute shift in any weather variable exceeds 0.3.

**Output: Standardised Weather Measurement Shifts**

| City | Temperature | Humidity | Pressure | Cloud cover | Wind speed | Flag |
|---|---:|---:|---:|---:|---:|---|
| Eldoret | 0.12 | 0.09 | 0.07 | 0.03 | -0.10 | False |
| Kisumu | 0.02 | 0.18 | 0.15 | 0.06 | -0.16 | False |
| Mombasa | 0.09 | -0.46 | -0.03 | -0.06 | 0.01 | True |
| Nairobi | 0.00 | -0.13 | 0.04 | 0.06 | -0.04 | False |
| Nakuru | 0.16 | -0.07 | 0.03 | 0.06 | -0.05 | False |

### Key Findings

- **Temperature:** Remained relatively stable across all five cities, with no major sudden changes.
- **Humidity:** Mombasa showed the clearest change. Its average humidity was around 81% between 2018 and 2020 but dropped to approximately 77–79% from 2021 onwards.
- **Pressure:** Remained relatively stable across all cities, with only small yearly variations.
- **Cloud cover:** Fluctuated over the years, but no clear sudden change affected all cities simultaneously.
- **Wind speed:** Remained fairly stable in most cities, although Nairobi experienced more noticeable fluctuations.
- **Early-versus-late comparison:** Mombasa had the largest shift in humidity (-0.46), making it the only city flagged for further investigation.

### Drift Over Time Conclusion

The yearly graphs show no clear gradual drift or sudden change affecting several cities at the same time. However, Mombasa experienced a noticeable humidity drop from approximately 81% in 2018–2020 to 77–79% from 2021 onwards.

Its early-versus-late humidity shift was -0.46, while all other city-variable shifts were below 0.3.

The humidity change began within the 2016–2022 training period and continued into the later years. The comparison is descriptive and does not by itself establish that the change will affect future model performance. It provides a pattern to keep in mind when we move on to model development.

---

## 10.5 Reporting Bias

### Purpose

This section examines potential limitations in the rainfall data obtained from ERA5 weather estimates. ERA5 represents weather conditions over grid areas of approximately 25–30 km rather than providing direct rainfall measurements at specific locations.

We investigate three areas: light rainfall, heavy rainfall and differences between cities. This helps us understand how these characteristics and data limitations may affect rainfall classification and the interpretation of future model predictions.

### Analysis

**1. Rainfall Distribution**

We group daily rainfall amounts into seven categories, ranging from zero rainfall to heavy rainfall above 20 mm.

We calculate the percentage of days in each category for every city. This helps us understand how frequently different rainfall amounts occur and identify differences in rainfall distribution across the five cities.

**Output: Percentage of Days in Each Rainfall Category**

| Rainfall (mm) | Eldoret (%) | Kisumu (%) | Mombasa (%) | Nairobi (%) | Nakuru (%) |
|---|---:|---:|---:|---:|---:|
| 0 | 23.9 | 13.4 | 17.1 | 35.9 | 46.4 |
| 0–0.1 | 3.8 | 3.0 | 5.4 | 6.0 | 5.0 |
| 0.1–0.5 | 11.0 | 9.1 | 15.8 | 17.8 | 11.2 |
| 0.5–1 (just dry) | 7.8 | 7.7 | 14.2 | 11.7 | 6.6 |
| 1–5 | 17.5 | 31.1 | 37.0 | 18.4 | 18.0 |
| 5–20 | 32.4 | 31.1 | 9.3 | 9.5 | 11.3 |
| Above 20 | 3.7 | 4.6 | 1.4 | 0.7 | 1.5 |

**2. Light Rainfall and Threshold Sensitivity**

We examine rainfall amounts between 0.1 and 1 mm to determine how frequently small rainfall amounts occur.

We also calculate the percentage of classified rainy days receiving less than 2 mm of rainfall, using the project's configured 1 mm rainfall threshold.

This helps identify cities where rainy-day classification may be particularly sensitive to the selected threshold.

Notebook 03 further examines this by testing alternative rainfall thresholds of 0.5, 1 and 5 mm.

**3. Heavy Rainfall**

We calculate the maximum daily rainfall and the 99th percentile of rainfall for each city.

The maximum identifies the highest recorded daily estimate, while the 99th percentile helps us understand unusually high rainfall amounts without relying only on a single extreme value.

**Output: Rainfall Extremes and Threshold Sensitivity**

| City | Rainy days under 2 mm (%) | Maximum daily rainfall (mm) | 99th percentile (mm) |
|---|---:|---:|---:|
| Eldoret | 14.47 | 58.10 | 29.64 |
| Kisumu | 16.79 | 75.30 | 31.44 |
| Mombasa | 43.33 | 271.90 | 22.56 |
| Nairobi | 34.15 | 42.10 | 18.32 |
| Nakuru | 24.31 | 73.30 | 24.64 |

**4. Location Differences**

We compare rainfall distributions across Eldoret, Kisumu, Mombasa, Nairobi and Nakuru.

This helps identify differences in rainfall patterns between the selected cities and establishes the geographical limitations of the analysis.

### Key Findings

- **Light rainfall:** Rainfall between 0.1 and 1 mm accounted for 18.8% of days in Eldoret, 16.8% in Kisumu, 30.0% in Mombasa, 29.5% in Nairobi and 17.8% in Nakuru.
- **Threshold sensitivity:** Mombasa had the highest percentage of barely rainy days (43.33%), followed by Nairobi (34.15%). This suggests that rainy-day classification in these cities may be more sensitive to the 1 mm threshold.
- **Heavy rainfall:** Mombasa recorded the highest maximum daily rainfall estimate at 271.90 mm, while Kisumu had the highest 99th-percentile rainfall at 31.44 mm.
- **Location differences:** Rainfall distributions varied across the five cities, highlighting the importance of considering local rainfall patterns when interpreting future model predictions.
- **Data accuracy:** We do not have direct rain gauge measurements to verify how closely ERA5 rainfall estimates represent actual rainfall at specific locations.

### Data Limitations

The analysis relies on ERA5 rainfall estimates from grid cells covering approximately 25–30 km rather than direct measurements from individual weather stations. As a result, local rainfall variations and the intensity of specific storms may not be fully represented.

Since no comparison with rain gauge measurements has been performed, we cannot confirm the accuracy of the estimated rainfall at specific locations.

Additionally, the analysis covers only five selected Kenyan cities: Eldoret, Kisumu, Mombasa, Nairobi and Nakuru. Therefore, the findings should be interpreted at the city level and should not be generalised to the whole of Kenya.

These limitations should be considered when interpreting future model predictions and evaluating the project's potential real-world application.

### Model Card Bias Statement

The rainfall data are ERA5 grid-cell estimates rather than direct rain gauge measurements, so local rainfall may differ from the values recorded in the dataset. Light rainfall is common in Mombasa and Nairobi, where 43.33% and 34.15% of classified rainy days respectively received less than 2 mm, making rainy-day classification sensitive to the selected 1 mm threshold. Because the analysis covers only five cities and has not been validated against station measurements, the results cannot establish rainfall accuracy at specific locations or be generalised to all of Kenya.
