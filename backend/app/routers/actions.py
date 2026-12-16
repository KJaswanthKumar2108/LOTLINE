from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import (
    ActionApproval,
    ActionExecution,
    ActionOutcome,
    CorrectiveAction,
    Incident,
    Investigation,
    Organisation,
    User,
)
from app.schemas import ActionApproveRequest, ActionCreate, ActionExecuteRequest, ActionOutcomeRequest
from app.services.agents import MemoryLearningAgent
from app.services.audit import log_audit
from app.services.auth import APPROVAL_ROLES, INVESTIGATION_ROLES, get_current_user, require_roles

router = APIRouter(prefix="/api/actions", tags=["Corrective Actions"])
memory_agent = MemoryLearningAgent()


@router.get("")
def list_actions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org_id = current_user.organisation_id
    actions = (
        db.query(CorrectiveAction)
        .filter(CorrectiveAction.organisation_id == org_id)
        .order_by(CorrectiveAction.created_at.desc())
        .all()
    )
    items = []
    for a in actions:
        inv = a.investigation
        inc = inv.incident if inv else None
        approvals = db.query(ActionApproval).filter(ActionApproval.corrective_action_id == a.id).all()
        executions = db.query(ActionExecution).filter(ActionExecution.corrective_action_id == a.id).all()
        outcomes = db.query(ActionOutcome).filter(ActionOutcome.corrective_action_id == a.id).all()
        items.append({
            "id": a.id,
            "investigation_id": a.investigation_id,
            "incident_id": inc.id if inc else None,
            "incident_reference": inc.incident_reference if inc else None,
            "incident_title": inc.title if inc else None,
            "description": a.description,
            "rationale": a.rationale,
            "supporting_evidence_refs": a.supporting_evidence_refs or [],
            "relevant_historical_cases": a.relevant_historical_cases or [],
            "expected_verification_evidence": a.expected_verification_evidence,
            "limitations": a.limitations,
            "status": a.status,
            "proposed_by": a.proposed_by,
            "created_at": a.created_at.isoformat(),
            "approvals": [{"decision": ap.decision, "notes": ap.notes, "approved_at": ap.approved_at.isoformat()} for ap in approvals],
            "executions": [{"execution_notes": ex.execution_notes, "follow_up_evidence_ref": ex.follow_up_evidence_ref, "executed_at": ex.executed_at.isoformat()} for ex in executions],
            "outcomes": [{"id": o.id, "classification": o.classification, "evidence_reference": o.evidence_reference, "verification_notes": o.verification_notes, "verified_at": o.verified_at.isoformat()} for o in outcomes],
        })
    return {"items": items}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_action(
    payload: ActionCreate,
    current_user: User = Depends(require_roles(INVESTIGATION_ROLES)),
    db: Session = Depends(get_db),
):
    org_id = current_user.organisation_id
    inv = db.query(Investigation).filter(Investigation.id == payload.investigation_id, Investigation.organisation_id == org_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found.")
    act = CorrectiveAction(
        organisation_id=org_id,
        investigation_id=inv.id,
        description=payload.description,
        rationale=payload.rationale,
        supporting_evidence_refs=payload.supporting_evidence_refs,
        expected_verification_evidence=payload.expected_verification_evidence,
        limitations=payload.limitations,
        status="PROPOSED",
        proposed_by=current_user.full_name,
    )
    db.add(act)
    db.flush()
    log_audit(db, organisation_id=org_id, user_id=current_user.id, action="ACTION_PROPOSED", entity_type="CorrectiveAction", entity_id=act.id)
    db.commit()
    return {"id": act.id, "status": act.status}


@router.post("/{action_id}/approve")
def approve_action(
    action_id: str,
    payload: ActionApproveRequest,
    current_user: User = Depends(require_roles(APPROVAL_ROLES)),
    db: Session = Depends(get_db),
):
    org_id = current_user.organisation_id
    act = db.query(CorrectiveAction).filter(CorrectiveAction.id == action_id, CorrectiveAction.organisation_id == org_id).first()
    if not act:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Corrective action not found.")

    if payload.decision == "MODIFIED" and payload.modified_description:
        act.description = payload.modified_description.strip()
    act.status = "APPROVED" if payload.decision in ("APPROVED", "MODIFIED") else "REJECTED"
    act.approved_by = current_user.id

    approval = ActionApproval(
        organisation_id=org_id,
        corrective_action_id=act.id,
        decision=payload.decision,
        notes=payload.notes,
        modified_description=payload.modified_description,
        approved_by=current_user.id,
    )
    db.add(approval)
    log_audit(
        db,
        organisation_id=org_id,
        user_id=current_user.id,
        action=f"ACTION_{payload.decision}",
        entity_type="CorrectiveAction",
        entity_id=act.id,
        details={"notes": payload.notes},
    )
    db.commit()
    return {"id": act.id, "status": act.status, "decision": payload.decision}


@router.post("/{action_id}/execute")
def execute_action(
    action_id: str,
    payload: ActionExecuteRequest,
    current_user: User = Depends(require_roles(INVESTIGATION_ROLES)),
    db: Session = Depends(get_db),
):
    org_id = current_user.organisation_id
    act = db.query(CorrectiveAction).filter(CorrectiveAction.id == action_id, CorrectiveAction.organisation_id == org_id).first()
    if not act:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Corrective action not found.")
    if act.status not in ("APPROVED", "EXECUTED"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Action must be APPROVED by an authorised human before execution.")

    act.status = "PENDING_VERIFICATION"
    execution = ActionExecution(
        organisation_id=org_id,
        corrective_action_id=act.id,
        executed_by=current_user.id,
        execution_notes=payload.execution_notes,
        follow_up_evidence_ref=payload.follow_up_evidence_ref,
        document_id=payload.document_id,
    )
    db.add(execution)
    log_audit(
        db,
        organisation_id=org_id,
        user_id=current_user.id,
        action="ACTION_EXECUTED",
        entity_type="CorrectiveAction",
        entity_id=act.id,
        details={"follow_up_evidence_ref": payload.follow_up_evidence_ref},
    )
    db.commit()
    return {"id": act.id, "status": act.status}


@router.post("/{action_id}/outcome")
def verify_outcome(
    action_id: str,
    payload: ActionOutcomeRequest,
    current_user: User = Depends(require_roles(APPROVAL_ROLES)),
    db: Session = Depends(get_db),
):
    org_id = current_user.organisation_id
    act = db.query(CorrectiveAction).filter(CorrectiveAction.id == action_id, CorrectiveAction.organisation_id == org_id).first()
    if not act:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Corrective action not found.")
    if act.status not in ("APPROVED", "EXECUTED", "PENDING_VERIFICATION", "EFFECTIVE", "INEFFECTIVE", "INCONCLUSIVE"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Action must be approved/executed before outcome verification.")

    existing_outcome = (
        db.query(ActionOutcome)
        .filter(
            ActionOutcome.organisation_id == org_id,
            ActionOutcome.corrective_action_id == act.id,
            ActionOutcome.classification == payload.classification,
            ActionOutcome.evidence_reference == payload.evidence_reference,
        )
        .first()
    )
    if existing_outcome:
        return {
            "outcome_id": existing_outcome.id,
            "action_status": act.status,
            "hindsight_operation_status": "ALREADY_VERIFIED",
            "memory_record_id": None,
            "idempotent": True,
        }

    outcome = ActionOutcome(
        organisation_id=org_id,
        corrective_action_id=act.id,
        classification=payload.classification,
        evidence_reference=payload.evidence_reference,
        verification_notes=payload.verification_notes,
        verified_by=current_user.id,
    )
    db.add(outcome)
    db.flush()

    act.status = payload.classification
    inv = act.investigation
    inc = inv.incident if inv else None
    if inc and payload.classification == "EFFECTIVE":
        inc.status = "RESOLVED"

    org = db.query(Organisation).filter(Organisation.id == org_id).first()
    mem_record = None
    if inc and inv and org and payload.classification in ("EFFECTIVE", "INEFFECTIVE", "INCONCLUSIVE"):
        mem_record = memory_agent.retain_verified_outcome(
            db,
            org=org,
            incident=inc,
            investigation=inv,
            action=act,
            outcome=outcome,
        )

    log_audit(
        db,
        organisation_id=org_id,
        user_id=current_user.id,
        action="OUTCOME_VERIFIED",
        entity_type="ActionOutcome",
        entity_id=outcome.id,
        details={
            "classification": payload.classification,
            "evidence_reference": payload.evidence_reference,
            "hindsight_operation_status": mem_record.operation_status if mem_record else "SKIPPED",
        },
    )
    db.commit()
    return {
        "outcome_id": outcome.id,
        "action_status": act.status,
        "hindsight_operation_status": mem_record.operation_status if mem_record else "NOT_RETAINED",
        "memory_record_id": mem_record.id if mem_record else None,
    }
