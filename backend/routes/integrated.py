"""FastAPI routes for the Integrated Dual-Horizon Forecasting Pipeline (Option C)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from backend.schemas.integrated_schema import (
    DualHorizonCompareResponse,
    IntegratedForecastRequest,
    SingleOutlookResponse,
)
from backend.services.integrated_service import IntegratedForecastError

router = APIRouter(prefix="/api/integrated", tags=["Integrated Dual-Horizon (Option C)"])


@router.get("/metadata")
def get_integrated_metadata(
    request: Request,
    refresh_live: bool = Query(default=False, description="Force refresh Open-Meteo & NOAA cache"),
):
    service = getattr(request.app.state, "integrated_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Integrated forecasting service is not loaded.")
    return service.get_metadata(refresh_live=refresh_live)


@router.post("/forecast-a", response_model=SingleOutlookResponse)
def forecast_cultivation(payload: IntegratedForecastRequest, request: Request):
    service = getattr(request.app.state, "integrated_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Integrated forecasting service is not loaded.")
    try:
        return service.forecast_cultivation(
            commodity=payload.commodity,
            apmc=payload.apmc,
            season=payload.season,
            cycle_year=payload.cycle_year,
            arrivals_scenario=payload.arrivals_scenario,
        )
    except IntegratedForecastError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/forecast-b", response_model=SingleOutlookResponse)
def forecast_post_harvest(payload: IntegratedForecastRequest, request: Request):
    service = getattr(request.app.state, "integrated_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Integrated forecasting service is not loaded.")
    try:
        return service.forecast_post_harvest(
            commodity=payload.commodity,
            apmc=payload.apmc,
            season=payload.season,
            cycle_year=payload.cycle_year,
            arrivals_scenario=payload.arrivals_scenario,
        )
    except IntegratedForecastError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/compare", response_model=DualHorizonCompareResponse)
def compare_dual_horizon(payload: IntegratedForecastRequest, request: Request):
    service = getattr(request.app.state, "integrated_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Integrated forecasting service is not loaded.")
    try:
        return service.compare_dual_horizon(
            commodity=payload.commodity,
            apmc=payload.apmc,
            season=payload.season,
            cycle_year=payload.cycle_year,
            arrivals_scenario=payload.arrivals_scenario,
        )
    except IntegratedForecastError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
