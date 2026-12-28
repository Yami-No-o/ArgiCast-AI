# Model_Yield — Technical Report & Academic Documentation

## 1. Problem Statement
Develop an independent, reproducible machine-learning system to predict **district-level agricultural crop yield (`tonnes/hectare`)** across Karnataka using historical agricultural records and growing-season IMD climate observations, comparing three XGBoost architectures under strict chronological evaluation.

## 2. Dataset Description & Inventory
- **Agricultural Source (`raw/raw/Agri/*.xlsx`):** 4 seasonal Excel reports (`Kharif`, `Rabi`, `Summer`, `WholeYear`), covering crop years `1997-1998` to `2022-2023` (26 crop years) across **31 Karnataka districts**.
- **Climate Source (`raw/raw/IMD-Karnataka/*.nc`):** Read-only NetCDF4 daily grids for Rainfall (`0.25°`, `mm/day`), $T_{\max}$ (`1.0°`, `°C`), and $T_{\min}$ (`1.0°`, `°C`) covering `1990-01-01` to `2025-12-31`.
- **Clean Analytical Dataset (`data/processed/yield_climate_clean.csv`):** **31,547 observations**, **58 crops** (all strictly in `Yield (Tonne/Hectare)`), **31 districts**.

## 3. Data Preprocessing
- **Unit Consistency:** `Coconut` (`Nuts/Hectare`), `Cotton(lint)` (`Bales/Hectare`), and `Mesta` (`Bales/Hectare`) were explicitly excluded and logged in `data/metadata/preprocessing_log.json` so all target values share identical units (`tonnes/hectare`).
- **Validation:** Verified `Production / Area` matches reported `Yield` within `0.005` tonnes/ha; 0 duplicate rows, 0 negative yields, 0 non-positive areas.
- **Seasonal Climate Alignment:**
  - *Kharif:* Jun–Sep (`JJAS`) monsoon rainfall, anomalies (vs `1997–2016` training climatology), temperature, and rainy days.
  - *Rabi:* Oct–Feb (`ONDJF`) seasonal climate.
  - *Summer:* Mar–May (`MAM`) seasonal climate.
  - *Whole Year:* Jun–May annual climate.

## 4. Feature Engineering (Zero Target Leakage)
- **Strictly Excluded:** Current-year `production_tonnes` and `area_hectare` (since $\text{Yield} = \text{Production}/\text{Area}$ mathematically leaks the target).
- **Historical Agricultural Features (strictly $< \text{start\_year}$):** `prev_year_yield`, `lag2_yield`, `prev_year_area_ha`, `yield_trend_1yr`, `hist_yield_mean_3yr`, `hist_yield_mean_all`, `hist_yield_std_all`, `crop_hist_mean_yield`, `district_crop_rel_yield`.
- **Seasonal Climate Features:** `season_rain_mm`, `season_tmax_mean_c`, `season_tmin_mean_c`, `season_tmean_c`, `season_rainy_days`, `season_rain_anom_mm`, `season_rain_anom_z`, `season_temp_anom_c`.

## 5. Three Modelling Architectures (XGBoost Regressor)
1. **Variant 1 — Common XGBoost:** Single unified model trained across all 58 crops and 31 districts with one-hot encoded `crop`, `district`, `season`. Learns cross-crop climate & historical-yield patterns.
2. **Variant 2 — Crop-Specific XGBoost:** Independent XGBoost models for the **39 / 54** crops with $\ge 100$ training and $\ge 15$ validation observations; remaining data-scarce crops fall back to Common XGBoost.
3. **Variant 3 — Hybrid XGBoost:** Uses Common XGBoost as default and routes a crop to its Crop-Specific model **only if** it strictly improved **Validation (`2017–2019`)** RMSE and MAE. Result: **17 Crop-Specific, 23 Common** (never using Test data for routing).

## 6. XGBoost Methodology & Training Strategy
- **Objective:** Squared error loss with L1 (`reg_alpha`) and L2 (`reg_lambda`) leaf regularization, row/column subsampling (`subsample`, `colsample_bytree`), and early stopping (`early_stopping_rounds=30–40`).
- **Chronological Splits (by `start_year`):**
  - **Train:** `<= 2016` (`22,474` rows, 20 crop years)
  - **Validation:** `2017–2019` (`4,089` rows, 3 crop years)
  - **Untouched Test:** `>= 2020` (`4,984` rows, 3 crop years)

## 7. Overall & Crop-Wise Results (Untouched Test Set, $n = 4,984$)

| Model | Test MAE (t/ha) | Test RMSE (t/ha) | Test R² | Test MAPE (%) | Train Time (s) |
|---|---:|---:|---:|---:|---:|
| Baseline: Persistence ($t-1$) | **0.7808** | **2.4230** | **0.9639** | **26.48** | 0.00 |
| Baseline: District Median ($\le 2019$) | 1.3262 | 3.2804 | 0.9338 | 41.05 | 0.00 |
| Variant 1: Common XGBoost | 0.9307 | 2.5912 | 0.9587 | 50.21 | 0.70 |
| Variant 2: Crop-Specific XGBoost | 0.9399 | 2.5365 | 0.9604 | 36.55 | 17.41 |
| **Variant 3: Hybrid XGBoost (Selected)** | **0.8585** | **2.4322** | **0.9636** | **37.83** | 18.11 |

- **Crop-Wise Highlights:** Hybrid XGBoost outperformed Common and Crop-Specific overall, and beat Persistence on high-volume crops such as **Maize** (`MAE 0.4481` vs `0.5102`), **Onion** (`MAE 2.4471` vs `2.6338`), **Sunflower** (`MAE 0.1949` vs `0.2322`), **Rice** (`RMSE 0.4712` vs `0.4978`), and **Potato** (`RMSE 2.5666` vs `2.6473`).

## 8. Feature Importance & Interpretability
- **Top SHAP Drivers:** `crop_Sugarcane` (`2.501`), `crop_hist_mean_yield` (`1.935`), `hist_yield_mean_3yr` (`0.704`), `prev_year_yield` (`0.514`), `hist_yield_mean_all` (`0.238`), `season_rain_mm` (`0.097`), `district_crop_rel_yield` (`0.096`), `season_tmax_mean_c` (`0.059`), `season_rainy_days` (`0.059`).
- **Association vs Causation:** SHAP values measure statistical contribution to predictions, not causal agronomic effects.

## 9. Final Model Selection & Limitations
- **Selected Architecture:** **Variant 3 — Hybrid XGBoost** (`models/hybrid/hybrid_router.joblib` + `models/common/` + `models/crop_specific/`). It achieves the lowest MAE (`0.8585 t/ha`) and RMSE (`2.4322 t/ha`) among all ML variants while preventing overfitting on data-scarce crops.
- **Limitations:** Statewide IMD climate aggregates do not capture micro-district rainfall variability; high-yield horticultural/plantation crops (`Sugarcane`, `Banana`, `Potato`, `Onion`) dominate aggregate RMSE (`tonnes/ha` scale differences); and irrigation/fertilizer/soil inputs are unavailable in the source data.

## 10. Viva Preparation Notes
- **Why exclude `production_tonnes` and `area_hectare`?** Because $\text{Yield} = \text{Production}/\text{Area}$ would trivially leak the target. Only `prev_year_area_ha` ($t-1$) is used.
- **Why did Hybrid beat both Common and Crop-Specific?** High-volume crops with distinct yield scales (e.g., Potato, Rice, Ragi, Cowpea) benefit from dedicated models, while lower-volume crops generalize better via shared patterns in the Common model.
- **Why is `R² = 0.9636` not called "96.36% accuracy"?** $R^2$ measures variance explained across crops ranging from `0.5 t/ha` (pulses) to `90+ t/ha` (Sugarcane), not per-crop accuracy; MAE and RMSE per crop are the true error metrics.
