"""
ArgiCast AI — Weather Module: Data Preprocessing Pipeline
=========================================================
Loads IMD gridded NetCDF4 datasets (Rainfall, Max Temp, Min Temp),
applies strict Karnataka state polygon spatial masking using the India States
shapefile, computes latitude-adjusted (cos(lat)) area-weighted spatial averages,
aggregates daily series to monthly frequency, and integrates NOAA ENSO indices
(ONI and MEI.v2) for 1990-01 to 2025-12.

Original raw datasets are never modified.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Tuple

import geopandas as gpd
import numpy as np
import pandas as pd
import xarray as xr
from shapely.geometry import Point


# Resolve project root relative to this file: models/weather/src/preprocessing.py -> ArgiCast-AI/
PROJECT_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = PROJECT_ROOT / "datasets" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "datasets" / "processed" / "weather"

IMD_DIR = RAW_DIR / "IMD" / "IMD-Karnataka"
STATES_SHP = RAW_DIR / "IMD" / "India Geodata" / "States" / "States.shp"
ENSO_DIR = RAW_DIR / "ENSO_IOD"

NETCDF_CONFIG = {
    "rainfall": {
        "file": IMD_DIR / "Rainfall_imdweb_5ql0wWPb.nc",
        "group": "rain",
        "var": "rain",
        "agg": "sum",  # mm/day -> mm/month accumulated rainfall
        "col": "rainfall_mm",
        "units": "mm/month",
    },
    "max_temp": {
        "file": IMD_DIR / "maxTemp_imdweb_r7fuxY68.nc",
        "group": "tmax",
        "var": "tmax",
        "agg": "mean",  # daily max temp (°C) -> monthly mean of daily max temp
        "col": "max_temp_c",
        "units": "°C",
    },
    "min_temp": {
        "file": IMD_DIR / "minTemp_imdweb_HcRhUhjN.nc",
        "group": "tmin",
        "var": "tmin",
        "agg": "mean",  # daily min temp (°C) -> monthly mean of daily min temp
        "col": "min_temp_c",
        "units": "°C",
    },
}


def load_karnataka_boundary(save_geojson: bool = True) -> gpd.GeoDataFrame:
    """Extract the Karnataka state boundary polygon from the India States shapefile."""
    states = gpd.read_file(STATES_SHP)
    if states.crs is None:
        states = states.set_crs("EPSG:4326")
    else:
        states = states.to_crs("EPSG:4326")

    karnataka = states[states["ST_NM"] == "Karnataka"].copy()
    if karnataka.empty:
        raise ValueError("Could not find ST_NM == 'Karnataka' in States.shp")

    if save_geojson:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        out_geojson = PROCESSED_DIR / "karnataka_boundary.geojson"
        karnataka.to_file(out_geojson, driver="GeoJSON")

    return karnataka


def build_karnataka_spatial_mask(
    lats: np.ndarray, lons: np.ndarray, karnataka_geom
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Build a 2D boolean mask of grid cell centers strictly inside Karnataka,
    along with latitude cosine area weights (cos(lat in radians)).
    """
    mask = np.zeros((len(lats), len(lons)), dtype=bool)
    for i, lat in enumerate(lats):
        for j, lon in enumerate(lons):
            mask[i, j] = karnataka_geom.contains(Point(float(lon), float(lat)))

    # Latitude-dependent area weight: cos(lat) accounts for meridian convergence
    lat_weights = np.cos(np.deg2rad(lats))[:, None] * np.ones((1, len(lons)))
    weights = np.where(mask, lat_weights, 0.0)
    return mask, weights


def extract_daily_karnataka_series(
    nc_path: Path, group: str, var: str, karnataka_geom
) -> Tuple[pd.Series, Dict]:
    """
    Load an IMD NetCDF4 file (from its named subgroup), apply the Karnataka
    polygon mask, and compute a cos(lat) area-weighted daily spatial average.
    """
    ds = xr.open_dataset(nc_path, group=group)
    try:
        da = ds[var]
        times = pd.to_datetime(ds["time"].values)
        lats = ds["lat"].values
        lons = ds["lon"].values
        vals = da.values  # shape: (time, lat, lon)

        mask, weights = build_karnataka_spatial_mask(lats, lons, karnataka_geom)

        # Restrict to grid cells inside Karnataka that have valid data
        ever_valid = (~np.isnan(vals)).any(axis=0)
        effective_mask = mask & ever_valid
        effective_weights = np.where(effective_mask, weights, 0.0)

        # Compute area-weighted average per day while handling any potential NaNs safely
        valid_obs = ~np.isnan(vals)
        w_3d = np.where(valid_obs, effective_weights[None, :, :], 0.0)
        w_sum = w_3d.sum(axis=(1, 2))
        weighted_vals = np.where(valid_obs, vals, 0.0) * w_3d
        daily_avg = np.divide(
            weighted_vals.sum(axis=(1, 2)),
            w_sum,
            out=np.full(len(times), np.nan, dtype=float),
            where=w_sum > 0,
        )

        series = pd.Series(daily_avg, index=times, name=var).sort_index()

        # Diagnostic metadata for transparency & reporting
        inside_vals = vals[:, effective_mask]
        diagnostics = {
            "file": nc_path.name,
            "group": group,
            "variable": var,
            "source_units": da.attrs.get("units", "unknown"),
            "grid_shape": [int(len(lats)), int(len(lons))],
            "lat_step_deg": float(np.round(np.abs(np.diff(lats)[0]), 4)),
            "lon_step_deg": float(np.round(np.abs(np.diff(lons)[0]), 4)),
            "total_grid_cells": int(mask.size),
            "ever_valid_cells_in_file": int(ever_valid.sum()),
            "cells_inside_karnataka": int(mask.sum()),
            "effective_masked_cells": int(effective_mask.sum()),
            "excluded_outside_valid_cells": int((ever_valid & (~mask)).sum()),
            "date_start": str(times.min().date()),
            "date_end": str(times.max().date()),
            "total_days": int(len(times)),
            "missing_cell_days_inside_karnataka": int(np.isnan(inside_vals).sum()),
            "missing_daily_series_count": int(series.isna().sum()),
        }
        return series, diagnostics
    finally:
        ds.close()


def load_enso_series(csv_path: Path, col_name: str) -> pd.Series:
    """Load a NOAA PSL monthly ENSO CSV, replacing sentinel missing codes with NaN."""
    df = pd.read_csv(csv_path)
    df.columns = ["date", col_name]
    df["date"] = pd.to_datetime(df["date"])
    df[col_name] = pd.to_numeric(df[col_name], errors="coerce")
    # NOAA PSL files encode missing values as -9.99, -99.9, -999, or -9999
    df.loc[df[col_name] <= -9.9, col_name] = np.nan
    df["date"] = df["date"].dt.to_period("M").dt.to_timestamp()
    return df.set_index("date")[col_name].sort_index()


def run_preprocessing() -> Tuple[pd.DataFrame, Dict]:
    """Execute the complete weather + ENSO preprocessing pipeline and save outputs."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    karnataka_gdf = load_karnataka_boundary(save_geojson=True)
    karnataka_geom = karnataka_gdf.geometry.union_all()

    monthly_frames = {}
    diagnostics: Dict[str, Dict] = {}

    for key, cfg in NETCDF_CONFIG.items():
        daily_series, diag = extract_daily_karnataka_series(
            nc_path=cfg["file"],
            group=cfg["group"],
            var=cfg["var"],
            karnataka_geom=karnataka_geom,
        )
        if cfg["agg"] == "sum":
            monthly = daily_series.resample("MS").sum(min_count=1)
        elif cfg["agg"] == "mean":
            monthly = daily_series.resample("MS").mean()
        else:
            raise ValueError(f"Unsupported aggregation: {cfg['agg']}")

        monthly.name = cfg["col"]
        monthly_frames[cfg["col"]] = monthly
        diag["monthly_aggregation"] = cfg["agg"]
        diag["output_column"] = cfg["col"]
        diag["output_units"] = cfg["units"]
        diag["monthly_count"] = int(len(monthly))
        diag["monthly_missing"] = int(monthly.isna().sum())
        diagnostics[key] = diag

    weather_df = pd.concat(monthly_frames.values(), axis=1)
    weather_df.index.name = "date"

    # Integrate NOAA ENSO indices (ONI and MEI.v2 both cover 1990-01 to 2025-12 completely)
    oni = load_enso_series(ENSO_DIR / "oni.csv", "oni")
    mei_v2 = load_enso_series(ENSO_DIR / "meiv2.csv", "mei_v2")

    merged = weather_df.join(oni, how="left").join(mei_v2, how="left")
    merged = merged.reset_index()
    merged["year"] = merged["date"].dt.year
    merged["month"] = merged["date"].dt.month

    # Enforce column ordering
    cols = ["date", "year", "month", "rainfall_mm", "max_temp_c", "min_temp_c", "oni", "mei_v2"]
    merged = merged[cols]

    # Validate completeness and physical sanity
    missing_counts = merged.isna().sum().to_dict()
    assert sum(missing_counts.values()) == 0, f"Unexpected missing values: {missing_counts}"
    assert (merged["max_temp_c"] > merged["min_temp_c"]).all(), "Found max_temp_c <= min_temp_c!"
    assert (merged["rainfall_mm"] >= 0).all(), "Found negative rainfall!"

    # Save cleaned monthly dataset and diagnostics report
    out_csv = PROCESSED_DIR / "karnataka_monthly_weather.csv"
    merged.to_csv(out_csv, index=False)

    summary = {
        "output_csv": str(out_csv),
        "rows": int(len(merged)),
        "date_start": str(merged["date"].min().date()),
        "date_end": str(merged["date"].max().date()),
        "missing_counts": {k: int(v) for k, v in missing_counts.items()},
        "duplicate_dates": int(merged["date"].duplicated().sum()),
        "spatial_masking": diagnostics,
    }
    with open(PROCESSED_DIR / "preprocessing_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return merged, summary


if __name__ == "__main__":
    df, info = run_preprocessing()
    print(f"Saved cleaned monthly dataset: {info['output_csv']}")
    print(f"Shape: {df.shape}, Date range: {info['date_start']} to {info['date_end']}")
    print(f"Missing values: {info['missing_counts']}")
    print("\nDescriptive Statistics:")
    print(df[["rainfall_mm", "max_temp_c", "min_temp_c", "oni", "mei_v2"]].describe().round(3))
