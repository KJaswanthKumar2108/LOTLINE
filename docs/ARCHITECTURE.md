# LOTLINE System Architecture

## 1. Hybrid Architecture
- **Frontend**: React 18, TypeScript, Vite 6, Tailwind CSS v4, React Router v7, Lucide Icons.
- **Backend**: Python FastAPI, Pydantic v2 validation, SQLAlchemy 2.0 ORM, Alembic migrations, PyJWT + bcrypt RBAC.
- **Database**: PostgreSQL (23 relational entities with UUID keys, foreign-key constraints, unique org-scoped constraints, and audit logs).
- **AI Reasoning**: Groq API (`llama-3.3-70b-versatile`, configurable) with structured JSON outputs and deterministic fallback.
- **Institutional Memory**: Official `hindsight-client` SDK targeting Hindsight Cloud (`retain`, `recall`, `reflect`, `create_bank`).

## 2. Central Agent Orchestrator & 5 Specialist Agents
Implemented in `backend/app/services/agents.py`:
1. **EvidenceIntelligenceAgent**: Extracts structured entities from PDF, DOCX, CSV, XLSX, JSON; flags scanned PDFs as `OCR_REQUIRED`; preserves provenance.
2. **RelationshipIntelligenceAgent**: Traverses PostgreSQL lineage (`Supplier -> Ingredient -> Batch -> Facility -> Shipment -> Incident -> Investigation -> CorrectiveAction -> ActionOutcome`) and classifies links as `CONFIRMED` or `INFERRED`.
3. **MemoryLearningAgent**: Queries Hindsight Cloud (`recall` + `reflect`) during investigations and retains human-verified outcomes (`EFFECTIVE`, `INEFFECTIVE`, `INCONCLUSIVE`) after verification.
4. **InvestigationAgent**: Synthesizes current evidence, historical matches, and Hindsight memories while strictly separating confirmed facts from `UNVERIFIED` hypotheses.
5. **CorrectiveActionAgent**: Generates advisory recommendations (`PROPOSED`) with supporting evidence references, historical comparisons (explicitly warning against repeating `INEFFECTIVE` actions), expected verification evidence, and limitations.

## 3. Security & Trust Controls
- **Organisation Isolation**: All operational queries filter by `current_user.organisation_id`.
- **RBAC**:
  - `Administrator` & `Quality Manager`: Approve/reject actions, verify outcomes, approve documents, reset demo data.
  - `Investigator`: Upload documents, create incidents, run investigations, record action execution.
  - `Read-only Viewer`: View dashboards, graphs, suppliers, batches, and audit logs.
- **Prompt Injection & Untrusted Input**: Uploaded documents are parsed deterministically and stored as structured data; they are never concatenated into system prompts.
- **Human-in-the-Loop**: AI cannot approve corrective actions, release batches, or verify its own outcomes.
