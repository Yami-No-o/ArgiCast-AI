"""
ArgiCast AI — Weather Module: Feature Engineering Pipeline
==========================================================
Constructs strictly leakage-free features for one-month-ahead forecasting
of Karnataka monthly weather (rainfall_mm, max_temp_c, min_temp_c).

Forecast formulation:
    Given observations available up to month t (cutoff = T - 1),
    predict the weather targets for month T = t + 1.

All dynamic inputs (weather lags, rolling means, diurnal range, ENSO indices)
use strictly T - 1 or earlier. Only the calendar month of T (month_sin,
month_cos) is deterministic and known ahead of time.
"""

from __future__ import annotations

from typing import List

import numpy as np
import pandas as pd

TARGET_COLUMNS: List[str] = ["rainfall_mm", "max_temp_c", "min_temp_c"]

TARGET_UNITS = {
    "rainfall_mm": "mm/month",
    "max_temp_c": "°C",
    "min_temp_c": "°C",
}

REQUIRED_HISTORY_MONTHS = 12

FEATURE_COLUMNS: List[str] = [
    # Deterministic cyclical encoding of target month T
    "month_sin",
    "month_cos",
    # Historical rainfall lags (observed at T-1, T-2, T-3, T-12)
    "rainfall_lag1",
    "rainfall_lag2",
    "rainfall_lag3",
    "rainfall_lag12",
    # Historical max temperature lags
    "max_temp_lag1",
    "max_temp_lag2",
    "max_temp_lag3",
    "max_temp_lag12",
    # Historical min temperature lags
    "min_temp_lag1",
    "min_temp_lag2",
    "min_temp_lag3",
    "min_temp_lag12",
    # Derived past-only weather features (ending at T-1)
    "temp_range_lag1",
    "rainfall_roll3_mean",
    "max_temp_roll3_mean",
    "min_temp_roll3_mean",
    # Lagged NOAA ENSO indices (strictly operational: observed at T-1 or earlier)
    "oni_lag1",
    "oni_lag2",
    "oni_lag3",
    "oni_lag6",
    "mei_v2_lag1",
    "mei_v2_lag3",
]


def engineer_features(monthly_df: pd.DataFrame) -> pd.DataFrame:
    """
    Create leakage-free one-month-ahead forecasting features from the cleaned
    monthly Karnataka weather + ENSO dataframe.

    Returns a dataframe indexed by integer row with columns:
        ['date', 'year', 'month'] + TARGET_COLUMNS + FEATURE_COLUMNS
    after dropping the initial 12-month warm-up period required for lag12.
    """
    df = monthly_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    # Verify strictly consecutive monthly steps so shifts correspond to exact months
    month_diffs = (df["date"].dt.year * 12 + df["date"].dt.month).diff().dropna()
    if not (month_diffs == 1).all():
        raise ValueError("Input monthly dataframe has gaps or duplicate months.")

    # 1. Target-month cyclical seasonal encoding (known in advance for month T)
    df["month_sin"] = np.sin(2.0 * np.pi * df["month"] / 12.0)
    df["month_cos"] = np.cos(2.0 * np.pi * df["month"] / 12.0)

    # 2. Lagged weather features (all strictly <= T - 1)
    for lag in (1, 2, 3, 12):
        df[f"rainfall_lag{lag}"] = df["rainfall_mm"].shift(lag)
        df[f"max_temp_lag{lag}"] = df["max_temp_c"].shift(lag)
        df[f"min_temp_lag{lag}"] = df["min_temp_c"].shift(lag)

    # 3. Past-only derived weather features (shifted by 1 before rolling)
    df["temp_range_lag1"] = df["max_temp_lag1"] - df["min_temp_lag1"]
    df["rainfall_roll3_mean"] = df["rainfall_mm"].shift(1).rolling(window=3).mean()
    df["max_temp_roll3_mean"] = df["max_temp_c"].shift(1).rolling(window=3).mean()
    df["min_temp_roll3_mean"] = df["min_temp_c"].shift(1).rolling(window=3).mean()

    # 4. Lagged ENSO features (strictly <= T - 1 for operational realism)
    for lag in (1, 2, 3, 6):
        df[f"oni_lag{lag}"] = df["oni"].shift(lag)
    for lag in (1, 3):
        df[f"mei_v2_lag{lag}"] = df["mei_v2"].shift(lag)

    # Drop initial 12 warm-up rows where lag12 is NaN
    out = df.dropna(subset=FEATURE_COLUMNS + TARGET_COLUMNS).reset_index(drop=True)
    keep_cols = ["date", "year", "month"] + TARGET_COLUMNS + FEATURE_COLUMNS
    return out[keep_cols]


def build_inference_features(
    history_df: pd.DataFrame, target_month: int
) -> pd.DataFrame:
    """
    Construct a single-row feature DataFrame in exact FEATURE_COLUMNS order
    for predicting month T given at least 12 consecutive historical months
    ending at T - 1.

    Parameters
    ----------
    history_df : pd.DataFrame
        Must contain columns: ['rainfall_mm', 'max_temp_c', 'min_temp_c', 'oni', 'mei_v2']
        ordered chronologically from oldest to most recent (last row = T - 1).
        Optionally includes 'date' (if present, sorted chronologically and verified).
    target_month : int
        Calendar month (1..12) being predicted (T).
    """
    if not isinstance(target_month, (int, np.integer)) or not (1 <= int(target_month) <= 12):
        raise ValueError(f"target_month must be an integer between 1 and 12, got {target_month!r}")

    required_cols = ["rainfall_mm", "max_temp_c", "min_temp_c", "oni", "mei_v2"]
    missing_cols = [c for c in required_cols if c not in history_df.columns]
    if missing_cols:
        raise ValueError(f"Missing required history columns: {missing_cols}")

    hist = history_df.copy()
    if "date" in hist.columns:
        hist["date"] = pd.to_datetime(hist["date"])
        hist = hist.sort_values("date").reset_index(drop=True)
        month_diffs = (hist["date"].dt.year * 12 + hist["date"].dt.month).diff().dropna()
        if not (month_diffs == 1).all():
            raise ValueError("Historical input dates must be consecutive monthly observations.")

    if len(hist) < REQUIRED_HISTORY_MONTHS:
        raise ValueError(
            f"At least {REQUIRED_HISTORY_MONTHS} consecutive historical months are required, "
            f"got {len(hist)}."
        )

    recent = hist.tail(REQUIRED_HISTORY_MONTHS).reset_index(drop=True)
    if recent[required_cols].isna().any().any():
        raise ValueError("Historical input contains NaN values in required columns.")

    # Index -1 is T-1 (lag1), -2 is T-2 (lag2), ..., -12 is T-12 (lag12)
    def lag_val(col: str, lag: int) -> float:
        return float(recent[col].iloc[-lag])

    row = {
        "month_sin": float(np.sin(2.0 * np.pi * int(target_month) / 12.0)),
        "month_cos": float(np.cos(2.0 * np.pi * int(target_month) / 12.0)),
        "rainfall_lag1": lag_val("rainfall_mm", 1),
        "rainfall_lag2": lag_val("rainfall_mm", 2),
        "rainfall_lag3": lag_val("rainfall_mm", 3),
        "rainfall_lag12": lag_val("rainfall_mm", 12),
        "max_temp_lag1": lag_val("max_temp_c", 1),
        "max_temp_lag2": lag_val("max_temp_c", 2),
        "max_temp_lag3": lag_val("max_temp_c", 3),
        "max_temp_lag12": lag_val("max_temp_c", 12),
        "min_temp_lag1": lag_val("min_temp_c", 1),
        "min_temp_lag2": lag_val("min_temp_c", 2),
        "min_temp_lag3": lag_val("min_temp_c", 3),
        "min_temp_lag12": lag_val("min_temp_c", 12),
        "temp_range_lag1": lag_val("max_temp_c", 1) - lag_val("min_temp_c", 1),
        "rainfall_roll3_mean": float(recent["rainfall_mm"].iloc[-3:].mean()),
        "max_temp_roll3_mean": float(recent["max_temp_c"].iloc[-3:].mean()),
        "min_temp_roll3_mean": float(recent["min_temp_c"].iloc[-3:].mean()),
        "oni_lag1": lag_val("oni", 1),
        "oni_lag2": lag_val("oni", 2),
        "oni_lag3": lag_val("oni", 3),
        "oni_lag6": lag_val("oni", 6),
        "mei_v2_lag1": lag_val("mei_v2", 1),
        "mei_v2_lag3": lag_val("mei_v2", 3),
    }

    return pd.DataFrame([row])[FEATURE_COLUMNS]


if __name__ == "__main__":
    from preprocessing import PROCESSED_DIR

    df_raw = pd.read_csv(PROCESSED_DIR / "karnataka_monthly_weather.csv")
    df_feat = engineer_features(df_raw)
    print(f"Engineered dataset shape: {df_feat.shape}")
    print(f"Date range: {df_feat['date'].min().date()} to {df_feat['date'].max().date()}")
    print(f"Feature count: {len(FEATURE_COLUMNS)}")
    # Verify inference helper matches batch feature engineering on the final row
    hist_slice = df_raw.iloc[-13:-1]
    target_row = df_feat.iloc[-1]
    inf_X = build_inference_features(hist_slice, int(target_row["month"]))
    np.testing.assert_allclose(
        inf_X[FEATURE_COLUMNS].values[0],
        target_row[FEATURE_COLUMNS].values.astype(float),
        rtol=1e-10,
        atol=1e-10,
    )
    print("Verification passed: build_inference_features() matches engineer_features() exactly!")
