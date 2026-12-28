"""End-to-end tests for the Integrated Dual-Horizon Option C endpoints."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app


def run_integrated_tests() -> None:
    with TestClient(app) as client:
        r_meta = client.get("/api/integrated/metadata")
        assert r_meta.status_code == 200, r_meta.text
        meta = r_meta.json()
        assert len(meta["commodities"]) == 7, meta["commodities"]
        print(f"[PASS] GET /api/integrated/metadata -> 7 commodities, live status: {meta['live_data_status']['open_meteo_source']} / NOAA: {meta['live_data_status']['noaa']['source']}")

        payload = {
            "commodity": "Maize",
            "apmc": "Davangere APMC",
            "season": "Kharif",
            "cycle_year": 2025,
            "arrivals_scenario": "seasonal_normal",
        }
        r_cmp = client.post("/api/integrated/compare", json=payload)
        assert r_cmp.status_code == 200, r_cmp.text
        data = r_cmp.json()
        fa = data["forecast_a"]
        fb = data["forecast_b"]
        assert len(fa["stage3_price"]["monthly_forecasts"]) == 6
        assert len(fb["stage3_price"]["monthly_forecasts"]) == 6
        print(
            f"[PASS] Forecast A (Cultivation): {fa['stage3_price']['forecast_start_month']}..{fa['stage3_price']['forecast_end_month']} | "
            f"Yield={fa['stage2_yield']['yield_t_per_ha']} t/ha ({fa['stage2_yield']['provenance']}) | "
            f"h+1=₹{fa['stage3_price']['monthly_forecasts'][0]['predicted_modal_price_rs_q']}/q -> "
            f"h+6=₹{fa['stage3_price']['monthly_forecasts'][5]['predicted_modal_price_rs_q']}/q"
        )
        print(
            f"[PASS] Forecast B (Post-Harvest): {fb['stage3_price']['forecast_start_month']}..{fb['stage3_price']['forecast_end_month']} | "
            f"Yield={fb['stage2_yield']['yield_t_per_ha']} t/ha ({fb['stage2_yield']['provenance']}) | "
            f"h+1=₹{fb['stage3_price']['monthly_forecasts'][0]['predicted_modal_price_rs_q']}/q -> "
            f"h+6=₹{fb['stage3_price']['monthly_forecasts'][5]['predicted_modal_price_rs_q']}/q"
        )

        # Verify unsupported crop (Ragi) is cleanly rejected with 422
        r_ragi = client.post(
            "/api/integrated/forecast-a",
            json={"commodity": "Ragi", "apmc": "Mysuru APMC", "season": "Kharif", "cycle_year": 2025},
        )
        assert r_ragi.status_code == 422, r_ragi.text
        print("[PASS] Unsupported integrated commodity ('Ragi') rejected cleanly (422)")

    print("\nALL INTEGRATED OPTION C BACKEND TESTS PASSED!")


if __name__ == "__main__":
    run_integrated_tests()
