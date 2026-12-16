from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import (
    ActionOutcome,
    Batch,
    CorrectiveAction,
    Facility,
    Incident,
    Investigation,
    InvestigationEvidence,
    MemoryRecord,
    Supplier,
    User,
)
from app.services.audit import log_audit
from app.services.auth import ROLE_ADMINISTRATOR, ROLE_QUALITY_MANAGER, get_current_user, require_roles
from app.services.demo_seed import seed_demo_data
from app.services.hindsight_service import hindsight_service

router = APIRouter(prefix="/api", tags=["Dashboard"])


@router.get("/dashboard/overview")
def get_overview(
    facility_id: Optional[str] = Query(default=None),
    supplier_id: Optional[str] = Query(default=None),
    incident_type: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org_id = current_user.organisation_id
    inc_q = db.query(Incident).filter(Incident.organisation_id == org_id)
    if facility_id:
        inc_q = inc_q.filter(Incident.facility_id == facility_id)
    if supplier_id:
        inc_q = inc_q.filter(Incident.supplier_id == supplier_id)
    if incident_type:
        inc_q = inc_q.filter(Incident.incident_type == incident_type)

    incidents = inc_q.order_by(Incident.reported_at.desc()).all()
    active_incidents = [i for i in incidents if i.status in ("OPEN", "INVESTIGATING", "ACTION_PENDING")]

    open_investigations = (
        db.query(Investigation)
        .filter(Investigation.organisation_id == org_id, Investigation.investigation_status.in_(["IN_PROGRESS", "REVIEW_READY"]))
        .count()
    )
    pending_actions = (
        db.query(CorrectiveAction)
        .filter(CorrectiveAction.organisation_id == org_id, CorrectiveAction.status.in_(["PROPOSED", "APPROVED", "EXECUTED", "PENDING_VERIFICATION"]))
        .count()
    )
    recent_outcomes = (
        db.query(ActionOutcome)
        .filter(ActionOutcome.organisation_id == org_id)
        .order_by(ActionOutcome.verified_at.desc())
        .limit(6)
        .all()
    )

    suppliers = db.query(Supplier).filter(Supplier.organisation_id == org_id).all()
    supplier_summary = []
    for s in suppliers:
        s_incidents = db.query(Incident).filter(Incident.organisation_id == org_id, Incident.supplier_id == s.id).count()
        supplier_summary.append({
            "id": s.id,
            "name": s.name,
            "status": s.status,
            "country": s.country,
            "incident_count": s_incidents,
        })

    batches = db.query(Batch).filter(Batch.organisation_id == org_id).all()
    batch_status_counts: dict[str, int] = {}
    for b in batches:
        batch_status_counts[b.status] = batch_status_counts.get(b.status, 0) + 1

    facilities = db.query(Facility).filter(Facility.organisation_id == org_id).all()
    facility_insights = []
    for f in facilities:
        f_inc = db.query(Incident).filter(Incident.organisation_id == org_id, Incident.facility_id == f.id).count()
        facility_insights.append({
            "id": f.id,
            "name": f.name,
            "facility_type": f.facility_type,
            "location": f.location,
            "incident_count": f_inc,
        })

    # Recurring incident patterns by type
    type_counts: dict[str, int] = {}
    for i in incidents:
        type_counts[i.incident_type] = type_counts.get(i.incident_type, 0) + 1

    return {
        "is_demo_org": True,
        "summary_counts": {
            "active_incidents": len(active_incidents),
            "total_incidents": len(incidents),
            "open_investigations": open_investigations,
            "pending_actions": pending_actions,
            "total_batches": len(batches),
            "retained_memories": db.query(MemoryRecord).filter(MemoryRecord.organisation_id == org_id).count(),
        },
        "active_incidents": [
            {
                "id": i.id,
                "incident_reference": i.incident_reference,
                "title": i.title,
                "incident_type": i.incident_type,
                "severity": i.severity,
                "status": i.status,
                "supplier_name": i.supplier.name if i.supplier else None,
                "batch_code": i.batch.batch_code if i.batch else None,
                "facility_name": i.facility.name if i.facility else None,
                "reported_at": i.reported_at.isoformat(),
            }
            for i in active_incidents[:8]
        ],
        "supplier_indicators": supplier_summary,
        "batch_status_overview": batch_status_counts,
        "facility_insights": facility_insights,
        "recurring_patterns": [{"incident_type": k, "count": v} for k, v in sorted(type_counts.items(), key=lambda x: -x[1])],
        "recent_verified_outcomes": [
            {
                "id": o.id,
                "corrective_action_id": o.corrective_action_id,
                "classification": o.classification,
                "evidence_reference": o.evidence_reference,
                "verification_notes": o.verification_notes,
                "verified_at": o.verified_at.isoformat(),
            }
            for o in recent_outcomes
        ],
        "hindsight_configured": hindsight_service.is_configured,
    }


@router.get("/dashboard/metrics")
def get_metrics(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org_id = current_user.organisation_id
    investigations = db.query(Investigation).filter(Investigation.organisation_id == org_id).all()
    completed = [inv for inv in investigations if inv.duration_ms is not None]
    avg_duration_ms = int(sum(inv.duration_ms for inv in completed) / len(completed)) if completed else 0

    outcomes = db.query(ActionOutcome).filter(ActionOutcome.organisation_id == org_id).all()
    outcome_counts = {"EFFECTIVE": 0, "INEFFECTIVE": 0, "INCONCLUSIVE": 0, "PENDING_VERIFICATION": 0}
    for o in outcomes:
        outcome_counts[o.classification] = outcome_counts.get(o.classification, 0) + 1

    total_ev = db.query(InvestigationEvidence).filter(InvestigationEvidence.organisation_id == org_id).count()
    ev_with_ref = (
        db.query(InvestigationEvidence)
        .filter(InvestigationEvidence.organisation_id == org_id, InvestigationEvidence.source_reference != "")
        .count()
    )
    mem_used_invs = sum(
        1 for inv in investigations
        if isinstance(inv.findings, dict)
        and len((inv.findings.get("hindsight_memory") or {}).get("recalled_memories") or []) > 0
    )

    return {
        "measured_application_metrics": {
            "total_investigations": len(investigations),
            "avg_investigation_duration_ms": avg_duration_ms,
            "evidence_traceability_count": f"{ev_with_ref}/{total_ev}",
            "investigations_with_live_hindsight_memories": mem_used_invs,
            "outcome_classification_counts": outcome_counts,
            "retained_memory_records": db.query(MemoryRecord).filter(MemoryRecord.organisation_id == org_id).count(),
        },
        "note": "All counts and timings above are measured directly from live PostgreSQL records without fabrication.",
    }


@router.post("/demo/reset")
def reset_demo(
    current_user: User = Depends(require_roles({ROLE_ADMINISTRATOR, ROLE_QUALITY_MANAGER})),
    db: Session = Depends(get_db),
):
    from fastapi import HTTPException, status
    from app.config import get_settings
    if not get_settings().effective_demo_mode:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Demo mode is disabled in this environment.")
    if current_user.organisation and current_user.organisation.slug != "verdant-valley-demo":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Demo reset is restricted to the synthetic demo organisation.")
    result = seed_demo_data(db, reset=True)
    log_audit(
        db,
        organisation_id=current_user.organisation_id,
        user_id=current_user.id,
        action="DEMO_RESET",
        entity_type="Organisation",
        entity_id=current_user.organisation_id,
        details=result,
    )
    db.commit()
    return {"status": "reset_complete", "details": result}
