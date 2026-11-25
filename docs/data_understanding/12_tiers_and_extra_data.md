### 9.3 Findings for Key features and tier relevance

- The table ranks features using Spearman correlation, mutual information and lift.
- Features with lower average ranks are considered more important.
- **Tier 1:** Contains the most useful features, including precipitation, humidity and recent rainfall.
- **Tier 2:** Contains supporting features such as cloud cover and previous rainfall.
- **Tier 3:** Contains features such as temperature and seasonal variables that are less useful on their own.

**Interpretation:** Recent rainfall and humidity have the strongest relationship with rainfall tomorrow, making them important features for our prediction model.


### Findings for: Do cities agree on what matters?

- The heatmap compares how similarly the five cities rank feature importance.
- Eldoret and Nakuru have the highest agreement at 0.88.
- Eldoret and Nairobi have the lowest agreement at 0.51.
- Tier 1 has 5 rainfall features and 2 atmospheric features.
- Tier 3 has 5 temperature features and 2 seasonal features.

**Interpretation:** Cities generally agree on which features are important, although some differences exist. Rainfall features dominate the most important tier, while temperature and seasonal features are mostly in the weakest tier.



### Final interpretation for 9.3

- Tier 1 contains 7 important features: 5 from rainfall (`precip_mm`, `rain_days_3d`, `rainy_today`, `rain_days_7d`, `precip_lag_1`) and 2 from atmosphere (`humidity_mean`, `humidity_mean_roll3`).
- Some Tier 3 features, such as `month_sin` and `month_cos`, are still useful because they represent seasonal patterns that simple correlation may not fully capture.
- The five cities generally agree on feature importance, with agreement scores ranging from 0.51 to 0.88.
- Nairobi has the lowest agreement with Eldoret (0.51), but the results do not provide enough evidence to require a separate model for any city.


### 9.4 Recommendation for additional data

The following are possible additions to improve rainfall prediction. Their availability, licensing and collection effort should be checked before implementation.

| Candidate data | What it could add | Possible source (verify) | Effort | Priority |
|---|---|---|---|---|
| More ERA5 variables (dew point, surface pressure, wind direction, convective energy) | Additional information about moisture and storm conditions | Open-Meteo historical API | Low (same pipeline) | High |
| Large-scale climate indices (ENSO, Indian Ocean Dipole) | Help explain seasonal rainfall changes in East Africa | NOAA monthly index tables | Medium (new source, monthly) | Medium |
| Rain-gauge observations | Help check ERA5 rainfall accuracy, especially drizzle and extreme rainfall | Kenya Meteorological Department | High | Low |
| Satellite rainfall estimates | Provide another rainfall source for comparison | CHIRPS or similar public products | Medium | Medium |
| Elevation and distance to coast per city | Help explain rainfall differences between cities | `configs/cities.yaml` (elevation already available) | Low | Low |

### Recommendations: the one addition worth doing first, the one to defer, and the one not worth the effort for this capstone

- **Do first:** Add more ERA5 variables, especially dew point and wind direction, to provide additional weather information.
- **Defer:** Climate indices such as ENSO and the Indian Ocean Dipole because they require an additional data source and processing.
- **Not worth the effort for this capstone:** Rain-gauge observations because access may be restricted and collection may require significant effort.
