"""Pydantic schemas for the Crop Yield prediction endpoint."""

from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class YieldPredictRequest(BaseModel):
    district: str = Field(..., min_length=1, description="Karnataka district name")
    crop: str = Field(..., min_length=1, description="Crop name")
    season: str = Field(..., min_length=1, description="Agricultural season (Kharif, Rabi, Summer, Whole Year)")
    target_year: int = Field(..., ge=1997, le=2022, description="Agricultural start year (e.g., 2022 for 2022–23)")


class YieldHistoryPoint(BaseModel):
    start_year: int
    agricultural_year: str
    actual_yield_t_per_ha: float


class YieldPredictResponse(BaseModel):
    district: str
    crop: str
    season: str
    target_year: int
    agricultural_year: str
    predicted_yield_t_per_ha: float
    unit: str
    model_name: str
    hybrid_routing_used: str
    persistence_baseline_t_per_ha: Optional[float] = None
    historical_mean_baseline_t_per_ha: Optional[float] = None
    actual_yield_t_per_ha: Optional[float] = None
    history_context: List[YieldHistoryPoint]
    test_metrics_summary: Dict[str, float]
    notes: str
