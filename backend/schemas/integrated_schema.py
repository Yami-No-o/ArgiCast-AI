"""Pydantic schemas for the Integrated Dual-Horizon Pipeline (Option C)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class IntegratedForecastRequest(BaseModel):
    commodity: str = Field(..., min_length=1, description="One of the 7 integrated commodities")
    apmc: str = Field(..., min_length=1, description="Karnataka APMC market name")
    season: str = Field(..., description="Agricultural season: Kharif, Rabi, or Summer")
    cycle_year: int = Field(..., ge=2021, le=2025, description="Cultivation start year (2021–2025)")
    arrivals_scenario: str = Field(
        default="seasonal_normal",
        description="Future arrivals scenario: seasonal_normal, low_supply, or high_supply",
    )


class MonthlyPriceStep(BaseModel):
    horizon_step: int
    target_month: str
    predicted_modal_price_rs_q: float
    step_price_change_rs_q: float
    cumulative_change_from_origin_rs_q: float
    persistence_baseline_rs_q: float
    actual_modal_price_rs_q: Optional[float] = None
    scenario_arrivals_tonnes: float
    weather_provenance: str


class SingleOutlookResponse(BaseModel):
    mode: str
    mode_title: str
    commodity: str
    yield_crop: str
    apmc: str
    district: str
    yield_district: str
    season: str
    cycle_year: int
    stage1_weather: Dict[str, Any]
    stage2_yield: Dict[str, Any]
    stage3_price: Dict[str, Any]
    live_data_status: Dict[str, Any]
    assumptions: List[str]
    uncertainty_note: str


class ComparativeTimelinePoint(BaseModel):
    month: str
    observed_price_rs_q: Optional[float] = None
    forecast_a_price_rs_q: Optional[float] = None
    forecast_b_price_rs_q: Optional[float] = None


class DualHorizonCompareResponse(BaseModel):
    forecast_a: SingleOutlookResponse
    forecast_b: SingleOutlookResponse
    comparative_timeline: List[ComparativeTimelinePoint]
