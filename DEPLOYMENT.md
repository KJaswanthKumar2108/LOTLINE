# Deployment Guide (`DEPLOYMENT.md`)

## 1. Backend Deployment (Render / Railway / Docker)
1. Provision a PostgreSQL 16+ database and copy its `DATABASE_URL` (`postgresql+psycopg://...`).
2. Set environment variables on your hosting provider (see `.env.example`):
   - `APP_ENV=production`
   - `DATABASE_URL`
   - `JWT_SECRET` (strong random 32+ byte secret)
   - `GROQ_API_KEY`, `GROQ_MODEL=llama-3.3-70b-versatile`
   - `HINDSIGHT_API_URL=https://api.hindsight.vectorize.io`
   - `HINDSIGHT_API_KEY`, `HINDSIGHT_BANK_ID=lotline-food-safety`
   - `FRONTEND_URL=https://your-vercel-app.vercel.app`
3. Build & start command (or use `backend/Dockerfile`):
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```
4. Verify `/api/health` returns `{"status": "ok", "database": "connected"}`.

## 2. Frontend Deployment (Vercel)
1. Import `frontend/` as the Root Directory in Vercel.
2. Build Command: `npm run build` | Output Directory: `dist` | Framework: `Vite`.
3. Set Environment Variable:
   - `VITE_API_BASE_URL=https://your-backend-url.onrender.com`
4. `frontend/vercel.json` is pre-configured for SPA routing fallback.
