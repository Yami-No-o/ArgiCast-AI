"""Crop Yield Prediction Service (Track A — Hybrid XGBoost System)."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd

from backend.config import YIELD_ARTIFACTS_DIR, YIELD_DATA_PATH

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


class YieldPredictionError(ValueError):
    """Raised when yield input validation or historical feature lookup fails."""


class YieldPredictionService:
    """Loads Track A Hybrid XGBoost artifacts (Common + Crop-Specific + Router) once at startup."""

    def __init__(self) -> None:
        self.common_bundle = joblib.load(YIELD_ARTIFACTS_DIR / "common_xgboost.joblib")
        self.cs_models = joblib.load(YIELD_ARTIFACTS_DIR / "crop_specific_models.joblib")
        router_bundle = joblib.load(YIELD_ARTIFACTS_DIR / "hybrid_router.joblib")
        self.routing: Dict[str, str] = router_bundle["routing"]

        with open(YIELD_ARTIFACTS_DIR / "hybrid_metrics.json", "r", encoding="utf-8") as f:
            metrics_raw = json.load(f)
        self.test_metrics_summary = {
            "mae": float(metrics_raw["test_metrics"]["MAE"]),
            "rmse": float(metrics_raw["test_metrics"]["RMSE"]),
            "r2": float(metrics_raw["test_metrics"]["R2"]),
            "mape_pct": float(metrics_raw["test_metrics"]["MAPE_pct"]),
            "persistence_test_mae": 0.7808,
            "persistence_test_rmse": 2.4230,
            "persistence_test_r2": 0.9639,
        }

        self.df = pd.read_csv(YIELD_DATA_PATH)
        self.df["start_year"] = self.df["start_year"].astype(int)

        # Precompute lookup indices for fast metadata and validation
        self.districts = sorted(self.df["district"].dropna().unique().tolist())
        self.crops = sorted(self.df["crop"].dropna().unique().tolist())
        self.seasons = sorted(self.df["season"].dropna().unique().tolist())
        self.min_year = int(self.df["start_year"].min())
        self.max_year = int(self.df["start_year"].max())

        # Valid combinations map: district -> crop -> season -> sorted years
        self._combo_years: Dict[str, Dict[str, Dict[str, List[int]]]] = {}
        grouped = self.df.groupby(["district", "crop", "season"])["start_year"].apply(
            lambda s: sorted(int(y) for y in s.unique())
        )
        for (dist, crop, season), years in grouped.items():
            self._combo_years.setdefault(dist, {}).setdefault(crop, {})[season] = years

    def get_metadata(self) -> Dict[str, Any]:
        return {
            "districts": self.districts,
            "crops": self.crops,
            "seasons": self.seasons,
            "min_year": self.min_year,
            "max_year": self.max_year,
            "combinations": self._combo_years,
            "selected_algorithm": "Hybrid XGBoost (Common + Crop-Specific Router)",
            "crop_specific_routed_count": sum(1 for v in self.routing.values() if v == "Crop_Specific"),
            "test_metrics": self.test_metrics_summary,
        }

    def predict(self, district: str, crop: str, season: str, target_year: int) -> Dict[str, Any]:
        if district not in self._combo_years:
            raise YieldPredictionError(f"Unsupported district '{district}'. Choose from supported Karnataka districts.")
        if crop not in self._combo_years[district]:
            available_crops = sorted(self._combo_years[district].keys())[:10]
            raise YieldPredictionError(
                f"Crop '{crop}' has no recorded historical series in district '{district}'. "
                f"Examples available in {district}: {', '.join(available_crops)}."
            )
        if season not in self._combo_years[district][crop]:
            avail_seasons = sorted(self._combo_years[district][crop].keys())
            raise YieldPredictionError(
                f"Season '{season}' is not recorded for {crop} in {district}. "
                f"Available seasons: {', '.join(avail_seasons)}."
            )

        valid_years = self._combo_years[district][crop][season]
        if target_year not in valid_years:
            raise YieldPredictionError(
                f"Historical features for ({district}, {crop}, {season}) are not available for "
                f"agricultural year {target_year}. Available years: {valid_years[0]}–{valid_years[-1]} "
                f"({len(valid_years)} years; latest={valid_years[-1]})."
            )

        sub = self.df[
            (self.df["district"] == district)
            & (self.df["crop"] == crop)
            & (self.df["season"] == season)
        ].sort_values("start_year")

        row_df = sub[sub["start_year"] == target_year].iloc[[0]].copy()

        # Exact Hybrid XGBoost routing logic from models/yield/src/predict_yield.py
        route_choice = self.routing.get(crop, "Common")
        if route_choice == "Crop_Specific" and crop in self.cs_models:
            cb = self.cs_models[crop]
            Xc = pd.get_dummies(row_df[CATEGORICAL_CROP], drop_first=False, dtype=float)
            X_in = pd.concat([row_df[NUMERIC_FEATURES].copy(), Xc], axis=1)
            X_in.columns = [str(c).replace("[", "_").replace("]", "_").replace("<", "_") for c in X_in.columns]
            X_in = X_in.reindex(columns=cb["features"], fill_value=0.0)
            pred = float(np.clip(cb["model"].predict(X_in)[0], 0.0, None))
            routing_label = f"Crop-Specific XGBoost (routed for {crop})"
        else:
            Xn = row_df[NUMERIC_FEATURES].copy()
            Xc = pd.get_dummies(row_df[CATEGORICAL_COMMON], drop_first=False, dtype=float)
            X_in = pd.concat([Xn, Xc], axis=1)
            X_in.columns = [str(c).replace("[", "_").replace("]", "_").replace("<", "_") for c in X_in.columns]
            X_in = X_in.reindex(columns=self.common_bundle["features"], fill_value=0.0)
            pred = float(np.clip(self.common_bundle["model"].predict(X_in)[0], 0.0, None))
            routing_label = "Common XGBoost (multi-crop model)"

        row = row_df.iloc[0]
        prev_yield = None if pd.isna(row["prev_year_yield"]) else round(float(row["prev_year_yield"]), 4)
        hist_mean = None if pd.isna(row["hist_yield_mean_all"]) else round(float(row["hist_yield_mean_all"]), 4)
        actual_yield = None if pd.isna(row["yield_t_per_ha"]) else round(float(row["yield_t_per_ha"]), 4)

        # Up to 12 most recent historical observations up to target_year for charting
        hist_rows = sub[sub["start_year"] <= target_year].tail(12)
        history_context = [
            {
                "start_year": int(r["start_year"]),
                "agricultural_year": f"{int(r['start_year'])}–{str(int(r['start_year']) + 1)[-2:]}",
                "actual_yield_t_per_ha": round(float(r["yield_t_per_ha"]), 4),
            }
            for _, r in hist_rows.iterrows()
            if not pd.isna(r["yield_t_per_ha"])
        ]

        ag_year_str = f"{target_year}–{str(target_year + 1)[-2:]}"
        return {
            "district": district,
            "crop": crop,
            "season": season,
            "target_year": target_year,
            "agricultural_year": ag_year_str,
            "predicted_yield_t_per_ha": round(pred, 4),
            "unit": "tonnes/hectare",
            "model_name": "Hybrid XGBoost",
            "hybrid_routing_used": routing_label,
            "persistence_baseline_t_per_ha": prev_yield,
            "historical_mean_baseline_t_per_ha": hist_mean,
            "actual_yield_t_per_ha": actual_yield,
            "history_context": history_context,
            "test_metrics_summary": self.test_metrics_summary,
            "notes": (
                "Track A Hybrid XGBoost prediction using historical crop-district yield lags and "
                "seasonal IMD weather features. Persistence baseline is the previous agricultural "
                "year's observed yield (which achieved slightly better aggregate test metrics)."
            ),
        }
