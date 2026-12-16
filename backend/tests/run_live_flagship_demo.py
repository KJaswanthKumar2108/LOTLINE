import os
import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings
from app.database import Base, get_db
from app.main import app
from app.services.demo_seed import seed_demo_data
from app.services.hindsight_service import hindsight_service

settings = get_settings()
LIVE_DB = Path(__file__).parent / "live_flagship_ephemeral.db"


def run_live_flagship_demo():
    assert settings.HINDSIGHT_API_KEY, "HINDSIGHT_API_KEY required"
    assert settings.GROQ_API_KEY, "GROQ_API_KEY required"

    if LIVE_DB.exists():
        LIVE_DB.unlink()

    engine = create_engine(f"sqlite:///{LIVE_DB}", connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db

    with SessionLocal() as db:
        seed_demo_data(db, reset=False)

    # Use isolated bank prefix for live verification so main bank stays clean
    original_bank = settings.HINDSIGHT_BANK_ID
    settings.HINDSIGHT_BANK_ID = "lotline-flagship-live"
    hindsight_service._ensured_banks.clear()

    client = TestClient(app)
    try:
        qm_tok = client.post("/api/auth/login", json={"email": "qm@verdantvalley.demo", "password": "LotlineDemo2026!"}).json()["access_token"]
        inv_tok = client.post("/api/auth/login", json={"email": "investigator@verdantvalley.demo", "password": "LotlineDemo2026!"}).json()["access_token"]
        qm_h = {"Authorization": f"Bearer {qm_tok}"}
        inv_h = {"Authorization": f"Bearer {inv_tok}"}

        # Step A: Retain the historical INC-2026-014 INEFFECTIVE experience into live Hindsight Cloud
        actions = client.get("/api/actions", headers=qm_h).json()["items"]
        act_014 = next(a for a in actions if a["incident_reference"] == "INC-2026-014")
        retain_res = client.post(
            "/api/memory/retain",
            json={
                "content": (
                    "VERIFIED FOOD-SAFETY EXPERIENCE (INEFFECTIVE)\n"
                    "Incident: INC-2026-014 — Nordic Cold Dairy Co. Cream Spoilage & 8.7C Excursion on BATCH-NCD-401.\n"
                    f"Corrective Action Taken: {act_014['description']}\n"
                    "Outcome: INEFFECTIVE. Relying on COA re-submission failed to prevent recurrence; "
                    "subsequent lot BATCH-NCD-409 suffered 9.4C excursion at Central Cold Hub."
                ),
                "context": "Historical INEFFECTIVE corrective action for Nordic Cold Dairy Co.",
                "source_reference": "INSP-2026-114 / THERM-NAG-DOCK-02",
                "tags": ["type:cold_chain_excursion", "outcome:ineffective"],
            },
            headers=qm_h,
        )
        assert retain_res.status_code == 200
        assert retain_res.json()["operation_status"] == "RETAIN_COMPLETED"
        print("STEP A (Retain INC-2026-014 INEFFECTIVE):", retain_res.json()["operation_status"])

        time.sleep(2)

        # Step B: Investigate INC-2026-021 using REAL Hindsight Cloud + REAL Groq
        incs = client.get("/api/incidents", headers=inv_h).json()["items"]
        inc_021 = next(i for i in incs if i["incident_reference"] == "INC-2026-021")
        inv_21 = client.post(f"/api/incidents/{inc_021['id']}/investigate", headers=inv_h)
        assert inv_21.status_code == 200
        inv_21_data = inv_21.json()
        print("STEP B (Investigate INC-2026-021):", inv_21_data["execution_state"], "duration_ms:", inv_21_data["duration_ms"])
        assert inv_21_data["execution_state"] == "COMPLETED"

        detail_21 = client.get(f"/api/investigations/{inv_21_data['investigation_id']}", headers=inv_h).json()
        print("STEP B LLM Mode:", detail_21["findings"].get("llm_mode"), "Model:", detail_21["findings"].get("llm_model"))
        print("STEP B Hindsight Recall Count:", len(detail_21["findings"]["hindsight_memory"]["recalled_memories"]))
        assert detail_21["findings"].get("llm_mode") == "groq"
        assert len(detail_21["findings"]["hindsight_memory"]["recalled_memories"]) >= 1

        # Step C: QM Approves -> Investigator Executes -> QM Verifies EFFECTIVE -> Retained in Hindsight
        new_act_id = detail_21["corrective_actions"][0]["id"]
        assert client.post(f"/api/actions/{new_act_id}/approve", json={"decision": "APPROVED", "notes": "Approved physical dock audit & seal inspection"}, headers=qm_h).status_code == 200
        assert client.post(f"/api/actions/{new_act_id}/execute", json={"execution_notes": "Audited Nag-Dock-02 & replaced trailer door seal", "follow_up_evidence_ref": "DOCK-AUDIT-2026-11"}, headers=inv_h).status_code == 200
        out_res = client.post(
            f"/api/actions/{new_act_id}/outcome",
            json={
                "classification": "EFFECTIVE",
                "evidence_reference": "DOCK-AUDIT-2026-11",
                "verification_notes": "EFFECTIVE: Physical dock thermal audit and trailer seal replacement kept next 3 Nordic Cold Dairy deliveries at 2.1C.",
            },
            headers=qm_h,
        )
        assert out_res.status_code == 200
        assert out_res.json()["hindsight_operation_status"] == "RETAIN_COMPLETED"
        print("STEP C (Verify & Retain INC-2026-021 EFFECTIVE):", out_res.json()["hindsight_operation_status"])

        time.sleep(2)

        # Step D: Create INC-2026-025 and verify newly retained lesson is recalled by live Hindsight + Groq
        inc_025 = client.post(
            "/api/incidents",
            json={
                "incident_reference": "INC-2026-025",
                "title": "Follow-up Nordic Cold Dairy Receiving Check",
                "incident_type": "COLD_CHAIN_EXCURSION",
                "severity": "MEDIUM",
                "description": "Minor dock door delay on Nordic Cold Dairy delivery; verifying prior dock seal fix.",
                "supplier_id": detail_21["incident"]["supplier"]["id"],
                "batch_id": detail_21["incident"]["batch"]["id"],
                "facility_id": detail_21["incident"]["facility"]["id"],
            },
            headers=inv_h,
        ).json()
        inv_25 = client.post(f"/api/incidents/{inc_025['id']}/investigate", headers=inv_h).json()
        detail_25 = client.get(f"/api/investigations/{inv_25['investigation_id']}", headers=inv_h).json()
        recalled_25 = detail_25["findings"]["hindsight_memory"]["recalled_memories"]
        print("STEP D (INC-2026-025 Live Recall Count):", len(recalled_25))
        print("STEP D Reflection Preview:", detail_25["findings"]["hindsight_memory"]["reflection_text"][:260])
        assert inv_25["execution_state"] == "COMPLETED"
        assert len(recalled_25) >= 1
    finally:
        settings.HINDSIGHT_BANK_ID = original_bank
        hindsight_service.close()
        app.dependency_overrides.clear()
        engine.dispose()
        if LIVE_DB.exists():
            try:
                LIVE_DB.unlink()
            except PermissionError:
                pass


if __name__ == "__main__":
    run_live_flagship_demo()
