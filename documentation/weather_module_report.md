# ArgiCast AI — Weather Prediction Module Completion Report

**Module Owner:** Arya  
**Project Architecture:** Architecture B (Three Independent Parallel ML Modules: Weather, Crop Yield, Commodity Price)  
**Target Region:** Karnataka, India  
**Forecasting Task:** Operational One-Month-Ahead Monthly Weather Forecasting  

---

## 1. Datasets Used

All raw datasets were preserved untouched in `datasets/raw/`:

| Dataset | Source Path | Format & Resolution | Date Coverage | Units & Notes |
|---|---|---|---|---|
| **IMD Daily Rainfall** | `datasets/raw/IMD/IMD-Karnataka/Rainfall_imdweb_5ql0wWPb.nc` | NetCDF4 (`group="rain"`), 0.25° × 0.25° (`29 × 19` grid) | 1990-01-01 to 2025-12-31 (13,149 days) | `mm/day`, WGS 84 (`EPSG:4326`) |
| **IMD Daily Max Temp** | `datasets/raw/IMD/IMD-Karnataka/maxTemp_imdweb_r7fuxY68.nc` | NetCDF4 (`group="tmax"`), 1.0° × 1.0° (`8 × 5` grid) | 1990-01-01 to 2025-12-31 (13,149 days) | `°C`, WGS 84 (`EPSG:4326`) |
| **IMD Daily Min Temp** | `datasets/raw/IMD/IMD-Karnataka/minTemp_imdweb_HcRhUhjN.nc` | NetCDF4 (`group="tmin"`), 1.0° × 1.0° (`8 × 5` grid) | 1990-01-01 to 2025-12-31 (13,149 days) | `°C`, WGS 84 (`EPSG:4326`) |
| **India States Shapefile** | `datasets/raw/IMD/India Geodata/States/States.shp` | ESRI Shapefile (`EPSG:4326`) | Static boundary | Filtered on `ST_NM == "Karnataka"`; exported to `datasets/processed/weather/karnataka_boundary.geojson` |
| **NOAA ONI (ENSO)** | `datasets/raw/ENSO_IOD/oni.csv` | Monthly CSV (NOAA PSL / CPC) | 1990-01 to 2025-12 (432/432 valid) | 3-month running mean SST anomaly (°C) in Niño 3.4 region |
| **NOAA MEI.v2 (ENSO)** | `datasets/raw/ENSO_IOD/meiv2.csv` | Monthly CSV (NOAA PSL) | 1990-01 to 2025-12 (432/432 valid) | Standardized Multivariate ENSO Index v2 |

> **Key Data Validation Finding:** All three IMD NetCDF4 files store variables inside named HDF5/NetCDF4 subgroups (`rain`, `tmax`, `tmin`). Opening them with `xr.open_dataset(path)` without specifying `group=...` returns an empty dataset. This issue in the original `01_Data_Inspection.ipynb` (along with incorrect relative paths) was identified and fixed.

---

## 2. Preprocessing Decisions

Implemented in [preprocessing.py](file:///c:/Users/Arya%20Shetty/Desktop/AIML%20Lab%20EL%20Project/ArgiCast-AI/models/weather/src/preprocessing.py):

1. **Strict Karnataka Spatial Masking:** Although IMDWeb clipped downloads around Karnataka, the files still included valid neighboring-state/border cells outside the state polygon:
   - **Rainfall (0.25°):** 322 valid cells in file → **253 grid centers strictly inside Karnataka** (69 outside cells excluded).
   - **Max & Min Temp (1.0°):** 30 valid cells in file → **17 grid centers strictly inside Karnataka** (13 outside cells excluded).
2. **Area-Weighted Spatial Aggregation:** Because the rainfall grid (0.25°) and temperature grids (1.0°) have incompatible spatial resolutions, each variable was spatially aggregated independently across its Karnataka-masked cells using latitude-adjusted cosine weights (`cos(lat)` in radians) to account for meridian convergence.
3. **Missing-Value Investigation:** Inside the Karnataka polygon, all 253 rainfall cells and all 17 temperature cells had **0 missing cell-days (0.0000%)** across all 13,149 days. All NaNs in the raw NetCDF files were strictly spatial-mask NaNs outside the downloaded region. No artificial imputation or zero-filling was required.
4. **Temporal Aggregation (Daily → Monthly):**
   - `rainfall_mm`: **Monthly sum** of daily `mm/day` → `mm/month`.
   - `max_temp_c`: **Monthly mean** of daily maximum temperature → `°C`.
   - `min_temp_c`: **Monthly mean** of daily minimum temperature → `°C`.
5. **ENSO Integration:** Merged monthly NOAA `oni` and `mei_v2` (replacing sentinel missing codes `<= -9.9` with `NaN`). Note that `dmi.had.long.csv` (IOD) only starts in `1995-01` (372 months), so using `oni` and `mei_v2` preserved all **432 complete months (1990-01 to 2025-12)** with zero missing values.
6. **Cleaned Output:** Saved to [karnataka_monthly_weather.csv](file:///c:/Users/Arya%20Shetty/Desktop/AIML%20Lab%20EL%20Project/ArgiCast-AI/datasets/processed/weather/karnataka_monthly_weather.csv) (`432 rows × 8 columns`).

---

## 3. Exploratory Data Analysis (EDA) Findings

EDA plots are saved in `models/weather/evaluation/eda_*.png` and embedded in [01_Data_Inspection.ipynb](file:///c:/Users/Arya%20Shetty/Desktop/AIML%20Lab%20EL%20Project/ArgiCast-AI/01_Data_Inspection.ipynb):

- **Monthly Rainfall (`rainfall_mm`):** Mean = `90.94 mm/month`, median = `58.13 mm/month`, SD = `91.75 mm/month`, range = `0.00` to `361.26 mm/month`. Strongly right-skewed and dominated by the Southwest Monsoon (June–September) with a secondary Northeast Monsoon peak in October.
- **Monthly Mean Max Temperature (`max_temp_c`):** Mean = `31.30 °C`, SD = `2.58 °C`, range = `27.21 °C` to `37.86 °C`. Peaks sharply in pre-monsoon summer (April–May) and drops rapidly upon monsoon onset (June–August).
- **Monthly Mean Min Temperature (`min_temp_c`):** Mean = `20.01 °C`, SD = `2.34 °C`, range = `14.26 °C` to `24.21 °C`. Lowest in winter (December–January), highest in April–May, and exhibits a gentle upward multi-decadal drift.
- **ENSO Relationship:** Removing the monthly climatological cycle shows a modest negative correlation between ONI and rainfall anomalies (El Niño tends to be associated with below-normal rainfall, though correlation does not prove causation and individual monsoon months show high scatter) and a positive correlation between ONI and temperature anomalies.

---

## 4. Feature Engineering & Leakage Prevention

Implemented in [features.py](file:///c:/Users/Arya%20Shetty/Desktop/AIML%20Lab%20EL%20Project/ArgiCast-AI/models/weather/src/features.py):

- **Forecast Horizon:** **One-month-ahead operational forecast** — observations up to cutoff month `t = T - 1` predict weather in target month `T`.
- **Zero Future Leakage:** No contemporaneous target-month weather or ENSO values are used. All dynamic inputs are strictly lagged (`T - 1` or earlier). Only the cyclical calendar month (`month_sin`, `month_cos`) of target month `T` is deterministic and known in advance.
- **Sample Size After Lag Warm-Up:** Dropping the first 12 months (`1990-01` to `1990-12`) required for `lag12` yields **420 usable monthly observations (`1991-01` to `2025-12`)**.

### Final 24-Feature Set

| Group | Features | Rationale |
|---|---|---|
| **Cyclical Seasonality (2)** | `month_sin`, `month_cos` | Smoothly encodes the 12-month annual cycle (Dec → Jan continuity). |
| **Rainfall Lags (4)** | `rainfall_lag1`, `rainfall_lag2`, `rainfall_lag3`, `rainfall_lag12` | Captures short-term persistence and same-month-last-year seasonal anchor. |
| **Max Temp Lags (4)** | `max_temp_lag1`, `max_temp_lag2`, `max_temp_lag3`, `max_temp_lag12` | Captures thermal inertia and seasonal cycle. |
| **Min Temp Lags (4)** | `min_temp_lag1`, `min_temp_lag2`, `min_temp_lag3`, `min_temp_lag12` | Captures night-time thermal trend and seasonal cycle. |
| **Past-Only Derived (4)** | `temp_range_lag1`, `rainfall_roll3_mean`, `max_temp_roll3_mean`, `min_temp_roll3_mean` | Diurnal temperature range (cloud/moisture proxy) and 3-month trailing regime ending at `T - 1`. |
| **Lagged ENSO (6)** | `oni_lag1`, `oni_lag2`, `oni_lag3`, `oni_lag6`, `mei_v2_lag1`, `mei_v2_lag3` | Operational large-scale Pacific climate forcing known at forecast cutoff. |

---

## 5. Chronological Split, Baselines & Algorithms Compared

- **Strict Chronological Split (no shuffling):**
  - **Training Set (70%):** 294 months (`1991-01` to `2015-06`)
  - **Validation Set (15%):** 63 months (`2015-07` to `2020-09`)
  - **Untouched Test Set (15%):** 63 months (`2020-10` to `2025-12`)
- **Baselines:**
  1. **Persistence Baseline:** $\hat{y}_T = y_{T-1}$
  2. **Monthly Climatology Baseline:** $\hat{y}_T = \bar{y}_{\text{month}(T)}$ computed strictly on the Training set.
- **Candidate ML Algorithms:**
  1. **Random Forest Regressor** (identity pass-through preprocessor)
  2. **XGBoost Regressor** (identity pass-through preprocessor)
  3. **Support Vector Regression (RBF SVR)** (`StandardScaler` fitted strictly inside each training fold/split)
- **Hyperparameter Tuning:** `GridSearchCV` with `TimeSeriesSplit(n_splits=5)` on the Training set only (scoring = `neg_root_mean_squared_error`). Rainfall predictions are clipped at `>= 0.0 mm/month` for physical validity.

---

## 6. Evaluation Metrics & Model Selection

Models were selected **separately for each target** strictly by lowest **Validation RMSE**. The Test set was evaluated once on the selected model only.

### A. Monthly Rainfall (`rainfall_mm`, units: `mm/month`)

| Model | Val MAE | Val RMSE | Val R² | Test MAE | Test RMSE | Test R² |
|---|---:|---:|---:|---:|---:|---:|
| Persistence Baseline | 43.40 | 64.37 | 0.530 | 65.68 | 92.91 | 0.161 |
| Climatology Baseline | 31.58 | 47.64 | 0.742 | 33.68 | 52.35 | 0.734 |
| Random Forest | 33.25 | 47.53 | 0.744 | — | — | — |
| **XGBoost (Selected)** | **34.63** | **47.09** | **0.748** | **37.80** | **55.54** | **0.700** |
| SVR (RBF) | 33.55 | 47.31 | 0.746 | — | — | — |

### B. Monthly Mean Max Temperature (`max_temp_c`, units: `°C`)

| Model | Val MAE | Val RMSE | Val R² | Test MAE | Test RMSE | Test R² |
|---|---:|---:|---:|---:|---:|---:|
| Persistence Baseline | 1.53 | 2.02 | 0.441 | 1.44 | 1.82 | 0.458 |
| Climatology Baseline | 0.74 | 0.92 | 0.884 | 0.62 | 0.84 | 0.884 |
| Random Forest | 0.72 | 0.90 | 0.890 | — | — | — |
| **XGBoost (Selected)** | **0.65** | **0.83** | **0.906** | **0.62** | **0.88** | **0.873** |
| SVR (RBF) | 0.74 | 0.90 | 0.888 | — | — | — |

### C. Monthly Mean Min Temperature (`min_temp_c`, units: `°C`)

| Model | Val MAE | Val RMSE | Val R² | Test MAE | Test RMSE | Test R² |
|---|---:|---:|---:|---:|---:|---:|
| Persistence Baseline | 1.24 | 1.55 | 0.554 | 1.14 | 1.49 | 0.500 |
| Climatology Baseline | 0.57 | 0.75 | 0.895 | 0.62 | 0.83 | 0.843 |
| Random Forest | 0.51 | 0.67 | 0.916 | — | — | — |
| **XGBoost (Selected)** | **0.47** | **0.60** | **0.933** | **0.50** | **0.69** | **0.891** |
| SVR (RBF) | 0.49 | 0.62 | 0.929 | — | — | — |

> **Important Note on R²:** High R² values (0.70–0.89 on Test) are substantially driven by strong annual seasonality in Karnataka's monsoon and temperature cycles. Comparing against the **Monthly Climatology Baseline** provides an honest assessment of true interannual forecasting skill beyond seasonality.

---

## 7. Selected Models & Serialized Artifacts

All artifacts are saved in `models/weather/artifacts/` and verified via fresh inference:

- `rainfall_model.pkl` & `rainfall_preprocessor.pkl` — **XGBoost** (`n_estimators=100, max_depth=3, learning_rate=0.03, subsample=0.8, colsample_bytree=0.8`)
- `max_temp_model.pkl` & `max_temp_preprocessor.pkl` — **XGBoost** (`n_estimators=100, max_depth=3, learning_rate=0.07, subsample=1.0, colsample_bytree=0.8`)
- `min_temp_model.pkl` & `min_temp_preprocessor.pkl` — **XGBoost** (`n_estimators=100, max_depth=3, learning_rate=0.07, subsample=0.8, colsample_bytree=0.8`)
- `weather_model_metadata.json` — Selected algorithms, date splits, units, and validation/test metrics.
- `feature_schema.json` — Exact 24-feature column order and required 12-month history schema.
- `evaluation_metrics.json` — Complete metrics across baselines, CV, train, validation, and test splits.

---

## 8. Limitations & Honest Assessment

1. **Rainfall Interannual Predictability:** While XGBoost outperforms Persistence dramatically (`55.54` vs `92.91 mm/month` Test RMSE) and slightly edges out Climatology on Validation (`47.09` vs `47.64 mm/month`), on the 2020–2025 Test set Climatology (`52.35 mm/month`) slightly outperforms XGBoost (`55.54 mm/month`) due to extreme localized monsoon anomalies in recent years that cannot be predicted purely from monthly state-wide lags and ENSO.
2. **Spatial Aggregation:** Averaging across all of Karnataka smooths out strong sub-regional contrasts (e.g., high-rainfall Coastal/Malnad districts vs. semi-arid North Interior Karnataka).
3. **Climate Non-Stationarity:** Minimum temperatures show a warming trend between the 1991–2015 training period and 2020–2025 test period; tree-based models cannot extrapolate beyond training-range maxima without periodic retraining.
4. **Excluded Climate Drivers:** The Indian Ocean Dipole (`dmi.had.long.csv`) was excluded to preserve the full 1990–2025 window (since DMI starts in 1995-01).

---

## 9. Remaining Tasks (Future Integration Phase)

- Integrate `backend/weather_service.py` into the shared FastAPI application alongside Anuranjan's Crop Yield service and Chethan's Price service.
- Connect the Next.js + Tailwind dashboard to the FastAPI `/api/weather/predict` endpoint.
- Optionally retrain on the full 1991–2025 history before production deployment (while keeping the locked 1991–2015 / 2015–2020 / 2020–2025 evaluation metrics for academic reporting).

---

## 10. Backend Integration Instructions

The ready-to-use inference service is implemented in [weather_service.py](file:///c:/Users/Arya%20Shetty/Desktop/AIML%20Lab%20EL%20Project/ArgiCast-AI/backend/weather_service.py).

### Python / FastAPI Usage

```python
from backend.weather_service import get_weather_service, WeatherPredictionError

weather_service = get_weather_service()

# Pass at least 12 consecutive monthly records ending at month T - 1
result = weather_service.predict_next_month(
    history=last_12_months_records,  # list[dict] or pd.DataFrame
    target_year=2026,
    target_month=1,
)
```

### Expected Input Schema (`history`: list of ≥ 12 consecutive monthly objects)

```json
{
  "target_year": 2026,
  "target_month": 1,
  "history": [
    {
      "date": "2025-01-01",
      "rainfall_mm": 0.45,
      "max_temp_c": 30.12,
      "min_temp_c": 16.40,
      "oni": -0.60,
      "mei_v2": -0.82
    }
  ]
}
```

### Returned Output Schema

```json
{
  "region": "Karnataka, India",
  "forecast_target": "2026-01",
  "forecast_horizon_months": 1,
  "predictions": {
    "rainfall_mm": { "value": 9.0, "units": "mm/month", "model": "XGBoost" },
    "max_temp_c": { "value": 30.22, "units": "°C", "model": "XGBoost" },
    "min_temp_c": { "value": 15.69, "units": "°C", "model": "XGBoost" }
  },
  "metadata": {
    "required_history_months": 12,
    "training_date_range": ["1991-01-01", "2015-06-01"]
  }
}
```
