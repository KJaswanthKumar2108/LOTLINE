# LOTLINE — Deployment Guide (`LOTLINE_DEPLOYMENT_GUIDE.md`)

## 1. Backend Deployment (Render Blueprint — `render.yaml`)
A complete [render.yaml](file:///c:/MY%20PROGRAMMING/LOTLINE/render.yaml) Blueprint is included at the repository root:
- **Runtime**: Python `3.11.9` (`PYTHON_VERSION=3.11.9`)
- **Root Directory**: `backend`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check**: `/api/health`
- **Database**: Managed PostgreSQL (`lotline-db`) wired to `DATABASE_URL`
- **Secrets to configure in Render Dashboard**:
  - `GROQ_API_KEY`
  - `HINDSIGHT_API_KEY`
  - `FRONTEND_URL` (your Vercel URL, e.g. `https://lotline.vercel.app`)

Alternatively, use `backend/Dockerfile` for any container host (Railway, Fly.io, Cloud Run).

## 2. Frontend Deployment (Vercel)
1. Import repository in Vercel with **Root Directory** set to `frontend`.
2. **Framework Preset**: Vite | **Build Command**: `npm run build` | **Output Directory**: `dist`.
3. **SPA Routing**: [frontend/vercel.json](file:///c:/MY%20PROGRAMMING/LOTLINE/frontend/vercel.json) rewrites all routes to `/index.html`.
4. **Environment Variable**:
   - `VITE_API_BASE_URL=https://<your-render-backend>.onrender.com`

## 3. Production Verification Checklist (Post-Deploy)
Once hosted credentials and URLs are provisioned:
1. `GET https://<backend>/api/health` → confirm `"status": "ok"`, `"database": "connected"`, `"groq_configured": true`, `"hindsight_configured": true`.
2. Open `https://<frontend>` in a fresh browser session → sign in as `qm@verdantvalley.demo` → verify Operational Overview, Investigation Workspace, Action Approval, Outcome Verification, Knowledge Graph, and Memory Dashboard with zero console errors.
