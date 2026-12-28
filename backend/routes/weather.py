"""FastAPI routes for the Weather prediction module."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from backend.schemas.weather_schema import WeatherPredictRequest, WeatherPredictResponse
from backend.weather_service import WeatherPredictionError

router = APIRouter(prefix="/api/weather", tags=["Weather"])


@router.post("/predict", response_model=WeatherPredictResponse)
def predict_weather(payload: WeatherPredictRequest, request: Request):
    service = getattr(request.app.state, "weather_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Weather prediction service is not loaded.")
    try:
        return service.predict(
            target_year=payload.target_year,
            target_month=payload.target_month,
        )
    except WeatherPredictionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
