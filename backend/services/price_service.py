"""Agricultural Wholesale Modal Price Prediction Service (Phase 1 Random Forest)."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd

from backend.config import PRICE_ARTIFACTS_DIR, PRICE_DATA_PATH

VAL_END = pd.Timestamp("2025-03-01")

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


class PricePredictionError(ValueError):
    """Raised when price input validation or historical feature lookup fails."""


class PricePredictionService:
    """
    Loads Phase 1 Random Forest (Delta-Target P_t + dP_{t+1}) once at startup and
    reproduces the exact Phase 1 preprocessing from models/price/src/common.py.
    """

    def __init__(self) -> None:
        bundle = joblib.load(PRICE_ARTIFACTS_DIR / "random_forest_model.joblib")
        self.model = bundle["model"]
        self.expected_features: List[str] = list(bundle["features"])

        with open(PRICE_ARTIFACTS_DIR / "final_model_metadata.json", "r", encoding="utf-8") as f:
            self.metadata = json.load(f)

        self.test_metrics_summary = {
            "mae": float(self.metadata["test_metrics"]["MAE"]),
            "rmse": float(self.metadata["test_metrics"]["RMSE"]),
            "r2": float(self.metadata["test_metrics"]["R2"]),
            "mape_pct": float(self.metadata["test_metrics"]["MAPE_pct"]),
            "persistence_test_mae": 236.74,
            "persistence_test_rmse": 390.83,
            "persistence_test_r2": 0.9630,
        }

        self.df = pd.read_csv(PRICE_DATA_PATH, parse_dates=["origin_date", "target_date"])
        self.df = self.df.sort_values(["commodity", "market_name", "target_date"]).reset_index(drop=True)

        # Reproduce exact Phase 1 training-val (<= 2025-03-01) imputation & smoothed target encoding
        train_val = self.df[self.df["target_date"] <= VAL_END].copy()
        self.train_medians = train_val[NUMERIC_FEATURES].median()
        self.global_mean = float(train_val["target_modal_price_t1"].mean())
        mkt_stats = train_val.groupby("market_name")["target_modal_price_t1"].agg(["count", "mean"])
        smooth = 10.0
        self.mkt_enc = (
            (mkt_stats["count"] * mkt_stats["mean"] + smooth * self.global_mean)
            / (mkt_stats["count"] + smooth)
        )

        # Precompute metadata: commodities -> apmcs -> available YYYY-MM target dates
        self.commodities = sorted(self.df["commodity"].dropna().unique().tolist())
        self.apmcs = sorted(self.df["market_name"].dropna().unique().tolist())
        self._combo_dates: Dict[str, Dict[str, List[str]]] = {}
        grouped = self.df.groupby(["commodity", "market_name"])["target_date"].apply(
            lambda s: sorted(d.strftime("%Y-%m") for d in s.unique())
        )
        for (comm, mkt), dates in grouped.items():
            self._combo_dates.setdefault(comm, {})[mkt] = dates

    def _transform_row(self, row_df: pd.DataFrame) -> pd.DataFrame:
        X_num = row_df[NUMERIC_FEATURES].fillna(self.train_medians).copy()
        X_num["market_target_enc"] = row_df["market_name"].map(self.mkt_enc).fillna(self.global_mean)
        X_cat = pd.get_dummies(row_df[CATEGORICAL_FEATURES], drop_first=False, dtype=float)
        X_full = pd.concat([X_num, X_cat], axis=1)
        return X_full.reindex(columns=self.expected_features, fill_value=0.0)

    def get_metadata(self) -> Dict[str, Any]:
        return {
            "commodities": self.commodities,
            "apmcs": self.apmcs,
            "min_target_date": self.df["target_date"].min().strftime("%Y-%m"),
            "max_target_date": self.df["target_date"].max().strftime("%Y-%m"),
            "combinations": self._combo_dates,
            "selected_algorithm": "Phase 1 Random Forest (Delta-Target: P(t) + ΔP(t+1))",
            "test_metrics": self.test_metrics_summary,
        }

    def predict(self, apmc: str, commodity: str, target_year: int, target_month: int) -> Dict[str, Any]:
        if commodity not in self._combo_dates:
            raise PricePredictionError(
                f"Unsupported commodity '{commodity}'. Supported: {', '.join(self.commodities)}."
            )
        if apmc not in self._combo_dates[commodity]:
            avail_mkts = sorted(self._combo_dates[commodity].keys())[:8]
            raise PricePredictionError(
                f"APMC '{apmc}' has no monthly series for '{commodity}'. "
                f"Examples available: {', '.join(avail_mkts)}."
            )

        target_ym = f"{target_year:04d}-{target_month:02d}"
        valid_dates = self._combo_dates[commodity][apmc]
        if target_ym not in valid_dates:
            raise PricePredictionError(
                f"Historical features for ({commodity}, {apmc}) are unavailable for {target_ym}. "
                f"Available target months: {valid_dates[0]} to {valid_dates[-1]} "
                f"({len(valid_dates)} months; latest={valid_dates[-1]})."
            )

        target_ts = pd.Timestamp(year=target_year, month=target_month, day=1)
        sub = self.df[
            (self.df["commodity"] == commodity) & (self.df["market_name"] == apmc)
        ].sort_values("target_date")
        row_df = sub[sub["target_date"] == target_ts].iloc[[0]].copy()

        X_in = self._transform_row(row_df)
        pred_delta = float(self.model.predict(X_in)[0])
        prev_price = float(row_df["price_t"].iloc[0])
        pred_price = max(0.0, prev_price + pred_delta)

        actual_raw = row_df["target_modal_price_t1"].iloc[0]
        actual_price = None if pd.isna(actual_raw) else round(float(actual_raw), 2)

        # Up to 12 most recent historical observations up to target_ts for charting
        hist_rows = sub[sub["target_date"] <= target_ts].tail(12)
        history_context = [
            {
                "date": r["target_date"].strftime("%Y-%m"),
                "modal_price_rs_q": round(float(r["target_modal_price_t1"]), 2),
            }
            for _, r in hist_rows.iterrows()
            if not pd.isna(r["target_modal_price_t1"])
        ]

        return {
            "apmc": apmc,
            "commodity": commodity,
            "target_year": target_year,
            "target_month": target_month,
            "forecast_target": target_ym,
            "origin_month": row_df["origin_date"].iloc[0].strftime("%Y-%m"),
            "predicted_modal_price_rs_q": round(pred_price, 2),
            "previous_modal_price_rs_q": round(prev_price, 2),
            "predicted_price_change_rs_q": round(pred_delta, 2),
            "persistence_baseline_rs_q": round(prev_price, 2),
            "actual_modal_price_rs_q": actual_price,
            "unit": "₹/quintal",
            "model_name": "Phase 1 Random Forest (Delta-Target)",
            "history_context": history_context,
            "test_metrics_summary": self.test_metrics_summary,
            "notes": (
                "Wholesale modal-price forecast (not retail price) using Phase 1 Random Forest "
                "trained on 52 features. Predicts ΔP(t+1) and reconstructs P(t) + ΔP(t+1). "
                "Persistence baseline equals the previous observed monthly modal price P(t)."
            ),
        }
