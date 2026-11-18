# 1. Stakeholders

*Extracted from notebook 01; this file is the master copy.*

### 1.2. Stakeholders
Who relies on, or is affected by, a next-day rain prediction, and what each of them needs from us.

| Stakeholder | Type | Interest | Influence | Decision they make | What success looks like | Harm to avoid |
|---|---|---|---|---|---|---|
| Small-scale farmers | User | High: rain timing affects planting, spraying and harvesting | Low | When to plant, spray or harvest | They get a simple rain probability they can act on | Over-trusting a model that is not an official forecast |
| Event organisers, construction and transport planners | User | High: rain affects whether outdoor work goes ahead | Low | Whether to schedule or move outdoor work | A next-day alert with the uncertainty shown | A false alarm causes delay; a missed rain causes damage |
| Commuters and the public | User | Medium: rain affects day-to-day plans | Low | Day-to-day plans | A clear yes or no plus a probability | Reading a probability as a certainty |
| Kenya Meteorological Department (KMD) | Authority | Medium: the official source of forecasts and warnings | High: its forecasts and warnings are the reference | Issues official forecasts and warnings | Our tool is seen as supplementing, not replacing, its service | Our output being mistaken for an official forecast or warning |
| Data providers (Open-Meteo, Copernicus/ECMWF) | Provider | Medium: they want credit and licence terms respected | High: they set the terms of use | Set the terms of use | Attribution is given and non-commercial use and call limits are respected | Breaking licence terms |
| Project team and reviewers | Builder | High: they build and judge the work | High: they decide what is built and how it is judged | Judge whether the work is sound | Reproducible, honestly validated results | Leakage of future information and over-claiming |

**Elaboration: stakeholders and cost of error.** In this task a prediction can be wrong in two ways: a *false alarm* (we predict rain, none falls) or a *missed rain* (we predict dry, rain falls). The "Main risk" column above shows who pays for which error.

- **Small-scale farmers:** trusting an unofficial model can mean planting, spraying or harvesting at the wrong time. A false alarm wastes working days, and a missed rain can wash away spray or seed.
- **Event organisers, construction and transport planners:** a false alarm delays work and costs idle time. A missed rain damages work or equipment, which is usually the costlier error.
- **Commuters and the public:** the cost is low. The main danger is reading "70%" as a certainty, so we show a probability and not only yes or no.
- **KMD:** the cost is confusion, since our output could be mistaken for an official warning. We state clearly that this model supplements their service and does not replace it.
- **Data providers:** the cost is legal, not predictive. Breaking attribution or non-commercial terms would put the project at risk.
- **Project team and reviewers:** the cost is over-claiming. Leakage in the features or a favourable test split can make the model look better than it is.

**Implication:** for the people who act on rain forecasts, a missed rain is usually costlier than a false alarm, so we evaluate recall and calibrated probabilities alongside accuracy. The model is not meant for safety-critical or severe-weather decisions.
## How the product serves each group

- **Small-scale farmers:** we will give a plain next-day rain probability and a simple alert, without technical wording, so they can decide when to plant, spray or harvest.
- **Event, construction and transport planners:** we will show the probability together with its uncertainty, so they can weigh the cost of a false alarm against the cost of a missed rain.
- **Commuters and the public:** we will give a clear yes or no with its probability beside it, so a probability is not read as a certainty.
- **KMD:** we will state plainly that the tool supplements, and does not replace, official forecasts and warnings, and is not for severe weather or safety decisions.
- **Data providers (Open-Meteo, Copernicus/ECMWF):** we will credit them correctly in the app, notebooks and report, stay non-commercial, and respect their call limits.
- **Project team and reviewers:** we will record every data check, use a time-ordered split that is never shuffled, and claim no model results until they exist.
