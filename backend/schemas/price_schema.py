"""Pydantic schemas for the Agricultural Wholesale Price prediction endpoint."""

from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class PricePredictRequest(BaseModel):
    apmc: str = Field(..., min_length=1, description="Karnataka APMC market name")
    commodity: str = Field(..., min_length=1, description="Agricultural commodity name")
    target_year: int = Field(..., ge=2021, le=2026, description="Target forecast year (2021–2026)")
    target_month: int = Field(..., ge=1, le=12, description="Target calendar month (1–12)")


class PriceHistoryPoint(BaseModel):
    date: str
    modal_price_rs_q: float


class PricePredictResponse(BaseModel):
    apmc: str
    commodity: str
    target_year: int
    target_month: int
    forecast_target: str
    origin_month: str
    predicted_modal_price_rs_q: float
    previous_modal_price_rs_q: float
    predicted_price_change_rs_q: float
    persistence_baseline_rs_q: float
    actual_modal_price_rs_q: Optional[float] = None
    unit: str
    model_name: str
    history_context: List[PriceHistoryPoint]
    test_metrics_summary: Dict[str, float]
    notes: str
