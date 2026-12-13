# Multi-crop data and benchmark protocol

## Data dictionary

| Field | Meaning |
|---|---|
| `district`, `crop`, `season`, `year` | Harmonized observation key. Year is the crop-year start. |
| `district_reported`, `crop_reported`, `season_reported`, `source`, `source_row` | Source provenance. The recent export also retains the publisher's codes and original labels. |
| `reported_yield`, `reported_unit`, `source_yield`, `yield_kg_ha` | Published or validated original yield, source unit and metric conversion. t/ha is multiplied by 1,000. Bales and nuts require publication-specific conversions before comparison in kg/ha. |
| `area_ha`, `production_reported`, `production_t` | Observed harvest statistics for audit. Current-season quantities are outside the model inputs. |
| `estimate_status`, `status_eligible` | Source version information. Historical archive records carry a separate tag; recent unspecified-version rows remain outside the fit. |
| `duplicate_key`, `metric_target_available`, `geography_comparable`, `model_eligible` | Explicit checks governing modelling eligibility. Keep all records in the master, including real zero yields. |
| `stage`, `issue_date`, `weather_start`, `observed_through` | Fixed calendar scenario and observation limits. In-season features stop seven days before the issue date. |
| `lag2_yield_kg_ha` | Archived yield two crop years back, subject to the assumed two-year publication lag. |
| `rolling3_yield_kg_ha`, `rolling5_yield_kg_ha` | Mean over exact crop-year offsets 2–4 and 2–6, requiring two and three nonmissing observations respectively. |
| `weather_rain_mm`, `weather_wet_days`, `weather_longest_dry_days`, `weather_longest_wet_days` | Window total, days at or above 1 mm and longest consecutive dry and wet periods. |
| `weather_tmin_c`, `weather_tmax_c`, `weather_peak_tmax_c` | Window means of daily minimum and maximum, and highest daily maximum. |
| `weather_rain_mm_anomaly`, `weather_tmax_c_anomaly` | Difference from the expanding same-window district mean using earlier years only, with eight prior windows required. |

## Stage assumptions

- The calendar comes from published crop-season windows. Stages use fixed dates as proxies for farm phenology. For example, the Kharif maize pilot issues on May 1, July 15, August 10 and August 31. The latest weather used for those last three dates ends July 8, August 3 and August 24. Rabi dates vary by crop and may cross into the next calendar year.
- The pre-sowing model uses historical yield features and key identifiers. Other stages use archived daily observations inside their defined windows. No archived weather forecasts were joined. The seven-day buffer is an explicit hindcast assumption. Operational use requires verified release timestamps or observed feeds with archived forecast vintages.
- Weather means weight grid cells by geographic overlap. Each accepted day has at least half of the district polygon covered by finite readings for each variable. To enable comparisons across stages on the same rows, the training panel retains district-crop-years with complete inputs across the three in-season weather windows. Inference can expose earlier stages when later observations have yet to arrive.
- Eight parent/successor district labels remain in the master and are outside the pilot fits. Historical crosswalks need comparable taluk or geographic intersection data before those districts can be added reliably.

Calendar sources. [State crop calendar, pp. 25–26](https://slbckarnataka.com/UserFiles/slbc/167th%20SLBC%20Meeting%20Proceedings.pdf#page=25) · [ICAR district contingency plans](https://icar-crida.res.in/CP/Karnataka/UAS%2C%20Dharward/KA7-Dharwad%203.2.2011.pdf) · [UAS agro-climatic zones](https://www.uasbangalore.edu.in/en/agro-climatic-zones-karnataka/)

## Model selection and verification

Use chronological expanding and rolling folds with an embargo consistent with the two-year label lag. Fit imputation, scaling and categorical encoding inside each fit. Compare individual, unified, category, pooled-plus-residual hybrid and ensemble architectures with historical baselines on common eligible crop-season rows. Choose using validation macro crop-season WAPE, then apply the frozen candidate to held-out years. Keep calibration years separate and evaluate nominal 80% empirical intervals by measured coverage and width. Year grouping and district dependence limit exchangeability and uncertainty claims. Quick mode covers a subset of district holdouts and hyperparameter candidates.

The pilot uses crop-year starts 2021 and 2022 for retrospective testing. The old maize project already evaluated those years. The matched comparison also has different observation cutoffs and training spans. The 2023 and 2024 publication vintages are a separate external check with version status shown in the outputs. Use later independently finalized seasons for an untouched test.

Use `metadata.json` for the library version and feature contract. The runner writes the fitting and validation log, architecture and baseline comparisons, interval and subgroup scores, weather ablation and blocked permutation importance. The inference explanation reports how estimated yield changes when one input is replaced with its training median. This sensitivity describes model behavior under a conditional change.

## Deployment evidence

Confirm recent district/taluk yield labels and release dates, crop-specific phenology and physiological thresholds, irrigation status, and old-to-new boundary relationships. The pilot lacks field-level calibration and economic, irrigation-regime, pest, fertilizer, satellite crop-mask and real-time forecast evidence. The source register records investigated alternatives. A recommendation system would additionally require reviewed local agronomy, cost, water and market constraints. Monitoring, approval for farmer-facing release and automated retraining on reviewed releases remain deployment work.
