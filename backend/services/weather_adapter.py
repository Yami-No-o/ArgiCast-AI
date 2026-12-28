"""Weather service adapter wrapping the existing WeatherPredictionService with historical lookup."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from backend.config import WEATHER_ARTIFACTS_DIR, WEATHER_DATA_PATH
from backend.weather_service import WeatherPredictionError, WeatherPredictionService


class WeatherServiceManager:
    """Loads WeatherPredictionService and historical monthly data once at startup."""

    def __init__(self) -> None:
        self.core_service = WeatherPredictionService(artifacts_dir=WEATHER_ARTIFACTS_DIR)
        self.df = pd.read_csv(WEATHER_DATA_PATH)
        self.df["date"] = pd.to_datetime(self.df["date"])
        self.df = self.df.sort_values("date").reset_index(drop=True)

        # Training-set monthly climatology baseline (1991-01 to 2015-06, matching train_evaluate.py)
        train_slice = self.df[
            (self.df["date"] >= "1991-01-01") & (self.df["date"] <= "2015-06-01")
        ]
        self.climatology: Dict[str, Dict[int, float]] = {
            col: train_slice.groupby("month")[col].mean().to_dict()
            for col in ("rainfall_mm", "max_temp_c", "min_temp_c")
        }

        with open(WEATHER_ARTIFACTS_DIR / "evaluation_metrics.json", "r", encoding="utf-8") as f:
            eval_metrics = json.load(f)
        self.test_metrics_summary = {
            target: {
                "mae": round(info["selected_test_metrics"]["mae"], 2),
                "rmse": round(info["selected_test_metrics"]["rmse"], 2),
                "r2": round(info["selected_test_metrics"]["r2"], 3),
                "climatology_test_rmse": round(info["baselines"]["Climatology_Baseline"]["test"]["rmse"], 2),
                "persistence_test_rmse": round(info["baselines"]["Persistence_Baseline"]["test"]["rmse"], 2),
            }
            for target, info in eval_metrics["targets"].items()
        }

        self.min_target_date = pd.Timestamp("1991-01-01")
        self.latest_observed_date = self.df["date"].max()
        self.max_target_date = self.latest_observed_date + pd.DateOffset(months=1)

    def get_metadata(self) -> Dict[str, Any]:
        return {
            "region": "Karnataka, India",
            "min_target_date": self.min_target_date.strftime("%Y-%m"),
            "latest_observed_date": self.latest_observed_date.strftime("%Y-%m"),
            "max_target_date": self.max_target_date.strftime("%Y-%m"),
            "supported_years": list(range(self.min_target_date.year, self.max_target_date.year + 1)),
            "operational_forecast_date": self.max_target_date.strftime("%Y-%m"),
            "selected_algorithm": "XGBoost (3 independent models: Rainfall, Max Temp, Min Temp)",
            "test_metrics": self.test_metrics_summary,
        }

    def predict(self, target_year: int, target_month: int) -> Dict[str, Any]:
        target_ts = pd.Timestamp(year=target_year, month=target_month, day=1)

        if target_ts < self.min_target_date or target_ts > self.max_target_date:
            raise WeatherPredictionError(
                f"Target date {target_ts.strftime('%Y-%m')} is outside supported coverage. "
                f"Historical data runs from 1990-01 to {self.latest_observed_date.strftime('%Y-%m')}, "
                f"so valid one-month-ahead targets are {self.min_target_date.strftime('%Y-%m')} "
                f"through {self.max_target_date.strftime('%Y-%m')}."
            )

        # Slice the exact 12 preceding months [T-12 .. T-1]
        start_hist = target_ts - pd.DateOffset(months=12)
        end_hist = target_ts - pd.DateOffset(months=1)
        hist_slice = self.df[(self.df["date"] >= start_hist) & (self.df["date"] <= end_hist)].copy()

        if len(hist_slice) != 12:
            raise WeatherPredictionError(
                f"Incomplete 12-month historical window for {target_ts.strftime('%Y-%m')} "
                f"(found {len(hist_slice)} months)."
            )

        # Invoke the real serialized WeatherPredictionService
        raw_result = self.core_service.predict_next_month(
            history=hist_slice,
            target_year=target_year,
            target_month=target_month,
        )

        # Check if actual observation exists (historical backtest vs operational 2026-01 forecast)
        actual_row = self.df[self.df["date"] == target_ts]
        has_actual = not actual_row.empty
        forecast_mode = (
            "Operational One-Month-Ahead Forecast"
            if not has_actual
            else (
                "Held-Out Test Evaluation (2020-10 to 2025-12)"
                if target_ts >= pd.Timestamp("2020-10-01")
                else "Historical Backtest"
            )
        )

        prev_row = hist_slice.iloc[-1]
        enriched_predictions: Dict[str, Any] = {}
        for target_col, pred_info in raw_result["predictions"].items():
            enriched_predictions[target_col] = {
                "value": pred_info["value"],
                "units": pred_info["units"],
                "model": pred_info["model"],
                "persistence_baseline": round(float(prev_row[target_col]), 2),
                "climatology_baseline": round(float(self.climatology[target_col][target_month]), 2),
                "actual": round(float(actual_row.iloc[0][target_col]), 2) if has_actual else None,
            }

        history_context: List[Dict[str, Any]] = [
            {
                "date": row["date"].strftime("%Y-%m"),
                "rainfall_mm": round(float(row["rainfall_mm"]), 2),
                "max_temp_c": round(float(row["max_temp_c"]), 2),
                "min_temp_c": round(float(row["min_temp_c"]), 2),
                "oni": round(float(row["oni"]), 2),
            }
            for _, row in hist_slice.iterrows()
        ]

        return {
            "region": raw_result["region"],
            "target_year": target_year,
            "target_month": target_month,
            "forecast_target": raw_result["forecast_target"],
            "forecast_mode": forecast_mode,
            "forecast_horizon_months": raw_result["forecast_horizon_months"],
            "predictions": enriched_predictions,
            "history_context": history_context,
            "test_metrics_summary": self.test_metrics_summary,
            "notes": (
                "Leakage-free one-month-ahead forecast using the preceding 12 months of Karnataka "
                "IMD weather and NOAA ENSO (ONI, MEI.v2) observations. Persistence is the prior "
                "month's value; Climatology is the 1991–2015 training-period monthly mean."
            ),
        }
