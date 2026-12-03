# Deployment Guide

> **Current live deployment:** UI https://ghostterminal-three.vercel.app (Vercel project `ghostterminal`) · API https://ghostterminal-api-production.up.railway.app (Railway service `ghostterminal-api`). Redeploy: `railway up --service ghostterminal-api` in `backend/`; `vercel deploy --prod --build-env VITE_API_BASE=<api-url>` in `frontend/`.

## Local Development

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

Health check: http://localhost:8001/health

### Frontend
```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173

## Environment Variables

Create `backend/.env` to override defaults:

```
APP_VERSION=1.0.0
DATABASE_URL=sqlite+aiosqlite:///./ghostterminal.db
FIXTURES_PATH=./fixtures
MAX_SCENARIO_OPERATIONS=500
VERIFICATION_TIMEOUT_SECONDS=60
HYPOTHESIS_MAX_EXAMPLES=100
```

## Production Deployment

### Backend — Render (recommended free tier)

1. Connect GitHub repository
2. Set build command: `pip install -r backend/requirements.txt`
3. Set start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Set root directory: `backend`
5. Environment: Python 3.11

### Frontend — Vercel (recommended free tier)

1. Connect GitHub repository
2. Set framework: Vite
3. Set root directory: `frontend`
4. Build command: `npm run build`
5. Output directory: `dist`
6. Add environment variable: `VITE_API_BASE=https://your-backend.render.com`

### Frontend API proxy for production

Update `frontend/vite.config.ts` for production or use `VITE_API_BASE` env variable.

Alternatively, serve the frontend build from the FastAPI backend:
```python
from fastapi.staticfiles import StaticFiles
app.mount("/", StaticFiles(directory="../frontend/dist", html=True), name="static")
```

## Health Check

```bash
curl https://your-deployment.com/health
# {"status":"ok","version":"1.0.0","fixture_version":"1.0.0","active_mutations":[]}
```

## Known Hosting Constraints

- Free tier services may sleep after inactivity (cold start ~10 seconds)
- The backend loads fixture data on startup — ensure `fixtures/` directory is included in deployment
- Interactive session state is process-local (not shared across instances in a multi-pod deployment)
