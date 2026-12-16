# LOTLINE — Automated & Live Test Report (`LOTLINE_TEST_REPORT.md`)

**Date:** 2026-12-16  
**Python Environment:** `backend\.venv311` (`Python 3.11.9`)  
**Node Environment:** `v26.13.0`

---

## 1. Automated Backend Suite (`pytest -v`)
- **Command**: `cd backend; .\.venv311\Scripts\pytest.exe -v`
- **Database**: Isolated SQLite (`test_lotline.db`, disposed at teardown)
- **External Services**: Mocked Hindsight responses & deterministic LLM fallback (explicitly separated from live tests below)
- **Result**: **7 passed, 0 failed**
  - `test_auth_and_health` — **PASSED**
  - `test_rbac_enforcement` — **PASSED**
  - `test_supplier_and_batch_traceability` — **PASSED**
  - `test_document_ingestion_validation_and_duplicate` — **PASSED**
  - `test_end_to_end_investigation_to_hindsight_and_next_incident` — **PASSED**
  - `test_organisation_isolation_and_graph_and_audit` — **PASSED**
  - `test_audit_immutability_and_prod_demo_defaults` — **PASSED**

---

## 2. Automated Frontend Suite & Build
- **Unit/Component Tests (`npm test`)**: **2 passed, 0 failed** (`src/App.test.tsx`, Vitest `v2.1.9` + `@testing-library/react` + `jsdom`)
- **TypeScript Check (`tsc --noEmit`)**: **PASSED** (exit 0)
- **Production Build (`npm run build`)**: **PASSED** (`tsc -b && vite build` in 3.76s, `dist/assets/index-C2bVo7lj.js` 263.67 kB)

---

## 3. Live External Integration Tests (Real Hindsight Cloud + Real Groq)
- **Command**: `cd backend; .\.venv311\Scripts\python.exe tests\run_live_flagship_demo.py`
- **Database**: Ephemeral SQLite (`live_flagship_ephemeral.db` — PostgreSQL 18 blocked on missing password)
- **External Services**: **Real** Hindsight Cloud (`https://api.hindsight.vectorize.io`, isolated bank `lotline-flagship-live-verdant-valley-demo`) + **Real** Groq API (`openai/gpt-oss-120b`)
- **Result**: **PASSED (exit 0)**
  - `STEP A`: Retained `INC-2026-014` (`INEFFECTIVE` COA action) → `RETAIN_COMPLETED`
  - `STEP B`: Investigated `INC-2026-021` via 5-agent orchestrator → `COMPLETED` (`duration_ms=16394`, `llm_mode='groq'`, `model='openai/gpt-oss-120b'`, `recalled_memories=12`)
  - `STEP C`: Approved (`QM`), Executed (`Investigator`), Verified `EFFECTIVE` (`QM`) → `RETAIN_COMPLETED`
  - `STEP D`: Investigated `INC-2026-025` → `COMPLETED`, `recalled_memories=16` (newly learned `INC-2026-021` outcome retrieved + live Hindsight Reflection synthesized).
  - Rate-limit resilience observed live: Groq `429 Too Many Requests` retried cleanly after 8s and succeeded with `200 OK`.

---

## 4. Blocked Tests
- **PostgreSQL 18 Live Migration, CRUD & Full-Stack E2E**: **BLOCKED** — `DATABASE_URL` in `backend/.env` has no password (`fe_sendauth: no password supplied`).
