"""Shared utilities, chronological splits, feature builders, and metrics for Model_Yield."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

YIELD_DIR = Path(__file__).resolve().parents[2]
DATA_PATH = YIELD_DIR / "data" / "processed" / "yield_features.csv"
MODELS_DIR = YIELD_DIR / "models"
RESULTS_DIR = YIELD_DIR / "results"
PLOTS_DIR = YIELD_DIR / "plots"
REPORTS_DIR = YIELD_DIR / "reports"
for d in [MODELS_DIR / "common", MODELS_DIR / "crop_specific", MODELS_DIR / "hybrid", RESULTS_DIR, PLOTS_DIR, REPORTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

NUMERIC_FEATURES = [
    "prev_year_yield",
    "lag2_yield",
    "prev_year_area_ha",
    "yield_trend_1yr",
    "hist_yield_mean_3yr",
    "hist_yield_mean_all",
    "hist_yield_std_all",
    "crop_hist_mean_yield",
    "district_crop_rel_yield",
    "season_rain_mm",
    "season_tmax_mean_c",
    "season_tmin_mean_c",
    "season_tmean_c",
    "season_rainy_days",
    "season_rain_anom_mm",
    "season_rain_anom_z",
    "season_temp_anom_c",
]

CATEGORICAL_COMMON = ["crop", "district", "season"]
CATEGORICAL_CROP = ["district", "season"]


def load_splits():
    df = pd.read_csv(DATA_PATH)
    train = df[df["start_year"] <= 2016].copy()
    val = df[(df["start_year"] >= 2017) & (df["start_year"] <= 2019)].copy()
    test = df[df["start_year"] >= 2020].copy()
    return df, train, val, test


def encode_features(train: pd.DataFrame, other_dfs: list[pd.DataFrame], cat_cols: list[str]):
    """Prepare numeric + one-hot categorical matrices aligned to training columns."""
    def xform(part: pd.DataFrame) -> pd.DataFrame:
        Xn = part[NUMERIC_FEATURES].copy()
        Xc = pd.get_dummies(part[cat_cols], drop_first=False, dtype=float)
        return pd.concat([Xn, Xc], axis=1)

    X_tr = xform(train)
    # Clean column names for XGBoost compatibility
    X_tr.columns = [str(c).replace("[", "_").replace("]", "_").replace("<", "_") for c in X_tr.columns]
    outs = []
    for d in other_dfs:
        Xd = xform(d)
        Xd.columns = [str(c).replace("[", "_").replace("]", "_").replace("<", "_") for c in Xd.columns]
        outs.append(Xd.reindex(columns=X_tr.columns, fill_value=0.0))
    return (X_tr, *outs)


def compute_metrics(y_true, y_pred) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred)) if len(y_true) > 1 and np.std(y_true) > 0 else np.nan
    # Guard MAPE against near-zero yields (< 0.05 t/ha)
    valid_mask = y_true >= 0.05
    mape = float(np.mean(np.abs((y_true[valid_mask] - y_pred[valid_mask]) / y_true[valid_mask])) * 100.0) if valid_mask.any() else np.nan
    return {"MAE": round(mae, 4), "RMSE": round(rmse, 4), "R2": round(r2, 4), "MAPE_pct": round(mape, 2)}
