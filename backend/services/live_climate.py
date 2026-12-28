"""
Live Climate Ingestion Clients (Open-Meteo Weather + NOAA PSL ENSO/IOD)
=======================================================================
Fetches live recent Karnataka weather from Open-Meteo (free, no API key) and
live monthly climate indices (ONI, RONI, MEI.v2, DMI) from NOAA PSL with
TTL caching and automatic graceful fallback to local cached datasets.

Every response explicitly reports data freshness & provenance so the UI never
silently presents cached fallback data as live API data.
"""

from __future__ import annotations

import logging
import time
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple

import httpx
import numpy as np
import pandas as pd

from backend.config import PROJECT_ROOT, WEATHER_DATA_PATH

logger = logging.getLogger("argicast.live_climate")

ENSO_RAW_DIR = PROJECT_ROOT / "datasets" / "raw" / "ENSO_IOD"

# Stratified Karnataka coordinates (Coastal, Malnad, North Interior, South Interior)
KARNATAKA_SAMPLE_POINTS: List[Tuple[str, float, float]] = [
    ("Bengaluru (South Interior)", 12.97, 77.59),
    ("Mysuru (South Interior)", 12.30, 76.64),
    ("Belagavi (North Interior)", 15.85, 74.50),
    ("Kalaburagi (North Interior)", 17.33, 76.83),
    ("Mangaluru (Coastal)", 12.91, 74.86),
    ("Shivamogga (Malnad)", 13.93, 75.57),
]

NOAA_URLS = {
    "oni": "https://psl.noaa.gov/data/correlation/oni.data",
    "roni": "https://psl.noaa.gov/data/correlation/roni.data",
    "mei_v2": "https://psl.noaa.gov/data/correlation/meiv2.data",
    "dmi": "https://psl.noaa.gov/data/correlation/dmi.had.long.data",
}

NOAA_LOCAL_FILES = {
    "oni": ENSO_RAW_DIR / "oni.csv",
    "roni": ENSO_RAW_DIR / "roni.csv",
    "mei_v2": ENSO_RAW_DIR / "meiv2.csv",
    "dmi": ENSO_RAW_DIR / "dmi.had.long.csv",
}


def _parse_noaa_psl_table(text: str) -> pd.Series:
    """Parse standard NOAA PSL fixed-width year + 12 monthly columns table."""
    records: List[Tuple[pd.Timestamp, float]] = []
    for line in text.splitlines():
        parts = line.strip().split()
        if len(parts) < 13:
            continue
        try:
            yr = int(parts[0])
            if not (1940 <= yr <= 2100):
                continue
            vals = [float(x) for x in parts[1:13]]
        except ValueError:
            continue
        for m_idx, v in enumerate(vals, start=1):
            if v <= -9.9:
                continue
            records.append((pd.Timestamp(year=yr, month=m_idx, day=1), v))
    if not records:
        return pd.Series(dtype=float)
    s = pd.Series(dict(records)).sort_index()
    return s


def _load_local_noaa_series(key: str) -> pd.Series:
    path = NOAA_LOCAL_FILES[key]
    if not path.exists():
        if key in ("oni", "mei_v2") and WEATHER_DATA_PATH.exists():
            base = pd.read_csv(WEATHER_DATA_PATH, usecols=["date", key])
            base["date"] = pd.to_datetime(base["date"]).dt.to_period("M").dt.to_timestamp()
            base[key] = pd.to_numeric(base[key], errors="coerce")
            return base.dropna(subset=[key]).set_index("date")[key].sort_index()
        return pd.Series(dtype=float)
    df = pd.read_csv(path)
    df.columns = ["date", key]
    if key == "dmi":
        df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
    else:
        df["date"] = pd.to_datetime(df["date"])
    df[key] = pd.to_numeric(df[key], errors="coerce")
    df.loc[df[key] <= -9.9, key] = np.nan
    df["date"] = df["date"].dt.to_period("M").dt.to_timestamp()
    return df.dropna(subset=[key]).set_index("date")[key].sort_index()


class LiveClimateClient:
    """Caches live Open-Meteo + NOAA PSL updates with graceful local fallback."""

    def __init__(self, weather_ttl_sec: int = 21600, noaa_ttl_sec: int = 86400) -> None:
        self.weather_ttl_sec = weather_ttl_sec
        self.noaa_ttl_sec = noaa_ttl_sec
        self._weather_cache: Optional[pd.DataFrame] = None
        self._weather_fetched_at: float = 0.0
        self._weather_status: Dict[str, Any] = {}
        self._noaa_cache: Optional[pd.DataFrame] = None
        self._noaa_fetched_at: float = 0.0
        self._noaa_status: Dict[str, Any] = {}

        # Load base historical weather once
        self._base_weather = pd.read_csv(WEATHER_DATA_PATH)
        self._base_weather["date"] = pd.to_datetime(self._base_weather["date"])
        self._base_weather = self._base_weather.sort_values("date").reset_index(drop=True)

    def get_noaa_indices(self, force_refresh: bool = False) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        now = time.time()
        if not force_refresh and self._noaa_cache is not None and (now - self._noaa_fetched_at) < self.noaa_ttl_sec:
            return self._noaa_cache.copy(), dict(self._noaa_status)

        series_map: Dict[str, pd.Series] = {}
        live_ok: List[str] = []
        fallback_used: List[str] = []

        for key, url in NOAA_URLS.items():
            try:
                resp = httpx.get(url, timeout=6.0, follow_redirects=True)
                resp.raise_for_status()
                s = _parse_noaa_psl_table(resp.text)
                if len(s) > 100:
                    series_map[key] = s
                    live_ok.append(key)
                    continue
            except Exception as exc:
                logger.warning("NOAA live fetch failed for %s (%s); using local CSV fallback.", key, exc)

            series_map[key] = _load_local_noaa_series(key)
            fallback_used.append(key)

        df_noaa = pd.DataFrame(series_map).sort_index()
        df_noaa.index.name = "date"
        latest_valid = {
            k: s.dropna().index.max().strftime("%Y-%m") if not s.dropna().empty else None
            for k, s in series_map.items()
        }
        status = {
            "source": "live_api" if len(live_ok) == len(NOAA_URLS) else ("partial_live" if live_ok else "cached_fallback"),
            "live_indices": live_ok,
            "fallback_indices": fallback_used,
            "latest_valid_month": latest_valid,
        }
        self._noaa_cache = df_noaa
        self._noaa_fetched_at = now
        self._noaa_status = status
        return df_noaa.copy(), dict(status)

    def get_stitched_monthly_weather(self, force_refresh: bool = False) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Return Karnataka monthly weather starting from 1990-01 IMD history,
        appending any complete recent months available from Open-Meteo Archive
        after 2025-12, and joined with latest NOAA ONI / MEI.v2 / RONI / DMI.
        """
        now = time.time()
        if not force_refresh and self._weather_cache is not None and (now - self._weather_fetched_at) < self.weather_ttl_sec:
            return self._weather_cache.copy(), dict(self._weather_status)

        df_noaa, noaa_status = self.get_noaa_indices(force_refresh=force_refresh)
        base = self._base_weather.copy()
        last_imd = base["date"].max()

        # Fetch complete months after last_imd up to yesterday via Open-Meteo Archive
        yesterday = date.today() - timedelta(days=2)
        start_fetch = (last_imd + pd.DateOffset(months=1)).date()
        live_rows: List[Dict[str, Any]] = []
        open_meteo_source = "cached_fallback"
        open_meteo_note = "Using verified IMD historical series through 2025-12."

        if start_fetch < yesterday:
            try:
                monthly_frames = []
                for _, lat, lon in KARNATAKA_SAMPLE_POINTS:
                    resp = httpx.get(
                        "https://archive-api.open-meteo.com/v1/archive",
                        params={
                            "latitude": lat,
                            "longitude": lon,
                            "start_date": start_fetch.isoformat(),
                            "end_date": yesterday.isoformat(),
                            "daily": "precipitation_sum,temperature_2m_max,temperature_2m_min",
                            "timezone": "Asia/Kolkata",
                        },
                        timeout=8.0,
                    )
                    resp.raise_for_status()
                    daily = resp.json().get("daily", {})
                    if not daily or not daily.get("time"):
                        continue
                    ddf = pd.DataFrame(
                        {
                            "date": pd.to_datetime(daily["time"]),
                            "rain": pd.to_numeric(daily["precipitation_sum"], errors="coerce"),
                            "tmax": pd.to_numeric(daily["temperature_2m_max"], errors="coerce"),
                            "tmin": pd.to_numeric(daily["temperature_2m_min"], errors="coerce"),
                        }
                    ).dropna()
                    ddf["month_start"] = ddf["date"].dt.to_period("M").dt.to_timestamp()
                    # Keep only months with >= 25 observed days
                    counts = ddf.groupby("month_start")["rain"].count()
                    full_months = counts[counts >= 25].index
                    ddf = ddf[ddf["month_start"].isin(full_months)]
                    if ddf.empty:
                        continue
                    mdf = ddf.groupby("month_start").agg(
                        rainfall_mm=("rain", "sum"),
                        max_temp_c=("tmax", "mean"),
                        min_temp_c=("tmin", "mean"),
                    )
                    monthly_frames.append(mdf)

                if monthly_frames:
                    combined = pd.concat(monthly_frames).groupby(level=0).mean().sort_index()
                    for dt_idx, row in combined.iterrows():
                        live_rows.append(
                            {
                                "date": dt_idx,
                                "year": dt_idx.year,
                                "month": dt_idx.month,
                                "rainfall_mm": float(row["rainfall_mm"]),
                                "max_temp_c": float(row["max_temp_c"]),
                                "min_temp_c": float(row["min_temp_c"]),
                            }
                        )
                    open_meteo_source = "live_api"
                    open_meteo_note = (
                        f"Stitched {len(live_rows)} complete month(s) from Open-Meteo Archive "
                        f"({combined.index.min().strftime('%Y-%m')} to {combined.index.max().strftime('%Y-%m')})."
                    )
            except Exception as exc:
                logger.warning("Open-Meteo Archive fetch failed (%s); falling back to IMD cache.", exc)
                open_meteo_note = f"Open-Meteo unavailable ({type(exc).__name__}); using cached IMD history."

        if live_rows:
            live_df = pd.DataFrame(live_rows)
            merged = pd.concat([base[["date", "year", "month", "rainfall_mm", "max_temp_c", "min_temp_c"]], live_df], ignore_index=True)
        else:
            merged = base[["date", "year", "month", "rainfall_mm", "max_temp_c", "min_temp_c"]].copy()

        merged = merged.drop_duplicates(subset=["date"]).sort_values("date").reset_index(drop=True)
        merged = merged.set_index("date").join(df_noaa, how="left")
        # Forward-fill trailing 1-2 unpublished NOAA months explicitly (LOCF)
        for col in ("oni", "mei_v2", "roni", "dmi"):
            if col in merged.columns:
                merged[col] = merged[col].ffill()
        merged = merged.reset_index()

        status = {
            "open_meteo_source": open_meteo_source,
            "open_meteo_note": open_meteo_note,
            "latest_weather_month": merged["date"].max().strftime("%Y-%m"),
            "noaa": noaa_status,
        }
        self._weather_cache = merged
        self._weather_fetched_at = now
        self._weather_status = status
        return merged.copy(), dict(status)
