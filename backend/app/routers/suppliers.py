from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import ActionOutcome, Batch, CorrectiveAction, Incident, Ingredient, Inspection, Investigation, Supplier, User
from app.schemas import SupplierCreate
from app.services.audit import log_audit
from app.services.auth import INVESTIGATION_ROLES, get_current_user, require_roles

router = APIRouter(prefix="/api/suppliers", tags=["Suppliers"])


@router.get("")
def list_suppliers(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org_id = current_user.organisation_id
    suppliers = db.query(Supplier).filter(Supplier.organisation_id == org_id).order_by(Supplier.name).all()
    items = []
    for s in suppliers:
        inc_count = db.query(Incident).filter(Incident.organisation_id == org_id, Incident.supplier_id == s.id).count()
        insp_fail = db.query(Inspection).filter(Inspection.organisation_id == org_id, Inspection.supplier_id == s.id, Inspection.result == "FAIL").count()
        ing_count = db.query(Ingredient).filter(Ingredient.organisation_id == org_id, Ingredient.supplier_id == s.id).count()
        items.append({
            "id": s.id,
            "name": s.name,
            "contact_reference": s.contact_reference,
            "country": s.country,
            "status": s.status,
            "incident_count": inc_count,
            "failed_inspections": insp_fail,
            "ingredient_count": ing_count,
            "created_at": s.created_at.isoformat(),
        })
    return {"items": items}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_supplier(
    payload: SupplierCreate,
    current_user: User = Depends(require_roles(INVESTIGATION_ROLES)),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(Supplier)
        .filter(Supplier.organisation_id == current_user.organisation_id, Supplier.name == payload.name.strip())
        .first()
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Supplier with this name already exists.")
    sup = Supplier(
        organisation_id=current_user.organisation_id,
        name=payload.name.strip(),
        contact_reference=payload.contact_reference,
        country=payload.country,
        status=payload.status,
    )
    db.add(sup)
    db.flush()
    log_audit(
        db,
        organisation_id=current_user.organisation_id,
        user_id=current_user.id,
        action="SUPPLIER_CREATED",
        entity_type="Supplier",
        entity_id=sup.id,
        details={"name": sup.name},
    )
    db.commit()
    return {"id": sup.id, "name": sup.name, "status": sup.status, "country": sup.country}


@router.get("/{supplier_id}")
def get_supplier(supplier_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sup = db.query(Supplier).filter(Supplier.id == supplier_id, Supplier.organisation_id == current_user.organisation_id).first()
    if not sup:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")
    return {
        "id": sup.id,
        "name": sup.name,
        "contact_reference": sup.contact_reference,
        "country": sup.country,
        "status": sup.status,
        "created_at": sup.created_at.isoformat(),
    }


@router.get("/{supplier_id}/history")
def get_supplier_history(supplier_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org_id = current_user.organisation_id
    sup = db.query(Supplier).filter(Supplier.id == supplier_id, Supplier.organisation_id == org_id).first()
    if not sup:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")

    ingredients = db.query(Ingredient).filter(Ingredient.organisation_id == org_id, Ingredient.supplier_id == sup.id).all()
    ing_ids = [i.id for i in ingredients]
    batches = db.query(Batch).filter(Batch.organisation_id == org_id, Batch.ingredient_id.in_(ing_ids)).all() if ing_ids else []
    inspections = db.query(Inspection).filter(Inspection.organisation_id == org_id, Inspection.supplier_id == sup.id).order_by(Inspection.inspection_date.desc()).all()
    incidents = db.query(Incident).filter(Incident.organisation_id == org_id, Incident.supplier_id == sup.id).order_by(Incident.reported_at.desc()).all()

    outcomes = []
    for inc in incidents:
        invs = db.query(Investigation).filter(Investigation.incident_id == inc.id).all()
        for inv in invs:
            acts = db.query(CorrectiveAction).filter(CorrectiveAction.investigation_id == inv.id).all()
            for act in acts:
                outs = db.query(ActionOutcome).filter(ActionOutcome.corrective_action_id == act.id).all()
                for o in outs:
                    outcomes.append({
                        "incident_reference": inc.incident_reference,
                        "action_description": act.description,
                        "classification": o.classification,
                        "evidence_reference": o.evidence_reference,
                        "verification_notes": o.verification_notes,
                        "verified_at": o.verified_at.isoformat(),
                    })

    return {
        "supplier": {"id": sup.id, "name": sup.name, "country": sup.country, "status": sup.status, "contact_reference": sup.contact_reference},
        "evidence_methodology_note": "Performance indicators are derived directly from recorded inspections, incidents, and verified action outcomes—no arbitrary risk scores are assigned.",
        "ingredients": [{"id": i.id, "name": i.name, "material_code": i.material_code, "allergen_info": i.allergen_info} for i in ingredients],
        "batches": [{"id": b.id, "batch_code": b.batch_code, "status": b.status, "production_date": b.production_date.isoformat(), "quantity_kg": b.quantity_kg} for b in batches],
        "inspections": [{"id": x.id, "inspection_reference": x.inspection_reference, "result": x.result, "findings": x.findings, "inspection_date": x.inspection_date.isoformat()} for x in inspections],
        "incidents": [{"id": i.id, "incident_reference": i.incident_reference, "title": i.title, "severity": i.severity, "status": i.status, "reported_at": i.reported_at.isoformat()} for i in incidents],
        "verified_outcomes": outcomes,
    }
