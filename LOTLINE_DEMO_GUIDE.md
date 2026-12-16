# LOTLINE — Judge & Live Demonstration Guide

> **"Every incident remembered. Every batch traceable. Every future decision better informed."**

## 1. The Operational Problem & Why LOTLINE Is Different
Food-safety teams often investigate recurring supplier and cold-chain incidents using disconnected spreadsheets, static PDFs, and generic dashboards. When an earlier corrective action fails, future investigators repeat the same ineffective intervention because there is no outcome-driven institutional memory.

**LOTLINE** connects:
1. **Historical Evidence** (What happened?)
2. **Operational Relationships** (Supplier → Ingredient → Batch → Facility → Shipment)
3. **Corrective Actions** (What did we do?)
4. **Verified Outcomes** (Did it actually work? `EFFECTIVE` vs. `INEFFECTIVE` vs. `INCONCLUSIVE`)
5. **Hindsight Institutional Memory** (What should future investigations learn from that experience?)

---

## 2. Synthetic Demo Accounts (`Verdant Valley Foods Ltd. [DEMO]`)
All demonstration records are synthetic and clearly labeled `[DEMO]`.

| Role | Email | Password | Capabilities |
|---|---|---|---|
| **Quality Manager** | `qm@verdantvalley.demo` | `LotlineDemo2026!` | Approve/reject actions, verify outcomes (triggers Hindsight retain), approve documents, reset demo |
| **Investigator** | `investigator@verdantvalley.demo` | `LotlineDemo2026!` | Upload documents, report incidents, run 5-agent orchestrator, record executions |
| **Administrator** | `admin@verdantvalley.demo` | `LotlineDemo2026!` | Full access + demo reset |
| **Read-only Viewer** | `viewer@verdantvalley.demo` | `LotlineDemo2026!` | Read-only inspection across all 7 screens |

### Demo Reset Procedure
Signed-in **Quality Managers** or **Administrators** can click **Reset** in the `Synthetic Demo Mode` sidebar banner (calls `POST /api/demo/reset`) to restore the original seeded state without deleting non-demo user records.

---

## 3. Concise 5-Minute Flagship Walkthrough
1. **Sign In & Operational Overview**: Sign in as `investigator@verdantvalley.demo`. View active incidents, recurring `COLD_CHAIN_EXCURSION` patterns, and supplier indicators.
2. **Document Ingestion**: Upload a sample CSV/PDF/DOCX inspection report on **Document Ingestion** and inspect extracted batch codes and provenance (or `OCR_REQUIRED` for scanned PDFs).
3. **Traceability & Knowledge Graph**: Open **Batch Intelligence** (`BATCH-NCD-409`) and **Knowledge Graph** to inspect confirmed supply-chain lineage from `Nordic Cold Dairy Co.` through `Hyderabad Culinary Plant A` to `Central Cold Hub`.
4. **Flagship Investigation (`INC-2026-021`)**: Open **Investigation Workspace**, select `INC-2026-021` (*Recurring Nordic Cold Dairy Cream Spoilage*), and click **Run Investigation**.
   - Observe the 5-agent timeline (`EvidenceIntelligenceAgent`, `RelationshipIntelligenceAgent`, `MemoryLearningAgent`, `InvestigationAgent`, `CorrectiveActionAgent`).
   - Observe **Hindsight Memory** surfacing `INC-2026-014` where COA re-submission was **VERIFIED INEFFECTIVE**.
   - Observe the advisory recommendation proposing a physical dock thermal audit & seal inspection instead of repeating COA paperwork.
5. **Human Approval & Outcome Verification**: Sign in as `qm@verdantvalley.demo`, open **Action & Audit Centre**, click **Approve**, record execution, and click **Verify EFFECTIVE** with an evidence reference.
   - LOTLINE retains the verified outcome in **Hindsight Cloud** and logs an immutable audit entry.
6. **Next-Incident Learning Confirmation**: Create/investigate a subsequent related incident (`INC-2026-025`) and observe Hindsight retrieving the newly verified lesson in real time.
