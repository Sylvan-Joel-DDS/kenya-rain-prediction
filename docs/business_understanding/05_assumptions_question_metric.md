# 5. Assumptions and business question to metric

*Extracted from notebook 01; this file is the master copy.*

### 1.9. Assumptions and constraints
- **Timeline:** The whole capstone project run 4 weeks. **Team:** capstone group 4 members.
- **Data:** free, non-commercial Open-Meteo data (CC BY 4.0, call limits apply).
- **Reanalysis, not stations:** the data is ERA5 (`models=era5`) on a 0.25 degree grid (about 25-30 km), so values describe regional cells and not the city points.

### 1.10. Business question → metric → notebook
| Business question | Metric | Notebook |
|---|---|---|
| Is the 1 mm threshold sensible? | Share of rainy days and scores at 0.5, 1 and 5 mm | 03 |
| Does it beat "tomorrow = today" and the monthly average? | PR-AUC and Brier score against each baseline | 04 and 06 |
| Are the probabilities trustworthy enough to act on? | Brier score and calibration plot | 06 |
| Which signals matter most, and do they differ by region? | Feature importance of the fitted model | 05 |
| Does performance differ by city and season? | PR-AUC, F1 and Brier score per city and per season | 06 |
