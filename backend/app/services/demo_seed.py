from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.models.entities import (
    ActionApproval,
    ActionExecution,
    ActionOutcome,
    AuditLog,
    Batch,
    Complaint,
    CorrectiveAction,
    Facility,
    Incident,
    Ingredient,
    Inspection,
    Investigation,
    InvestigationEvidence,
    MemoryRecord,
    Organisation,
    PurchaseOrder,
    Role,
    RootCauseHypothesis,
    Shipment,
    Supplier,
    TemperatureEvent,
    User,
)
from app.services.auth import (
    ROLE_ADMINISTRATOR,
    ROLE_INVESTIGATOR,
    ROLE_QUALITY_MANAGER,
    ROLE_VIEWER,
    hash_password,
)


def _dt(days_ago: int, hours: int = 10) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days_ago, hours=hours)


def ensure_roles(db: Session) -> dict[str, Role]:
    role_defs = [
        (ROLE_ADMINISTRATOR, "Full system administration, user & demo management, approvals"),
        (ROLE_QUALITY_MANAGER, "Approve corrective actions, verify outcomes, manage investigations"),
        (ROLE_INVESTIGATOR, "Upload documents, run investigations, record executions"),
        (ROLE_VIEWER, "Read-only access to dashboards, batches, suppliers, and audit logs"),
    ]
    roles = {}
    for name, desc in role_defs:
        r = db.query(Role).filter(Role.name == name).first()
        if not r:
            r = Role(name=name, description=desc)
            db.add(r)
            db.flush()
        roles[name] = r
    return roles


def seed_demo_data(db: Session, *, reset: bool = False) -> dict:
    """
    Seed or reset the synthetic demonstration dataset ('Verdant Valley Foods Ltd.').
    When reset=True, removes only is_demo=True operational records while preserving non-demo user data.
    """
    roles = ensure_roles(db)

    org = db.query(Organisation).filter(Organisation.slug == "verdant-valley-demo").first()
    if not org:
        org = Organisation(
            name="Verdant Valley Foods Ltd. [DEMO]",
            slug="verdant-valley-demo",
            industry="Multi-Facility Food Manufacturing & Cold-Chain Distribution (Synthetic Demo)",
        )
        db.add(org)
        db.flush()

    # Demo Users (password configurable via DEMO_USER_PASSWORD)
    from app.config import get_settings
    demo_pwd = get_settings().DEMO_USER_PASSWORD
    demo_users = [
        ("admin@verdantvalley.demo", "Ananya Rao", ROLE_ADMINISTRATOR, demo_pwd),
        ("qm@verdantvalley.demo", "Vikram Menon", ROLE_QUALITY_MANAGER, demo_pwd),
        ("investigator@verdantvalley.demo", "Priya Sharma", ROLE_INVESTIGATOR, demo_pwd),
        ("viewer@verdantvalley.demo", "Rohan Kapoor", ROLE_VIEWER, demo_pwd),
    ]
    users_by_email: dict[str, User] = {}
    for email, full_name, role_name, pwd in demo_users:
        u = db.query(User).filter(User.email == email).first()
        if not u:
            u = User(
                organisation_id=org.id,
                role_id=roles[role_name].id,
                email=email,
                full_name=full_name,
                password_hash=hash_password(pwd),
                is_active=True,
            )
            db.add(u)
            db.flush()
        users_by_email[email] = u

    if reset:
        # Delete demo operational records in reverse FK order
        for model in (
            MemoryRecord,
            ActionOutcome,
            ActionExecution,
            ActionApproval,
            CorrectiveAction,
            RootCauseHypothesis,
            InvestigationEvidence,
            Investigation,
            Complaint,
            Incident,
            TemperatureEvent,
            Inspection,
            Shipment,
            Batch,
            PurchaseOrder,
            Ingredient,
            Facility,
            Supplier,
        ):
            db.query(model).filter(model.organisation_id == org.id, model.is_demo.is_(True)).delete(synchronize_session=False)
        db.flush()
    else:
        existing_suppliers = db.query(Supplier).filter(Supplier.organisation_id == org.id, Supplier.is_demo.is_(True)).count()
        if existing_suppliers > 0:
            return {"status": "already_seeded", "organisation_id": org.id}

    qm_user = users_by_email["qm@verdantvalley.demo"]
    inv_user = users_by_email["investigator@verdantvalley.demo"]

    # 5 Suppliers
    suppliers_data = [
        ("Nordic Cold Dairy Co.", "qa-desk@nordiccold.example", "Denmark", "WATCHLIST"),
        ("SunHarvest Spices Pvt Ltd", "compliance@sunharvest.example", "India", "ACTIVE"),
        ("Apex Packaging & Sealants", "quality@apexpack.example", "Germany", "ACTIVE"),
        ("FreshLeaf Hydroponics", "safety@freshleaf.example", "Netherlands", "ACTIVE"),
        ("Vanguard Poultry Farms", "vet-qa@vanguardpoultry.example", "Poland", "ACTIVE"),
    ]
    suppliers: list[Supplier] = []
    for name, contact, country, status in suppliers_data:
        s = Supplier(organisation_id=org.id, name=name, contact_reference=contact, country=country, status=status, is_demo=True)
        db.add(s)
        suppliers.append(s)
    db.flush()

    # 8 Ingredients
    ingredients_data = [
        ("Pasteurized Heavy Cream", suppliers[0].id, "ING-NCD-001", "Milk"),
        ("Cultured Butterfat Base", suppliers[0].id, "ING-NCD-002", "Milk"),
        ("Ground Tellicherry Black Pepper", suppliers[1].id, "ING-SHS-101", "None declared"),
        ("Organic Turmeric Powder", suppliers[1].id, "ING-SHS-102", "None declared"),
        ("Vacuum Barrier Pouch Film", suppliers[2].id, "ING-APX-201", "None declared"),
        ("Baby Spinach Leaves", suppliers[3].id, "ING-FLH-301", "None declared"),
        ("Romaine Heart Cut", suppliers[3].id, "ING-FLH-302", "None declared"),
        ("Chilled Chicken Breast Fillet", suppliers[4].id, "ING-VPF-401", "None declared"),
    ]
    ingredients: list[Ingredient] = []
    for name, sup_id, code, allergen in ingredients_data:
        ing = Ingredient(organisation_id=org.id, name=name, supplier_id=sup_id, material_code=code, allergen_info=allergen, is_demo=True)
        db.add(ing)
        ingredients.append(ing)
    db.flush()

    # Purchase Orders
    for idx, ing in enumerate(ingredients, start=1):
        db.add(PurchaseOrder(
            organisation_id=org.id,
            po_number=f"PO-2026-0{idx:02d}",
            supplier_id=ing.supplier_id,
            ingredient_id=ing.id,
            quantity_kg=1200.0 + idx * 150,
            order_date=_dt(50 - idx * 2),
            status="RECEIVED",
            is_demo=True,
        ))

    # 4 Facilities
    facilities_data = [
        ("Hyderabad Culinary Plant A", "PRODUCTION", "Hyderabad, IN", "FSSC 22000 Certified"),
        ("Bengaluru Chilled Assembly Plant B", "PRODUCTION", "Bengaluru, IN", "FSSC 22000 Certified"),
        ("Central Cold Hub", "COLD_STORAGE", "Nagpur, IN", "ISO 22000 Cold Chain"),
        ("West Coast Distribution Center", "DISTRIBUTION", "Mumbai, IN", "GDP Certified"),
    ]
    facilities: list[Facility] = []
    for name, ftype, loc, cert in facilities_data:
        f = Facility(organisation_id=org.id, name=name, facility_type=ftype, location=loc, certification_status=cert, is_demo=True)
        db.add(f)
        facilities.append(f)
    db.flush()

    # 10 Production Batches
    batches_data = [
        ("BATCH-NCD-401", ingredients[0].id, facilities[0].id, 42, "QUARANTINED", 1500.0),
        ("BATCH-NCD-405", ingredients[0].id, facilities[0].id, 25, "RELEASED", 1400.0),
        ("BATCH-NCD-409", ingredients[0].id, facilities[0].id, 3, "ON_HOLD", 1600.0),
        ("BATCH-NCD-410", ingredients[1].id, facilities[1].id, 2, "ACTIVE", 1100.0),
        ("BATCH-SHS-201", ingredients[2].id, facilities[0].id, 35, "RELEASED", 800.0),
        ("BATCH-SHS-208", ingredients[3].id, facilities[1].id, 18, "ON_HOLD", 650.0),
        ("BATCH-APX-301", ingredients[4].id, facilities[0].id, 30, "RELEASED", 2000.0),
        ("BATCH-FLH-501", ingredients[5].id, facilities[1].id, 14, "QUARANTINED", 950.0),
        ("BATCH-FLH-504", ingredients[6].id, facilities[1].id, 6, "ACTIVE", 900.0),
        ("BATCH-VPF-601", ingredients[7].id, facilities[0].id, 10, "RELEASED", 1800.0),
    ]
    batches: list[Batch] = []
    for code, ing_id, fac_id, days_ago, status, qty in batches_data:
        b = Batch(
            organisation_id=org.id,
            batch_code=code,
            ingredient_id=ing_id,
            production_facility_id=fac_id,
            production_date=_dt(days_ago),
            expiry_date=_dt(days_ago - 30),
            status=status,
            quantity_kg=qty,
            is_demo=True,
        )
        db.add(b)
        batches.append(b)
    db.flush()

    # Shipments (Cross-facility traceability)
    shipments_data = [
        (batches[0].id, facilities[0].id, facilities[2].id, "ROUTE-HYD-NAG-01", "ArcticLine Logistics", 41),
        (batches[0].id, facilities[2].id, facilities[3].id, "ROUTE-NAG-MUM-04", "ArcticLine Logistics", 40),
        (batches[2].id, facilities[0].id, facilities[2].id, "ROUTE-HYD-NAG-09", "ArcticLine Logistics", 2),
        (batches[2].id, facilities[2].id, facilities[3].id, "ROUTE-NAG-MUM-11", "ArcticLine Logistics", 1),
        (batches[3].id, facilities[1].id, facilities[2].id, "ROUTE-BLR-NAG-03", "ColdFleet Express", 1),
        (batches[7].id, facilities[1].id, facilities[3].id, "ROUTE-BLR-MUM-07", "ColdFleet Express", 13),
        (batches[9].id, facilities[0].id, facilities[3].id, "ROUTE-HYD-MUM-02", "FrostHaul India", 9),
    ]
    shipments: list[Shipment] = []
    for b_id, src_id, dst_id, route, carrier, d_ago in shipments_data:
        sh = Shipment(
            organisation_id=org.id,
            batch_id=b_id,
            source_facility_id=src_id,
            destination_facility_id=dst_id,
            route_reference=route,
            carrier_name=carrier,
            dispatch_date=_dt(d_ago, 12),
            delivery_date=_dt(d_ago - 1, 8),
            status="DELIVERED",
            is_demo=True,
        )
        db.add(sh)
        shipments.append(sh)
    db.flush()

    # Temperature Events
    temp_events = [
        (batches[0].id, facilities[2].id, shipments[0].id, 8.7, 0.0, 4.0, True, "THERM-NAG-DOCK-02", 41),
        (batches[2].id, facilities[2].id, shipments[2].id, 9.4, 0.0, 4.0, True, "THERM-NAG-DOCK-02", 2),
        (batches[3].id, facilities[1].id, None, 2.8, 0.0, 4.0, False, "THERM-BLR-VAULT-01", 1),
        (batches[7].id, facilities[1].id, shipments[5].id, 7.1, 0.0, 4.0, True, "THERM-BLR-TRUCK-07", 13),
        (batches[9].id, facilities[0].id, shipments[6].id, 1.9, 0.0, 4.0, False, "THERM-HYD-TRUCK-02", 9),
    ]
    for b_id, f_id, sh_id, rec, tmin, tmax, exc, sensor, d_ago in temp_events:
        db.add(TemperatureEvent(
            organisation_id=org.id,
            batch_id=b_id,
            facility_id=f_id,
            shipment_id=sh_id,
            recorded_c=rec,
            threshold_min_c=tmin,
            threshold_max_c=tmax,
            excursion_detected=exc,
            sensor_reference=sensor,
            recorded_at=_dt(d_ago, 6),
            is_demo=True,
        ))

    # Inspections
    inspections_data = [
        ("INSP-2026-101", suppliers[0].id, batches[0].id, facilities[2].id, "Dr. Meera Nair", 41, "FAIL", "Elevated psychrotrophic plate count (4.2e5 CFU/mL) and warm dock receiving at 8.7°C."),
        ("INSP-2026-114", suppliers[0].id, batches[2].id, facilities[2].id, "Dr. Meera Nair", 2, "FAIL", "Cream viscosity separation and sour off-odor on arrival at Central Cold Hub; dock sensor peaked at 9.4°C."),
        ("INSP-2026-108", suppliers[1].id, batches[5].id, facilities[1].id, "Karan Verma", 18, "CONDITIONAL", "Moisture content 11.8% slightly above 10% spec; no Salmonella detected."),
        ("INSP-2026-105", suppliers[3].id, batches[7].id, facilities[1].id, "Priya Sharma", 14, "FAIL", "Wilting and elevated microbial load linked to 7.1°C transit excursion."),
        ("INSP-2026-109", suppliers[4].id, batches[9].id, facilities[0].id, "Karan Verma", 10, "PASS", "All microbiological and thermal checks within specification."),
    ]
    for ref, sup_id, b_id, f_id, insp_name, d_ago, res, findings in inspections_data:
        db.add(Inspection(
            organisation_id=org.id,
            inspection_reference=ref,
            supplier_id=sup_id,
            batch_id=b_id,
            facility_id=f_id,
            inspector_name=insp_name,
            inspection_date=_dt(d_ago, 4),
            result=res,
            findings=findings,
            is_demo=True,
        ))

    # Incidents (10 historical/active incidents, featuring the flagship recurring Nordic Cold Dairy Co. scenario)
    incidents_spec = [
        ("INC-2026-014", "Nordic Cold Dairy Cream Spoilage & Cold-Chain Excursion", "COLD_CHAIN_EXCURSION", "HIGH",
         "Batch BATCH-NCD-401 of Pasteurized Heavy Cream from Nordic Cold Dairy Co. arrived at Central Cold Hub with 8.7°C reading and failed psychrotrophic count.",
         suppliers[0].id, ingredients[0].id, batches[0].id, facilities[2].id, "CLOSED", 41),
        ("INC-2026-015", "Tellicherry Pepper Lot Moisture Deviation", "MOISTURE_DEVIATION", "MEDIUM",
         "Batch BATCH-SHS-208 turmeric/pepper blend showed 11.8% moisture during incoming QA check.",
         suppliers[1].id, ingredients[3].id, batches[5].id, facilities[1].id, "RESOLVED", 18),
        ("INC-2026-016", "Baby Spinach Transit Temperature Spike", "COLD_CHAIN_EXCURSION", "HIGH",
         "Batch BATCH-FLH-501 experienced 7.1°C excursion on ROUTE-BLR-MUM-07 causing premature wilting.",
         suppliers[3].id, ingredients[5].id, batches[7].id, facilities[3].id, "CLOSED", 14),
        ("INC-2026-017", "Vacuum Barrier Pouch Minor Seal Wrinkle", "PACKAGING_DEFECT", "LOW",
         "Isolated seal wrinkle observed on 12 units of BATCH-APX-301; no leak test failures.",
         suppliers[2].id, ingredients[4].id, batches[6].id, facilities[0].id, "CLOSED", 28),
        ("INC-2026-018", "Poultry Cold-Storage Sensor Drift Alert", "SENSOR_CALIBRATION", "LOW",
         "Temporary +0.6°C sensor drift flagged on Vault-03; secondary probe confirmed 1.9°C.",
         suppliers[4].id, ingredients[7].id, batches[9].id, facilities[0].id, "CLOSED", 9),
        ("INC-2026-019", "Nordic Cold Dairy Minor Receiving Delay", "LOGISTICS_DELAY", "MEDIUM",
         "Shipment of BATCH-NCD-405 delayed 3 hours; internal core temp remained 3.6°C.",
         suppliers[0].id, ingredients[0].id, batches[1].id, facilities[2].id, "CLOSED", 24),
        ("INC-2026-020", "Romaine Cut Foreign Material Visual Check", "FOREIGN_MATERIAL", "MEDIUM",
         "Plastic clip fragment found near outer carton of BATCH-FLH-504; inner liner intact.",
         suppliers[3].id, ingredients[6].id, batches[8].id, facilities[1].id, "RESOLVED", 6),
        ("INC-2026-021", "Recurring Nordic Cold Dairy Cream Spoilage at Central Cold Hub", "COLD_CHAIN_EXCURSION", "CRITICAL",
         "Batch BATCH-NCD-409 of Pasteurized Heavy Cream from Nordic Cold Dairy Co. failed receiving inspection INSP-2026-114 with 9.4°C dock reading and sour off-odor.",
         suppliers[0].id, ingredients[0].id, batches[2].id, facilities[2].id, "OPEN", 2),
        ("INC-2026-022", "Cultured Butterfat Base Cross-Batch Hold Evaluation", "SUPPLIER_QUALITY", "MEDIUM",
         "Follow-up quality check on BATCH-NCD-410 from Nordic Cold Dairy Co. due to shared supplier cold-chain route.",
         suppliers[0].id, ingredients[1].id, batches[3].id, facilities[1].id, "OPEN", 1),
        ("INC-2026-023", "Spices Micro-Check Pending Verification", "MICROBIOLOGICAL_CHECK", "LOW",
         "Routine spore count re-test on BATCH-SHS-201 awaiting final lab sign-off.",
         suppliers[1].id, ingredients[2].id, batches[4].id, facilities[0].id, "OPEN", 5),
    ]
    incidents: list[Incident] = []
    for ref, title, itype, sev, desc, sup_id, ing_id, b_id, f_id, status, d_ago in incidents_spec:
        inc = Incident(
            organisation_id=org.id,
            incident_reference=ref,
            title=title,
            incident_type=itype,
            severity=sev,
            description=desc,
            supplier_id=sup_id,
            ingredient_id=ing_id,
            batch_id=b_id,
            facility_id=f_id,
            status=status,
            reported_at=_dt(d_ago, 3),
            reported_by=inv_user.id,
            is_demo=True,
        )
        db.add(inc)
        incidents.append(inc)
    db.flush()

    # Complaints
    db.add(Complaint(
        organisation_id=org.id,
        complaint_reference="CMP-2026-088",
        incident_id=incidents[7].id,
        batch_id=batches[2].id,
        source_channel="INTERNAL_QA_DOCK",
        summary="Receiving QA team rejected pallet #3 of BATCH-NCD-409 due to 9.4°C surface temp and sour odor.",
        received_at=_dt(2, 2),
        is_demo=True,
    ))

    # Historical Investigations, Corrective Actions, Approvals, Executions & Verified Outcomes
    # 1) INC-2026-014 -> INEFFECTIVE corrective action (the flagship learning scenario!)
    inv_014 = Investigation(
        organisation_id=org.id,
        incident_id=incidents[0].id,
        summary="Investigation of BATCH-NCD-401 cold-chain excursion (8.7°C) and psychrotrophic failure at Central Cold Hub.",
        findings={
            "incident_summary": "BATCH-NCD-401 arrived at 8.7°C with elevated psychrotrophic count.",
            "historical_comparison": "First recorded excursion on ROUTE-HYD-NAG-01 for Nordic Cold Dairy Co.",
        },
        root_cause_status="HYPOTHESIS_ONLY",
        investigation_status="COMPLETED",
        execution_state="COMPLETED",
        duration_ms=1420,
        created_by=inv_user.id,
        created_at=_dt(41),
        completed_at=_dt(40),
        is_demo=True,
    )
    db.add(inv_014)
    db.flush()

    act_014 = CorrectiveAction(
        organisation_id=org.id,
        investigation_id=inv_014.id,
        description="Request Nordic Cold Dairy Co. to re-submit updated Certificate of Analysis (COA) and supplier self-attestation before next dispatch.",
        rationale="Initial assumption was incomplete supplier pre-dispatch documentation.",
        supporting_evidence_refs=["INSP-2026-101", "BATCH:BATCH-NCD-401"],
        relevant_historical_cases=[],
        expected_verification_evidence="No repeat cold-chain excursions on subsequent Nordic Cold Dairy Co. deliveries.",
        limitations="Paperwork attestation does not physically verify truck pre-cooling or dock seal integrity.",
        status="INEFFECTIVE",
        proposed_by="CorrectiveActionAgent",
        approved_by=qm_user.id,
        is_demo=True,
    )
    db.add(act_014)
    db.flush()

    db.add(ActionApproval(
        organisation_id=org.id,
        corrective_action_id=act_014.id,
        decision="APPROVED",
        notes="Approved initial COA re-submission requirement.",
        approved_by=qm_user.id,
        approved_at=_dt(40),
    ))
    db.add(ActionExecution(
        organisation_id=org.id,
        corrective_action_id=act_014.id,
        executed_by=inv_user.id,
        execution_notes="Collected signed COA from Nordic Cold Dairy Co. and filed in supplier portal.",
        follow_up_evidence_ref="DOC:NCD-COA-2026-04",
        executed_at=_dt(39),
    ))
    out_014 = ActionOutcome(
        organisation_id=org.id,
        corrective_action_id=act_014.id,
        classification="INEFFECTIVE",
        evidence_reference="INSP-2026-114 / THERM-NAG-DOCK-02",
        verification_notes="INEFFECTIVE: Relying on supplier COA re-submission failed to prevent recurrence. Subsequent lot BATCH-NCD-409 still suffered 9.4°C excursion and spoilage at Central Cold Hub.",
        verified_by=qm_user.id,
        verified_at=_dt(2),
    )
    db.add(out_014)

    # 2) INC-2026-016 -> EFFECTIVE corrective action
    inv_016 = Investigation(
        organisation_id=org.id,
        incident_id=incidents[2].id,
        summary="Investigation of Baby Spinach transit spike (7.1°C) on ROUTE-BLR-MUM-07.",
        findings={"incident_summary": "Pre-cooling bypass at loading bay caused 7.1°C transit spike."},
        root_cause_status="CONFIRMED",
        investigation_status="COMPLETED",
        execution_state="COMPLETED",
        duration_ms=1180,
        created_by=inv_user.id,
        created_at=_dt(14),
        completed_at=_dt(13),
        is_demo=True,
    )
    db.add(inv_016)
    db.flush()

    act_016 = CorrectiveAction(
        organisation_id=org.id,
        investigation_id=inv_016.id,
        description="Mandate pre-dispatch trailer thermal soak verification (<2.5°C) and replace worn rear door gasket on ColdFleet trailer #07.",
        rationale="Physical thermal soak + door seal replacement directly addresses heat ingress during transit.",
        supporting_evidence_refs=["INSP-2026-105", "TEMP:THERM-BLR-TRUCK-07"],
        relevant_historical_cases=["INC-2026-016"],
        expected_verification_evidence="3 consecutive shipments maintaining 0–4°C.",
        limitations="Requires driver compliance sign-off.",
        status="EFFECTIVE",
        proposed_by="CorrectiveActionAgent",
        approved_by=qm_user.id,
        is_demo=True,
    )
    db.add(act_016)
    db.flush()
    db.add(ActionOutcome(
        organisation_id=org.id,
        corrective_action_id=act_016.id,
        classification="EFFECTIVE",
        evidence_reference="ROUTE-BLR-MUM-LOG-09",
        verification_notes="EFFECTIVE: Door gasket replaced and pre-cooling verified; next 4 shipments held 1.8°C–2.9°C.",
        verified_by=qm_user.id,
        verified_at=_dt(7),
    ))

    # 3) INC-2026-015 -> INCONCLUSIVE outcome
    inv_015 = Investigation(
        organisation_id=org.id,
        incident_id=incidents[1].id,
        summary="Investigation of moisture deviation (11.8%) in BATCH-SHS-208.",
        findings={"incident_summary": "Humidity spike during monsoon transit suspected, awaiting warehouse hygrometer calibration."},
        root_cause_status="INCONCLUSIVE",
        investigation_status="COMPLETED",
        execution_state="COMPLETED",
        duration_ms=980,
        created_by=inv_user.id,
        created_at=_dt(18),
        completed_at=_dt(17),
        is_demo=True,
    )
    db.add(inv_015)
    db.flush()
    act_015 = CorrectiveAction(
        organisation_id=org.id,
        investigation_id=inv_015.id,
        description="Add desiccant liners to spice pallets and re-calibrate Bengaluru dry-store hygrometer.",
        rationale="Mitigates ambient moisture absorption during storage.",
        supporting_evidence_refs=["INSP-2026-108"],
        relevant_historical_cases=["INC-2026-015"],
        expected_verification_evidence="Follow-up moisture test <= 10.0%.",
        limitations="Pending 30-day seasonal humidity data.",
        status="INCONCLUSIVE",
        proposed_by="CorrectiveActionAgent",
        approved_by=qm_user.id,
        is_demo=True,
    )
    db.add(act_015)
    db.flush()
    db.add(ActionOutcome(
        organisation_id=org.id,
        corrective_action_id=act_015.id,
        classification="INCONCLUSIVE",
        evidence_reference="LAB-SHS-208-RETEST",
        verification_notes="INCONCLUSIVE: Moisture dropped to 10.2% (borderline); additional seasonal sampling required.",
        verified_by=qm_user.id,
        verified_at=_dt(10),
    ))

    # Local Memory Ledger entries corresponding to the verified outcomes
    db.add(MemoryRecord(
        organisation_id=org.id,
        incident_id=incidents[0].id,
        investigation_id=inv_014.id,
        corrective_action_id=act_014.id,
        hindsight_bank_id="lotline-food-safety-verdant-valley-demo",
        hindsight_document_id=f"outcome-{out_014.id}",
        memory_type="OUTCOME_EXPERIENCE",
        content_summary="[INEFFECTIVE] INC-2026-014 (Nordic Cold Dairy Co.): COA re-submission alone failed to prevent 9.4°C excursion recurrence.",
        verification_status="VERIFIED",
        operation_status="RETAIN_COMPLETED",
        source_reference="INSP-2026-114 / THERM-NAG-DOCK-02",
        retained_at=_dt(2),
        is_demo=True,
    ))
    db.add(MemoryRecord(
        organisation_id=org.id,
        incident_id=incidents[2].id,
        investigation_id=inv_016.id,
        corrective_action_id=act_016.id,
        hindsight_bank_id="lotline-food-safety-verdant-valley-demo",
        hindsight_document_id="outcome-demo-016",
        memory_type="OUTCOME_EXPERIENCE",
        content_summary="[EFFECTIVE] INC-2026-016 (FreshLeaf Hydroponics): Trailer pre-cooling soak + door gasket replacement maintained 1.8–2.9°C.",
        verification_status="VERIFIED",
        operation_status="RETAIN_COMPLETED",
        source_reference="ROUTE-BLR-MUM-LOG-09",
        retained_at=_dt(7),
        is_demo=True,
    ))

    db.add(AuditLog(
        organisation_id=org.id,
        user_id=qm_user.id,
        action="DEMO_DATA_SEEDED",
        entity_type="Organisation",
        entity_id=org.id,
        details={"note": "Synthetic demonstration dataset initialized for Verdant Valley Foods Ltd."},
    ))
    db.commit()
    return {"status": "seeded", "organisation_id": org.id}
