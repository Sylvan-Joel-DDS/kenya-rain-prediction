# 6. Conclusion

**Summary.** Rain shapes farming, transport, construction, events and everyday plans in Kenya, yet
easy-to-use local forecasts are not available to everyone. This project builds and honestly tests a
next-day rain classifier for Nairobi, Eldoret, Kisumu, Mombasa and Nakuru. It uses ten years
(2016-2025) of hourly ERA5 data from Open-Meteo, a complete dataset verified at 50 of 50 files and
439,200 hourly rows with no missing values (data fingerprint `58f76b85d0c5`).

**Value.** The potential value lies in earlier, better-calibrated rain warnings for people exposed
to weather risk, fewer wasted inputs and delays (a cost saving that rests on assumptions still to be
validated with users), regional insight into the long and short rains to support planning, and a
transparent, reproducible and tested approach that is compared against simple baselines. None of
this value has been measured yet.

**Limits.** The tool supplements the Kenya Meteorological Department and does not replace it. It
describes regions of about 25-30 km around each city, not the city points; the Mombasa cell lies
inland and the Kisumu cell probably mixes land and lake. It is trained on reanalysis, not station
readings, and the live app will use forecast-system data. No stakeholder has been interviewed, and
the free data licence is non-commercial.

**Next steps.** The data is confirmed and shared with the team. Next come the features and the
leakage check (notebook 03), the baselines and the Nairobi MVP (notebook 04), model tuning
(notebook 05), and evaluation and calibration (notebook 06). Success will be judged on whether the
models beat "tomorrow = today" and monthly climatology on the 2024-2025 test years. When results
exist, the word "potential" above is replaced by what was measured.
