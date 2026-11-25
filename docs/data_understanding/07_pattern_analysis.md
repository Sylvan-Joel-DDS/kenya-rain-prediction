
# Rainfall Pattern Analysis

## 6.1 Feature Differences Before Rainy Days

This analysis identifies the weather features that differ most between days followed by rain and days not followed by rain.

A standardised feature difference chart and a top-12 comparison table are used to rank the features according to the size of their differences.

The analysis uses training data from 2016–2022 and helps identify which weather conditions may provide useful information for predicting rainfall tomorrow.

## 6.2 Distributions of the Four Strongest Features

The four features with the largest differences identified in Section 6.1 are selected for further investigation.

Their distributions are compared between rainy and non-rainy days using visualisations. This makes it easier to understand how the values of each feature behave under different rainfall conditions.

The purpose is to determine whether these features show clear differences between the two groups and may therefore be useful predictors.

## 6.3 Monthly and Seasonal Rainfall Patterns

This analysis examines how rainfall varies throughout the year and across different cities.

Monthly rainfall patterns are visualised alongside rainy-day frequency by season using the existing plotting helpers.

The analysis aims to identify wetter and drier months, understand seasonal variations, and determine whether cities experience similar or different rainfall patterns.

## 6.4 Rainfall Persistence and Wet Spells

This section investigates whether rainfall on a previous day is associated with rainfall tomorrow.

A persistence table compares the probability of rain tomorrow after a dry day with the probability after a rainy day for each city.

A wet-spell curve is also used to examine rainfall behaviour during consecutive rainy days and how the probability of continued rainfall changes as wet spells progress.

This analysis helps establish whether rainfall tends to occur independently or in consecutive periods.

## 6.5 Annual Rainfall Frequency Across Cities

This analysis examines how the frequency of rainy days changes across different years and cities.

Annual rainfall frequency is compared across the training years (2016–2022) and the later years (2023–2025).

The objective is to identify year-to-year variations and determine whether the later years show noticeable differences from the patterns observed during training.

These comparisons also provide useful context for investigating possible changes in the data over time.

## 6.6 Key Insights and Open Questions

This subsection brings together the main findings from Sections 6.1–6.5.

It presents 3–5 key insights supported by numerical evidence, highlighting important feature differences, city and seasonal variations, rainfall persistence, and changes in annual rainfall frequency.

It also identifies 2–3 open questions to guide further investigation in Section 7 or Notebook 03.

The aim is to translate the exploratory findings into useful observations that can inform subsequent data preparation and model development.
