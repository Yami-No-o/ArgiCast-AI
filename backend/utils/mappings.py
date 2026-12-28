"""
Canonical mappings between Model_Weather, Model_Yield (Track A), and Model_Price (Phase 1).
Zero model retraining — purely aligns verified crop names, district spellings,
and agricultural season windows across the three independent datasets.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

# Verified 1-to-1 mapping for the 7 commodities present in BOTH Model_Price and Model_Yield
PRICE_TO_YIELD_CROP: Dict[str, str] = {
    "Bengal Gram(Gram)(Whole)": "Gram",
    "Jowar(Sorghum)": "Jowar",
    "Maize": "Maize",
    "Mustard": "Rapeseed &Mustard",
    "Red gram/Arhar/Tur(whole)": "Arhar/Tur",
    "Safflower": "Safflower",
    "Wheat": "Wheat",
}

YIELD_TO_PRICE_CROP: Dict[str, str] = {v: k for k, v in PRICE_TO_YIELD_CROP.items()}

# Verified spelling normalization from Model_Price district names -> Model_Yield district names
PRICE_TO_YIELD_DISTRICT: Dict[str, str] = {
    "Ballari": "Bellary",
    "Bengaluru Urban": "Bengaluru urban",
    "Chikkamagaluru": "Chikmagalur",
    "Davanagere": "Davangere",
    "Kalaburagi": "Gulbarga",
    "Mysuru": "Mysore",
    "Shivamogga": "Shimoga",
    "Tumakuru": "Tumkur",
    "Vijayapura": "Bijapur",
    # Exact matches preserved explicitly
    "Bagalkot": "Bagalkot",
    "Belagavi": "Belgaum",
    "Bidar": "Bidar",
    "Chitradurga": "Chitradurga",
    "Dharwad": "Dharwad",
    "Gadag": "Gadag",
    "Hassan": "Hassan",
    "Haveri": "Haveri",
    "Koppal": "Koppal",
    "Raichur": "Raichur",
    "Yadgir": "Yadgir",
}

# Season lifecycle definitions for Option C (Forecast A = Cultivation, Forecast B = Post-Harvest)
# Each entry: (growing_months, cultivation_month, harvest_month, harvest_year_offset)
SEASON_CONFIG: Dict[str, Dict] = {
    "Kharif": {
        "growing_months": [6, 7, 8, 9],  # JJAS
        "cultivation_month": 6,          # June (Forecast A covers Jul–Dec)
        "harvest_month": 10,             # October (Forecast B covers Nov–Apr)
        "harvest_year_offset": 0,
        "label": "Kharif (Jun–Sep growing, Oct harvest)",
    },
    "Rabi": {
        "growing_months": [10, 11, 12, 1, 2],  # ONDJF
        "cultivation_month": 10,               # October (Forecast A covers Nov–Apr)
        "harvest_month": 3,                    # March next year (Forecast B covers Apr–Sep)
        "harvest_year_offset": 1,
        "label": "Rabi (Oct–Feb growing, Mar harvest)",
    },
    "Summer": {
        "growing_months": [3, 4, 5],  # MAM
        "cultivation_month": 3,       # March (Forecast A covers Apr–Sep)
        "harvest_month": 6,           # June (Forecast B covers Jul–Dec)
        "harvest_year_offset": 0,
        "label": "Summer (Mar–May growing, Jun harvest)",
    },
}

ARRIVALS_SCENARIOS: Dict[str, Tuple[str, float]] = {
    "seasonal_normal": ("Seasonal Normal (Historical Monthly Mean)", 1.0),
    "low_supply": ("Low Arrivals Scenario (-20% Supply)", 0.80),
    "high_supply": ("High Arrivals Scenario (+20% Supply)", 1.20),
}


def normalize_district_for_yield(price_district: str) -> str:
    """Map a Model_Price district name to its exact Model_Yield spelling."""
    return PRICE_TO_YIELD_DISTRICT.get(price_district, price_district)


def estimate_monthly_rainy_days(monthly_rain_mm: float) -> float:
    """
    Estimate IMD rainy days (days with >= 2.5 mm/day) from monthly accumulated
    rainfall when only monthly totals are available from recursive Weather XGBoost.
    Calibrated empirically for Karnataka (~1 rainy day per 14 mm, capped at 26 days).
    """
    if monthly_rain_mm <= 2.5:
        return 0.0
    return float(min(26.0, max(1.0, monthly_rain_mm / 14.0)))


def target_ag_season_for_month(month: int) -> str:
    """Match Model_Price target_ag_season encoding."""
    if month in (6, 7, 8, 9):
        return "Kharif"
    if month in (10, 11, 12, 1, 2):
        return "Rabi"
    return "Summer"


def enso_phase_from_oni(oni: float) -> str:
    """Match Model_Price enso_phase categorical encoding."""
    if oni >= 0.5:
        return "El_Nino"
    if oni <= -0.5:
        return "La_Nina"
    return "Neutral"
