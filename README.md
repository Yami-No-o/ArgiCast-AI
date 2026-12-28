# ArgiCast AI — Karnataka Agricultural Forecasting Platform

**AIML Engineering Lab Project** | Architecture B (Three Independent Parallel ML Modules)

ArgiCast AI is a full-stack agricultural forecasting and decision-support application for **Karnataka, India**, integrating three independently trained machine-learning models through a **FastAPI** backend and **Next.js + Tailwind CSS** dashboard:

| Module | Owner | Selected ML Model | Prediction Target (Units) |
|---|---|---|---|
| **Weather** | Arya | XGBoost (3 separate models) | Monthly Rainfall (`mm/month`), Max Temp (`°C`), Min Temp (`°C`) |
| **Crop Yield** | Anuranjan | Track A Hybrid XGBoost (Common + Crop-Specific Router) | District × Crop × Season Yield (`tonnes/hectare`) |
| **Wholesale Price** | Chethan | Phase 1 Random Forest ($\Delta P$ target) | APMC × Commodity Wholesale Modal Price (`₹/quintal`) |

## Quick Start

### 1. Run Backend (FastAPI)
```bash
uvicorn backend.main:app --reload --port 8000
```

### 2. Run Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

### 3. Run Backend Test Suite
```bash
python backend/tests/test_api.py
```

## Documentation
- [Weather Module Report](documentation/weather_module_report.md)
- [Yield Module Report](documentation/yield_module_report.md)
- [Price Module Report](documentation/price_module_report.md)
- [System Architecture](documentation/system_architecture.md)
- [Deployment Guide](documentation/deployment_guide.md)
