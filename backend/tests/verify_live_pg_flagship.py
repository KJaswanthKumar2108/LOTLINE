import httpx
import time

BASE = "http://127.0.0.1:8000"


def main():
    h = httpx.get(f"{BASE}/api/health", timeout=10).json()
    print("HEALTH:", h)
    assert h["status"] == "ok", h
    assert h["database"] == "connected", h
    assert h["groq_configured"] is True
    assert h["hindsight_configured"] is True

    qm_tok = httpx.post(f"{BASE}/api/auth/login", json={"email": "qm@verdantvalley.demo", "password": "LotlineDemo2026!"}).json()["access_token"]
    inv_tok = httpx.post(f"{BASE}/api/auth/login", json={"email": "investigator@verdantvalley.demo", "password": "LotlineDemo2026!"}).json()["access_token"]
    qm_h = {"Authorization": f"Bearer {qm_tok}"}
    inv_h = {"Authorization": f"Bearer {inv_tok}"}

    # Step A: Retain INC-2026-014 INEFFECTIVE experience in live Hindsight
    ret = httpx.post(
        f"{BASE}/api/memory/retain",
        json={
            "content": "VERIFIED INEFFECTIVE (INC-2026-014): Nordic Cold Dairy Co. COA re-submission failed to prevent 9.4C excursion on BATCH-NCD-409.",
            "context": "PostgreSQL + Hindsight Live Flagship Validation",
            "source_reference": "INSP-2026-114",
            "tags": ["type:cold_chain_excursion", "outcome:ineffective"],
        },
        headers=qm_h,
        timeout=30,
    ).json()
    print("STEP A Retain:", ret.get("operation_status"))
    assert ret.get("operation_status") == "RETAIN_COMPLETED", ret
    time.sleep(2)

    # Step B/C/D: Investigate INC-2026-021
    incs = httpx.get(f"{BASE}/api/incidents", headers=inv_h).json()["items"]
    inc_021 = next(i for i in incs if i["incident_reference"] == "INC-2026-021")
    inv21 = httpx.post(f"{BASE}/api/incidents/{inc_021['id']}/investigate", headers=inv_h, timeout=90).json()
    print("STEP B Investigate 021:", inv21)
    assert inv21["execution_state"] == "COMPLETED", inv21

    d21 = httpx.get(f"{BASE}/api/investigations/{inv21['investigation_id']}", headers=inv_h).json()
    recall_21 = len(d21["findings"]["hindsight_memory"]["recalled_memories"])
    print("STEP C Recall count:", recall_21, "LLM:", d21["findings"].get("llm_mode"), d21["findings"].get("llm_model"))
    assert recall_21 >= 1

    # Step F: Approve, Execute, Verify EFFECTIVE
    act21_id = d21["corrective_actions"][0]["id"]
    print("STEP F Approve:", httpx.post(f"{BASE}/api/actions/{act21_id}/approve", json={"decision": "APPROVED", "notes": "QM approved physical dock audit"}, headers=qm_h).json())
    print("STEP F Execute:", httpx.post(f"{BASE}/api/actions/{act21_id}/execute", json={"execution_notes": "Audited dock-02 and replaced trailer seal", "follow_up_evidence_ref": "DOCK-AUDIT-PG-01"}, headers=inv_h).json())
    ver = httpx.post(
        f"{BASE}/api/actions/{act21_id}/outcome",
        json={"classification": "EFFECTIVE", "evidence_reference": "DOCK-AUDIT-PG-01", "verification_notes": "Next 3 shipments held 2.1C"},
        headers=qm_h,
        timeout=30,
    ).json()
    print("STEP F Verify:", ver)
    assert ver["hindsight_operation_status"] == "RETAIN_COMPLETED", ver
    time.sleep(2)

    # Step G/H: Create or reuse INC-2026-025 and investigate
    existing_025 = next((i for i in incs if i["incident_reference"] == "INC-2026-025"), None)
    if existing_025:
        inc25 = existing_025
    else:
        inc25 = httpx.post(
            f"{BASE}/api/incidents",
            json={
                "incident_reference": "INC-2026-025",
                "title": "Follow-up Nordic Cold Dairy Receiving Check",
                "incident_type": "COLD_CHAIN_EXCURSION",
                "severity": "MEDIUM",
                "description": "Minor dock door delay on Nordic Cold Dairy delivery; verifying prior dock seal fix.",
                "supplier_id": d21["incident"]["supplier"]["id"],
                "batch_id": d21["incident"]["batch"]["id"],
                "facility_id": d21["incident"]["facility"]["id"],
            },
            headers=inv_h,
        ).json()
    inv25 = httpx.post(f"{BASE}/api/incidents/{inc25['id']}/investigate", headers=inv_h, timeout=90).json()
    d25 = httpx.get(f"{BASE}/api/investigations/{inv25['investigation_id']}", headers=inv_h).json()
    recall_25 = len(d25["findings"]["hindsight_memory"]["recalled_memories"])
    print("STEP G/H Investigate 025:", inv25["execution_state"], "Recall count:", recall_25)
    assert inv25["execution_state"] == "COMPLETED", inv25
    assert recall_25 >= 1
    print("FLAGSHIP LIVE PG + HINDSIGHT + GROQ PASSED!")


if __name__ == "__main__":
    main()
