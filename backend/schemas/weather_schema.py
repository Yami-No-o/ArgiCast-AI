"""Pydantic schemas for the Weather prediction endpoint."""

from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class WeatherPredictRequest(BaseModel):
    target_year: int = Field(..., ge=1991, le=2026, description="Target forecast year (1991–2026)")
    target_month: int = Field(..., ge=1, le=12, description="Target calendar month (1–12)")


class WeatherTargetPrediction(BaseModel):
    value: float
    units: str
    model: str
    persistence_baseline: float
    climatology_baseline: float
    actual: Optional[float] = None


class WeatherHistoryPoint(BaseModel):
    date: str
    rainfall_mm: float
    max_temp_c: float
    min_temp_c: float
    oni: float


class WeatherPredictResponse(BaseModel):
    region: str
    target_year: int
    target_month: int
    forecast_target: str
    forecast_mode: str
    forecast_horizon_months: int
    predictions: Dict[str, WeatherTargetPrediction]
    history_context: List[WeatherHistoryPoint]
    test_metrics_summary: Dict[str, Dict[str, float]]
    notes: str
