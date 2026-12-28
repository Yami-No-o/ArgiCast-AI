"""Configuration and verified project paths for ArgiCast AI FastAPI backend."""

from __future__ import annotations

import os
from pathlib import Path
from typing import List

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Processed datasets
WEATHER_DATA_PATH = PROJECT_ROOT / "datasets" / "processed" / "weather" / "karnataka_monthly_weather.csv"
YIELD_DATA_PATH = PROJECT_ROOT / "datasets" / "processed" / "yield" / "yield_features.csv"
PRICE_DATA_PATH = PROJECT_ROOT / "datasets" / "processed" / "price" / "price_training_dataset.csv"

# Serialized model artifacts
WEATHER_ARTIFACTS_DIR = PROJECT_ROOT / "models" / "weather" / "artifacts"
YIELD_ARTIFACTS_DIR = PROJECT_ROOT / "models" / "yield" / "artifacts"
PRICE_ARTIFACTS_DIR = PROJECT_ROOT / "models" / "price" / "artifacts"

# CORS origins (comma-separated via ALLOWED_ORIGINS env var, defaulting to local Next.js dev)
_DEFAULT_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001"
ALLOWED_ORIGINS: List[str] = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", _DEFAULT_ORIGINS).split(",")
    if origin.strip()
]

APP_TITLE = "ArgiCast AI — Agricultural Forecasting API"
APP_VERSION = "1.0.0"
