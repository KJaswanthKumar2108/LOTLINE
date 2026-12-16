from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import Batch, Facility, Incident, Ingredient, Inspection, Shipment, Supplier, TemperatureEvent, User
from app.schemas import BatchCreate
from app.services.audit import log_audit
from app.services.auth import INVESTIGATION_ROLES, get_current_user, require_roles

router = APIRouter(prefix="/api/batches", tags=["Batches"])


@router.get("")
def list_batches(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org_id = current_user.organisation_id
    batches = db.query(Batch).filter(Batch.organisation_id == org_id).order_by(Batch.production_date.desc()).all()
    items = []
    for b in batches:
        ing = b.ingredient
        sup = ing.supplier if ing else None
        items.append({
            "id": b.id,
            "batch_code": b.batch_code,
            "status": b.status,
            "quantity_kg": b.quantity_kg,
            "production_date": b.production_date.isoformat(),
            "expiry_date": b.expiry_date.isoformat() if b.expiry_date else None,
            "ingredient_name": ing.name if ing else None,
            "supplier_name": sup.name if sup else None,
            "production_facility": b.production_facility.name if b.production_facility else None,
        })
    return {"items": items}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_batch(
    payload: BatchCreate,
    current_user: User = Depends(require_roles(INVESTIGATION_ROLES)),
    db: Session = Depends(get_db),
):
    org_id = current_user.organisation_id
    ing = db.query(Ingredient).filter(Ingredient.id == payload.ingredient_id, Ingredient.organisation_id == org_id).first()
    if not ing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingredient not found.")
    fac = db.query(Facility).filter(Facility.id == payload.production_facility_id, Facility.organisation_id == org_id).first()
    if not fac:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Production facility not found.")

    existing = db.query(Batch).filter(Batch.organisation_id == org_id, Batch.batch_code == payload.batch_code).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Batch code already exists.")

    batch = Batch(
        organisation_id=org_id,
        batch_code=payload.batch_code,
        ingredient_id=ing.id,
        production_facility_id=fac.id,
        production_date=payload.production_date or datetime.now(timezone.utc),
        expiry_date=payload.expiry_date,
        status=payload.status,
        quantity_kg=payload.quantity_kg,
    )
    db.add(batch)
    db.flush()
    log_audit(
        db,
        organisation_id=org_id,
        user_id=current_user.id,
        action="BATCH_CREATED",
        entity_type="Batch",
        entity_id=batch.id,
        details={"batch_code": batch.batch_code},
    )
    db.commit()
    return {"id": batch.id, "batch_code": batch.batch_code, "status": batch.status}


@router.get("/{batch_id}")
def get_batch(batch_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    b = db.query(Batch).filter(Batch.id == batch_id, Batch.organisation_id == current_user.organisation_id).first()
    if not b:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Batch not found.")
    return {
        "id": b.id,
        "batch_code": b.batch_code,
        "status": b.status,
        "quantity_kg": b.quantity_kg,
        "production_date": b.production_date.isoformat(),
        "ingredient_id": b.ingredient_id,
        "production_facility_id": b.production_facility_id,
    }


@router.get("/{batch_id}/trace")
def trace_batch(batch_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org_id = current_user.organisation_id
    b = db.query(Batch).filter(Batch.id == batch_id, Batch.organisation_id == org_id).first()
    if not b:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Batch not found.")

    ing = b.ingredient
    sup = ing.supplier if ing else None
    shipments = db.query(Shipment).filter(Shipment.batch_id == b.id, Shipment.organisation_id == org_id).order_by(Shipment.dispatch_date).all()
    inspections = db.query(Inspection).filter(Inspection.batch_id == b.id, Inspection.organisation_id == org_id).order_by(Inspection.inspection_date.desc()).all()
    temps = db.query(TemperatureEvent).filter(TemperatureEvent.batch_id == b.id, TemperatureEvent.organisation_id == org_id).order_by(TemperatureEvent.recorded_at.desc()).all()
    incidents = db.query(Incident).filter(Incident.batch_id == b.id, Incident.organisation_id == org_id).order_by(Incident.reported_at.desc()).all()

    return {
        "batch": {
            "id": b.id,
            "batch_code": b.batch_code,
            "status": b.status,
            "quantity_kg": b.quantity_kg,
            "production_date": b.production_date.isoformat(),
            "expiry_date": b.expiry_date.isoformat() if b.expiry_date else None,
        },
        "ingredient": {"id": ing.id, "name": ing.name, "material_code": ing.material_code, "allergen_info": ing.allergen_info} if ing else None,
        "supplier": {"id": sup.id, "name": sup.name, "country": sup.country, "status": sup.status} if sup else None,
        "production_facility": {
            "id": b.production_facility.id,
            "name": b.production_facility.name,
            "location": b.production_facility.location,
        } if b.production_facility else None,
        "shipments": [
            {
                "id": s.id,
                "route_reference": s.route_reference,
                "carrier_name": s.carrier_name,
                "source_facility": s.source_facility.name if s.source_facility else None,
                "destination_facility": s.destination_facility.name if s.destination_facility else None,
                "dispatch_date": s.dispatch_date.isoformat(),
                "status": s.status,
            }
            for s in shipments
        ],
        "inspections": [
            {"id": x.id, "inspection_reference": x.inspection_reference, "result": x.result, "findings": x.findings, "inspector_name": x.inspector_name, "inspection_date": x.inspection_date.isoformat()}
            for x in inspections
        ],
        "temperature_events": [
            {"id": t.id, "recorded_c": t.recorded_c, "threshold_min_c": t.threshold_min_c, "threshold_max_c": t.threshold_max_c, "excursion_detected": t.excursion_detected, "sensor_reference": t.sensor_reference, "recorded_at": t.recorded_at.isoformat()}
            for t in temps
        ],
        "incidents": [
            {"id": i.id, "incident_reference": i.incident_reference, "title": i.title, "severity": i.severity, "status": i.status, "reported_at": i.reported_at.isoformat()}
            for i in incidents
        ],
    }
