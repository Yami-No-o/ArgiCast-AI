"""FastAPI routes for the Crop Yield prediction module."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from backend.schemas.yield_schema import YieldPredictRequest, YieldPredictResponse
from backend.services.yield_service import YieldPredictionError

router = APIRouter(prefix="/api/yield", tags=["Crop Yield"])


@router.post("/predict", response_model=YieldPredictResponse)
def predict_yield(payload: YieldPredictRequest, request: Request):
    service = getattr(request.app.state, "yield_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Crop yield prediction service is not loaded.")
    try:
        return service.predict(
            district=payload.district,
            crop=payload.crop,
            season=payload.season,
            target_year=payload.target_year,
        )
    except YieldPredictionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
