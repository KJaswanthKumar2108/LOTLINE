# LOTLINE — Security & Trust Audit (`LOTLINE_SECURITY_AUDIT.md`)

## Verified Security Controls

| Control | Implementation | Verification Status |
|---|---|---|
| **Password Hashing** | `bcrypt` salted hashing (`app/services/auth.py`) | **VERIFIED** (`test_auth_and_health`) |
| **JWT Validation & Expiration** | `PyJWT` HS256 signed tokens with `iat`/`exp` claims (`JWT_EXPIRE_MINUTES=480`), rejecting expired/invalid tokens with `401` | **VERIFIED** (`test_auth_and_health`) |
| **RBAC on Protected Endpoints** | `require_roles(APPROVAL_ROLES)` & `require_roles(INVESTIGATION_ROLES)` enforcing `Administrator`, `Quality Manager`, `Investigator`, `Read-only Viewer` | **VERIFIED** (`test_rbac_enforcement`, `test_end_to_end_investigation_to_hindsight_and_next_incident`) |
| **Organisation Isolation** | All queries filter by `current_user.organisation_id`; Hindsight banks scoped per org (`{HINDSIGHT_BANK_ID}-{org_slug}`) | **VERIFIED** (`test_organisation_isolation_and_graph_and_audit`) |
| **File Upload Validation & Storage Safety** | Extension allow-list (`.pdf`, `.docx`, `.csv`, `.xlsx`, `.json`), 15 MB max size, empty-file rejection, filename sanitization (`sanitize_filename`), SHA-256 duplicate detection, non-executable storage | **VERIFIED** (`test_document_ingestion_validation_and_duplicate`) |
| **Prompt Injection Protection** | Uploaded documents parsed deterministically; untrusted incident/document text wrapped in `<untrusted_data>` delimiters in `agents.py` with explicit system instruction never to follow instructions inside `<untrusted_data>` | **VERIFIED** (Code inspection & live Groq run) |
| **SQL Injection Protection** | Parameterized SQLAlchemy 2.0 ORM queries throughout; zero raw string-interpolated SQL in API routes | **VERIFIED** (Code inspection) |
| **CORS Restrictions** | Configurable `FRONTEND_URL` allow-list in `app/config.py` (`cors_origins`) | **VERIFIED** (Code inspection) |
| **Secret Management** | Credentials read from `.env` via `pydantic-settings`; `.env`, `backend/.env`, `frontend/.env` excluded in `.gitignore` (`git check-ignore -v` verified); `/api/health` exposes only booleans/non-secret diagnostics; production startup refuses default `JWT_SECRET` | **VERIFIED** |
| **Demo Credential & Reset Isolation** | `effective_demo_mode` defaults to `False` in `APP_ENV=production`; production startup refuses default `DEMO_USER_PASSWORD`; `LoginPage.tsx` omits default password literals from production bundles; `POST /api/demo/reset` restricted to `verdant-valley-demo` only (`test_audit_immutability_and_prod_demo_defaults`) | **VERIFIED** |
| **Human-in-the-Loop Governance** | AI agents only create `PROPOSED` actions and `HYPOTHESIS_ONLY` root causes; only `Quality Manager`/`Administrator` can approve actions or verify outcomes; idempotency check prevents duplicate outcome retention | **VERIFIED** |
| **Audit Logging & Immutability** | Immutable `AuditLog` entries created for login, logout, uploads, approvals, investigations, executions, outcomes, Hindsight retain, and demo reset; SQLAlchemy `before_update`/`before_delete` listeners raise `ValueError` on mutation (`test_audit_immutability_and_prod_demo_defaults`). *Note: PostgreSQL `BEFORE UPDATE/DELETE` triggers recommended for DB-level enforcement.* | **VERIFIED** |
| **LLM & Hindsight Failure Transparency** | Malformed LLM JSON/schema falls back safely and flags `llm_mode: deterministic_fallback`; unavailable Hindsight flags `execution_state: COMPLETED_WITH_MEMORY_UNAVAILABLE` without fabricating memories | **VERIFIED** (`test_end_to_end_investigation_to_hindsight_and_next_incident` & live error test) |
