# LOTLINE — Final Submission Checklist (`LOTLINE_FINAL_SUBMISSION_CHECKLIST.md`)

**Date:** 2026-12-16  
**Workspace:** `c:\MY PROGRAMMING\LOTLINE`

---

## 1. Verified Technical Foundation
- [x] **PostgreSQL 18**: `alembic upgrade head` (`0001_initial`), 24 tables, 64 FKs, 87 indexes, live flagship data persisted
- [x] **Backend Automated Suite**: `.\.venv311\Scripts\pytest.exe -v` — **8 passed, 0 failed**
- [x] **Frontend Checks & Build**: `tsc --noEmit` (exit 0), `vitest` (**2 passed, 0 failed**), `vite build` (succeeded)
- [x] **Live Groq (`openai/gpt-oss-120b`)**: Verified structured JSON + Pydantic validation
- [x] **Live Hindsight Cloud (`hindsight-client 1.3.2`)**: Verified `create_bank`, `retain`, `recall`, `reflect`
- [x] **Flagship E2E (`INC-2026-014` → `021` → `025`)**: Verified on PostgreSQL 18 + Hindsight Cloud + Groq
- [x] **Browser QA (Verdant Pulse, 9 Pages + Mobile `390×844`)**: Verified with 0 console errors, 0 failed requests, 0 broken images
- [x] **Security Remediations**: Cross-org FK isolation on `incidents` & `memory/retain`, Render `postgresql+psycopg://` URL normalization, ORM `AuditLog` immutability

---

## 2. Exact Remaining Manual Actions (In Priority Order)

1. **Deploy Backend on Render**:
   - Connect repo and create Blueprint from [render.yaml](file:///c:/MY%20PROGRAMMING/LOTLINE/render.yaml) (`backend/` root, Python `3.11.9`, `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
   - Set `GROQ_API_KEY`, `HINDSIGHT_API_KEY`, `FRONTEND_URL`, and `DEMO_USER_PASSWORD`.
   - Verify `GET https://<render-url>/api/health` returns `"status": "ok"`, `"database": "connected"`.
2. **Deploy Frontend on Vercel**:
   - Import `frontend/` root (Framework: Vite, Build: `npm run build`, Output: `dist`).
   - Set `VITE_API_BASE_URL=https://<render-url>`.
   - Verify fresh-browser login, investigation, approval, and SPA refresh.
3. **Complete Band AI Desktop Compliance**:
   - Sign up / sign in at `https://app.band.ai`.
   - Download `jam-windows-x64-setup.exe` from `https://docs.band.ai`, install Band Desktop, complete the Setup Wizard, and create/join a workspace room.
   - Capture screenshots of your signed-in Band Desktop session and workspace room as hackathon submission evidence.
