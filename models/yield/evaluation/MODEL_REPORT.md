# IS3531A Model_Yield

Estimate Kharif maize yield in Karnataka, in tonnes per hectare, for an end-of-monsoon prediction. Under Architecture B, the inputs are observed IMD weather, observed ENSO and the district's historical yield. The model runs independently of Model_Weather and Model_Price.

## Dataset inventory and suitability

| Source | Contents and coverage | Use |
|---|---|---|
| Four agriculture workbooks | District × crop year rows, with crop triplets for area, production and yield. Kharif, Rabi, Summer and Whole Year, 1997–98 through 2022–23, 31 district labels | Observed outcomes and historical yield |
| NOAA ONI CSV | 924 monthly labels, 919 valid values spanning January 1950 to July 2026 | Primary ENSO feature. RONI, CENSO and MEI v2 are available for sensitivity checks. DMI describes the Indian Ocean Dipole |
| Three IMD NetCDF files | 13,149 daily dates per file, 1990–2025. Rainfall on a 0.25° grid in mm/day, minimum and maximum temperature on 1° grids in °C | District weather features |
| District boundaries | Survey of India NWIC layer in EPSG:7755. The downloaded layer contains 30 Karnataka shapes | Grid-to-district mapping |
| Monthly climate CSV | 372 rows, 1995–2025, one location code `IND.11517` | Held aside because the supplied files lack a verified district mapping for the code |
| Mandi exports and price references | Commodity arrival and prices or support-price information | Part of the shared project data |

The dataset is sufficient for a scoped lab comparison. The source contains 692 usable Kharif maize labels across 31 district names. The aligned panel uses 461 rows from 21 districts with adequate training-era coverage and no identified major split in the model window. The effective climate sample is small. For example, the 314 training rows contain only 15 distinct ENSO observations, and nearby districts can share IMD cells. Three test years can rank the candidates for this exercise, with substantial uncertainty about future seasons. Labels end in 2022–23. Testing operational forecasts would also require recent labels and release-date metadata.

Boundary layer and known splits. [NWIC district dataset](https://nwdp.nwic.gov.in/dataset/district-boundary) · [District formation history](https://www.nddb.coop/sites/default/files/pdfs/NDDB-Karnataka_10-March-2015.pdf#page=9) · [Vijayanagara split](https://www.flame.edu.in/in-the-media/what-is-in-a-name)

## Cleaning and feature construction

1. Keep the original XLSX, CSV and NetCDF files under [datasets/raw](../../../datasets/raw). The long-form source view retains file and row provenance. Fill grouped state and district labels down, remove ordinal prefixes, trim header labels, and parse two consecutive calendar years into a crop-year start. Use explicit district aliases when matching to the map.
2. The workbooks contain 80,583 possible crop slots, of which 47,405 have all three measures blank. Preserve these in the audit and exclude them from labelled data. The other 33,178 slots have a reported yield and area, including 171 without production. Keep those reported yields. The quality checks found zero duplicate keys with data, zero conflicting keys, zero flagged invalid keys or measures, and zero mismatches against production/area where both were reported, within 0.00501 units of rounding.
3. Check area > 0, production ≥ 0 and reported yield ≥ 0 wherever present. The parser retains a unique copy of an exact duplicate, excludes conflicting records and can derive a missing yield if valid area and production exist. This export uses several units. Cotton lint can be reported in bales per hectare and coconut in nuts per hectare. Restrict comparisons and models to the required units. For example, Bagalkot Kharif maize in 2020–21 reports 277,170 tonnes over 61,525 ha, which gives 4.505 t/ha before reporting to two decimal places.
4. Use June–September in the crop-year start as a common Kharif maize window, based on the Karnataka maize and monsoon calendars. For each grid, intersect grid cell footprints with district polygons and weight daily values by intersecting area. Require every day of the 122-day season to have at least half of the district's area represented by finite cells. Sum daily rainfall and average daily minimum and maximum temperatures. The threshold retains coverage for every candidate maize row, but coarse temperature cells are still a district-level approximation.
5. Convert out-of-range ONI values including source sentinels to missing. Average `MJJ` and `JJA` for the target year. The CSV timestamps identify centered three-month seasons. Both windows end by August, providing a buffer before the end-of-monsoon cutoff. Archival weather and index releases can be revised, so the exercise is a retrospective estimate with calendar cutoffs.
6. Exclude district groups affected by the Bengaluru Rural/Ramanagara, Kolar/Chikballapur, Gulbarga/Yadgir and Bellary/Vijayanagar splits. Require at least 10 available maize labels during training. Join observed yield from exactly two crop years earlier for the same district. This is a conservative publication-lag assumption because the workbooks have no release dates. Seven training rows lack the lag. Fit median imputation within the corresponding fitting period. Exclude current-year area and production from predictors.

Calendar sources. [Karnataka crop calendar](https://slbckarnataka.com/UserFiles/slbc/167th%20SLBC%20Meeting%20Proceedings.pdf#page=25) · [IMD Karnataka monsoon window](https://mausam.imd.gov.in/bengaluru/mcdata/press.pdf#page=5) · [NOAA ONI archive](https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/ensostuff/ONI_v5.php)

## Exploratory findings

The agriculture-wide figures describe the source. The climate figures use only initial training years. EDA images and tables are in [figures](figures).

| Figure | Observation |
|---|---|
| Missing values | About 46% of Kharif and 68% of Summer yield slots are blank. Much of this comes from the wide export, which reserves crop columns even when a district-year has no entry. A blank is an unknown yield. |
| Kharif crop distributions | For the most frequently reported crops in t/ha, median maize yield was 3.00 and median rice yield 2.60. Groundnut was 0.72, and several pulses or oilseeds fell around 0.51–0.55. Crop-specific targets make these distributions interpretable. |
| District maize distributions | For all 692 Kharif maize records, mean yield was 3.03 t/ha, SD 1.02 and range 0.65–7.60. District medians ranged from 1.89 in Bidar to 4.39 in Kodagu. Some districts contribute very few years. |
| Crop-year and season trends | Kharif district-median maize yield ranged from 2.00 t/ha in 2002 to 4.20 in 2017. Across all source years, Kharif, Rabi and Summer medians were 3.00, 3.00 and 3.10. Each trend is a district median with potentially changing coverage. |
| Outliers | A training-era Kharif maize IQR flag marked 18 observations in the full source using fences of 0.435 and 5.195 t/ha. The flagged source rows are available for review. Plausible extremes remain in the modelling data. |
| Climate distributions and scatterplots | Training rainfall was right-skewed, with a median of 466 mm, mean of 671 mm and range of 130–3,382 mm. Seasonal means of daily minimum and maximum temperature were about 21.0°C and 29.0°C. The plots show substantial yield variation at similar weather values. The ONI scatterplot aggregates yield by year. |
| Correlations | Training district-year Pearson correlations of yield were 0.37 with lagged yield, 0.25 with rain, −0.15 with minimum temperature, −0.30 with maximum temperature and −0.23 with ONI. These descriptive associations mix year and district effects and do not establish causation. |

## Evaluation design

Train on 1999–2013 (314 district-years), select hyperparameters and model by validation MAE on 2015–2018 (84), then refit on training plus validation for testing on 2020–2022 (63). The gaps in 2014 and 2019 allow for label publication lag. Keep districts from each year together. The rainfall-timing experiment replaces total monsoon rainfall with June–July and August–September totals and adds the longest consecutive spell with district-average rain below 1 mm/day.

Ridge minimizes squared error plus a squared-coefficient penalty. Its additive linear response and shrinkage suit small samples, but can miss threshold effects. Random Forest averages trees trained on resampled observations and feature subsets, allowing interactions while reducing variance. It needs enough observations to estimate stable splits. XGBoost adds regularized trees sequentially to reduce prediction loss. Shallow trees can capture rainfall thresholds and district interactions, while deeper ensembles can overfit a few unusual seasons. District is one-hot encoded and numeric preprocessing is fitted within the training period.

## Results for the rainfall-timing inputs

MAE is the mean absolute difference between observed and predicted yield. RMSE weights large misses more heavily. Both are in t/ha. R² compares squared error against predicting the evaluation set mean and can be negative.

| Method | Validation MAE | RMSE | R² | Test MAE | RMSE | R² |
|---|---:|---:|---:|---:|---:|---:|
| District historical median | 1.010 | 1.320 | 0.127 | 0.874 | 1.181 | −0.114 |
| Two-year persistence | 1.214 | 1.496 | −0.121 | 0.853 | 1.118 | 0.003 |
| Ridge | 1.064 | 1.380 | 0.047 | 0.597 | 0.907 | 0.344 |
| Random Forest | 1.074 | 1.383 | 0.042 | 0.751 | 1.026 | 0.159 |
| XGBoost | 1.037 | 1.339 | 0.102 | 0.678 | 0.944 | 0.288 |

XGBoost led the three trained candidates on validation MAE. The district median had the lowest validation MAE overall. Ridge led on test MAE. Adding rainfall timing reduced XGBoost validation MAE from 1.058 to 1.037 and test MAE from 0.703 to 0.678. The three test years had already been examined during the earlier experiment, so these gains need confirmation on later seasons.

## Paired soil experiment

The 2011 atlas supplies a single district snapshot. Both XGBoost variants trained on 2012–2013 and used the same 21 districts. One added soil pH, organic carbon and available phosphorus.

| Validation year | Rainfall model MAE | With soil MAE |
|---|---:|---:|
| 2015 | 0.8890 | 0.8433 |
| 2016 | 1.2846 | 1.2780 |
| 2017 | 1.5156 | 1.5203 |
| 2018 | 0.8039 | 0.8060 |
| Pooled | 1.1233 | 1.1119 |

Soil lowered pooled MAE by about 1%, with improvements in two of four years. The main model retains rainfall timing. The short training window and fixed soil snapshot limit this comparison.

## Reproduce the prediction demonstration

Download the [results ZIP](weather_results.zip) from this folder. In its rain_timing directory, yield_demo.json records the sample inputs, predicted yield and observed yield. The notebook reloads the fitted pipeline and checks that its prediction matches the original. The yield_predictions.csv file contains district-year predictions and residuals for all five methods.

[Executed rainfall experiment](https://colab.research.google.com/drive/1-5ZJd6TtbvD_UH9ABzLH-kV5-M4p6sbn) · [Executed soil experiment](https://colab.research.google.com/drive/1JTz4BQm8iDCaOb8eSR3clKuMGSLkEkL4)
