# Hindsight Integration Guide (`HINDSIGHT.md`)

LOTLINE uses the official **`hindsight-client`** Python SDK (`backend/app/services/hindsight_service.py`) to power outcome-driven institutional memory.

## 1. Memory Bank Isolation
Each organisation is mapped to a dedicated Hindsight memory bank:
```python
bank_id = f"{settings.HINDSIGHT_BANK_ID}-{org_slug}"
```
Created via `client.create_bank(bank_id=..., name=..., mission=...)`.

## 2. Core Operations
- **RETAIN (`client.retain`)**: Triggered only when an authorised Quality Manager or Administrator verifies an action outcome (`EFFECTIVE`, `INEFFECTIVE`, or `INCONCLUSIVE`) via `POST /api/actions/{id}/outcome` or `POST /api/memory/retain`. Never retains unverified AI hypotheses.
- **RECALL (`client.recall`)**: Triggered during `CentralAgentOrchestrator.run_investigation` and `POST /api/memory/recall` using incident type, supplier, ingredient, batch, and facility context.
- **REFLECT (`client.reflect`)**: Synthesizes recalled experiences into commonalities, differences, effective vs. ineffective interventions, and missing evidence.

## 3. Unavailability & Resilience
If `HINDSIGHT_API_KEY` is unset or Hindsight Cloud is unreachable:
- LOTLINE **never fabricates memories**.
- `hindsight_service` returns `{ "available": False, "operation_status": "UNAVAILABLE" | "FAILED", "error": "..." }`.
- Investigations complete with `execution_state = "COMPLETED_WITH_MEMORY_UNAVAILABLE"` and clearly display the memory gap in the UI while preserving PostgreSQL structured evidence.

## 4. Live Hindsight Cloud Verification Procedure
1. Set `HINDSIGHT_API_KEY` and `HINDSIGHT_API_URL=https://api.hindsight.vectorize.io` in `.env`.
2. Run:
```powershell
cd backend
.\.venv\Scripts\python.exe -c "from app.services.hindsight_service import hindsight_service; print(hindsight_service.ensure_bank('lotline-verify-test', 'Verify Org')); print(hindsight_service.retain_experience(bank_id='lotline-verify-test', org_name='Verify Org', content='INC-TEST: COA-only action was INEFFECTIVE.', context='Verification test', document_id='verify-1')); print(hindsight_service.recall_memories(bank_id='lotline-verify-test', query='COA action ineffective'))"
```
