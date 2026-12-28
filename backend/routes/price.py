"""FastAPI routes for the Agricultural Wholesale Price prediction module."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from backend.schemas.price_schema import PricePredictRequest, PricePredictResponse
from backend.services.price_service import PricePredictionError

router = APIRouter(prefix="/api/price", tags=["Commodity Price"])


@router.post("/predict", response_model=PricePredictResponse)
def predict_price(payload: PricePredictRequest, request: Request):
    service = getattr(request.app.state, "price_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Price prediction service is not loaded.")
    try:
        return service.predict(
            apmc=payload.apmc,
            commodity=payload.commodity,
            target_year=payload.target_year,
            target_month=payload.target_month,
        )
    except PricePredictionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
