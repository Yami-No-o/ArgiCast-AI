"""Shared data loading, chronological splitting, feature preparation, and metrics for Model_Price."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

MODEL_DIR = Path(__file__).resolve().parents[2]
DATA_PATH = MODEL_DIR / "data" / "integrated" / "Model_Price" / "price_training_dataset.csv"
ARTIFACTS_DIR = MODEL_DIR / "artifacts"
REPORTS_DIR = MODEL_DIR / "reports"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Chronological split boundaries (target_date)
TRAIN_END = pd.Timestamp("2024-06-01")   # 2021-02 .. 2024-06 (41 months)
VAL_START = pd.Timestamp("2024-07-01")   # 2024-07 .. 2025-03 (9 months)
VAL_END = pd.Timestamp("2025-03-01")
TEST_START = pd.Timestamp("2025-04-01")  # 2025-04 .. 2026-01 (10 months)

NUMERIC_FEATURES = [
    "price_t", "price_lag1", "price_lag2", "price_lag3", "price_lag6", "price_lag12",
    "price_roll_mean_3m", "price_roll_std_3m", "price_roll_mean_6m", "price_roll_mean_12m",
    "price_pct_change_1m", "price_spread_t",
    "arrivals_t", "arrivals_lag1", "arrivals_roll_mean_3m",
    "target_month", "month_sin", "month_cos",
    "imd_rain_total_mm", "imd_rain_lag1", "imd_rain_lag2", "imd_rain_3m_sum",
    "imd_tmax_mean_c", "imd_tmin_mean_c", "imd_tmean_c", "imd_diurnal_range_c", "imd_rainy_days",
    "oni", "roni", "dmi", "enso_intensity", "oni_lag1", "dmi_lag1",
    "state_yield_t_per_ha", "district_yield_t_per_ha", "state_production_tonnes",
]

CATEGORICAL_FEATURES = ["commodity", "primary_season", "target_ag_season", "enso_phase"]

# Representative top-volume continuous market per commodity for SARIMAX & per-series comparison
REPRESENTATIVE_SERIES = [
    ("Maize", "Davangere APMC"),
    ("Bengal Gram(Gram)(Whole)", "Bengaluru APMC"),
    ("Jowar(Sorghum)", "Bengaluru APMC"),
    ("Red gram/Arhar/Tur(whole)", "Kalaburagi APMC"),
    ("Wheat", "Shimoga APMC"),
    ("Safflower", "Gadag APMC"),
    ("Mustard", "Shimoga APMC"),
]


def load_split_data():
    df = pd.read_csv(DATA_PATH, parse_dates=["origin_date", "target_date"])
    train = df[df["target_date"] <= TRAIN_END].copy()
    val = df[(df["target_date"] >= VAL_START) & (df["target_date"] <= VAL_END)].copy()
    test = df[df["target_date"] >= TEST_START].copy()
    return df, train, val, test


def prepare_tabular_features(train: pd.DataFrame, val: pd.DataFrame, test: pd.DataFrame):
    """Prepare leakage-free numeric + encoded features fitted strictly on train."""
    # Impute lag warm-up NaNs using training medians (per commodity where possible, else global)
    train_medians = train[NUMERIC_FEATURES].median()
    # Target-encode market_name using ONLY training data (smoothed mean modal price)
    global_mean = train["target_modal_price_t1"].mean()
    mkt_stats = train.groupby("market_name")["target_modal_price_t1"].agg(["count", "mean"])
    smooth = 10.0
    mkt_enc = (mkt_stats["count"] * mkt_stats["mean"] + smooth * global_mean) / (mkt_stats["count"] + smooth)

    def transform(part: pd.DataFrame) -> pd.DataFrame:
        X_num = part[NUMERIC_FEATURES].fillna(train_medians).copy()
        X_num["market_target_enc"] = part["market_name"].map(mkt_enc).fillna(global_mean)
        X_cat = pd.get_dummies(part[CATEGORICAL_FEATURES], drop_first=False, dtype=float)
        return pd.concat([X_num, X_cat], axis=1)

    X_train = transform(train)
    X_val = transform(val).reindex(columns=X_train.columns, fill_value=0.0)
    X_test = transform(test).reindex(columns=X_train.columns, fill_value=0.0)

    y_train = train["target_modal_price_t1"].values
    y_val = val["target_modal_price_t1"].values
    y_test = test["target_modal_price_t1"].values

    return X_train, y_train, X_val, y_val, X_test, y_test, list(X_train.columns)


def compute_metrics(y_true, y_pred) -> dict:
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred)) if len(y_true) > 1 else np.nan
    mape = float(np.mean(np.abs((y_true - y_pred) / np.clip(y_true, 1.0, None))) * 100.0)
    return {"MAE": round(mae, 2), "RMSE": round(rmse, 2), "R2": round(r2, 4), "MAPE_pct": round(mape, 2)}
