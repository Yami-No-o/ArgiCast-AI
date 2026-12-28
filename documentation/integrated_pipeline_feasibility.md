# ArgiCast AI — Technical Feasibility Assessment: Integrated Live-API Dual-Horizon Forecasting Architecture (Option C)

**Document Status:** Pre-Implementation Feasibility & Architecture Audit  
**Constraint Verified:** No existing models were retrained, modified, or overwritten during this assessment. All findings are derived from direct inspection of the serialized artifacts (`models/{weather,yield,price}/artifacts/`), processed datasets (`datasets/processed/`), and empirical read-only backtesting.

---

## Executive Summary

Transitioning ArgiCast AI from **Architecture B** (three independent historical-lookup modules) to an **Operational Integrated Pipeline (NOAA + Open-Meteo → Weather → Yield → Dual-Horizon 6-Month Wholesale Price)** is **partially feasible immediately using existing serialized artifacts**, provided that strict domain boundaries, explicit canonical mappings, scenario-based future arrivals, and honest recursive-horizon disclaimers are enforced.

**Four Critical Findings from Direct Code & Data Audit:**
1. **Crop Scope Bottleneck:** `Model_Yield` supports **58 crops**, whereas `Model_Price` supports only **7 commodities** (`Bengal Gram`, `Jowar`, `Maize`, `Mustard`, `Red gram/Arhar/Tur`, `Safflower`, `Wheat`). **Ragi** (used in the illustrative example) is supported in Stage 2 (`Model_Yield`) but **NOT** in Stage 3 (`Model_Price`) without new AGMARKNET data collection and Price model retraining.
2. **District Naming & Coverage Mismatch:** `Model_Yield` covers **31 Karnataka districts**, while `Model_Price` covers **19 districts (92 active APMCs)**. Nine overlapping districts use different spellings (`Mysore` vs `Mysuru`, `Bellary` vs `Ballari`, `Gulbarga` vs `Kalaburagi`, `Shimoga` vs `Shivamogga`, `Bijapur` vs `Vijayapura`, `Tumkur` vs `Tumakuru`, `Davangere` vs `Davanagere`, `Chikmagalur` vs `Chikkamagaluru`, `Bengaluru urban` vs `Bengaluru Urban`), requiring a verified canonical lookup table.
3. **Empirical 6-Month Recursive Price Error Triples:** A read-only recursive backtest of the existing Phase 1 Random Forest across **139 consecutive test series (`2025-04` to `2025-09`)** shows MAE rising from **₹173.52/q at $h=+1$ month** (beating Persistence `₹177.48`) to **₹535.24/q at $h=+6$ months** (worse than frozen Persistence `₹477.52`). Recursive 6-month forecasting is mechanically executable with the current artifact, but **cannot** be presented as having the same reliability as a 1-month or directly trained multi-horizon model.
4. **Climate Index Split Across Models:** `Model_Weather` requires **ONI + MEI.v2** (does **not** use RONI); `Model_Yield` uses **no ENSO features directly** (ENSO enters indirectly via Stage 1's weather forecast); `Model_Price` requires **ONI + RONI + DMI (IOD)** (does **not** use MEI.v2).

---

## Task 1 — Feature Compatibility Audit

All feature names, orders, and preprocessing steps were verified directly against `feature_schema.json`, `common_xgboost.joblib`, `crop_specific_models.joblib`, and `random_forest_model.joblib`.

### 1.1 Stage 1 — `Model_Weather` (3 XGBoost Models, 24 Features)

| Model | Required Feature(s) | Current Data Source | Historical Availability | Future Availability | Construction Method | Usable by Existing Model? | Retraining Needed? |
|---|---|---|---|---|---|---|---|
| Weather (x3) | `month_sin`, `month_cos` (2) | Calendar month $T$ | 100% | Deterministic (known forever) | $\sin/\cos(2\pi \cdot m / 12)$ | Yes | No |
| Weather (x3) | `rainfall_lag{1,2,3,12}`, `max_temp_lag{1,2,3,12}`, `min_temp_lag{1,2,3,12}` (12) | IMD NetCDF (1990–2025) | 1990-01 to 2025-12 | Open-Meteo Archive (2026-01 to yesterday) + recursive predictions for future months | Stitch Open-Meteo monthly Karnataka averages after 2025-12; shift lags | Yes (caveat: Open-Meteo vs IMD minor sensor bias) | No (optional bias calibration) |
| Weather (x3) | `temp_range_lag1`, `{rainfall,max_temp,min_temp}_roll3_mean` (4) | Derived from weather lags | 1990-04 to 2025-12 | Derived from stitched Open-Meteo + recursive buffer | Exact formulas in `models/weather/src/features.py` | Yes | No |
| Weather (x3) | `oni_lag{1,2,3,6}` (4) | NOAA `oni.csv` | 1950 to 2025-12 | NOAA PSL live `oni.data` (~1–2 mo publication lag; carry-forward/persistence for future steps) | Fetch live NOAA ONI; shift lags | Yes | No |
| Weather (x3) | `mei_v2_lag{1,3}` (2) | NOAA `meiv2.csv` | 1979 to 2025-12 | NOAA PSL live `meiv2.data` (~1–2 mo publication lag; carry-forward for future steps) | Fetch live NOAA MEI.v2; shift lags | Yes | No |
| Weather (x3) | **NOAA RONI** *(proposed)* | Not in Weather schema | 1950 to 2026-10 | NOAA PSL live `roni.data` | **Not accepted** by existing 24-feature Weather models | **No** | **Yes** (if RONI is added to Weather) |

### 1.2 Stage 2 — `Model_Yield` (Track A Hybrid XGBoost: 17 Numeric + 3 Categoricals = 105 Common Features)

| Model | Required Feature(s) | Current Data Source | Historical Availability | Future Availability | Construction Method | Usable by Existing Model? | Retraining Needed? |
|---|---|---|---|---|---|---|---|
| Yield (Hybrid) | `prev_year_yield`, `lag2_yield`, `prev_year_area_ha`, `yield_trend_1yr` (4) | `yield_features.csv` | **1997–98 to 2022–23 only** (stops 2022–23) | **Unavailable in official CSV for 2023–2027** | User/farmer-supplied recent yield & area, OR explicit carry-forward from 2022–23 (labelled as stale assumption) | Yes | No |
| Yield (Hybrid) | `hist_yield_mean_3yr`, `hist_yield_mean_all`, `hist_yield_std_all`, `crop_hist_mean_yield`, `district_crop_rel_yield` (5) | `yield_features.csv` | 1997–2022 | Recomputed dynamically from historical table + user's recent yields | Expanding mean/std over past years up to $Y-1$ | Yes | No |
| Yield (Hybrid) | `season_rain_mm`, `season_tmax_mean_c`, `season_tmin_mean_c`, `season_tmean_c` (4) | Seasonal IMD aggregation | 1997–2022 | Observed season-to-date (Open-Meteo) + recursive `Model_Weather` monthly forecasts for remaining season months | Sum monthly rainfall; average monthly tmax/tmin/tmean across season window (JJAS / ONDJF / MAM / Jun–May) | Yes (state-wide Weather → district proxy caveat) | No |
| Yield (Hybrid) | `season_rainy_days` (1) | Daily IMD count ($\ge 2.5\text{ mm/day}$) | 1997–2022 | Open-Meteo daily for past/next 16 days; **unavailable directly from monthly `Model_Weather`** | Empirical regression/ratio from predicted monthly `rainfall_mm` + calendar month climatology (must be labelled estimated) | Yes (estimated) | No |
| Yield (Hybrid) | `season_rain_anom_mm`, `season_rain_anom_z`, `season_temp_anom_c` (3) | Deviation from 1997–2022 seasonal mean/std | 1997–2022 | Computed against locked historical seasonal climatology | `(season_rain - clim_mean)`, `(season_rain - clim_mean)/clim_std`, `(season_tmean - clim_tmean)` | Yes | No |
| Yield (Hybrid) | `crop`, `district`, `season` (one-hot) | User selection | 58 crops × 31 districts × 4 seasons | User-selected (must map canonical district & crop names) | One-hot reindexed to `common_bundle["features"]` / `cs_models[crop]["features"]` | Yes | No |
| Yield (Hybrid) | **ENSO indices** *(mentioned in prompt)* | Not in Yield schema | N/A | Enters **indirectly** via Stage 1 Weather forecast | Not passed as direct column to Hybrid XGBoost | **No (indirect only)** | **Yes** (only if direct ENSO columns desired) |

### 1.3 Stage 3 — `Model_Price` (Phase 1 Random Forest, 52 Features, $\Delta P$ Target)

| Model | Required Feature(s) | Current Data Source | Historical Availability | Future Availability | Construction Method | Usable by Existing Model? | Retraining Needed? |
|---|---|---|---|---|---|---|---|
| Price (P1 RF) | `price_t`, `price_lag{1,2,3,6,12}`, `price_roll_mean_{3m,6m,12m}`, `price_roll_std_3m`, `price_pct_change_1m`, `price_spread_t` (12) | `price_training_dataset.csv` | 2021-01 to 2026-01 | Step $h=1$: latest observed or farmer-entered `price_t`; Steps $h=2..6$: **recursively updated** using prior $\hat{P}$ (`price_spread_t` held at seasonal/recent baseline) | Maintain 12-month rolling price buffer; append $\hat{P}_{t+h}$ each step | Yes (recursive error accumulates) | Recommended for direct $h=2..6$ |
| Price (P1 RF) | `arrivals_t`, `arrivals_lag1`, `arrivals_roll_mean_3m` (3) | AGMARKNET monthly arrivals | 2021-01 to 2025-12 | **Unavailable for future months** | User-supplied, seasonal climatology by `(commodity, apmc, month)`, or explicit scenario (`Low -20%`, `Normal`, `High +20%`) | Yes (scenario-based) | No |
| Price (P1 RF) | `target_month`, `month_sin`, `month_cos`, `primary_season`, `target_ag_season` (5+) | Calendar date of step $h$ | 100% | Deterministic | Computed for each forecast month $T+h$ | Yes | No |
| Price (P1 RF) | `imd_rain_total_mm`, `imd_rain_lag{1,2}`, `imd_rain_3m_sum`, `imd_tmax_mean_c`, `imd_tmin_mean_c`, `imd_tmean_c`, `imd_diurnal_range_c`, `imd_rainy_days` (9) | Monthly IMD weather | 2021-01 to 2025-12 | Open-Meteo (recent) + Stage 1 `Model_Weather` recursive outputs (future months); `imd_rainy_days` estimated from monthly rain | Feed Stage 1 weather buffer into each step $h=1..6$ | Yes | No |
| Price (P1 RF) | `oni`, `roni`, `dmi`, `enso_intensity`, `oni_lag1`, `dmi_lag1`, `enso_phase` (7) | NOAA ENSO + HadISST DMI | 2021-01 to 2025-12 | NOAA PSL live ONI/RONI/DMI (~1–2 mo lag; persist latest observed value across future steps) | Fetch live NOAA; derive `enso_intensity = abs(oni)` and `enso_phase` (`El_Nino` if $\ge 0.5$, `La_Nina` if $\le -0.5$, else `Neutral`) | Yes | No |
| Price (P1 RF) | `district_yield_t_per_ha`, `state_yield_t_per_ha`, `state_production_tonnes` (3) | DES Yield (lagged) | Up to 2022–23 (carried forward in CSV) | **Forecast A:** Stage 2 predicted yield; **Forecast B:** Observed/user-provided harvested yield (or Stage 2 fallback); `state_production_tonnes` scaled via `yield × historical_area` | Inject Stage 2 / user yield into `district_yield_t_per_ha` and proportional `state_yield_t_per_ha` | Yes (**3.6% combined RF importance**) | Optional |
| Price (P1 RF) | `market_target_enc`, `commodity` (one-hot) | `train_val` smoothed encoding + 7 commodities | 7 commodities, 92 APMCs | Only supported for the **7 trained commodities** and **92 APMCs** (unknown APMC falls back to `global_mean`) | Exact Phase 1 `prepare_tabular_features` transform | Yes (7 crops only) | **Yes** for Ragi or any other crop |

---

## Task 2 — Temporal Compatibility & Dual-Horizon Mapping (Option C)

### 2.1 Mapping Agricultural Seasons to Monthly Weather
- **Kharif:** June–September (**JJAS**, 4 months) → Typical harvest: **October**.
- **Rabi:** October–February (**ONDJF**, 5 months) → Typical harvest: **March**.
- **Summer:** March–May (**MAM**, 3 months) → Typical harvest: **May–June**.
- **Whole Year:** June–May (12 months).

### 2.2 Forecast A — Cultivation-Stage 6-Month Price Outlook
*Example: Maize (or supported crop), Mysuru, Cultivation = June 2027, Kharif season.*
1. **12-Month Historical Window:** June 2026 – May 2027 (Open-Meteo + NOAA + AGMARKNET/user price & arrivals).
2. **Stage 1 (Weather):** Starting from May 2027, run `Model_Weather` **recursively 4 steps** (Jun, Jul, Aug, Sep 2027) to construct the Kharif JJAS seasonal weather vector (and up to Dec 2027 = 7 steps to supply monthly weather to Stage 3).
3. **Stage 2 (Yield):** Feed JJAS predicted weather + farmer/historical prior yield into Hybrid XGBoost → **Predicted Kharif 2027 Yield (`t/ha`)**.
4. **Stage 3 (Price — 6 Consecutive Months: July–December 2027):**
   - Step $h=1$ (`Jul 2027`): uses `Jun 2027` observed/user price $P_t$, predicted yield, `Jun 2027` weather, and scenario/seasonal arrivals → $\hat{P}_{t+1}$.
   - Steps $h=2..6$ (`Aug..Dec 2027`): recursively feeds $\hat{P}_{t+h-1}$ into `price_t` and updates all 12 price lag/rolling features, uses recursive weather, keeps predicted yield fixed, and applies the chosen **arrivals scenario** (`Seasonal Normal`, `Low Supply -20%`, `High Supply +20%`, or user-entered).
   - **Label:** Explicitly badged as **"Early Cultivation-Stage Outlook (High Uncertainty — Recursive Weather + Predicted Yield + Recursive Price)"**.

### 2.3 Forecast B — Post-Harvest 6-Month Market Outlook
*Example: Same crop & district, Harvest = October 2027 → Forecast Period = November 2027 – April 2028.*
1. **Updated Inputs at October 2027:**
   - **Actual observed** JJAS monsoon weather from Open-Meteo (eliminating Stage 1 weather forecast error for the growing season!).
   - **Actual harvested yield** (user-entered or official if available; if unavailable, falls back to Forecast A's predicted yield with an explicit `"Predicted Yield Fallback"` badge).
   - **Latest observed October 2027 wholesale modal price & arrivals** (eliminating 4 months of cultivation-to-harvest price drift!).
2. **Stage 3 (Price — 6 Consecutive Months: November 2027 – April 2028):**
   - Runs recursive 6-month Price RF from the fresh October 2027 origin, with recursive weather forecasts for `Nov 2027–Apr 2028` and explicitly labelled arrivals scenarios.
   - **Label:** Badged as **"Post-Harvest Market Outlook (Updated Actuals + Recursive 6-Month Price)"**.

### 2.4 Empirical Validation of Recursive 6-Month Price Forecasting (Existing Phase 1 RF)
We simulated strict leakage-free recursive 6-month forecasting on **139 continuous APMC–commodity series** in the untouched held-out test set (`2025-04` to `2025-09`), updating all price lags recursively and freezing arrivals at the origin month:

| Forecast Step | Recursive Phase 1 RF MAE (₹/q) | Recursive Phase 1 RF RMSE (₹/q) | Frozen Persistence MAE (₹/q) | Frozen Persistence RMSE (₹/q) | Assessment |
|---|---:|---:|---:|---:|---|
| **h = +1 month** | **173.52** | **253.29** | 177.48 | 256.90 | RF beats Persistence |
| **h = +2 months** | 294.55 | 495.26 | **281.72** | **489.82** | Error +70%; Persistence slightly better |
| **h = +3 months** | 373.14 | 583.80 | **346.74** | **569.47** | Error +115%; Persistence better |
| **h = +4 months** | **408.61** | **669.95** | 411.82 | 671.34 | RF marginally beats Persistence |
| **h = +5 months** | **466.72** | **834.38** | 471.92 | 847.45 | RF marginally beats Persistence |
| **h = +6 months** | 535.24 | 786.76 | **477.52** | **769.39** | Error >3× $h=+1$; Persistence clearly better |

**Conclusion:** Recursive 6-month forecasting works mechanically and stays bounded (no explosive divergence), **but MAE triples by month 6** and does not consistently beat frozen persistence beyond $h=+1$. For an academic/decision-support prototype, recursive 6-month trajectories are acceptable **only if** (a) accompanied by this empirical horizon-degradation disclaimer, (b) shown alongside Persistence, and (c) direct multi-horizon models ($h=1..6$) are documented as the required upgrade for production accuracy.

---

## Task 3 — Live API Integration Feasibility (NOAA & Open-Meteo)

### 3.1 Open-Meteo Weather Client
- **Endpoints (Free, No API Key Required):**
  - Historical Reanalysis (up to ~5 days ago): `https://archive-api.open-meteo.com/v1/archive`
  - Recent + Short-Range Forecast (past 92 days + next 16 days): `https://api.open-meteo.com/v1/forecast`
- **Variables:** `daily=precipitation_sum,temperature_2m_max,temperature_2m_min` (`timezone=Asia/Kolkata`).
- **Spatial Resolution & Aggregation:**
  - Open-Meteo ERA5-Land/IFS resolution is ~9–11 km (`~0.1°`), finer than IMD (`0.25°` / `1.0°`).
  - Query a fixed set of **10–15 stratified Karnataka representative coordinates** (covering Coastal, Malnad, North Interior, South Interior) with area weights, OR query the selected **district centroid** for Stage 2 district-specific weather.
- **Temporal Resolution:** Daily → aggregated to monthly sum (`rainfall_mm`), monthly mean (`max_temp_c`, `min_temp_c`), and rainy days ($\ge 2.5\text{ mm/day}$).
- **Important Sensor Bias Caveat:** ERA5/Open-Meteo rainfall can differ systematically from IMD rain-gauge grids during extreme monsoon months; optional monthly bias correction against 2020–2025 IMD overlap should be documented.

### 3.2 NOAA PSL Climate Indices Client
- **Endpoints (Public Plain-Text Monthly Tables, No API Key):**
  - ONI: `https://psl.noaa.gov/data/correlation/oni.data`
  - RONI: `https://psl.noaa.gov/data/correlation/roni.data`
  - MEI.v2: `https://psl.noaa.gov/data/correlation/meiv2.data`
  - DMI (IOD): `https://psl.noaa.gov/data/correlation/dmi.had.long.data`
- **Temporal Resolution & Lag:** Monthly; published with a **1–2 month operational lag**. Missing trailing months are encoded as `-99.9` / `-999` / `-9999`.
- **Missing-Data Handling:** Strip sentinel values $\le -9.9$; for the 1–2 trailing unpublished months, apply last-observation-carried-forward (LOCF) with an explicit UI freshness badge (e.g., `"NOAA ONI as of YYYY-MM"`).

### 3.3 Caching & Fallback Strategy
- **Disk + In-Memory TTL Cache (`backend/cache/`):** 6-hour TTL for Open-Meteo, 24-hour TTL for NOAA PSL.
- **Offline / API-Failure Fallback:** Automatically fall back to the latest local cached JSON/CSV (`karnataka_monthly_weather.csv` + `datasets/raw/ENSO_IOD/*.csv`) and return `data_freshness: "cached_fallback"` in the API payload so the UI never silently pretends stale data is live.

---

## Task 4 — Data & Model Limitations (Honest Audit)

1. **Dataset Coverage Gaps:**
   - Official Karnataka Yield records end at **2022–23** (3–4 year gap to 2026–27).
   - AGMARKNET Price records end at **2026-01** (live AGMARKNET scraping is fragile/rate-limited; current prices for 2026–27 must be user-entered or sourced from an updated CSV/API).
   - **No future data exists for 2027:** Forecasting June 2027 or October 2027 today (in 2026) requires either (a) **scenario/simulation mode** where the user supplies expected cultivation-time baseline price/yield, OR (b) anchoring operational forecasts to the **current calendar date**.
2. **Crop Mapping Limitation (7 vs 58 Crops):**
   - Only **7 crops** exist in both `Model_Yield` and `Model_Price`: `Gram` (`Bengal Gram(Gram)(Whole)`), `Jowar` (`Jowar(Sorghum)`), `Maize`, `Rapeseed &Mustard` (`Mustard`), `Arhar/Tur` (`Red gram/Arhar/Tur(whole)`), `Safflower`, and `Wheat`.
   - **51 other Yield crops (including Ragi, Rice, Onion, Sugarcane)** cannot enter Stage 3 (`Model_Price`) without new AGMARKNET data and retraining.
3. **District & APMC Mismatches:**
   - Only **19 of 31 Yield districts** have active APMCs in `Model_Price`, and **9 district names differ in spelling** (must be normalized via an explicit mapping dictionary).
4. **Spatial Scale Mismatch:**
   - `Model_Weather` predicts **Karnataka state-wide** averages, whereas `Model_Yield` is **district-level** and `Model_Price` is **APMC-level**.
5. **Compounding Error Propagation (Serial Chaining):**
   - Training inputs for Yield and Price were *observed* weather and *observed* yield. Passing *recursively predicted* weather → *predicted* yield → *recursively predicted* 6-month prices compounds variance across all three stages.
6. **Low Yield Sensitivity in Existing Price RF:**
   - `district_yield_t_per_ha` (`1.55%`), `state_yield_t_per_ha` (`1.26%`), and `state_production_tonnes` (`0.79%`) represent only **3.6% combined importance** in Phase 1 RF; short-term price lags (`59%`) dominate predictions.

---

## Task 5 — Recommended Phased Implementation Plan

> **Architecture Preservation Rule:** Keep the existing `/weather`, `/yield`, `/price`, and `/about` pages and their Architecture B independent endpoints **completely untouched** for academic evaluation and viva defense. Build the new Option C integrated workflow as an additional operational module (`/integrated` + `/api/integrated/*`).

1. **Phase 1 — Canonical Mapping & Schema Layer (`backend/utils/mappings.py`):**
   - Implement verified 7-crop Yield↔Price map, 19-district spelling normalizer, season-to-month definitions, and rainy-days estimator.
2. **Phase 2 — Live API Ingestion Clients (`backend/services/live_climate.py`):**
   - Implement Open-Meteo + NOAA PSL (ONI, RONI, MEI.v2, DMI) clients with 6h/24h caching, sentinel cleaning, and explicit `freshness` metadata.
3. **Phase 3 — Recursive Weather & Seasonal Aggregator (`backend/services/recursive_weather.py`):**
   - Stitch Open-Meteo + NOAA onto `karnataka_monthly_weather.csv`, run `WeatherPredictionService` recursively across the target growing season + 6-month price window, and compute the 8 Yield seasonal weather features.
4. **Phase 4 — Dynamic Yield Inference Wrapper (`backend/services/integrated_yield.py`):**
   - Construct all 17 Yield features dynamically from historical baselines + farmer-supplied `prev_year_yield`/`prev_year_area_ha` + Stage 1 seasonal weather, then call the existing Hybrid XGBoost router.
5. **Phase 5 — Dual-Horizon Recursive 6-Month Price Engine (`backend/services/integrated_price.py`):**
   - Implement **Forecast A (Cultivation-Stage: $t_{cult}+1 \dots t_{cult}+6$)** and **Forecast B (Post-Harvest: $t_{harv}+1 \dots t_{harv}+6$)** using the existing Phase 1 RF with recursive price-lag updates, Stage 2 predicted yield (Forecast A) or user/actual yield (Forecast B), and explicit arrivals scenarios (`Seasonal Normal`, `Low -20%`, `High +20%`, or `Custom`).
6. **Phase 6 — Integrated FastAPI Endpoints (`backend/routes/integrated.py`):**
   - `GET /api/integrated/metadata` (returns the 7 integrated crops, mapped districts, APMCs, and live API freshness).
   - `POST /api/integrated/forecast-a` (Cultivation-Stage Outlook).
   - `POST /api/integrated/forecast-b` (Post-Harvest Market Outlook).
   - `POST /api/integrated/compare` (runs both Forecast A & Forecast B for comparative trajectory visualization).
7. **Phase 7 — Integrated Dual-Horizon Frontend (`/integrated`):**
   - Two clearly separated tabs/panels (**Forecast A: Cultivation-Stage Outlook** & **Forecast B: Post-Harvest Market Outlook**) plus a **Comparative 6-Month Trajectory Chart** (Recharts) showing both curves, historical price reference, Persistence baseline, explicit data-provenance badges (*Historical Observed*, *Live API*, *Farmer-Provided*, *ML Predicted*, *Scenario Estimate*), and horizon uncertainty notes.
8. **Phase 8 — Verification & Documentation:**
   - End-to-end API + frontend tests across all 7 integrated crops, offline-fallback testing, and updated system documentation.

---

## Final Feasibility Conclusion & Decision Matrix

| Category | Exact Scope |
|---|---|
| **1. Implementable Immediately (Existing Artifacts, Zero Retraining)** | Full **Weather → Yield → Dual-Horizon 6-Month Price (Forecast A & B)** operational pipeline for the **7 overlapping commodities** across **19 mapped Karnataka districts / 92 APMCs**, using live Open-Meteo + NOAA (ONI, RONI, MEI.v2, DMI), farmer-editable baseline yield/price, scenario-based arrivals, and recursive 6-month Phase 1 RF forecasting (with honest uncertainty disclaimers). |
| **2. Requires Additional Data (Before Implementation)** | Supporting **Ragi** (or any of the other 51 Yield crops) in Stage 3 Price requires collecting monthly AGMARKNET wholesale price & arrivals CSVs for those commodities. Automatic current-month APMC price fetching for 2026–27 requires a live AGMARKNET/e-NAM data feed (otherwise user-entered). Official 2023–2025 Karnataka district crop yields require updated DES Karnataka releases. |
| **3. Requires Model Retraining** | (a) Adding **RONI** into `Model_Weather` (currently trained on ONI + MEI.v2); (b) Adding **direct ENSO columns** into `Model_Yield`; (c) Supporting **Ragi / additional crops** in `Model_Price`; (d) Training **direct multi-horizon Price models ($h=1..6$)** to reduce the $3\times$ recursive MAE growth measured at $h=+6$ months. |
| **4. Assumptions Requiring User Input / Approval** | (a) **Farmer-supplied or carried-forward** `prev_year_yield` & `prev_year_area_ha` (to bridge the 2022–23 official yield cutoff); (b) **Farmer-supplied or latest-available** current APMC modal price $P_t$; (c) **Future arrivals scenario** (`Seasonal Normal`, `Low -20%`, `High +20%`, or custom); (d) Confirming whether to launch Phase 1 with the **7 currently supported crops** (e.g., Maize, Jowar, Wheat, Gram, Tur, Safflower, Mustard) without retraining. |
| **5. Cannot Be Reliably Predicted Yet** | (a) Guaranteed 6-month-ahead wholesale prices for distant future years (e.g., 2027–2028) without live cultivation-time prices — these can only be run as **explicitly labelled scenario simulations**; (b) Sub-district/APMC-level extreme monsoon shocks from state-wide monthly weather averages; (c) Price forecasts for the 51 non-AGMARKNET crops (including Ragi) using current artifacts. |
