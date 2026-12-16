import io
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Point tests to isolated SQLite DB before importing app
TEST_DB_PATH = Path(__file__).parent / "test_lotline.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["GROQ_API_KEY"] = ""
os.environ["HINDSIGHT_API_KEY"] = ""

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import Base, engine as app_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.entities import Organisation, Role, User  # noqa: E402
from app.services.auth import hash_password  # noqa: E402
from app.services.demo_seed import seed_demo_data  # noqa: E402

engine = create_engine(f"sqlite:///{TEST_DB_PATH}", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="module", autouse=True)
def setup_database():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    Base.metadata.create_all(bind=engine)
    with TestingSessionLocal() as db:
        seed_demo_data(db, reset=False)
    yield
    engine.dispose()
    app_engine.dispose()
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except PermissionError:
            pass


client = TestClient(app)


def login_as(email: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": "LotlineDemo2026!"})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_auth_and_health():
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["database"] == "connected"

    bad = client.post("/api/auth/login", json={"email": "qm@verdantvalley.demo", "password": "wrong"})
    assert bad.status_code == 401

    token = login_as("qm@verdantvalley.demo")
    me = client.get("/api/auth/me", headers=auth_headers(token))
    assert me.status_code == 200
    assert me.json()["role"] == "Quality Manager"


def test_rbac_enforcement():
    viewer_token = login_as("viewer@verdantvalley.demo")
    inv_token = login_as("investigator@verdantvalley.demo")

    # Viewer cannot create supplier
    r1 = client.post("/api/suppliers", json={"name": "Blocked Supplier"}, headers=auth_headers(viewer_token))
    assert r1.status_code == 403

    # Investigator cannot reset demo
    r2 = client.post("/api/demo/reset", headers=auth_headers(inv_token))
    assert r2.status_code == 403


def test_supplier_and_batch_traceability():
    token = login_as("investigator@verdantvalley.demo")
    sups = client.get("/api/suppliers", headers=auth_headers(token))
    assert sups.status_code == 200
    assert len(sups.json()["items"]) >= 5

    nordic = next(s for s in sups.json()["items"] if "Nordic Cold Dairy" in s["name"])
    hist = client.get(f"/api/suppliers/{nordic['id']}/history", headers=auth_headers(token))
    assert hist.status_code == 200
    assert len(hist.json()["verified_outcomes"]) >= 1

    batches = client.get("/api/batches", headers=auth_headers(token))
    assert batches.status_code == 200
    b409 = next(b for b in batches.json()["items"] if b["batch_code"] == "BATCH-NCD-409")
    trace = client.get(f"/api/batches/{b409['id']}/trace", headers=auth_headers(token))
    assert trace.status_code == 200
    assert len(trace.json()["shipments"]) >= 2
    assert len(trace.json()["temperature_events"]) >= 1


def test_document_ingestion_validation_and_duplicate():
    token = login_as("investigator@verdantvalley.demo")

    # Valid CSV upload
    csv_bytes = b"Supplier,Batch,TempC,Finding\nNordic Cold Dairy Co.,BATCH-NCD-409,9.4,Sour odor at dock\n"
    res = client.post(
        "/api/documents/upload",
        files=[("files", ("dock_check.csv", io.BytesIO(csv_bytes), "text/csv"))],
        data={"doc_category": "INSPECTION"},
        headers=auth_headers(token),
    )
    assert res.status_code == 200
    uploaded = res.json()["uploaded"][0]
    assert uploaded["processing_status"] == "EXTRACTED"
    assert "BATCH-NCD-409" in uploaded["extracted_payload"]["batch_codes"]

    # Duplicate upload detection
    dup = client.post(
        "/api/documents/upload",
        files=[("files", ("dock_check.csv", io.BytesIO(csv_bytes), "text/csv"))],
        data={"doc_category": "INSPECTION"},
        headers=auth_headers(token),
    )
    assert dup.status_code == 200
    assert dup.json()["uploaded"][0].get("duplicate_detected") is True

    # Empty file error
    empty = client.post(
        "/api/documents/upload",
        files=[("files", ("empty.csv", io.BytesIO(b""), "text/csv"))],
        data={"doc_category": "INSPECTION"},
        headers=auth_headers(token),
    )
    assert empty.status_code == 200
    assert empty.json()["uploaded"][0]["processing_status"] == "FAILED"

    # Unsupported format error
    bad_fmt = client.post(
        "/api/documents/upload",
        files=[("files", ("script.exe", io.BytesIO(b"MZ"), "application/octet-stream"))],
        data={"doc_category": "GENERAL"},
        headers=auth_headers(token),
    )
    assert bad_fmt.status_code == 200
    assert bad_fmt.json()["uploaded"][0]["processing_status"] == "FAILED"


def test_end_to_end_investigation_to_hindsight_and_next_incident():
    inv_token = login_as("investigator@verdantvalley.demo")
    qm_token = login_as("qm@verdantvalley.demo")

    # 1) Find INC-2026-021
    incs = client.get("/api/incidents", headers=auth_headers(inv_token)).json()["items"]
    inc_021 = next(i for i in incs if i["incident_reference"] == "INC-2026-021")

    # 2) Run investigation while Hindsight is unavailable -> should still complete with honest status
    inv_res = client.post(f"/api/incidents/{inc_021['id']}/investigate", headers=auth_headers(inv_token))
    assert inv_res.status_code == 200
    inv_id = inv_res.json()["investigation_id"]
    assert inv_res.json()["execution_state"] == "COMPLETED_WITH_MEMORY_UNAVAILABLE"

    detail = client.get(f"/api/investigations/{inv_id}", headers=auth_headers(inv_token)).json()
    assert detail["root_cause_status"] == "HYPOTHESIS_ONLY"
    assert len(detail["evidence"]) >= 3
    assert len(detail["corrective_actions"]) >= 1
    hist_refs = [m["incident_reference"] for m in detail["findings"]["relationship_analysis"]["historical_matches"]]
    assert "INC-2026-014" in hist_refs

    action_id = detail["corrective_actions"][0]["id"]

    # 3) Investigator cannot approve action (403)
    forb = client.post(
        f"/api/actions/{action_id}/approve",
        json={"decision": "APPROVED", "notes": "Attempt"},
        headers=auth_headers(inv_token),
    )
    assert forb.status_code == 403

    # 4) Quality Manager approves action
    appr = client.post(
        f"/api/actions/{action_id}/approve",
        json={"decision": "APPROVED", "notes": "Approved physical dock audit & seal inspection."},
        headers=auth_headers(qm_token),
    )
    assert appr.status_code == 200
    assert appr.json()["status"] == "APPROVED"

    # 5) Investigator records execution
    exe = client.post(
        f"/api/actions/{action_id}/execute",
        json={"execution_notes": "Audited Nag-Dock-02 & replaced truck seal.", "follow_up_evidence_ref": "DOCK-AUDIT-2026-11"},
        headers=auth_headers(inv_token),
    )
    assert exe.status_code == 200
    assert exe.json()["status"] == "PENDING_VERIFICATION"

    # 6) Quality Manager verifies outcome with mocked Hindsight Cloud retain
    with patch("app.services.hindsight_service.hindsight_service.retain_experience") as mock_retain:
        mock_retain.return_value = {"available": True, "operation_status": "RETAIN_COMPLETED", "bank_id": "test-bank", "document_id": "doc-1"}
        out = client.post(
            f"/api/actions/{action_id}/outcome",
            json={"classification": "EFFECTIVE", "evidence_reference": "DOCK-AUDIT-2026-11", "verification_notes": "Next 3 shipments held 2.1C."},
            headers=auth_headers(qm_token),
        )
        assert out.status_code == 200
        assert out.json()["hindsight_operation_status"] == "RETAIN_COMPLETED"
        mock_retain.assert_called_once()

    # 7) Create subsequent related incident INC-2026-024 and verify recalled Hindsight memory & structured match
    inc_024 = client.post(
        "/api/incidents",
        json={
            "incident_reference": "INC-2026-024",
            "title": "Follow-up Nordic Cold Dairy Receiving Check",
            "incident_type": "COLD_CHAIN_EXCURSION",
            "severity": "MEDIUM",
            "description": "Minor dock door delay on Nordic Cold Dairy delivery.",
            "supplier_id": detail["incident"]["supplier"]["id"],
            "batch_id": detail["incident"]["batch"]["id"],
            "facility_id": detail["incident"]["facility"]["id"],
        },
        headers=auth_headers(inv_token),
    ).json()

    with patch("app.services.hindsight_service.hindsight_service.recall_memories") as mock_recall, \
         patch("app.services.hindsight_service.hindsight_service.reflect_on_experience") as mock_reflect:
        mock_recall.return_value = {
            "available": True,
            "operation_status": "RECALL_COMPLETED",
            "results": [{"id": "m1", "type": "experience", "text": "INC-2026-021 EFFECTIVE: Dock audit & seal replacement worked.", "document_id": "outcome-1"}],
        }
        mock_reflect.return_value = {
            "available": True,
            "operation_status": "REFLECT_COMPLETED",
            "text": "Previous COA-only action (INC-2026-014) failed; physical dock audit (INC-2026-021) was effective.",
        }
        inv_024 = client.post(f"/api/incidents/{inc_024['id']}/investigate", headers=auth_headers(inv_token))
        assert inv_024.status_code == 200
        assert inv_024.json()["execution_state"] == "COMPLETED"


def test_organisation_isolation_and_graph_and_audit():
    # Create a second org and user directly in DB
    with TestingSessionLocal() as db:
        viewer_role = db.query(Role).filter(Role.name == "Administrator").first()
        other_org = Organisation(name="Other Foods Org", slug="other-foods")
        db.add(other_org)
        db.flush()
        other_user = User(
            organisation_id=other_org.id,
            role_id=viewer_role.id,
            email="other@otherfoods.test",
            full_name="Other Admin",
            password_hash=hash_password("LotlineDemo2026!"),
        )
        db.add(other_user)
        db.commit()

    other_token = login_as("other@otherfoods.test")
    # Other org sees 0 suppliers from Verdant Valley
    other_sups = client.get("/api/suppliers", headers=auth_headers(other_token)).json()["items"]
    assert len(other_sups) == 0

    qm_token = login_as("qm@verdantvalley.demo")
    graph = client.get("/api/graph", headers=auth_headers(qm_token)).json()
    assert len(graph["nodes"]) > 10
    assert len(graph["edges"]) > 10

    audits = client.get("/api/audit", headers=auth_headers(qm_token)).json()["items"]
    assert len(audits) >= 5

    metrics = client.get("/api/dashboard/metrics", headers=auth_headers(qm_token)).json()
    assert metrics["measured_application_metrics"]["total_investigations"] >= 2


def test_audit_immutability_and_prod_demo_defaults():
    from app.config import Settings
    from app.models.entities import AuditLog

    prod_settings = Settings(APP_ENV="production", DEMO_MODE_ENABLED=None)
    assert prod_settings.effective_demo_mode is False

    with TestingSessionLocal() as db:
        entry = db.query(AuditLog).first()
        assert entry is not None
        entry.action = "TAMPERED"
        with pytest.raises(ValueError, match="immutable"):
            db.commit()
        db.rollback()


def test_database_url_normalization_and_cross_org_fk_isolation():
    from app.config import Settings

    s1 = Settings(DATABASE_URL="postgresql://u:p@h:5432/lotline")
    assert s1.DATABASE_URL == "postgresql+psycopg://u:p@h:5432/lotline"
    s2 = Settings(DATABASE_URL="postgres://u:p@h:5432/lotline")
    assert s2.DATABASE_URL == "postgresql+psycopg://u:p@h:5432/lotline"

    qm_token = login_as("qm@verdantvalley.demo")
    other_token = login_as("other@otherfoods.test")
    verdant_sup_id = client.get("/api/suppliers", headers=auth_headers(qm_token)).json()["items"][0]["id"]
    verdant_inc_id = client.get("/api/incidents", headers=auth_headers(qm_token)).json()["items"][0]["id"]

    # Cross-org FK injection on POST /api/incidents must be rejected with 404
    r_inc = client.post(
        "/api/incidents",
        json={"title": "Cross-org test", "incident_type": "SUPPLIER_QUALITY", "description": "Testing FK isolation", "supplier_id": verdant_sup_id},
        headers=auth_headers(other_token),
    )
    assert r_inc.status_code == 404

    # Cross-org FK injection on POST /api/memory/retain must be rejected with 404
    r_mem = client.post(
        "/api/memory/retain",
        json={"incident_id": verdant_inc_id, "content": "Cross-org memory attempt"},
        headers=auth_headers(other_token),
    )
    assert r_mem.status_code == 404
