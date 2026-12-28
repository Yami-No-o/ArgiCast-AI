# ArgiCast AI — System Architecture Documentation

## 1. Architecture B: Three Independent Parallel ML Modules

ArgiCast AI integrates three independently trained machine-learning modules behind a unified FastAPI backend and Next.js + Tailwind CSS dashboard:

```text
                       USER
                         |
                         v
            NEXT.JS + TAILWIND DASHBOARD
           (/, /weather, /yield, /price, /about)
                         |
                    HTTP JSON API
              (NEXT_PUBLIC_API_BASE_URL)
                         |
                         v
                 FASTAPI BACKEND
             (backend/main.py, Port 8000)
                         |
       -------------------------------------
       |                 |                 |
       v                 v                 v
  WEATHER SERVICE   YIELD SERVICE    PRICE SERVICE
  (XGBoost x3)      (Hybrid XGBoost) (Phase 1 RF)
       |                 |                 |
  models/weather/   models/yield/    models/price/
   artifacts/*.pkl   artifacts/*.joblib artifacts/*.joblib
```

### Why Independent Parallel Modules?
- Weather predictions are **not** fed into Yield; Yield predictions are **not** fed into Price.
- Prevents compounding forecast errors across domains.
- Each module retrieves its own validated historical datasets (`datasets/processed/{weather,yield,price}/`) and reproduces the exact training-time feature pipeline.

---

## 2. Module Specifications

| Module | Owner | Model Artifact(s) | Historical Feature Store | Output & Units |
|---|---|---|---|---|
| **Weather** | Arya | `rainfall_model.pkl`, `max_temp_model.pkl`, `min_temp_model.pkl` + `*_preprocessor.pkl` | `datasets/processed/weather/karnataka_monthly_weather.csv` (432 months, 1990–2025) | Rainfall (`mm/month`), Max Temp (`°C`), Min Temp (`°C`) |
| **Crop Yield** | Anuranjan | `common_xgboost.joblib`, `crop_specific_models.joblib`, `hybrid_router.joblib` | `datasets/processed/yield/yield_features.csv` (31,547 rows, 31 districts, 58 crops, 1997–2022) | Crop Yield (`tonnes/hectare`) + hybrid routing info |
| **Wholesale Price** | Chethan | `random_forest_model.joblib` (Phase 1, 52 features, $\Delta P$ target) | `datasets/processed/price/price_training_dataset.csv` (7,654 rows, 7 commodities, 92 active APMCs, 2021–2026) | Wholesale Modal Price (`₹/quintal`) via $P_t + \widehat{\Delta P}_{t+1}$ |

---

## 3. API Endpoints

- `GET /` — Application metadata and endpoint directory.
- `GET /api/health` — Live model-loading status for all 3 services.
- `GET /api/metadata` — Supported districts, crops, seasons, APMCs, commodities, valid date ranges, and cascading combination maps.
- `POST /api/weather/predict` — Body: `{"target_year": 2026, "target_month": 1}`
- `POST /api/yield/predict` — Body: `{"district": "Bagalkot", "crop": "Ragi", "season": "Kharif", "target_year": 2022}`
- `POST /api/price/predict` — Body: `{"apmc": "Davangere APMC", "commodity": "Maize", "target_year": 2026, "target_month": 1}`
