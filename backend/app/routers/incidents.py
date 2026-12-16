import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import Batch, Facility, Incident, Ingredient, Investigation, Organisation, Supplier, User
from app.schemas import IncidentCreate
from app.services.agents import orchestrator
from app.services.audit import log_audit
from app.services.auth import INVESTIGATION_ROLES, get_current_user, require_roles

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])


def _incident_out(i: Incident) -> dict:
    return {
        "id": i.id,
        "incident_reference": i.incident_reference,
        "title": i.title,
        "incident_type": i.incident_type,
        "severity": i.severity,
        "description": i.description,
        "status": i.status,
        "supplier_id": i.supplier_id,
        "supplier_name": i.supplier.name if i.supplier else None,
        "ingredient_id": i.ingredient_id,
        "ingredient_name": i.ingredient.name if i.ingredient else None,
        "batch_id": i.batch_id,
        "batch_code": i.batch.batch_code if i.batch else None,
        "facility_id": i.facility_id,
        "facility_name": i.facility.name if i.facility else None,
        "reported_at": i.reported_at.isoformat(),
    }


@router.get("")
def list_incidents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (
        db.query(Incident)
        .filter(Incident.organisation_id == current_user.organisation_id)
        .order_by(Incident.reported_at.desc())
        .all()
    )
    return {"items": [_incident_out(i) for i in items]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_incident(
    payload: IncidentCreate,
    current_user: User = Depends(require_roles(INVESTIGATION_ROLES)),
    db: Session = Depends(get_db),
):
    org_id = current_user.organisation_id
    if payload.supplier_id and not db.query(Supplier).filter(Supplier.id == payload.supplier_id, Supplier.organisation_id == org_id).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")
    if payload.ingredient_id and not db.query(Ingredient).filter(Ingredient.id == payload.ingredient_id, Ingredient.organisation_id == org_id).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingredient not found.")
    if payload.batch_id and not db.query(Batch).filter(Batch.id == payload.batch_id, Batch.organisation_id == org_id).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Batch not found.")
    if payload.facility_id and not db.query(Facility).filter(Facility.id == payload.facility_id, Facility.organisation_id == org_id).first():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Facility not found.")
    ref = payload.incident_reference or f"INC-2026-{str(uuid.uuid4())[:6].upper()}"
    if db.query(Incident).filter(Incident.organisation_id == org_id, Incident.incident_reference == ref).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Incident reference already exists.")

    inc = Incident(
        organisation_id=org_id,
        incident_reference=ref,
        title=payload.title.strip(),
        incident_type=payload.incident_type.strip().upper(),
        severity=payload.severity.strip().upper(),
        description=payload.description.strip(),
        supplier_id=payload.supplier_id,
        ingredient_id=payload.ingredient_id,
        batch_id=payload.batch_id,
        facility_id=payload.facility_id,
        status="OPEN",
        reported_by=current_user.id,
    )
    db.add(inc)
    db.flush()
    log_audit(
        db,
        organisation_id=org_id,
        user_id=current_user.id,
        action="INCIDENT_CREATED",
        entity_type="Incident",
        entity_id=inc.id,
        details={"incident_reference": inc.incident_reference, "severity": inc.severity},
    )
    db.commit()
    db.refresh(inc)
    return _incident_out(inc)


@router.get("/lookups")
def get_incident_lookups(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Provide valid supplier, ingredient, batch, and facility choices for incident creation."""
    org_id = current_user.organisation_id
    from app.models.entities import Batch
    return {
        "suppliers": [{"id": s.id, "name": s.name} for s in db.query(Supplier).filter(Supplier.organisation_id == org_id).all()],
        "ingredients": [{"id": i.id, "name": i.name, "supplier_id": i.supplier_id} for i in db.query(Ingredient).filter(Ingredient.organisation_id == org_id).all()],
        "batches": [{"id": b.id, "batch_code": b.batch_code, "ingredient_id": b.ingredient_id} for b in db.query(Batch).filter(Batch.organisation_id == org_id).all()],
        "facilities": [{"id": f.id, "name": f.name} for f in db.query(Facility).filter(Facility.organisation_id == org_id).all()],
    }


@router.get("/{incident_id}")
def get_incident(incident_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inc = db.query(Incident).filter(Incident.id == incident_id, Incident.organisation_id == current_user.organisation_id).first()
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    invs = (
        db.query(Investigation)
        .filter(Investigation.incident_id == inc.id, Investigation.organisation_id == current_user.organisation_id)
        .order_by(Investigation.created_at.desc())
        .all()
    )
    return {
        **_incident_out(inc),
        "investigations": [
            {
                "id": inv.id,
                "execution_state": inv.execution_state,
                "investigation_status": inv.investigation_status,
                "hindsight_status": inv.hindsight_status,
                "duration_ms": inv.duration_ms,
                "created_at": inv.created_at.isoformat(),
            }
            for inv in invs
        ],
    }


@router.post("/{incident_id}/investigate")
def investigate_incident(
    incident_id: str,
    current_user: User = Depends(require_roles(INVESTIGATION_ROLES)),
    db: Session = Depends(get_db),
):
    org_id = current_user.organisation_id
    inc = db.query(Incident).filter(Incident.id == incident_id, Incident.organisation_id == org_id).first()
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    org = db.query(Organisation).filter(Organisation.id == org_id).first()
    investigation = orchestrator.run_investigation(db, org=org, incident=inc, user_id=current_user.id)
    return {
        "investigation_id": investigation.id,
        "incident_id": inc.id,
        "execution_state": investigation.execution_state,
        "hindsight_status": investigation.hindsight_status,
        "duration_ms": investigation.duration_ms,
    }
