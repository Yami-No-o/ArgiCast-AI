"""
ArgiCast AI — Weather Prediction Backend Service
================================================
Loads the serialized Weather ML model artifacts (models, preprocessors,
feature schema, and metadata), validates incoming historical monthly inputs,
constructs features in exact training-time order, and generates one-month-ahead
predictions for Karnataka:
    - rainfall_mm (mm/month)
    - max_temp_c (°C)
    - min_temp_c (°C)

Designed for direct integration into a FastAPI backend without hardcoding
any predictions.
"""

from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path
from typing import Any, Dict, List, Union

import numpy as np
import pandas as pd

# Allow importing shared feature-engineering logic from models/weather/src
PROJECT_ROOT = Path(__file__).resolve().parents[1]
WEATHER_SRC_DIR = PROJECT_ROOT / "models" / "weather" / "src"
if str(WEATHER_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(WEATHER_SRC_DIR))

from features import FEATURE_COLUMNS, REQUIRED_HISTORY_MONTHS, build_inference_features

DEFAULT_ARTIFACTS_DIR = PROJECT_ROOT / "models" / "weather" / "artifacts"


class WeatherPredictionError(ValueError):
    """Raised when input validation or model inference fails."""


class WeatherPredictionService:
    """Inference service wrapping the trained ArgiCast AI Weather models."""

    def __init__(self, artifacts_dir: Union[str, Path] = DEFAULT_ARTIFACTS_DIR) -> None:
        self.artifacts_dir = Path(artifacts_dir)
        self.metadata: Dict[str, Any] = {}
        self.feature_schema: Dict[str, Any] = {}
        self.models: Dict[str, Any] = {}
        self.preprocessors: Dict[str, Any] = {}
        self._load_artifacts()

    def _load_artifacts(self) -> None:
        meta_path = self.artifacts_dir / "weather_model_metadata.json"
        schema_path = self.artifacts_dir / "feature_schema.json"

        if not meta_path.exists() or not schema_path.exists():
            raise FileNotFoundError(
                f"Weather model artifacts not found in {self.artifacts_dir}. "
                "Run models/weather/src/train_evaluate.py first."
            )

        with open(meta_path, "r", encoding="utf-8") as f:
            self.metadata = json.load(f)
        with open(schema_path, "r", encoding="utf-8") as f:
            self.feature_schema = json.load(f)

        expected_features = self.feature_schema["feature_columns"]
        if expected_features != FEATURE_COLUMNS:
            raise RuntimeError(
                "Feature schema mismatch between serialized feature_schema.json and features.py."
            )

        for target, info in self.metadata["selected_models"].items():
            model_path = self.artifacts_dir / info["model_file"]
            prep_path = self.artifacts_dir / info["preprocessor_file"]
            with open(model_path, "rb") as f:
                self.models[target] = pickle.load(f)
            with open(prep_path, "rb") as f:
                self.preprocessors[target] = pickle.load(f)

    def predict_next_month(
        self,
        history: Union[pd.DataFrame, List[Dict[str, Any]]],
        target_year: int,
        target_month: int,
    ) -> Dict[str, Any]:
        """
        Generate a one-month-ahead Karnataka weather prediction for
        (target_year, target_month) given at least 12 consecutive historical
        monthly records ending at the immediately preceding month.

        Parameters
        ----------
        history : DataFrame or list of dicts
            Each record must contain:
                - rainfall_mm (float, >= 0)
                - max_temp_c (float)
                - min_temp_c (float)
                - oni (float)
                - mei_v2 (float)
                - date (optional ISO string 'YYYY-MM-01', recommended for continuity check)
        target_year : int
            Year of the target month (e.g., 2026).
        target_month : int
            Calendar month (1..12) being predicted.

        Returns
        -------
        dict
            Structured JSON-serializable prediction payload.
        """
        if not isinstance(target_year, (int, np.integer)) or not (1990 <= int(target_year) <= 2100):
            raise WeatherPredictionError(f"Invalid target_year: {target_year!r}")
        if not isinstance(target_month, (int, np.integer)) or not (1 <= int(target_month) <= 12):
            raise WeatherPredictionError(f"Invalid target_month: {target_month!r} (must be 1..12)")

        if isinstance(history, list):
            if len(history) == 0:
                raise WeatherPredictionError("Input history list is empty.")
            history_df = pd.DataFrame(history)
        elif isinstance(history, pd.DataFrame):
            history_df = history.copy()
        else:
            raise WeatherPredictionError("history must be a pandas DataFrame or a list of dicts.")

        # Validate physical bounds on incoming history
        required_cols = self.feature_schema["required_history_columns"]
        missing_cols = [c for c in required_cols if c not in history_df.columns]
        if missing_cols:
            raise WeatherPredictionError(f"Missing required input columns: {missing_cols}")

        for col in required_cols:
            history_df[col] = pd.to_numeric(history_df[col], errors="coerce")
        if history_df[required_cols].isna().any().any():
            raise WeatherPredictionError("Input history contains non-numeric or missing values.")
        if (history_df["rainfall_mm"] < 0).any():
            raise WeatherPredictionError("Historical rainfall_mm cannot be negative.")
        if (history_df["max_temp_c"] < history_df["min_temp_c"]).any():
            raise WeatherPredictionError("Historical max_temp_c cannot be less than min_temp_c.")

        # If date is provided, verify the last historical month is exactly T - 1
        if "date" in history_df.columns:
            dates = pd.to_datetime(history_df["date"], errors="coerce")
            if dates.isna().any():
                raise WeatherPredictionError("Invalid date format in history records.")
            history_df = history_df.assign(date=dates).sort_values("date").reset_index(drop=True)
            last_date = history_df["date"].iloc[-1]
            expected_last_ym = int(target_year) * 12 + int(target_month) - 1
            actual_last_ym = last_date.year * 12 + last_date.month
            if actual_last_ym != expected_last_ym:
                raise WeatherPredictionError(
                    f"Latest history month ({last_date.strftime('%Y-%m')}) must immediately "
                    f"precede target month ({int(target_year):04d}-{int(target_month):02d})."
                )

        try:
            X_infer = build_inference_features(history_df, target_month=int(target_month))
        except ValueError as exc:
            raise WeatherPredictionError(str(exc)) from exc

        # Enforce exact feature ordering from saved schema
        feature_order = self.feature_schema["feature_columns"]
        X_ordered = X_infer[feature_order]

        predictions: Dict[str, Dict[str, Any]] = {}
        for target, info in self.metadata["selected_models"].items():
            prep = self.preprocessors[target]
            model = self.models[target]
            X_transformed = prep.transform(X_ordered)
            raw_pred = float(model.predict(X_transformed)[0])
            if info.get("clip_non_negative", False):
                raw_pred = max(0.0, raw_pred)
            predictions[target] = {
                "value": round(raw_pred, 2),
                "units": info["units"],
                "model": info["algorithm"],
            }

        return {
            "region": self.metadata["region"],
            "forecast_target": f"{int(target_year):04d}-{int(target_month):02d}",
            "forecast_horizon_months": self.metadata["forecast_horizon_months"],
            "predictions": predictions,
            "metadata": {
                "required_history_months": REQUIRED_HISTORY_MONTHS,
                "training_date_range": self.metadata["training_date_range"],
            },
        }


def get_weather_service(artifacts_dir: Union[str, Path] = DEFAULT_ARTIFACTS_DIR) -> WeatherPredictionService:
    """Factory helper for FastAPI dependency injection."""
    return WeatherPredictionService(artifacts_dir=artifacts_dir)


if __name__ == "__main__":
    # Fresh end-to-end inference test using real serialized artifacts and historical data
    csv_path = PROJECT_ROOT / "datasets" / "processed" / "weather" / "karnataka_monthly_weather.csv"
    df = pd.read_csv(csv_path)

    service = WeatherPredictionService()

    # Test 1: Predict 2025-12 using 2024-12..2025-11 and compare against actual 2025-12
    hist_for_dec = df.iloc[-13:-1]
    actual_dec = df.iloc[-1]
    result_dec = service.predict_next_month(hist_for_dec, target_year=2025, target_month=12)
    print("=== Fresh Inference Test (2025-12, held-out comparison) ===")
    print(json.dumps(result_dec, indent=2))
    print(
        f"Actual 2025-12 -> rainfall_mm={actual_dec['rainfall_mm']:.2f}, "
        f"max_temp_c={actual_dec['max_temp_c']:.2f}, min_temp_c={actual_dec['min_temp_c']:.2f}"
    )

    # Test 2: Out-of-sample operational forecast for 2026-01 using 2025-01..2025-12
    hist_for_jan2026 = df.iloc[-12:]
    result_jan2026 = service.predict_next_month(hist_for_jan2026, target_year=2026, target_month=1)
    print("\n=== Operational One-Month-Ahead Forecast (2026-01) ===")
    print(json.dumps(result_jan2026, indent=2))

    # Test 3: Validation error handling check
    try:
        service.predict_next_month(df.iloc[-5:], target_year=2026, target_month=1)
        raise AssertionError("Expected WeatherPredictionError for insufficient history!")
    except WeatherPredictionError as err:
        print(f"\nInput validation check passed: {err}")
