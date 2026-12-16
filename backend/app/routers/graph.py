from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import (
    ActionOutcome,
    Batch,
    CorrectiveAction,
    Facility,
    Incident,
    Ingredient,
    Investigation,
    Shipment,
    Supplier,
    User,
)
from app.services.auth import get_current_user

router = APIRouter(prefix="/api/graph", tags=["Knowledge Graph"])


def _build_graph(db: Session, org_id: str) -> dict:
    nodes = []
    edges = []

    suppliers = db.query(Supplier).filter(Supplier.organisation_id == org_id).all()
    for s in suppliers:
        nodes.append({"id": f"supplier:{s.id}", "entity_type": "Supplier", "entity_id": s.id, "label": s.name, "meta": {"status": s.status, "country": s.country}})

    ingredients = db.query(Ingredient).filter(Ingredient.organisation_id == org_id).all()
    for ing in ingredients:
        nodes.append({"id": f"ingredient:{ing.id}", "entity_type": "Ingredient", "entity_id": ing.id, "label": ing.name, "meta": {"material_code": ing.material_code}})
        edges.append({
            "id": f"e-sup-ing-{ing.id}",
            "source": f"supplier:{ing.supplier_id}",
            "target": f"ingredient:{ing.id}",
            "relationship": "SUPPLIES",
            "classification": "CONFIRMED",
            "evidence_reference": f"INGREDIENT:{ing.material_code}",
            "provenance": "PostgreSQL ingredients",
            "created_at": ing.created_at.isoformat(),
        })

    facilities = db.query(Facility).filter(Facility.organisation_id == org_id).all()
    for f in facilities:
        nodes.append({"id": f"facility:{f.id}", "entity_type": "Facility", "entity_id": f.id, "label": f.name, "meta": {"facility_type": f.facility_type, "location": f.location}})

    batches = db.query(Batch).filter(Batch.organisation_id == org_id).all()
    for b in batches:
        nodes.append({"id": f"batch:{b.id}", "entity_type": "Batch", "entity_id": b.id, "label": b.batch_code, "meta": {"status": b.status, "quantity_kg": b.quantity_kg}})
        edges.append({
            "id": f"e-ing-batch-{b.id}",
            "source": f"ingredient:{b.ingredient_id}",
            "target": f"batch:{b.id}",
            "relationship": "USED_IN",
            "classification": "CONFIRMED",
            "evidence_reference": f"BATCH:{b.batch_code}",
            "provenance": "PostgreSQL batches",
            "created_at": b.created_at.isoformat(),
        })
        edges.append({
            "id": f"e-batch-prod-{b.id}",
            "source": f"batch:{b.id}",
            "target": f"facility:{b.production_facility_id}",
            "relationship": "PRODUCED_AT",
            "classification": "CONFIRMED",
            "evidence_reference": f"BATCH:{b.batch_code}",
            "provenance": "PostgreSQL batches",
            "created_at": b.created_at.isoformat(),
        })

    shipments = db.query(Shipment).filter(Shipment.organisation_id == org_id).all()
    for sh in shipments:
        edges.append({
            "id": f"e-ship-{sh.id}",
            "source": f"batch:{sh.batch_id}",
            "target": f"facility:{sh.destination_facility_id}",
            "relationship": "DISTRIBUTED_TO",
            "classification": "CONFIRMED",
            "evidence_reference": f"SHIPMENT:{sh.route_reference}",
            "provenance": "PostgreSQL shipments",
            "created_at": sh.created_at.isoformat(),
        })

    incidents = db.query(Incident).filter(Incident.organisation_id == org_id).all()
    for inc in incidents:
        nodes.append({"id": f"incident:{inc.id}", "entity_type": "Incident", "entity_id": inc.id, "label": inc.incident_reference, "meta": {"title": inc.title, "severity": inc.severity, "status": inc.status}})
        if inc.batch_id:
            edges.append({
                "id": f"e-inc-batch-{inc.id}",
                "source": f"incident:{inc.id}",
                "target": f"batch:{inc.batch_id}",
                "relationship": "INVOLVES",
                "classification": "CONFIRMED",
                "evidence_reference": f"INCIDENT:{inc.incident_reference}",
                "provenance": "PostgreSQL incidents",
                "created_at": inc.created_at.isoformat(),
            })
        if inc.supplier_id:
            edges.append({
                "id": f"e-inc-sup-{inc.id}",
                "source": f"incident:{inc.id}",
                "target": f"supplier:{inc.supplier_id}",
                "relationship": "ASSOCIATED_WITH",
                "classification": "CONFIRMED",
                "evidence_reference": f"INCIDENT:{inc.incident_reference}",
                "provenance": "PostgreSQL incidents",
                "created_at": inc.created_at.isoformat(),
            })

    investigations = db.query(Investigation).filter(Investigation.organisation_id == org_id).all()
    for inv in investigations:
        nodes.append({"id": f"investigation:{inv.id}", "entity_type": "Investigation", "entity_id": inv.id, "label": f"INV-{inv.id[:6]}", "meta": {"status": inv.investigation_status}})
        edges.append({
            "id": f"e-inv-inc-{inv.id}",
            "source": f"investigation:{inv.id}",
            "target": f"incident:{inv.incident_id}",
            "relationship": "EXAMINES",
            "classification": "CONFIRMED",
            "evidence_reference": f"INVESTIGATION:{inv.id[:8]}",
            "provenance": "PostgreSQL investigations",
            "created_at": inv.created_at.isoformat(),
        })

    actions = db.query(CorrectiveAction).filter(CorrectiveAction.organisation_id == org_id).all()
    for act in actions:
        nodes.append({"id": f"action:{act.id}", "entity_type": "CorrectiveAction", "entity_id": act.id, "label": f"ACT-{act.status}", "meta": {"description": act.description[:100], "status": act.status}})
        edges.append({
            "id": f"e-act-inv-{act.id}",
            "source": f"action:{act.id}",
            "target": f"investigation:{act.investigation_id}",
            "relationship": "ADDRESSES",
            "classification": "CONFIRMED",
            "evidence_reference": f"ACTION:{act.id[:8]}",
            "provenance": "PostgreSQL corrective_actions",
            "created_at": act.created_at.isoformat(),
        })

    outcomes = db.query(ActionOutcome).filter(ActionOutcome.organisation_id == org_id).all()
    for o in outcomes:
        nodes.append({"id": f"outcome:{o.id}", "entity_type": "ActionOutcome", "entity_id": o.id, "label": o.classification, "meta": {"evidence_reference": o.evidence_reference}})
        edges.append({
            "id": f"e-out-act-{o.id}",
            "source": f"outcome:{o.id}",
            "target": f"action:{o.corrective_action_id}",
            "relationship": "EVALUATES",
            "classification": "CONFIRMED",
            "evidence_reference": o.evidence_reference,
            "provenance": "PostgreSQL action_outcomes",
            "created_at": o.verified_at.isoformat(),
        })

    return {"nodes": nodes, "edges": edges}


@router.get("")
def get_full_graph(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _build_graph(db, current_user.organisation_id)


@router.get("/{entity_type}/{entity_id}")
def get_entity_neighbourhood(
    entity_type: str,
    entity_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    full = _build_graph(db, current_user.organisation_id)
    target_node_id = f"{entity_type.lower()}:{entity_id}"
    rel_edges = [e for e in full["edges"] if e["source"] == target_node_id or e["target"] == target_node_id]
    connected_ids = {target_node_id}
    for e in rel_edges:
        connected_ids.add(e["source"])
        connected_ids.add(e["target"])
    rel_nodes = [n for n in full["nodes"] if n["id"] in connected_ids]
    return {"nodes": rel_nodes, "edges": rel_edges}
