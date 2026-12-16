import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    event,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Organisation(Base):
    __tablename__ = "organisations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    industry: Mapped[str] = mapped_column(String(100), default="Food Manufacturing & Distribution")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(255), default="")


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    role_id: Mapped[str] = mapped_column(ForeignKey("roles.id"), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    organisation: Mapped["Organisation"] = relationship()
    role: Mapped["Role"] = relationship()


class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = (
        UniqueConstraint("organisation_id", "name", name="uq_supplier_org_name"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    contact_reference: Mapped[str] = mapped_column(String(255), default="")
    country: Mapped[str] = mapped_column(String(100), default="")
    status: Mapped[str] = mapped_column(String(50), default="ACTIVE", index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Ingredient(Base):
    __tablename__ = "ingredients"
    __table_args__ = (
        UniqueConstraint("organisation_id", "material_code", name="uq_ingredient_org_code"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"), nullable=False, index=True)
    material_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    allergen_info: Mapped[str] = mapped_column(String(255), default="None declared")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    supplier: Mapped["Supplier"] = relationship()


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    __table_args__ = (
        UniqueConstraint("organisation_id", "po_number", name="uq_po_org_number"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    po_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"), nullable=False, index=True)
    ingredient_id: Mapped[str] = mapped_column(ForeignKey("ingredients.id"), nullable=False, index=True)
    quantity_kg: Mapped[float] = mapped_column(Float, default=0.0)
    order_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    status: Mapped[str] = mapped_column(String(50), default="RECEIVED")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Facility(Base):
    __tablename__ = "facilities"
    __table_args__ = (
        UniqueConstraint("organisation_id", "name", name="uq_facility_org_name"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    facility_type: Mapped[str] = mapped_column(String(100), nullable=False)  # PRODUCTION / DISTRIBUTION / COLD_STORAGE
    location: Mapped[str] = mapped_column(String(200), default="")
    certification_status: Mapped[str] = mapped_column(String(100), default="FSSC 22000 Certified")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Batch(Base):
    __tablename__ = "batches"
    __table_args__ = (
        UniqueConstraint("organisation_id", "batch_code", name="uq_batch_org_code"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    batch_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    ingredient_id: Mapped[str] = mapped_column(ForeignKey("ingredients.id"), nullable=False, index=True)
    production_facility_id: Mapped[str] = mapped_column(ForeignKey("facilities.id"), nullable=False, index=True)
    production_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expiry_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="ACTIVE", index=True)  # ACTIVE, ON_HOLD, QUARANTINED, RELEASED
    quantity_kg: Mapped[float] = mapped_column(Float, default=0.0)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    ingredient: Mapped["Ingredient"] = relationship()
    production_facility: Mapped["Facility"] = relationship()


class Shipment(Base):
    __tablename__ = "shipments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("batches.id"), nullable=False, index=True)
    source_facility_id: Mapped[str] = mapped_column(ForeignKey("facilities.id"), nullable=False, index=True)
    destination_facility_id: Mapped[str] = mapped_column(ForeignKey("facilities.id"), nullable=False, index=True)
    route_reference: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    carrier_name: Mapped[str] = mapped_column(String(150), default="")
    dispatch_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    delivery_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="DELIVERED")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    batch: Mapped["Batch"] = relationship()
    source_facility: Mapped["Facility"] = relationship(foreign_keys=[source_facility_id])
    destination_facility: Mapped["Facility"] = relationship(foreign_keys=[destination_facility_id])


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    file_hash: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    doc_category: Mapped[str] = mapped_column(String(80), default="GENERAL")  # INSPECTION, BATCH_RECORD, COMPLAINT, EVIDENCE
    processing_status: Mapped[str] = mapped_column(String(50), default="PENDING", index=True)  # PENDING, EXTRACTED, OCR_REQUIRED, FAILED, APPROVED
    review_status: Mapped[str] = mapped_column(String(50), default="PENDING_REVIEW")  # PENDING_REVIEW, APPROVED, REJECTED
    extracted_payload: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    validation_errors: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    provenance_meta: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    uploaded_by: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_by: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id"), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Inspection(Base):
    __tablename__ = "inspections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    inspection_reference: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    supplier_id: Mapped[Optional[str]] = mapped_column(ForeignKey("suppliers.id"), nullable=True, index=True)
    batch_id: Mapped[Optional[str]] = mapped_column(ForeignKey("batches.id"), nullable=True, index=True)
    facility_id: Mapped[Optional[str]] = mapped_column(ForeignKey("facilities.id"), nullable=True, index=True)
    inspector_name: Mapped[str] = mapped_column(String(150), default="QA Inspector")
    inspection_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    result: Mapped[str] = mapped_column(String(50), default="PASS")  # PASS, CONDITIONAL, FAIL
    findings: Mapped[str] = mapped_column(Text, default="")
    document_id: Mapped[Optional[str]] = mapped_column(ForeignKey("documents.id"), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TemperatureEvent(Base):
    __tablename__ = "temperature_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    batch_id: Mapped[str] = mapped_column(ForeignKey("batches.id"), nullable=False, index=True)
    facility_id: Mapped[Optional[str]] = mapped_column(ForeignKey("facilities.id"), nullable=True, index=True)
    shipment_id: Mapped[Optional[str]] = mapped_column(ForeignKey("shipments.id"), nullable=True, index=True)
    recorded_c: Mapped[float] = mapped_column(Float, nullable=False)
    threshold_min_c: Mapped[float] = mapped_column(Float, default=0.0)
    threshold_max_c: Mapped[float] = mapped_column(Float, default=4.0)
    excursion_detected: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    sensor_reference: Mapped[str] = mapped_column(String(100), default="COLD-SENSOR-01")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Incident(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        UniqueConstraint("organisation_id", "incident_reference", name="uq_incident_org_ref"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    incident_reference: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    incident_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(50), default="HIGH", index=True)  # LOW, MEDIUM, HIGH, CRITICAL
    description: Mapped[str] = mapped_column(Text, nullable=False)
    supplier_id: Mapped[Optional[str]] = mapped_column(ForeignKey("suppliers.id"), nullable=True, index=True)
    ingredient_id: Mapped[Optional[str]] = mapped_column(ForeignKey("ingredients.id"), nullable=True, index=True)
    batch_id: Mapped[Optional[str]] = mapped_column(ForeignKey("batches.id"), nullable=True, index=True)
    facility_id: Mapped[Optional[str]] = mapped_column(ForeignKey("facilities.id"), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(50), default="OPEN", index=True)  # OPEN, INVESTIGATING, ACTION_PENDING, RESOLVED, CLOSED
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    reported_by: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id"), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    supplier: Mapped[Optional["Supplier"]] = relationship()
    ingredient: Mapped[Optional["Ingredient"]] = relationship()
    batch: Mapped[Optional["Batch"]] = relationship()
    facility: Mapped[Optional["Facility"]] = relationship()


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    complaint_reference: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    incident_id: Mapped[Optional[str]] = mapped_column(ForeignKey("incidents.id"), nullable=True, index=True)
    batch_id: Mapped[Optional[str]] = mapped_column(ForeignKey("batches.id"), nullable=True, index=True)
    source_channel: Mapped[str] = mapped_column(String(100), default="CUSTOMER_QA")
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    document_id: Mapped[Optional[str]] = mapped_column(ForeignKey("documents.id"), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    incident_id: Mapped[str] = mapped_column(ForeignKey("incidents.id"), nullable=False, index=True)
    findings: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    root_cause_status: Mapped[str] = mapped_column(String(50), default="HYPOTHESIS_ONLY")  # HYPOTHESIS_ONLY, CONFIRMED, INCONCLUSIVE
    investigation_status: Mapped[str] = mapped_column(String(50), default="IN_PROGRESS", index=True)
    execution_state: Mapped[str] = mapped_column(String(50), default="INITIALIZED")
    agent_timeline: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    missing_evidence: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    hindsight_status: Mapped[str] = mapped_column(String(50), default="PENDING")
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_by: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id"), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    incident: Mapped["Incident"] = relationship()


class InvestigationEvidence(Base):
    __tablename__ = "investigation_evidence"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    investigation_id: Mapped[str] = mapped_column(ForeignKey("investigations.id"), nullable=False, index=True)
    evidence_type: Mapped[str] = mapped_column(String(80), nullable=False)  # STRUCTURED_RECORD, DOCUMENT, HINDSIGHT_MEMORY, RELATIONSHIP
    source_table: Mapped[str] = mapped_column(String(80), default="")
    source_id: Mapped[str] = mapped_column(String(100), default="")
    source_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    provenance: Mapped[str] = mapped_column(String(255), default="")
    confidence_classification: Mapped[str] = mapped_column(String(40), default="CONFIRMED")  # CONFIRMED, INFERRED, UNVERIFIED
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RootCauseHypothesis(Base):
    __tablename__ = "root_cause_hypotheses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    investigation_id: Mapped[str] = mapped_column(ForeignKey("investigations.id"), nullable=False, index=True)
    hypothesis_text: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_evidence_refs: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="UNVERIFIED")  # UNVERIFIED, CONFIRMED, REFUTED
    confidence_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CorrectiveAction(Base):
    __tablename__ = "corrective_actions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    investigation_id: Mapped[str] = mapped_column(ForeignKey("investigations.id"), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_evidence_refs: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    relevant_historical_cases: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    expected_verification_evidence: Mapped[str] = mapped_column(Text, default="")
    limitations: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(50), default="PROPOSED", index=True)
    proposed_by: Mapped[str] = mapped_column(String(120), default="CorrectiveActionAgent")
    approved_by: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id"), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    investigation: Mapped["Investigation"] = relationship()


class ActionApproval(Base):
    __tablename__ = "action_approvals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    corrective_action_id: Mapped[str] = mapped_column(ForeignKey("corrective_actions.id"), nullable=False, index=True)
    decision: Mapped[str] = mapped_column(String(50), nullable=False)  # APPROVED, MODIFIED, REJECTED
    notes: Mapped[str] = mapped_column(Text, default="")
    modified_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approved_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    approved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ActionExecution(Base):
    __tablename__ = "action_executions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    corrective_action_id: Mapped[str] = mapped_column(ForeignKey("corrective_actions.id"), nullable=False, index=True)
    executed_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    execution_notes: Mapped[str] = mapped_column(Text, nullable=False)
    follow_up_evidence_ref: Mapped[str] = mapped_column(String(255), default="")
    document_id: Mapped[Optional[str]] = mapped_column(ForeignKey("documents.id"), nullable=True)
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ActionOutcome(Base):
    __tablename__ = "action_outcomes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    corrective_action_id: Mapped[str] = mapped_column(ForeignKey("corrective_actions.id"), nullable=False, index=True)
    classification: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # EFFECTIVE, INEFFECTIVE, INCONCLUSIVE, PENDING_VERIFICATION
    evidence_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    verification_notes: Mapped[str] = mapped_column(Text, default="")
    verified_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MemoryRecord(Base):
    __tablename__ = "memory_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    incident_id: Mapped[Optional[str]] = mapped_column(ForeignKey("incidents.id"), nullable=True, index=True)
    investigation_id: Mapped[Optional[str]] = mapped_column(ForeignKey("investigations.id"), nullable=True, index=True)
    corrective_action_id: Mapped[Optional[str]] = mapped_column(ForeignKey("corrective_actions.id"), nullable=True, index=True)
    hindsight_bank_id: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    hindsight_document_id: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    memory_type: Mapped[str] = mapped_column(String(50), default="OUTCOME_EXPERIENCE")  # OUTCOME_EXPERIENCE, RECALL_QUERY, REFLECTION
    content_summary: Mapped[str] = mapped_column(Text, default="")
    verification_status: Mapped[str] = mapped_column(String(50), default="VERIFIED")
    operation_status: Mapped[str] = mapped_column(String(50), default="RETAIN_COMPLETED")  # RETAIN_COMPLETED, RECALL_COMPLETED, REFLECT_COMPLETED, PENDING, FAILED
    source_reference: Mapped[str] = mapped_column(String(255), default="")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    retained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_org_created", "organisation_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    organisation_id: Mapped[str] = mapped_column(ForeignKey("organisations.id"), nullable=False, index=True)
    user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    details: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


@event.listens_for(AuditLog, "before_update")
@event.listens_for(AuditLog, "before_delete")
def _prevent_audit_mutation(_mapper, _connection, _target):
    raise ValueError("AuditLog entries are immutable and cannot be modified or deleted.")
