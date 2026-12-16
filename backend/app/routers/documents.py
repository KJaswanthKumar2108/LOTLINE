from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.entities import Document, User
from app.schemas import DocumentApproveRequest
from app.services.audit import log_audit
from app.services.auth import APPROVAL_ROLES, INVESTIGATION_ROLES, get_current_user, require_roles
from app.services.document_parser import (
    ALLOWED_EXTENSIONS,
    compute_file_hash,
    parse_document_bytes,
    sanitize_filename,
)

router = APIRouter(prefix="/api/documents", tags=["Documents"])


def _doc_out(d: Document) -> dict:
    return {
        "id": d.id,
        "filename": d.filename,
        "content_type": d.content_type,
        "file_size_bytes": d.file_size_bytes,
        "file_hash": d.file_hash,
        "doc_category": d.doc_category,
        "processing_status": d.processing_status,
        "review_status": d.review_status,
        "extracted_payload": d.extracted_payload,
        "validation_errors": d.validation_errors or [],
        "provenance_meta": d.provenance_meta,
        "created_at": d.created_at.isoformat(),
    }


@router.post("/upload")
async def upload_documents(
    files: List[UploadFile] = File(...),
    doc_category: str = Form(default="GENERAL"),
    current_user: User = Depends(require_roles(INVESTIGATION_ROLES)),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    results = []
    for upload in files:
        safe_name = sanitize_filename(upload.filename or "document.bin")
        ext = Path(safe_name).suffix.lower()
        content = await upload.read()

        if len(content) > settings.max_upload_bytes:
            results.append({
                "filename": safe_name,
                "processing_status": "FAILED",
                "validation_errors": [f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB."],
            })
            continue

        file_hash = compute_file_hash(content) if content else "EMPTY"
        duplicate = (
            db.query(Document)
            .filter(Document.organisation_id == current_user.organisation_id, Document.file_hash == file_hash)
            .first()
        )
        if duplicate and content:
            results.append({
                **_doc_out(duplicate),
                "duplicate_detected": True,
                "validation_errors": [f"Duplicate upload detected; matches existing document '{duplicate.filename}' (id: {duplicate.id})."],
            })
            continue

        storage_file = settings.upload_path / f"{file_hash[:12]}_{safe_name}"
        if ext in ALLOWED_EXTENSIONS and content:
            storage_file.write_bytes(content)

        status_str, payload, errors, provenance = parse_document_bytes(filename=safe_name, content=content)
        doc = Document(
            organisation_id=current_user.organisation_id,
            filename=safe_name,
            content_type=upload.content_type or "application/octet-stream",
            file_size_bytes=len(content),
            file_hash=file_hash,
            storage_path=str(storage_file),
            doc_category=doc_category,
            processing_status=status_str,
            review_status="PENDING_REVIEW" if status_str == "EXTRACTED" else "ACTION_REQUIRED",
            extracted_payload=payload,
            validation_errors=errors,
            provenance_meta=provenance,
            uploaded_by=current_user.id,
        )
        db.add(doc)
        db.flush()
        log_audit(
            db,
            organisation_id=current_user.organisation_id,
            user_id=current_user.id,
            action="DOCUMENT_UPLOADED",
            entity_type="Document",
            entity_id=doc.id,
            details={"filename": safe_name, "processing_status": status_str},
        )
        results.append(_doc_out(doc))

    db.commit()
    return {"uploaded": results}


@router.get("")
def list_documents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = (
        db.query(Document)
        .filter(Document.organisation_id == current_user.organisation_id)
        .order_by(Document.created_at.desc())
        .all()
    )
    return {"items": [_doc_out(d) for d in docs]}


@router.get("/{doc_id}")
def get_document(doc_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.organisation_id == current_user.organisation_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return _doc_out(doc)


@router.post("/{doc_id}/approve")
def approve_document(
    doc_id: str,
    payload: DocumentApproveRequest,
    current_user: User = Depends(require_roles(APPROVAL_ROLES)),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.organisation_id == current_user.organisation_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    if payload.corrected_payload is not None:
        doc.extracted_payload = payload.corrected_payload
    doc.review_status = "APPROVED"
    doc.processing_status = "APPROVED"
    doc.approved_by = current_user.id
    log_audit(
        db,
        organisation_id=current_user.organisation_id,
        user_id=current_user.id,
        action="DOCUMENT_APPROVED",
        entity_type="Document",
        entity_id=doc.id,
        details={"notes": payload.notes},
    )
    db.commit()
    return _doc_out(doc)


@router.post("/{doc_id}/reprocess")
def reprocess_document(
    doc_id: str,
    current_user: User = Depends(require_roles(INVESTIGATION_ROLES)),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.organisation_id == current_user.organisation_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    path = Path(doc.storage_path)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored document file no longer exists on disk.")
    content = path.read_bytes()
    status_str, payload, errors, provenance = parse_document_bytes(filename=doc.filename, content=content)
    doc.processing_status = status_str
    doc.extracted_payload = payload
    doc.validation_errors = errors
    doc.provenance_meta = provenance
    db.commit()
    return _doc_out(doc)
