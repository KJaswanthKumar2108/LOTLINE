from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import (
    ActionOutcome,
    CorrectiveAction,
    Investigation,
    InvestigationEvidence,
    RootCauseHypothesis,
    User,
)
from app.services.auth import get_current_user

router = APIRouter(prefix="/api/investigations", tags=["Investigations"])


@router.get("")
def list_investigations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    invs = (
        db.query(Investigation)
        .filter(Investigation.organisation_id == current_user.organisation_id)
        .order_by(Investigation.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": inv.id,
                "incident_id": inv.incident_id,
                "incident_reference": inv.incident.incident_reference if inv.incident else None,
                "incident_title": inv.incident.title if inv.incident else None,
                "severity": inv.incident.severity if inv.incident else None,
                "summary": inv.summary,
                "execution_state": inv.execution_state,
                "investigation_status": inv.investigation_status,
                "root_cause_status": inv.root_cause_status,
                "hindsight_status": inv.hindsight_status,
                "duration_ms": inv.duration_ms,
                "created_at": inv.created_at.isoformat(),
            }
            for inv in invs
        ]
    }


@router.get("/{investigation_id}")
def get_investigation(investigation_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org_id = current_user.organisation_id
    inv = db.query(Investigation).filter(Investigation.id == investigation_id, Investigation.organisation_id == org_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found.")

    evidence = db.query(InvestigationEvidence).filter(InvestigationEvidence.investigation_id == inv.id).all()
    hypotheses = db.query(RootCauseHypothesis).filter(RootCauseHypothesis.investigation_id == inv.id).all()
    actions = db.query(CorrectiveAction).filter(CorrectiveAction.investigation_id == inv.id).all()

    action_items = []
    for a in actions:
        outcomes = db.query(ActionOutcome).filter(ActionOutcome.corrective_action_id == a.id).all()
        action_items.append({
            "id": a.id,
            "description": a.description,
            "rationale": a.rationale,
            "supporting_evidence_refs": a.supporting_evidence_refs or [],
            "relevant_historical_cases": a.relevant_historical_cases or [],
            "expected_verification_evidence": a.expected_verification_evidence,
            "limitations": a.limitations,
            "status": a.status,
            "proposed_by": a.proposed_by,
            "created_at": a.created_at.isoformat(),
            "outcomes": [
                {
                    "id": o.id,
                    "classification": o.classification,
                    "evidence_reference": o.evidence_reference,
                    "verification_notes": o.verification_notes,
                    "verified_at": o.verified_at.isoformat(),
                }
                for o in outcomes
            ],
        })

    inc = inv.incident
    return {
        "id": inv.id,
        "incident": {
            "id": inc.id,
            "incident_reference": inc.incident_reference,
            "title": inc.title,
            "incident_type": inc.incident_type,
            "severity": inc.severity,
            "description": inc.description,
            "status": inc.status,
            "supplier": {"id": inc.supplier.id, "name": inc.supplier.name} if inc.supplier else None,
            "ingredient": {"id": inc.ingredient.id, "name": inc.ingredient.name, "material_code": inc.ingredient.material_code} if inc.ingredient else None,
            "batch": {"id": inc.batch.id, "batch_code": inc.batch.batch_code, "status": inc.batch.status} if inc.batch else None,
            "facility": {"id": inc.facility.id, "name": inc.facility.name, "location": inc.facility.location} if inc.facility else None,
        } if inc else None,
        "summary": inv.summary,
        "findings": inv.findings or {},
        "root_cause_status": inv.root_cause_status,
        "investigation_status": inv.investigation_status,
        "execution_state": inv.execution_state,
        "hindsight_status": inv.hindsight_status,
        "agent_timeline": inv.agent_timeline or [],
        "missing_evidence": inv.missing_evidence or [],
        "duration_ms": inv.duration_ms,
        "created_at": inv.created_at.isoformat(),
        "evidence": [
            {
                "id": e.id,
                "evidence_type": e.evidence_type,
                "source_table": e.source_table,
                "source_reference": e.source_reference,
                "summary": e.summary,
                "provenance": e.provenance,
                "confidence_classification": e.confidence_classification,
            }
            for e in evidence
        ],
        "hypotheses": [
            {
                "id": h.id,
                "hypothesis_text": h.hypothesis_text,
                "supporting_evidence_refs": h.supporting_evidence_refs or [],
                "status": h.status,
                "confidence_note": h.confidence_note,
            }
            for h in hypotheses
        ],
        "corrective_actions": action_items,
    }


@router.get("/{investigation_id}/evidence")
def get_investigation_evidence(investigation_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inv = db.query(Investigation).filter(Investigation.id == investigation_id, Investigation.organisation_id == current_user.organisation_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found.")
    evidence = db.query(InvestigationEvidence).filter(InvestigationEvidence.investigation_id == inv.id).all()
    return {
        "items": [
            {
                "id": e.id,
                "evidence_type": e.evidence_type,
                "source_reference": e.source_reference,
                "summary": e.summary,
                "provenance": e.provenance,
                "confidence_classification": e.confidence_classification,
            }
            for e in evidence
        ]
    }


@router.get("/{investigation_id}/memories")
def get_investigation_memories(investigation_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inv = db.query(Investigation).filter(Investigation.id == investigation_id, Investigation.organisation_id == current_user.organisation_id).first()
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found.")
    return (inv.findings or {}).get("hindsight_memory", {"available": False, "recalled_memories": [], "reflection_text": ""})
