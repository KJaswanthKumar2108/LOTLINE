# LOTLINE — Institutional Memory Intelligence Platform for Food Safety Operations

> *"Every incident remembered. Every batch traceable. Every future decision better informed."*

LOTLINE is an outcome-driven institutional memory and operational intelligence platform built for food-safety operations. Instead of treating each incident in isolation, LOTLINE connects historical evidence, supply-chain relationships, corrective actions, and human-verified outcomes—powered by **Hindsight**—so every future investigation learns from what actually worked and what failed.

## Key Capabilities

- **7 Integrated Screens**: Operational Overview, Investigation Workspace, Supplier Intelligence, Batch Intelligence, Knowledge Graph Explorer, Institutional Memory Dashboard, and Action & Audit Centre, plus Document Ingestion.
- **5-Agent Central Orchestrator**: Evidence Intelligence, Relationship Intelligence, Investigation, Corrective Action, and Memory & Learning agents coordinated deterministically.
- **Official Hindsight Integration**: Uses `hindsight-client` (`create_bank`, `retain`, `recall`, `reflect`) with organisation-scoped memory banks and honest unavailability reporting.
- **Human-in-the-Loop Governance**: RBAC (`Administrator`, `Quality Manager`, `Investigator`, `Read-only Viewer`), explicit separation of confirmed facts vs. inferred relationships vs. unverified hypotheses, and immutable audit logging.

## Quick Start (Local Development)

### 1. Environment Configuration
Copy `.env.example` to `.env` at the repository root and configure:
- `DATABASE_URL` (PostgreSQL 16+/18)
- `GROQ_API_KEY` and `GROQ_MODEL`
- `HINDSIGHT_API_URL`, `HINDSIGHT_API_KEY`, `HINDSIGHT_BANK_ID`
- `JWT_SECRET`

### 2. Backend (FastAPI + PostgreSQL)
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 3. Frontend (React + Vite + Tailwind CSS)
```powershell
cd frontend
npm run dev
```
Open `http://localhost:5173`.

### 4. Synthetic Demo Credentials (`Verdant Valley Foods Ltd. [DEMO]`)
- **Quality Manager**: `qm@verdantvalley.demo` / `LotlineDemo2026!`
- **Investigator**: `investigator@verdantvalley.demo` / `LotlineDemo2026!`
- **Administrator**: `admin@verdantvalley.demo` / `LotlineDemo2026!`
- **Read-only Viewer**: `viewer@verdantvalley.demo` / `LotlineDemo2026!`

## Flagship Demonstration Workflow (Steps 1–15)
1. Sign in as **Investigator** (`investigator@verdantvalley.demo`) and upload inspection/batch/complaint documents on **Document Ingestion**.
2. Open **Investigation Workspace** and select `INC-2026-021` (*Recurring Nordic Cold Dairy Cream Spoilage*).
3. Click **Run Investigation**: the orchestrator surfaces historical incident `INC-2026-014` where COA re-submission was **VERIFIED INEFFECTIVE**, recalls Hindsight memories, and proposes a physical dock & seal audit.
4. Sign in as **Quality Manager** (`qm@verdantvalley.demo`), open **Action & Audit Centre**, **Approve** the recommendation, record execution, and **Verify Outcome** (`EFFECTIVE` / `INEFFECTIVE` / `INCONCLUSIVE`).
5. Verification triggers `hindsight_service.retain_experience(...)` to store the verified experience in Hindsight Cloud.
6. Create/investigate a subsequent related incident (`INC-2026-024`) and observe the newly retained experience retrieved in Hindsight Recall & Reflection.

## Band AI Desktop Requirement (Hack With Hyderabad 4.0)
Hack With Hyderabad 4.0 requires participants to download and use **Band Desktop** (`https://docs.band.ai`).
- **Status**: LOTLINE does not invent an undocumented API integration with Band AI. Participants should install Band Desktop separately per the official organiser instructions and capture usage evidence for submission.
