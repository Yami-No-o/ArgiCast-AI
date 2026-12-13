"""District-level research demo backed by a frozen input and model snapshot."""
from functools import lru_cache
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
from typing import Literal

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import modeling
from .catalog import CALENDARS, STAGES

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("KARNATAKA_YIELD_DATA", HERE / "data/processed"))
MODELS = Path(os.environ.get("KARNATAKA_YIELD_MODELS", HERE / "benchmark"))
app = FastAPI(title="Karnataka district crop yield", version="0.1.0")
SCOPE = "District averages from archived inputs. Field-level yields and agronomic decisions require local evidence."


def current_crop_year():
    today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
    return today.year - int(today.month < 6)


def scenario_years():
    current = current_crop_year()
    return range(max(2025, current - 1), current + 3)


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    stage: Literal["pre_sowing", "early", "mid", "pre_harvest"]
    district: str = Field(min_length=1, max_length=80)
    crop: str = Field(min_length=1, max_length=80)
    season: str = Field(min_length=1, max_length=40)
    year: int = Field(ge=1997, le=2100)
    area_ha: float | None = Field(default=None, gt=0)
    rainfall_change_pct: float | None = Field(default=None, ge=-50, le=50)


@lru_cache(maxsize=1)
def inputs():
    return pd.read_csv(DATA / "inference_inputs.csv")


@lru_cache(maxsize=1)
def historical_labels():
    return pd.read_csv(DATA / "master_yield.csv").query("model_eligible")


@lru_cache(maxsize=2)
def catalog_data(planning_years):
    result = []
    for stage, frame in inputs().groupby("stage", sort=False):
        groups = []
        for (district, crop, season), batch in frame.groupby(["district", "crop", "season"]):
            archived = set(map(int, batch.year))
            years = archived | set(planning_years) if max(archived) >= 2020 else archived
            groups.append(dict(district=district, crop=crop, season=season, years=sorted(years)))
        result.append({"stage": stage, "groups": groups})
    return {"stages": result, "scenario_years": list(planning_years), "observational_scope": SCOPE}


@app.get("/catalog")
def catalog():
    return {**catalog_data(tuple(scenario_years())), "current_crop_year": current_crop_year()}


@app.get("/health")
def health():
    return {
        "inputs_available": (DATA / "inference_inputs.csv").is_file(),
        "benchmark_stages": sorted(path.parent.name for path in MODELS.glob("*/metadata.json")
                                   if path.with_name("model.joblib").is_file()),
    }


FLAG_TEXT = {
    "district_not_in_training_for_crop_season": "The model did not train on this district for the selected crop and season.",
    "no_validation_advantage_over_historical_baselines": "A historical benchmark matched or beat this model for the crop and season during validation.",
    "inputs_outside_training_range": "One or more inputs fall outside the ranges in the training records.",
    "numeric_inputs_imputed": "The model filled one or more missing inputs using its training data.",
    "pooled_interval_calibration": "The prediction range uses calibration across several crops or districts.",
    "crop_year_beyond_evaluated_range": "This crop year is later than those used to evaluate the model.",
}
FEATURE_LABELS = {
    "lag2_yield_kg_ha": "district yield two years ago",
    "rolling3_yield_kg_ha": "three-year historical yield average",
    "rolling5_yield_kg_ha": "five-year historical yield average",
    "weather_rain_mm": "rainfall total",
    "weather_rain_mm_anomaly": "rainfall departure from the historical mean",
    "weather_longest_dry_days": "longest dry spell",
    "weather_longest_wet_days": "longest wet spell",
    "weather_wet_days": "number of wet days",
    "weather_tmin_c": "average daily minimum temperature",
    "weather_tmax_c": "average daily maximum temperature",
    "weather_peak_tmax_c": "peak daily maximum temperature",
    "weather_tmax_c_anomaly": "temperature departure from the historical mean",
}


def planning_inputs(request, archived, labels):
    """Build a what-if forecast using one typical archived weather window."""
    if request.year not in scenario_years() or archived.empty or archived.year.max() < 2020:
        raise HTTPException(404, "No supported district, crop, stage and year matches this request.")
    # Use the complete weather window nearest the median rainfall among the latest
    # ten available windows. Keep dry spells, wet days and temperatures together.
    windows = archived.loc[archived.year.lt(request.year)].nlargest(10, "year")
    if windows.empty:
        raise HTTPException(422, "There is no prior weather window for this scenario.")
    rain = windows.weather_rain_mm
    representative = windows.loc[(rain - rain.median()).abs().idxmin()] if rain.notna().any() else windows.iloc[0]
    row = representative.to_dict()
    expected_lag = request.year - 2
    exact = labels.loc[labels.year.eq(expected_lag), "yield_kg_ha"]
    row.update(year=request.year, yield_kg_ha=None, estimate_status=None)
    for size, field in [(3, "rolling3_yield_kg_ha"), (5, "rolling5_yield_kg_ha")]:
        recent = labels.loc[labels.year.le(expected_lag)].nlargest(size, "year")
        row[field] = float(recent.yield_kg_ha.mean())
    row["lag2_yield_kg_ha"] = float(exact.iloc[0]) if len(exact) else row["rolling5_yield_kg_ha"]
    pre, sowing, *later = CALENDARS[(request.season, request.crop)]
    day = dict(zip(STAGES, [pre, *later]))[request.stage]
    cutoff_year = request.year + int(day < sowing and day[:2] in ("01", "02"))
    row["issue_date"] = f"{cutoff_year}-{day}"
    return row, int(representative.year), bool(len(exact))


@app.post("/predict")
def prediction(request: Request):
    frame = inputs()
    keys = request.model_dump(include={"district", "crop", "season", "stage"})
    archived = frame.loc[frame[list(keys)].eq(pd.Series(keys)).all(axis=1)]
    matches = archived.loc[archived.year.eq(request.year)]
    is_scenario = matches.empty
    if archived.empty or (is_scenario and request.year not in scenario_years()):
        raise HTTPException(404, "No supported district, crop, stage and year matches this request.")
    history = historical_labels()
    subset = history.loc[
        history.district.eq(request.district) & history.crop.eq(request.crop)
        & history.season.eq(request.season) & history.year.between(request.year - 9, request.year - 2),
    ]
    benchmark = float(subset.yield_kg_ha.median())
    if pd.isna(benchmark):
        raise HTTPException(422, "A historical comparison is unavailable for this combination.")

    warnings = []
    explanation = []
    if is_scenario:
        row, weather_year, has_exact_lag = planning_inputs(request, archived, subset)
        warnings.append("Planning scenario. This estimate uses archived inputs. It has no live weather forecast or calibrated prediction interval.")
        if not has_exact_lag:
            warnings.append("The model's two-year yield input uses the mean of up to five available earlier yields.")
        if request.stage != "pre_sowing":
            explanation.append(f"The weather scenario uses the crop-year {weather_year} window closest to typical rainfall among recent archived windows.")
        explanation.append(f"The scenario uses {row['lag2_yield_kg_ha']:,.0f} kg/ha for the two-year yield input.")
    else:
        row = matches.iloc[0].to_dict()
        if row["estimate_status"] == "unspecified":
            warnings.append("The source publishes this recorded yield without marking it final or provisional.")
        explanation.append(f"Recorded district yield two crop years earlier was {row['lag2_yield_kg_ha']:,.0f} kg/ha.")
        if pd.notna(row.get("weather_rain_mm")):
            explanation.append(f"The archived weather window contains {row['weather_rain_mm']:,.0f} mm of rain.")
    output = {
        "expected_kg_ha": benchmark, "lower_kg_ha": None, "upper_kg_ha": None,
        "nominal_interval_level": None, "historical_median_kg_ha": benchmark,
        "recorded_yield_kg_ha": float(row["yield_kg_ha"]) if pd.notna(row["yield_kg_ha"]) else None,
        "recorded_estimate_status": row["estimate_status"] if pd.notna(row["estimate_status"]) else None,
        "information_cutoff": row["issue_date"],
        "data_quality": "District archive", "reliability": "Historical reference",
        "prediction_method": "district_historical_median", "warnings": warnings, "explanation": explanation,
        "prediction_context": "planning_scenario" if is_scenario else "archived_season",
        "scenario_expected_kg_ha": None,
    }
    stage_path = MODELS / request.stage
    if not (stage_path / "model.joblib").is_file():
        warnings.append("Historical median only. A fitted model and calibrated range are unavailable for this stage.")
    else:
        try:
            result, = modeling.predict([row], MODELS, stage=request.stage, explain=True)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        warnings.extend(FLAG_TEXT.get(flag, flag) for flag in result["flags"])
        output.update(
            expected_kg_ha=result["predicted_kg_ha"], lower_kg_ha=result["low_kg_ha"],
            upper_kg_ha=result["high_kg_ha"], nominal_interval_level=result["nominal_interval_level"],
            data_quality="Some inputs imputed" if result["missing_features"] else "District archive",
            reliability=result["reliability"], prediction_method="evaluated_stage_model",
        )
        if is_scenario:
            output.update(lower_kg_ha=None, upper_kg_ha=None, nominal_interval_level=None,
                          data_quality="Archived scenario", reliability="limited")
        for effect in result.get("local_sensitivity", []):
            label = FEATURE_LABELS.get(effect["feature"])
            change = effect["change_if_replaced_kg_ha"]
            if label and abs(change) >= 10:
                explanation.append(f"Replacing {label} with its training median changes this estimate by {change:+,.0f} kg/ha.")
        if request.rainfall_change_pct is not None and pd.notna(row.get("weather_rain_mm")):
            delta = row["weather_rain_mm"] * request.rainfall_change_pct / 100
            scenario = {**row, "weather_rain_mm": row["weather_rain_mm"] + delta,
                        "weather_rain_mm_anomaly": row["weather_rain_mm_anomaly"] + delta}
            changed, = modeling.predict([scenario], MODELS, stage=request.stage)
            output["scenario_expected_kg_ha"] = changed["predicted_kg_ha"]
            warnings.append("The scenario changes the rainfall total while holding wet days, dry spells and other inputs fixed.")
            warnings.extend(FLAG_TEXT.get(flag, flag) for flag in changed["flags"] if flag not in result["flags"])
    if request.rainfall_change_pct is not None and output["scenario_expected_kg_ha"] is None:
        warnings.append("A rainfall scenario needs an evaluated weather-based model for this stage.")
    output["expected_total_kg"] = output["expected_kg_ha"] * request.area_ha if request.area_ha else None
    return output


app.mount("/", StaticFiles(directory=HERE / "web", html=True), name="dashboard")
