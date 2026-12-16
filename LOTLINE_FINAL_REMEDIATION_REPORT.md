# LOTLINE — Final Remediation Report (`LOTLINE_FINAL_REMEDIATION_REPORT.md`)

**Date:** 2026-12-16

---

## Confirmed Defects Found & Remediated During Audit

| ID | Severity | Defect & Root Cause | Files Changed | Fix Implemented | Verification |
|---|---|---|---|---|---|
| **REM-01** | **P0 (Deployment Blocker)** | Render's managed PostgreSQL injects `DATABASE_URL` starting with `postgresql://` (or `postgres://`). Because `requirements.txt` uses `psycopg[binary]` (v3) without `psycopg2`, SQLAlchemy defaults to `psycopg2` and would fail on Render startup. Also `render.yaml` did not run `alembic upgrade head` before `uvicorn`. | `backend/app/config.py`, `render.yaml` | Added `@field_validator("DATABASE_URL")` normalizing `postgres://` and `postgresql://` to `postgresql+psycopg://`. Updated `render.yaml` `startCommand` to `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`. | Verified in `test_database_url_normalization_and_cross_org_fk_isolation` (`pytest`: 8/8 passed) |
| **REM-02** | **P1 (Cross-Tenant Security)** | `POST /api/incidents` accepted `supplier_id`, `ingredient_id`, `batch_id`, and `facility_id` without verifying those UUIDs belong to `current_user.organisation_id`. | `backend/app/routers/incidents.py` | Added explicit `organisation_id == current_user.organisation_id` ownership checks for every supplied FK, returning `404` on cross-org references. | Verified in `test_database_url_normalization_and_cross_org_fk_isolation` (`404` returned) |
| **REM-03** | **P1 (Cross-Tenant Security)** | `POST /api/memory/retain` accepted `incident_id`, `investigation_id`, and `corrective_action_id` without verifying those UUIDs belong to `current_user.organisation_id`. | `backend/app/routers/memory.py` | Added explicit `organisation_id == current_user.organisation_id` ownership checks for all three optional FKs, returning `404` on cross-org references. | Verified in `test_database_url_normalization_and_cross_org_fk_isolation` (`404` returned) |

## Remaining Non-Blocking Observations (Documented)
- **ORM-only AuditLog Immutability (P2)**: Enforced via SQLAlchemy `before_update`/`before_delete` events (`entities.py`); PostgreSQL DB triggers can be added via a future Alembic migration if raw SQL protection is required.
- **Health Endpoint Probe Scope (P3)**: `/api/health` checks live PostgreSQL connectivity (`SELECT 1`) and configuration booleans for Groq/Hindsight rather than issuing billable external LLM/memory calls on every health probe.
