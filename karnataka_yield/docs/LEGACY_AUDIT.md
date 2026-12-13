# Legacy Karnataka maize model audit

Audit date: 12 December 2026. Coverage and scores were recalculated from the existing CSV exports. The legacy code, raw inputs and fitted models were inspected in place. No models were trained for this audit.

## What the baseline predicts

The target is district-level Kharif maize yield in tonnes per hectare. The estimate uses observed weather through 30 September of the crop-year start. A crop-year start of 2024 means the 2024–25 season. This is a retrospective end-of-monsoon estimate. A pre-sowing or early-season forecast requires a different feature set and evaluation cutoff.

The baseline is published as a fitted scikit-learn pipeline and as a static dashboard of stored predictions. The dashboard can display results for 2015–2018 validation, 2020–2022 testing and unverified estimates for 2023–24 and 2024–25. The latter two seasons have no observed labels in the legacy dataset. The 2025–26 estimate additionally requires the matching 2023–24 lagged yield. [Local model overview](../../Model_Yield/README.md) · [Dashboard files](../../Model_Yield/frontend/dist)

## Sources and coverage

| Source | Verified legacy coverage | Use and gap |
|---|---|---|
| Agricultural XLSX exports | Four workbooks labelled Kharif, Rabi, Summer and Whole Year. 80,583 crop slots across crop-year starts 1997–2022, with 33,178 cleaned targets. | Source workbook and row number are carried into the audit. Publication vintages, final/provisional flags, a license and authenticated source URLs are absent from the files. Labels after 2022–23, taluk-level observations, dates of sowing and harvest, variety, inputs and irrigation status require independent sources. |
| IMD daily rainfall | 1990–2025, 0.25° grid, mm/day, Karnataka extract. | Spatially area-weighted against district boundaries. Climate information for recent years exists even when yield labels are missing. The fixed Kharif window excludes October–May and ignores crop-specific phases. |
| IMD daily minimum and maximum temperature | 1990–2025, 1° grids, °C, Karnataka extracts. | Suitable for district averages at this resolution, with many districts sharing temperature cells. Coverage of precipitation, heat and water stress for other seasons still needs verification in a multi-season join. |
| NOAA ONI | Local CSV contains 924 monthly labels and 919 valid values, ending July 2026. The two centered three-month seasons used in maize are MJJ and JJA. | One feature value per year. Release timing and archive revisions can affect a realistic forecast. Other local ENSO and IOD files do not enter the baseline. |
| NWIC district geometry | 30 Karnataka shapes from the local archive in EPSG:7755. | Used for weather aggregation. The archive predates the full 31-district footprint in the yield file. Historical boundaries need their own crosswalk. |
| Soil references | ICRISAT 2011 district-level snapshot, Karnataka LRI portal map, and a ten-row village preview across two districts. | The 2011 atlas can support cross-sectional experiments after its availability date. Annual fertility changes and representative district-year observations remain unverified. |
| Monthly climate and market data | Local climate table contains one location code. Mandi reports describe markets and arrivals. | The location code lacks verified district correspondence in the legacy project. Market records remain separate from the crop-yield target. |

[Raw dataset inventory](../../datasets/README.md) · [Soil inventory](../../datasets/soil_karnataka/README.md) · [Original workbooks](../../datasets/raw/agricultural_yield) · [IMD files](../../datasets/raw/imd_karnataka) · [Local ENSO archives](../../datasets/raw/enso_iod)

| Workbook season label | Clean targets | Distinct source crop labels | District labels |
|---|---:|---:|---:|
| Kharif | 12,835 | 32 | 31 |
| Rabi | 8,623 | 25 | 31 |
| Summer | 4,199 | 18 | 31 |
| Whole Year | 7,521 | 34 | 31 |
| All labels | 33,178 | 61 | 31 |

There are 109 source crop–season–unit groups and 2,879 district–crop–season–unit groups. These are counts of observations with a valid target, before any climate join, availability checks or boundary harmonization. Raw labels include processed products, aliases and aggregates such as Other Kharif pulses. In particular, Whole Year is an annual reporting label. One district–crop–year combination already overlaps exactly with a named-season label, even before harmonizing crop aliases. Keep annual production and named-season prediction tasks distinct. Do not sum separate archive versions for the same agricultural period.

The crop table counts legacy train, validation and test candidate labels using the maize split windows for reference. Actual usable training counts depend on new split boundaries and feature eligibility. As a rough capacity check, 34 named-season, mass-unit groups have at least 10 initial training districts, 10 training years and 30 labels in each of those historical validation and test periods. They include rice in three seasons, maize in three seasons, Kharif and Rabi jowar, Kharif ragi, Kharif groundnut, Kharif pigeon pea, Rabi chickpea, Kharif soybean and Rabi wheat. That screen only prioritizes investigation. Some groups are aggregates or may have insufficient climate and boundary coverage.

[Crop-season availability CSV](legacy_crop_season_availability.csv) · [District-crop-season availability CSV](legacy_crop_season_district_availability.csv) · [Clean target export](../../Model_Yield/outputs/yield_clean.csv)

## Cleaning and unit checks

The parser reads each workbook's crop-specific area, production and yield triplet, carries forward grouped district and state labels, verifies the two consecutive years and retains source row provenance. The audit found 47,405 entirely blank slots, zero flagged invalid nonblank keys or measures, zero duplicate or conflicting nonblank rows and zero production-to-yield mismatches at the legacy reporting tolerance. The cleaned records have no missing area or yield values. A total of 171 have missing production. All 33,178 targets are reported values. The code can derive yield from production divided by area when both are valid, but the shipped export did not need to. There are 280 exact-zero targets. Preserve them for investigation and define MAPE over nonzero targets.

Exactly 31,547 rows report t/ha, which converts to kg/ha by multiplying by 1,000. Another 913 report bales/ha for cotton lint and mesta, and 718 report nuts/ha for coconut. Mass conversion needs documented commodity- and source-specific factors for bales, and reliable mass per nut for coconut. Retain these rows and their original units in the master inventory. Current yield, production and area can be used for label checks, while current-season production and harvested area must stay out of forecast predictors.

The maize weather preparation uses district intersections with the IMD grid in a projected CRS. Each accepted season has all 122 June–September days represented by finite grid cells covering at least 50% of its district area per day. Rainfall below 1 mm on the district-weighted series defines a dry day. The atlas soils and irrigation indicators were excluded from the final rainfall model. [Preparation code](../../Model_Yield/prepare.py) · [Weather feature code](../../Model_Yield/features.py) · [Join audit](../../Model_Yield/outputs/maize_join_audit.csv)

## Model, selection and measured results

The eligible panel uses 461 of 692 cleaned Kharif maize labels across 21 districts. The code omits four parent–child district boundary groups, Bengaluru Rural/Ramanagara, Kolar/Chikkaballapura, Kalaburagi/Yadgir and Ballari/Vijayanagara. Dakshina Kannada and Udupi also fall below the requirement of ten maize labels during the initial training window. Candidate district selection uses training-era counts. The final district encoder rejects unknown names. Spatial holdout performance is unmeasured.

The predictor uses district, mean daily minimum and maximum temperature, the average of MJJ and JJA ONI, June–July rainfall, August–September rainfall, the longest dry spell, and observed yield from exactly two crop years earlier. The older baseline substitutes a single June–September rainfall total for the two bins and dry spell. Numeric variables pass through training-fitted median imputation and scaling. District is one-hot encoded. Seven training records have missing lagged yield. Validation and test lags are complete.

The initial fit uses crop-year starts 1999–2013 (314 rows), validation uses 2015–2018 (84), and test uses 2020–2022 (63). The control years 2014 and 2019 permit the assumed two-year lag. The final model refits on training and validation labels. The same chronological rows are used for each algorithm. Ridge tests alpha from 0.1 to 100 over five values. Random Forest tests depths 3, 6 and 10 and minimum leaves 3 and 8 with 150 trees. XGBoost tests 80 or 160 rounds, depth 2 or 3, learning rates 0.03 and 0.08, and fixed 0.8 row and column subsampling, L2 of 2 and minimum child weight of 5. Both tree families use random seed 42. Validation MAE selects the model and validation RMSE breaks ties.

| Rainfall-timing method | Validation MAE (kg/ha) | Test MAE (kg/ha) | Test RMSE (kg/ha) | Test R² |
|---|---:|---:|---:|---:|
| District historical median | 1,009.52 | 873.57 | 1,181.41 | −0.11428 |
| Two-year persistence | 1,213.45 | 852.86 | 1,117.78 | 0.00252 |
| Ridge | 1,063.96 | 596.74 | 906.69 | 0.34369 |
| Random Forest | 1,073.81 | 750.69 | 1,026.22 | 0.15925 |
| XGBoost | 1,036.97 | 678.12 | 944.19 | 0.28829 |

XGBoost won validation among the three fitted candidates. The district historical median had lower MAE on validation. Ridge had the lowest MAE in each of the three inspected test years. XGBoost with total monsoon rainfall scored 702.88 kg/ha test MAE. Rainfall timing reduced that to 678.12 kg/ha, a 3.5% reduction, on the same three test years. The already inspected seasons are retrospective comparison years for later modeling decisions. In 2020–21 the updated model estimated 3,945.74 kg/ha for Bagalkot, with 4,500 kg/ha recorded. Across all 63 held-out rows, XGBoost mean predicted-minus-recorded bias was −178.56 kg/ha. The soil snapshot experiment improved validation MAE in two of four evaluated years, supporting continued investigation without inclusion in the deployed legacy baseline.

[Training code](../../Model_Yield/train_colab.py) · [Timing experiment code](../../Model_Yield/build_weather_experiment.py) · [Tuning trials](../../Model_Yield/weather_results/rain_timing/yield_tuning.csv) · [All timing evaluation predictions](../../Model_Yield/weather_results/rain_timing/yield_predictions.csv) · [Test-year results](../../Model_Yield/weather_results/rain_timing/yield_test_metrics_by_year.csv) · [Legacy handoff report](../../ArgiCast-AI/models/yield/evaluation/MODEL_REPORT.md)

## Risks to address in the multi-crop system

| Risk | Evidence and treatment |
|---|---|
| Availability leakage | Record each feature's observation end date, release date and vintage. The audited model uses archival IMD/ONI and assumes a two-year release lag for yield. The latest release might revise previously observed years. Hold pre-sowing features to the information cutoff, and use vintage-appropriate data or clearly label retrospective evaluation. |
| Overstated sample size | Many district rows share reporting years, weather cells and ONI. Treat years as temporal blocks. Report district and year spread. Add grouped spatial holdouts, and keep the final year outside model and feature selection. Use proximity or regional grouping where grid cells overlap. |
| Weak or ambiguous baselines | The best fitted model did not beat the district median on validation MAE. Add trend-aware, last-known and rolling median baselines across crop and season. Choose a model per eligible crop using chronological validation evidence and publish macro and crop-level errors. |
| Leakage between same-year records | Use time-ordered joins within stable district, crop and season keys. Leave out current harvest area, realized production and target-derived values. Keep near-duplicates across annual and seasonal sources out of simultaneous validation and training. |
| Boundary drift | Maintain versioned district/taluk codes and explicit parent or child crosswalks. Aggregate matched production and area before calculating yield. Report incomplete or noncomparable areas separately. Precise spatial allocation needs supporting data. |
| Data and feature gaps | Crop and district sample counts show coverage only. Crop-specific sowing/harvest windows, rainfed/irrigated strata, contemporary soil, water, pests, and crop masks for satellite summaries remain incomplete. Validate agricultural thresholds and release calendars before adding mechanisms or farmer advice. |
| Uncertainty and actionability | The baseline has no intervals, coverage evaluation, out-of-distribution flag or causal attribution. Calibrate prediction intervals on historical year blocks and evaluate coverage by crop, district and stage. District averages need independent field-level evidence before farm-specific interpretation. |
| Portability and operations | The legacy Colab pickle required a compatibility workaround in one Windows inference run. Prefer stable model export alongside pinned preprocessing dependencies and check numerical parity. A dashboard rendering stored estimates does not exercise production inference, input validation, live data updating or monitoring. |

The project is a reproducible historical maize benchmark with a usable inference artifact and dashboard. A statewide research system requires representative target coverage across crops and regions, independently verified data provenance, genuine temporal and geographic tests, and calibrated uncertainty before its performance supports farmer use.
