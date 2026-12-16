import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import ActionOutcome, CorrectiveAction, Incident, Investigation, MemoryRecord, Organisation, User
from app.schemas import MemoryQueryRequest, MemoryRetainRequest
from app.services.audit import log_audit
from app.services.auth import APPROVAL_ROLES, get_current_user, require_roles
from app.services.hindsight_service import hindsight_service

router = APIRouter(prefix="/api/memory", tags=["Hindsight Memory"])


@router.post("/retain")
def retain_memory(
    payload: MemoryRetainRequest,
    current_user: User = Depends(require_roles(APPROVAL_ROLES)),
    db: Session = Depends(get_db),
):
    org_id = current_user.organisation_id
    if payload.incident_id and not db.query(Incident).filter(Incident.id == payload.incident_id, Incident.organisation_id == org_id).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    if payload.investigation_id and not db.query(Investigation).filter(Investigation.id == payload.investigation_id, Investigation.organisation_id == org_id).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found.")
    if payload.corrective_action_id and not db.query(CorrectiveAction).filter(CorrectiveAction.id == payload.corrective_action_id, CorrectiveAction.organisation_id == org_id).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Corrective action not found.")
    org = db.query(Organisation).filter(Organisation.id == org_id).first()
    bank_id = hindsight_service.bank_id_for_org(org.slug)
    doc_id = f"manual-{uuid.uuid4().hex[:12]}"
    res = hindsight_service.retain_experience(
        bank_id=bank_id,
        org_name=org.name,
        content=payload.content,
        context=payload.context,
        document_id=doc_id,
        metadata={"organisation_id": org.id, "source_reference": payload.source_reference},
        tags=[f"org:{org.slug}", *payload.tags],
    )
    record = MemoryRecord(
        organisation_id=org.id,
        incident_id=payload.incident_id,
        investigation_id=payload.investigation_id,
        corrective_action_id=payload.corrective_action_id,
        hindsight_bank_id=bank_id,
        hindsight_document_id=doc_id,
        memory_type="OUTCOME_EXPERIENCE",
        content_summary=payload.content[:240],
        verification_status="VERIFIED",
        operation_status=res.get("operation_status", "FAILED"),
        source_reference=payload.source_reference,
    )
    db.add(record)
    db.flush()
    log_audit(db, organisation_id=org.id, user_id=current_user.id, action="HINDSIGHT_RETAIN", entity_type="MemoryRecord", entity_id=record.id, details={"status": record.operation_status})
    db.commit()
    return {"memory_record_id": record.id, **res}


@router.post("/recall")
def recall_memory(payload: MemoryQueryRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org = db.query(Organisation).filter(Organisation.id == current_user.organisation_id).first()
    bank_id = hindsight_service.bank_id_for_org(org.slug)
    return hindsight_service.recall_memories(bank_id=bank_id, query=payload.query, tags=payload.tags or [f"org:{org.slug}"])


@router.post("/reflect")
def reflect_memory(payload: MemoryQueryRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org = db.query(Organisation).filter(Organisation.id == current_user.organisation_id).first()
    bank_id = hindsight_service.bank_id_for_org(org.slug)
    return hindsight_service.reflect_on_experience(
        bank_id=bank_id,
        query=payload.query,
        context=payload.context,
        tags=payload.tags or [f"org:{org.slug}"],
    )


@router.get("/analytics")
def memory_analytics(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org_id = current_user.organisation_id
    org = db.query(Organisation).filter(Organisation.id == org_id).first()
    records = (
        db.query(MemoryRecord)
        .filter(MemoryRecord.organisation_id == org_id)
        .order_by(MemoryRecord.retained_at.desc())
        .all()
    )
    outcomes = db.query(ActionOutcome).filter(ActionOutcome.organisation_id == org_id).all()
    effective = sum(1 for o in outcomes if o.classification == "EFFECTIVE")
    ineffective = sum(1 for o in outcomes if o.classification == "INEFFECTIVE")
    inconclusive = sum(1 for o in outcomes if o.classification == "INCONCLUSIVE")

    return {
        "hindsight_configured": hindsight_service.is_configured,
        "hindsight_bank_id": hindsight_service.bank_id_for_org(org.slug) if org else "",
        "total_retained_experiences": len(records),
        "verified_effective_count": effective,
        "verified_ineffective_count": ineffective,
        "inconclusive_count": inconclusive,
        "recent_memories": [
            {
                "id": r.id,
                "incident_id": r.incident_id,
                "memory_type": r.memory_type,
                "content_summary": r.content_summary,
                "verification_status": r.verification_status,
                "operation_status": r.operation_status,
                "source_reference": r.source_reference,
                "hindsight_bank_id": r.hindsight_bank_id,
                "retained_at": r.retained_at.isoformat(),
            }
            for r in records[:25]
        ],
    }
