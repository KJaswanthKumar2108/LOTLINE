from typing import Optional
from sqlalchemy.orm import Session
from app.models.entities import AuditLog


def log_audit(
    db: Session,
    *,
    organisation_id: str,
    action: str,
    entity_type: str,
    entity_id: str,
    user_id: Optional[str] = None,
    details: Optional[dict] = None,
    ip_address: str = "",
) -> AuditLog:
    """Persist an immutable audit log entry in the current transaction."""
    entry = AuditLog(
        organisation_id=organisation_id,
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {},
        ip_address=ip_address,
    )
    db.add(entry)
    return entry
