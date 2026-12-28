"""
ArgiCast AI — FastAPI Application Entrypoint
=============================================
Architecture B: Three Independent Parallel ML Modules
  - Weather Module (Arya): 3 XGBoost models (Rainfall, Max Temp, Min Temp)
  - Yield Module (Anuranjan): Track A Hybrid XGBoost (Common + Crop-Specific Router)
  - Price Module (Chethan): Phase 1 Random Forest (Delta-Target P_t + ΔP_{t+1})

Run locally from ArgiCast-AI root:
    uvicorn backend.main:app --reload --port 8000
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.config import ALLOWED_ORIGINS, APP_TITLE, APP_VERSION
from backend.routes.integrated import router as integrated_router
from backend.routes.price import router as price_router
from backend.routes.weather import router as weather_router
from backend.routes.yield_route import router as yield_router
from backend.services.integrated_service import IntegratedForecastService
from backend.services.price_service import PricePredictionService
from backend.services.weather_adapter import WeatherServiceManager
from backend.services.yield_service import YieldPredictionService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("argicast.backend")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Loading ArgiCast AI ML artifacts for all three independent modules...")
    app.state.load_errors = {}

    try:
        app.state.weather_service = WeatherServiceManager()
        logger.info("Loaded Weather module (XGBoost x3).")
    except Exception as exc:
        logger.exception("Failed to load Weather module")
        app.state.weather_service = None
        app.state.load_errors["weather"] = str(exc)

    try:
        app.state.yield_service = YieldPredictionService()
        logger.info("Loaded Yield module (Track A Hybrid XGBoost).")
    except Exception as exc:
        logger.exception("Failed to load Yield module")
        app.state.yield_service = None
        app.state.load_errors["yield"] = str(exc)

    try:
        app.state.price_service = PricePredictionService()
        logger.info("Loaded Price module (Phase 1 Random Forest).")
    except Exception as exc:
        logger.exception("Failed to load Price module")
        app.state.price_service = None
        app.state.load_errors["price"] = str(exc)

    if app.state.weather_service and app.state.yield_service and app.state.price_service:
        try:
            app.state.integrated_service = IntegratedForecastService(
                weather_mgr=app.state.weather_service,
                yield_svc=app.state.yield_service,
                price_svc=app.state.price_service,
            )
            logger.info("Loaded Integrated Dual-Horizon Option C pipeline.")
        except Exception as exc:
            logger.exception("Failed to initialize Integrated Option C pipeline")
            app.state.integrated_service = None
            app.state.load_errors["integrated"] = str(exc)
    else:
        app.state.integrated_service = None

    yield
    logger.info("Shutting down ArgiCast AI backend.")


app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    description=(
        "Karnataka-focused agricultural forecasting API serving three independent ML models "
        "(Weather XGBoost, Yield Hybrid XGBoost, Price Phase 1 Random Forest) under Architecture B."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(weather_router)
app.include_router(yield_router)
app.include_router(price_router)
app.include_router(integrated_router)


@app.get("/")
def root() -> Dict[str, Any]:
    return {
        "application": "ArgiCast AI",
        "version": APP_VERSION,
        "architecture": "Architecture B — Three Independent Parallel ML Modules",
        "region": "Karnataka, India",
        "status": "online",
        "endpoints": {
            "health": "/api/health",
            "metadata": "/api/metadata",
            "weather_predict": "/api/weather/predict",
            "yield_predict": "/api/yield/predict",
            "price_predict": "/api/price/predict",
            "docs": "/docs",
        },
    }


@app.get("/api/health")
def health(request: Request) -> Dict[str, Any]:
    services = {
        "weather": request.app.state.weather_service is not None,
        "yield": request.app.state.yield_service is not None,
        "price": request.app.state.price_service is not None,
        "integrated": getattr(request.app.state, "integrated_service", None) is not None,
    }
    all_ready = all(services.values())
    return {
        "status": "healthy" if all_ready else "degraded",
        "services": services,
        "errors": getattr(request.app.state, "load_errors", {}),
    }


@app.get("/api/metadata")
def metadata(request: Request) -> Dict[str, Any]:
    return {
        "architecture": "Architecture B — Three Independent Parallel ML Modules",
        "region": "Karnataka, India",
        "weather": request.app.state.weather_service.get_metadata()
        if request.app.state.weather_service
        else None,
        "yield": request.app.state.yield_service.get_metadata()
        if request.app.state.yield_service
        else None,
        "price": request.app.state.price_service.get_metadata()
        if request.app.state.price_service
        else None,
    }
