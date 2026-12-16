from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    organisation_id: str
    organisation_name: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class SupplierCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    contact_reference: str = ""
    country: str = ""
    status: str = "ACTIVE"


class BatchCreate(BaseModel):
    batch_code: str = Field(min_length=2, max_length=100)
    ingredient_id: str
    production_facility_id: str
    production_date: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    status: str = "ACTIVE"
    quantity_kg: float = 0.0


class IncidentCreate(BaseModel):
    incident_reference: Optional[str] = None
    title: str = Field(min_length=3, max_length=255)
    incident_type: str = Field(min_length=2, max_length=100)
    severity: str = "HIGH"
    description: str = Field(min_length=5)
    supplier_id: Optional[str] = None
    ingredient_id: Optional[str] = None
    batch_id: Optional[str] = None
    facility_id: Optional[str] = None


class DocumentApproveRequest(BaseModel):
    corrected_payload: Optional[Dict[str, Any]] = None
    notes: str = ""


class ActionCreate(BaseModel):
    investigation_id: str
    description: str = Field(min_length=5)
    rationale: str = Field(min_length=5)
    supporting_evidence_refs: List[str] = []
    expected_verification_evidence: str = ""
    limitations: str = ""


class ActionApproveRequest(BaseModel):
    decision: str = Field(pattern="^(APPROVED|MODIFIED|REJECTED)$")
    notes: str = ""
    modified_description: Optional[str] = None


class ActionExecuteRequest(BaseModel):
    execution_notes: str = Field(min_length=3)
    follow_up_evidence_ref: str = ""
    document_id: Optional[str] = None


class ActionOutcomeRequest(BaseModel):
    classification: str = Field(pattern="^(EFFECTIVE|INEFFECTIVE|INCONCLUSIVE|PENDING_VERIFICATION)$")
    evidence_reference: str = Field(min_length=2)
    verification_notes: str = ""


class MemoryRetainRequest(BaseModel):
    incident_id: Optional[str] = None
    investigation_id: Optional[str] = None
    corrective_action_id: Optional[str] = None
    content: str = Field(min_length=5)
    context: str = "Manual verified experience retention"
    source_reference: str = "MANUAL_VERIFIED"
    tags: List[str] = []


class MemoryQueryRequest(BaseModel):
    query: str = Field(min_length=2)
    context: Optional[str] = None
    tags: List[str] = []
