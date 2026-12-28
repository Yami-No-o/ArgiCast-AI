"""
End-to-end backend test suite for ArgiCast AI.
Tests:
  1. Health and Metadata endpoints
  2. Real ML predictions for Weather, Yield, and Price
  3. Direct Python service vs FastAPI HTTP response numerical parity
  4. Input validation and unsupported combination error handling
"""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app


def run_all_tests() -> None:
    with TestClient(app) as client:
        # 1. Root & Health
        r_root = client.get("/")
        assert r_root.status_code == 200, r_root.text
        r_health = client.get("/api/health")
        assert r_health.status_code == 200, r_health.text
        h = r_health.json()
        assert h["status"] == "healthy" and all(h["services"].values()), h
        print("[PASS] GET / and GET /api/health -> all 3 services healthy")

        # 2. Metadata
        r_meta = client.get("/api/metadata")
        assert r_meta.status_code == 200, r_meta.text
        meta = r_meta.json()
        assert len(meta["yield"]["districts"]) == 31
        assert len(meta["yield"]["crops"]) == 58
        assert len(meta["price"]["commodities"]) == 7
        assert len(meta["price"]["apmcs"]) == 92
        print("[PASS] GET /api/metadata -> 31 districts, 58 crops, 7 commodities, 92 APMCs")

        # 3. Weather real prediction (2026-01 operational + 2025-12 held-out) + direct parity
        r_w = client.post("/api/weather/predict", json={"target_year": 2026, "target_month": 1})
        assert r_w.status_code == 200, r_w.text
        w_api = r_w.json()
        w_direct = app.state.weather_service.predict(2026, 1)
        assert w_api["predictions"]["rainfall_mm"]["value"] == w_direct["predictions"]["rainfall_mm"]["value"]
        assert w_api["predictions"]["max_temp_c"]["value"] == w_direct["predictions"]["max_temp_c"]["value"]
        assert w_api["predictions"]["min_temp_c"]["value"] == w_direct["predictions"]["min_temp_c"]["value"]
        print(
            f"[PASS] POST /api/weather/predict (2026-01): "
            f"rain={w_api['predictions']['rainfall_mm']['value']} mm, "
            f"tmax={w_api['predictions']['max_temp_c']['value']} °C, "
            f"tmin={w_api['predictions']['min_temp_c']['value']} °C"
        )

        # Weather invalid date (out of coverage)
        r_w_bad = client.post("/api/weather/predict", json={"target_year": 2026, "target_month": 6})
        assert r_w_bad.status_code == 422, r_w_bad.text
        print("[PASS] Weather out-of-coverage date rejected cleanly (422)")

        # 4. Yield real prediction (pick a valid Mysuru / Ragi / Kharif year from metadata)
        y_combos = meta["yield"]["combinations"]
        dist = "Mysuru" if "Mysuru" in y_combos else list(y_combos.keys())[0]
        crop = "Ragi" if "Ragi" in y_combos[dist] else list(y_combos[dist].keys())[0]
        season = "Kharif" if "Kharif" in y_combos[dist][crop] else list(y_combos[dist][crop].keys())[0]
        yr = y_combos[dist][crop][season][-1]

        r_y = client.post(
            "/api/yield/predict",
            json={"district": dist, "crop": crop, "season": season, "target_year": yr},
        )
        assert r_y.status_code == 200, r_y.text
        y_api = r_y.json()
        y_direct = app.state.yield_service.predict(dist, crop, season, yr)
        assert y_api["predicted_yield_t_per_ha"] == y_direct["predicted_yield_t_per_ha"]
        print(
            f"[PASS] POST /api/yield/predict ({dist}, {crop}, {season}, {yr}): "
            f"pred={y_api['predicted_yield_t_per_ha']} t/ha ({y_api['hybrid_routing_used']}), "
            f"actual={y_api['actual_yield_t_per_ha']}, persistence={y_api['persistence_baseline_t_per_ha']}"
        )

        # Yield unsupported combination
        r_y_bad = client.post(
            "/api/yield/predict",
            json={"district": "Atlantis", "crop": "Ragi", "season": "Kharif", "target_year": 2020},
        )
        assert r_y_bad.status_code == 422, r_y_bad.text
        print("[PASS] Yield unsupported district rejected cleanly (422)")

        # 5. Price real prediction (Maize / Davangere APMC / latest date) + direct parity
        p_combos = meta["price"]["combinations"]
        comm = "Maize"
        apmc = "Davangere APMC" if "Davangere APMC" in p_combos[comm] else list(p_combos[comm].keys())[0]
        latest_ym = p_combos[comm][apmc][-1]
        py, pm = map(int, latest_ym.split("-"))

        r_p = client.post(
            "/api/price/predict",
            json={"apmc": apmc, "commodity": comm, "target_year": py, "target_month": pm},
        )
        assert r_p.status_code == 200, r_p.text
        p_api = r_p.json()
        p_direct = app.state.price_service.predict(apmc, comm, py, pm)
        assert p_api["predicted_modal_price_rs_q"] == p_direct["predicted_modal_price_rs_q"]
        assert abs(
            (p_api["previous_modal_price_rs_q"] + p_api["predicted_price_change_rs_q"])
            - p_api["predicted_modal_price_rs_q"]
        ) < 0.02
        print(
            f"[PASS] POST /api/price/predict ({comm}, {apmc}, {latest_ym}): "
            f"pred=₹{p_api['predicted_modal_price_rs_q']}/q, "
            f"prev=₹{p_api['previous_modal_price_rs_q']}/q, "
            f"delta={p_api['predicted_price_change_rs_q']:+.2f}, "
            f"actual=₹{p_api['actual_modal_price_rs_q']}/q"
        )

        # Price unsupported combination
        r_p_bad = client.post(
            "/api/price/predict",
            json={"apmc": "Unknown APMC", "commodity": "Maize", "target_year": 2025, "target_month": 12},
        )
        assert r_p_bad.status_code == 422, r_p_bad.text
        print("[PASS] Price unsupported APMC rejected cleanly (422)")

    print("\nALL BACKEND TESTS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    run_all_tests()
