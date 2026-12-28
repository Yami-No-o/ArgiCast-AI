"""
Generates the complete 24-section academic ML Jupyter Notebook
at ArgiCast-AI/01_Data_Inspection.ipynb using nbformat.
"""

from pathlib import Path
import nbformat as nbf

PROJECT_ROOT = Path(__file__).resolve().parents[3]
NOTEBOOK_PATH = PROJECT_ROOT / "01_Data_Inspection.ipynb"

nb = nbf.v4.new_notebook()
cells = []


def md(text: str):
    cells.append(nbf.v4.new_markdown_cell(text.strip()))


def code(text: str):
    cells.append(nbf.v4.new_code_cell(text.strip()))


# Title & Section 1
md("""
# ArgiCast AI — Weather Prediction Module (Karnataka)
**AIML Engineering Lab Project | Module Owner: Arya**

---

## 1. Project Objective

The objective of this module is to design, implement, evaluate, and serialize a reproducible, leakage-free **Machine Learning Weather Forecasting Pipeline** for **Karnataka, India**, as part of **ArgiCast AI**.

ArgiCast AI follows **Architecture B (Parallel Independent Models)**:
- **Weather Module (Arya):** Independently forecasts monthly Karnataka rainfall, maximum temperature, and minimum temperature.
- **Crop Yield Module (Anuranjan):** Independently models crop yield.
- **Price Module (Chethan):** Independently models agricultural commodity prices.

This notebook documents the complete end-to-end ML workflow for the Weather module — from raw NetCDF4 gridded meteorological inspection and Karnataka polygon masking to ENSO integration, feature engineering, chronological model training, evaluation, serialization, and backend inference verification.
""")

# Section 2
md("""
## 2. Problem Statement

Given historical Karnataka weather observations and large-scale Pacific climate indices (ENSO) available up to month $t$, predict the **one-month-ahead** ($T = t + 1$) state-wide monthly weather conditions for Karnataka:
1. **Monthly Accumulated Rainfall** (`rainfall_mm`, in `mm/month`)
2. **Monthly Mean Daily Maximum Temperature** (`max_temp_c`, in `°C`)
3. **Monthly Mean Daily Minimum Temperature** (`min_temp_c`, in `°C`)

This is formulated as **three separate supervised time-series regression problems** using strictly past observations (zero data leakage) and evaluated chronologically against both Persistence and Seasonal Climatology baselines.
""")

# Section 3
md("""
## 3. Dataset Description

All original datasets are stored untouched in `datasets/raw/`:

| Dataset | Path | Resolution / Frequency | Coverage | Units |
|---|---|---|---|---|
| **IMD Daily Rainfall** | `datasets/raw/IMD/IMD-Karnataka/Rainfall_imdweb_5ql0wWPb.nc` | 0.25° × 0.25° (`29 × 19` grid), Daily | 1990-01-01 to 2025-12-31 | `mm/day` |
| **IMD Daily Max Temp** | `datasets/raw/IMD/IMD-Karnataka/maxTemp_imdweb_r7fuxY68.nc` | 1.0° × 1.0° (`8 × 5` grid), Daily | 1990-01-01 to 2025-12-31 | `°C` |
| **IMD Daily Min Temp** | `datasets/raw/IMD/IMD-Karnataka/minTemp_imdweb_HcRhUhjN.nc` | 1.0° × 1.0° (`8 × 5` grid), Daily | 1990-01-01 to 2025-12-31 | `°C` |
| **India States Shapefile** | `datasets/raw/IMD/India Geodata/States/States.shp` | Vector polygon (`EPSG:4326`) | Static | `ST_NM == "Karnataka"` |
| **NOAA ONI (ENSO)** | `datasets/raw/ENSO_IOD/oni.csv` | Monthly | 1950–2026 (432/432 valid for 1990–2025) | °C SST anomaly |
| **NOAA MEI.v2 (ENSO)** | `datasets/raw/ENSO_IOD/meiv2.csv` | Monthly | 1979–2026 (432/432 valid for 1990–2025) | Standardized index |

> **Why Monthly Aggregation?** Rainfall (`0.25°`) and Temperature (`1.0°`) have incompatible spatial resolutions, and NOAA ENSO indices are published at monthly frequency. Spatially aggregating each grid independently over Karnataka and then aggregating daily observations to monthly frequency ensures a scientifically consistent, 432-month time series.
""")

# Section 4
md("""
## 4. Data Loading

> **Important Technical Fix:** The IMDWeb NetCDF4 files store variables inside named HDF5/NetCDF4 subgroups (`group="rain"`, `group="tmax"`, `group="tmin"`). Opening them with `xr.open_dataset(path)` without specifying `group=...` returns an empty dataset. Below we load each dataset from its verified path and subgroup.
""")

code("""
import json
import pickle
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import netCDF4 as nc
import numpy as np
import pandas as pd
import seaborn as sns
import xarray as xr
from shapely.geometry import Point

warnings.filterwarnings("ignore", category=UserWarning)
sns.set_theme(style="whitegrid", context="notebook")

PROJECT_ROOT = Path.cwd()
if (PROJECT_ROOT / "models" / "weather" / "src").exists():
    sys.path.insert(0, str(PROJECT_ROOT / "models" / "weather" / "src"))
    sys.path.insert(0, str(PROJECT_ROOT))
else:
    raise FileNotFoundError("Please run this notebook with ArgiCast-AI as the working directory.")

RAW_DIR = PROJECT_ROOT / "datasets" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "datasets" / "processed" / "weather"
ARTIFACTS_DIR = PROJECT_ROOT / "models" / "weather" / "artifacts"
EVAL_DIR = PROJECT_ROOT / "models" / "weather" / "evaluation"

rain_path = RAW_DIR / "IMD" / "IMD-Karnataka" / "Rainfall_imdweb_5ql0wWPb.nc"
tmax_path = RAW_DIR / "IMD" / "IMD-Karnataka" / "maxTemp_imdweb_r7fuxY68.nc"
tmin_path = RAW_DIR / "IMD" / "IMD-Karnataka" / "minTemp_imdweb_HcRhUhjN.nc"
states_shp = RAW_DIR / "IMD" / "India Geodata" / "States" / "States.shp"

ds_rain = xr.open_dataset(rain_path, group="rain")
ds_tmax = xr.open_dataset(tmax_path, group="tmax")
ds_tmin = xr.open_dataset(tmin_path, group="tmin")
states_gdf = gpd.read_file(states_shp).to_crs("EPSG:4326")
karnataka_gdf = states_gdf[states_gdf["ST_NM"] == "Karnataka"].copy()

print("Loaded all 3 NetCDF4 datasets and Karnataka boundary successfully.")
print(f"Karnataka polygon bounds (lon_min, lat_min, lon_max, lat_max): {np.round(karnataka_gdf.total_bounds, 3)}")
""")

# Section 5
md("""
## 5. Data Inspection

We verify variable names, units, dimensions, CRS, date coverage, value ranges, and missing-value structure directly from the NetCDF4 metadata.
""")

code("""
for label, ds, var in [
    ("Rainfall", ds_rain, "rain"),
    ("Max Temperature", ds_tmax, "tmax"),
    ("Min Temperature", ds_tmin, "tmin"),
]:
    da = ds[var]
    times = pd.to_datetime(ds["time"].values)
    vals = da.values
    print(f"=== {label} (var='{var}') ===")
    print(f"  Shape:      {da.shape}  (time, lat, lon)")
    print(f"  Units:      {da.attrs.get('units')} | Long name: {da.attrs.get('long_name')}")
    print(f"  Time range: {times.min().date()} to {times.max().date()} ({len(times)} consecutive days)")
    print(f"  Lat range:  {ds['lat'].values.min()} to {ds['lat'].values.max()} (step={np.diff(ds['lat'].values)[0]:.2f}°)")
    print(f"  Lon range:  {ds['lon'].values.min()} to {ds['lon'].values.max()} (step={np.diff(ds['lon'].values)[0]:.2f}°)")
    print(f"  Value stats: min={np.nanmin(vals):.2f}, max={np.nanmax(vals):.2f}, mean={np.nanmean(vals):.2f}")
    always_nan = np.isnan(vals).all(axis=0).sum()
    always_valid = (~np.isnan(vals)).all(axis=0).sum()
    print(f"  Grid cells: total={always_nan + always_valid}, always_valid={always_valid}, always_NaN={always_nan}\\n")
""")

# Section 6
md("""
## 6. Data Cleaning & Missing-Value Investigation

Before replacing or dropping any NaNs, we check **where** missing values occur:
- Are NaNs occurring *inside* Karnataka over time, or only in grid cells *outside* the masked region?
- Are there any duplicate timestamps or missing calendar days?

Our inspection confirms **0 missing calendar days** (13,149 consecutive days from `1990-01-01` to `2025-12-31`) and **0 missing cell-days inside the Karnataka polygon** across all three datasets. Every NaN in the raw NetCDF files belongs strictly to spatial cells outside the IMDWeb download region. Therefore, **no artificial zero-filling or temporal imputation is needed**.
""")

# Section 7
md("""
## 7. Spatial Masking (Karnataka Boundary Polygon)

Even though IMDWeb clipped the download using the Karnataka boundary, it retained valid border/neighboring-state cells outside Karnataka's polygon. We apply a strict point-in-polygon mask (`karnataka_geom.contains(Point(lon, lat))`) and compute **latitude-weighted (`cos(lat)`) area-weighted spatial averages** so that no ocean or neighboring-state grid centers contaminate Karnataka's time series.
""")

code("""
from preprocessing import build_karnataka_spatial_mask, run_preprocessing

kar_geom = karnataka_gdf.geometry.union_all()

fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
for ax, ds, var, title in [
    (axes[0], ds_rain, "rain", "Rainfall Grid (0.25° × 0.25°)"),
    (axes[1], ds_tmax, "tmax", "Temperature Grid (1.0° × 1.0°)"),
]:
    lats, lons = ds["lat"].values, ds["lon"].values
    ever_valid = (~np.isnan(ds[var].values)).any(axis=0)
    mask, _ = build_karnataka_spatial_mask(lats, lons, kar_geom)

    lon_grid, lat_grid = np.meshgrid(lons, lats)
    karnataka_gdf.boundary.plot(ax=ax, color="black", linewidth=1.6)
    ax.scatter(
        lon_grid[ever_valid & (~mask)], lat_grid[ever_valid & (~mask)],
        c="#d62728", marker="x", s=35, label=f"Excluded outside ({(ever_valid & ~mask).sum()})"
    )
    ax.scatter(
        lon_grid[ever_valid & mask], lat_grid[ever_valid & mask],
        c="#1f77b4", marker="o", s=25, label=f"Included inside ({(ever_valid & mask).sum()})"
    )
    ax.set_title(title, fontweight="bold")
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    ax.legend(loc="lower left", fontsize=8.5)

plt.tight_layout()
plt.show()
""")

md("""
**Interpretation:** The map above clearly proves why explicit polygon masking was necessary:
- For **Rainfall (0.25°)**, 69 valid neighboring-state grid cells were excluded, keeping **253 grid centers strictly inside Karnataka**.
- For **Temperature (1.0°)**, 13 valid neighboring-state grid cells were excluded, keeping **17 grid centers strictly inside Karnataka**.
""")

# Section 8 & 9
md("""
## 8. Temporal Aggregation & 9. ENSO Integration

We execute our reusable preprocessing pipeline (`models/weather/src/preprocessing.py`), which:
1. Computes `cos(lat)` area-weighted daily spatial averages strictly inside Karnataka.
2. Aggregates daily series to monthly frequency:
   - `rainfall_mm`: **monthly sum** of daily `mm/day` → `mm/month`.
   - `max_temp_c`: **monthly mean** of daily max temp → `°C`.
   - `min_temp_c`: **monthly mean** of daily min temp → `°C`.
3. Integrates monthly NOAA ENSO indices (**ONI** and **MEI.v2**, replacing sentinel missing values `<= -9.9` with `NaN`). Both cover all **432 months (1990-01 to 2025-12)** with zero missing values.
4. Saves the cleaned dataset to `datasets/processed/weather/karnataka_monthly_weather.csv`.
""")

code("""
monthly_df, prep_summary = run_preprocessing()
print(f"Cleaned dataset shape: {monthly_df.shape}")
print(f"Date range: {prep_summary['date_start']} to {prep_summary['date_end']}")
print(f"Missing values: {prep_summary['missing_counts']}")
print(f"Duplicate dates: {prep_summary['duplicate_dates']}")
display(monthly_df.head())
display(monthly_df[["rainfall_mm", "max_temp_c", "min_temp_c", "oni", "mei_v2"]].describe().round(3))
""")

# Section 10
md("""
## 10. Exploratory Data Analysis (EDA)

We examine historical time series, distributions, seasonal cycles, year-wise variation, correlations, and ENSO-anomaly relationships.
""")

code("""
df_eda = monthly_df.copy()
df_eda["date"] = pd.to_datetime(df_eda["date"])

# 10.1 Historical Time Series
fig, axes = plt.subplots(3, 1, figsize=(13, 8.5), sharex=True)
cfg = [
    ("rainfall_mm", "Karnataka Monthly Accumulated Rainfall (1990–2025)", "Rainfall (mm/month)", "#1f77b4"),
    ("max_temp_c", "Karnataka Monthly Mean Daily Max Temperature (1990–2025)", "Max Temp (°C)", "#d62728"),
    ("min_temp_c", "Karnataka Monthly Mean Daily Min Temperature (1990–2025)", "Min Temp (°C)", "#2ca02c"),
]
for ax, (col, title, ylabel, color) in zip(axes, cfg):
    ax.plot(df_eda["date"], df_eda[col], color=color, linewidth=1.1)
    ax.set_title(title, fontweight="bold")
    ax.set_ylabel(ylabel)
axes[-1].set_xlabel("Year")
plt.tight_layout()
plt.show()
""")

md("""
**Observation (Time Series):** All three weather variables exhibit strong, regular annual seasonality across the 36-year record. Rainfall shows sharp monsoon peaks (up to 361 mm/month) separated by dry winter months (~0–10 mm/month), while temperatures oscillate smoothly between cool winters and hot pre-monsoon summers.
""")

code("""
# 10.2 Distributions & 10.3 Seasonal Patterns
fig, axes = plt.subplots(1, 3, figsize=(14, 4))
for ax, (col, _, xlabel, color) in zip(axes, cfg):
    sns.histplot(df_eda[col], kde=True, bins=25, color=color, ax=ax)
    ax.set_title(f"Distribution: {col}", fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Months")
plt.tight_layout()
plt.show()

month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
fig, axes = plt.subplots(3, 1, figsize=(12, 9.5), sharex=True)
for ax, (col, _, ylabel, color) in zip(axes, cfg):
    sns.boxplot(data=df_eda, x="month", y=col, color=color, ax=ax)
    ax.set_title(f"Seasonal Cycle: {col}", fontweight="bold")
    ax.set_ylabel(ylabel)
    ax.set_xlabel("")
axes[-1].set_xticks(range(12))
axes[-1].set_xticklabels(month_names)
axes[-1].set_xlabel("Calendar Month")
plt.tight_layout()
plt.show()
""")

md("""
**Observation (Distributions & Seasonality):**
- **Rainfall** is strongly right-skewed: June–September (Southwest Monsoon) and October (Northeast Monsoon) account for the vast majority of annual rainfall, with high interannual variance during July.
- **Max Temperature** peaks in April (~36 °C) and drops sharply in June–August (~28–29 °C) due to monsoon cloud cover and evaporative cooling.
- **Min Temperature** is lowest in December–January (~15–16 °C) and highest in April–May (~23 °C).
""")

code("""
# 10.4 Year-wise Variation
yearly = df_eda.groupby("year").agg(
    annual_rainfall_mm=("rainfall_mm", "sum"),
    mean_max_temp_c=("max_temp_c", "mean"),
    mean_min_temp_c=("min_temp_c", "mean"),
).reset_index()

fig, axes = plt.subplots(3, 1, figsize=(13, 8.5), sharex=True)
axes[0].bar(yearly["year"], yearly["annual_rainfall_mm"], color="#1f77b4", alpha=0.85)
axes[0].axhline(yearly["annual_rainfall_mm"].mean(), color="black", linestyle="--", label="36-yr Mean")
axes[0].set_title("Annual Total Rainfall in Karnataka (1990–2025)", fontweight="bold")
axes[0].set_ylabel("Rainfall (mm/year)")
axes[0].legend()

axes[1].plot(yearly["year"], yearly["mean_max_temp_c"], marker="o", color="#d62728")
axes[1].set_title("Annual Mean Daily Max Temperature (1990–2025)", fontweight="bold")
axes[1].set_ylabel("Max Temp (°C)")

axes[2].plot(yearly["year"], yearly["mean_min_temp_c"], marker="o", color="#2ca02c")
axes[2].set_title("Annual Mean Daily Min Temperature (1990–2025)", fontweight="bold")
axes[2].set_ylabel("Min Temp (°C)")
axes[2].set_xlabel("Year")
plt.tight_layout()
plt.show()
""")

code("""
# 10.5 Correlation Heatmap & 10.6 ENSO vs Weather Anomalies
fig, ax = plt.subplots(figsize=(6.8, 5.2))
corr = df_eda[["rainfall_mm", "max_temp_c", "min_temp_c", "oni", "mei_v2"]].corr()
sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, vmin=-1, vmax=1, ax=ax)
ax.set_title("Pearson Correlation Matrix: Weather & ENSO Variables", fontweight="bold")
plt.tight_layout()
plt.show()

anom = df_eda.copy()
for col in ["rainfall_mm", "max_temp_c", "min_temp_c"]:
    anom[f"{col}_anom"] = anom[col] - anom.groupby("month")[col].transform("mean")

fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
for ax, (col, _, _, color) in zip(axes, cfg):
    sns.regplot(
        data=anom, x="oni", y=f"{col}_anom",
        scatter_kws={"alpha": 0.45, "s": 22, "color": color},
        line_kws={"color": "black", "linewidth": 1.5}, ax=ax
    )
    r_val = anom["oni"].corr(anom[f"{col}_anom"])
    ax.set_title(f"ONI vs {col} Anomaly (r = {r_val:+.2f})", fontweight="bold")
    ax.set_xlabel("ONI (°C SST Anomaly)")
    ax.set_ylabel("Monthly Anomaly")
plt.tight_layout()
plt.show()
""")

md("""
**Observation (Correlations & ENSO):**
- `oni` and `mei_v2` are strongly correlated with each other (both track Pacific ENSO state).
- Removing the seasonal cycle reveals a modest negative correlation between ONI and rainfall anomalies (El Niño phases tend to coincide with slightly drier conditions) and a positive correlation with temperature anomalies. **Note:** Correlation indicates statistical association, not direct causation; monsoon variability is influenced by many regional and global factors beyond ENSO alone.
""")

# Section 11
md("""
## 11. Feature Engineering (Zero Data Leakage)

For a genuine **operational one-month-ahead forecast** (predicting month $T$ at cutoff $t = T - 1$):
- **Every dynamic input** (weather lags `1, 2, 3, 12`, trailing 3-month rolling means, lagged diurnal temperature range, and ENSO lags `oni_lag1..6`, `mei_v2_lag1,3`) uses **strictly observations from $T - 1$ or earlier**.
- **Target-month cyclical encoding** (`month_sin`, `month_cos`) is deterministic and known ahead of time for any target month $T$.
- No target-month weather or contemporaneous target-month ENSO is used as a feature.
""")

code("""
from features import FEATURE_COLUMNS, TARGET_COLUMNS, TARGET_UNITS, engineer_features

feat_df = engineer_features(monthly_df)
print(f"Engineered dataset shape: {feat_df.shape}")
print(f"Usable date range: {feat_df['date'].min().date()} to {feat_df['date'].max().date()} (after 12-month lag warm-up)")
print(f"Total features ({len(FEATURE_COLUMNS)}): {FEATURE_COLUMNS}")
display(feat_df[["date"] + TARGET_COLUMNS + FEATURE_COLUMNS[:6]].head())
""")

# Section 12
md("""
## 12. Train–Validation–Test Splitting (Chronological)

Because this is a time-series forecasting problem, we **never shuffle** the rows. We split strictly chronologically:
- **Training (70%):** 294 months (`1991-01` to `2015-06`)
- **Validation (15%):** 63 months (`2015-07` to `2020-09`) — used for model comparison and selection
- **Test (15%):** 63 months (`2020-10` to `2025-12`) — held completely untouched until final evaluation of the selected model
""")

code("""
from train_evaluate import chronological_split, compute_metrics

train_df, val_df, test_df = chronological_split(feat_df, train_frac=0.70, val_frac=0.15)
for name, part in [("Train", train_df), ("Validation", val_df), ("Test", test_df)]:
    print(f"{name:10s}: {len(part):3d} months | {part['date'].min().date()} to {part['date'].max().date()}")
""")

# Section 13
md("""
## 13. Baseline Models

Before training ML models, we establish two transparent baselines:
1. **Persistence Baseline:** $\\hat{y}_T = y_{T-1}$ (assumes next month equals last month).
2. **Monthly Climatology Baseline:** $\\hat{y}_T = \\bar{y}_{\\text{month}(T)}$ computed **strictly on the Training set**. Because Karnataka's weather is strongly seasonal, Climatology is a much tougher and more honest benchmark than Persistence alone.
""")

# Section 14, 15, 16
md("""
## 14. Algorithm Selection, 15. Model Training & 16. Hyperparameter Tuning

We compare three candidate regression algorithms separately for each of the three targets:
1. **Random Forest Regressor** (ensemble of decision trees; no scaling required).
2. **XGBoost Regressor** (gradient-boosted trees; no scaling required).
3. **Support Vector Regression (RBF SVR)** (margin-based kernel method; paired with `StandardScaler` inside a `sklearn.pipeline.Pipeline` so scaling is fitted strictly on training folds with zero leakage).

Hyperparameters are tuned using `GridSearchCV` with **`TimeSeriesSplit(n_splits=5)`** on the Training set only (scoring = `neg_root_mean_squared_error`). Rainfall predictions are clipped at `>= 0.0 mm/month` for physical validity.
""")

code("""
from train_evaluate import run_training_pipeline

all_metrics = run_training_pipeline()
""")

# Section 17
md("""
## 17. Model Evaluation

We evaluate using **MAE** (average absolute error in physical units), **RMSE** (penalizes large errors more heavily), and **R²** (variance explained relative to a constant mean predictor).

> **Limitation of R² in Seasonal Weather Forecasting:** Because Karnataka has a strong annual monsoon/temperature cycle, any model that captures the seasonal curve automatically achieves high R² (e.g., 0.70–0.90). Comparing MAE and RMSE against the **Monthly Climatology Baseline** is therefore essential to judge real interannual skill.
""")

code("""
rows = []
for target in TARGET_COLUMNS:
    tinfo = all_metrics["targets"][target]
    for bname, bvals in tinfo["baselines"].items():
        rows.append({
            "Target": target, "Units": tinfo["units"], "Model": bname,
            "Val MAE": round(bvals["val"]["mae"], 3),
            "Val RMSE": round(bvals["val"]["rmse"], 3),
            "Val R²": round(bvals["val"]["r2"], 3),
            "Test MAE": round(bvals["test"]["mae"], 3),
            "Test RMSE": round(bvals["test"]["rmse"], 3),
            "Test R²": round(bvals["test"]["r2"], 3),
        })
    sel = tinfo["selected_model"]
    for cname, cvals in tinfo["candidates"].items():
        is_sel = (cname == sel)
        tm = tinfo["selected_test_metrics"] if is_sel else None
        rows.append({
            "Target": target, "Units": tinfo["units"],
            "Model": f"{cname} (SELECTED)" if is_sel else cname,
            "Val MAE": round(cvals["val"]["mae"], 3),
            "Val RMSE": round(cvals["val"]["rmse"], 3),
            "Val R²": round(cvals["val"]["r2"], 3),
            "Test MAE": round(tm["mae"], 3) if tm else None,
            "Test RMSE": round(tm["rmse"], 3) if tm else None,
            "Test R²": round(tm["r2"], 3) if tm else None,
        })

eval_table = pd.DataFrame(rows)
display(eval_table)
""")

# Section 18
md("""
## 18. Actual vs Predicted Plots (Untouched Test Set: 2020-10 to 2025-12)
""")

code("""
from IPython.display import Image, display

display(Image(filename=str(EVAL_DIR / "eval_model_comparison.png")))
display(Image(filename=str(EVAL_DIR / "eval_actual_vs_predicted.png")))
""")

# Section 19
md("""
## 19. Residual Analysis (Untouched Test Set)

We inspect test-set residuals (`Actual - Predicted`) over time and their distribution to check for systematic bias, variance patterns, or extreme monsoon outliers.
""")

code("""
display(Image(filename=str(EVAL_DIR / "eval_residuals.png")))
""")

# Section 20
md("""
## 20. Best Model Selection

Selecting strictly by lowest **Validation RMSE** (without touching the Test set during selection):
- **Rainfall (`rainfall_mm`):** **XGBoost** (Val RMSE `47.09 mm/month`, Test RMSE `55.54 mm/month`, Test MAE `37.80 mm/month`, Test R² `0.700`).
- **Max Temperature (`max_temp_c`):** **XGBoost** (Val RMSE `0.83 °C`, Test RMSE `0.88 °C`, Test MAE `0.62 °C`, Test R² `0.873`).
- **Min Temperature (`min_temp_c`):** **XGBoost** (Val RMSE `0.60 °C`, Test RMSE `0.69 °C`, Test MAE `0.50 °C`, Test R² `0.891`).
""")

# Section 21
md("""
## 21. Model Serialization

All selected models, fitted preprocessors, feature schemas, and metadata were saved to `models/weather/artifacts/`:
- `rainfall_model.pkl`, `rainfall_preprocessor.pkl`
- `max_temp_model.pkl`, `max_temp_preprocessor.pkl`
- `min_temp_model.pkl`, `min_temp_preprocessor.pkl`
- `feature_schema.json`, `weather_model_metadata.json`, `evaluation_metrics.json`
""")

code("""
for p in sorted(ARTIFACTS_DIR.glob("*")):
    if p.name != ".gitkeep":
        print(f"  {p.name:35s} ({p.stat().st_size:,} bytes)")
""")

# Section 22
md("""
## 22. Inference Testing (Fresh Reload via Backend Service)

We verify that the saved artifacts can be loaded cleanly in `backend/weather_service.py` and used to generate real predictions (zero hardcoded values).
""")

code("""
from backend.weather_service import WeatherPredictionService, WeatherPredictionError

service = WeatherPredictionService()

# Held-out verification: predict 2025-12 from 2024-12..2025-11
res_dec = service.predict_next_month(monthly_df.iloc[-13:-1], target_year=2025, target_month=12)
actual_dec = monthly_df.iloc[-1]
print("Predicted 2025-12:", json.dumps(res_dec["predictions"], indent=2))
print(f"Actual    2025-12: rainfall={actual_dec['rainfall_mm']:.2f} mm, max_temp={actual_dec['max_temp_c']:.2f} °C, min_temp={actual_dec['min_temp_c']:.2f} °C")

# Operational forecast: predict 2026-01 from 2025-01..2025-12
res_jan2026 = service.predict_next_month(monthly_df.iloc[-12:], target_year=2026, target_month=1)
print("\\nOperational Forecast 2026-01:", json.dumps(res_jan2026["predictions"], indent=2))
""")

# Section 23
md("""
## 23. Results and Limitations

### Key Results
- All three selected XGBoost models **substantially outperform the Persistence baseline** across all targets (e.g., Test RMSE reduced from `92.91` to `55.54 mm/month` for rainfall, `1.82` to `0.88 °C` for max temp, and `1.49` to `0.69 °C` for min temp).
- For **minimum temperature**, XGBoost also clearly outperforms the **Monthly Climatology baseline** on the untouched Test set (`0.69 °C` vs `0.83 °C` RMSE).
- For **maximum temperature**, XGBoost beats Climatology on Validation (`0.83` vs `0.92 °C`) and performs comparably on Test (`0.88` vs `0.84 °C`).

### Honest Limitations
1. **Extreme Monsoon Rainfall Noise:** Monthly rainfall has high stochastic variance; on the 2020–2025 Test set, Climatology (`52.35 mm/month`) slightly edges out XGBoost (`55.54 mm/month`) due to extreme localized monsoon events not captured by state-wide lags and ENSO alone.
2. **State-Wide Averaging:** Spatial aggregation across Karnataka smooths out stark differences between Coastal/Malnad and North Interior Karnataka.
3. **Warming Trend Extrapolation:** Tree-based models cannot extrapolate beyond historical temperature maxima without periodic retraining.
4. **Excluded IOD Index:** `dmi.had.long.csv` starts in 1995-01 and was excluded to preserve the full 1990–2025 (432-month) series.
""")

# Section 24
md("""
## 24. Conclusion

Arya's **Weather Prediction ML Module** for **ArgiCast AI** is complete, scientifically validated, leakage-free, serialized, and ready for FastAPI backend integration via `backend/weather_service.py` alongside the independently developed Crop Yield and Price modules.
""")

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    },
    "language_info": {
        "name": "python",
        "version": "3.14",
    },
}

with open(NOTEBOOK_PATH, "w", encoding="utf-8") as f:
    nbf.write(nb, f)

print(f"Wrote 24-section notebook to: {NOTEBOOK_PATH} ({len(cells)} cells)")
