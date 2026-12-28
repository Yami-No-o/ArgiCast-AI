# ArgiCast AI — Local Run & Production Deployment Guide

## 1. Local Development

### Step A — Start the FastAPI Backend (Port 8000)

From the `ArgiCast-AI/` root directory:

```bash
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

Verify health at `http://localhost:8000/api/health` and interactive Swagger docs at `http://localhost:8000/docs`.

### Step B — Start the Next.js Frontend (Port 3000)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` in your browser. Ensure `frontend/.env.local` contains:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

---

## 2. Production Deployment (Render Backend + Vercel Frontend)

> **Important:** Vercel hosts the Next.js frontend only. The Python ML backend must be hosted independently (e.g., Render or Railway) because it loads scikit-learn/XGBoost model artifacts (~14 MB total) and processed CSV feature stores (~17 MB total).

### Backend Deployment (Render)

1. Push the repository to GitHub (excluding `datasets/raw/`, `.venv/`, and `frontend/node_modules/`).
   - Keep `models/*/artifacts/` and `datasets/processed/{weather,yield,price}/*.csv` available to the backend runtime.
2. In Render, create a new **Web Service** from the repository (or use the included `render.yaml`):
   - **Root Directory:** `.` (project root)
   - **Build Command:** `pip install -r backend/requirements.txt`
   - **Start Command:** `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/health`
3. Set Environment Variable:
   - `ALLOWED_ORIGINS` = `https://<your-vercel-domain>.vercel.app` (comma-separated if multiple origins).

### Frontend Deployment (Vercel)

1. In Vercel, import the same GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Add Environment Variable:
   - `NEXT_PUBLIC_API_BASE_URL` = `https://<your-render-backend>.onrender.com`
4. Deploy. Vercel automatically detects Next.js (`frontend/vercel.json`) and builds the production app.

### Post-Deployment Verification

1. Check `https://<backend>/api/health` returns `"status": "healthy"` with all 3 services `true`.
2. Open the Vercel URL and verify the top-right status pill shows **3 ML Models Online**.
3. Run one live prediction on `/weather`, `/yield`, and `/price`.
