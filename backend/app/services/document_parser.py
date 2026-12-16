import csv
import hashlib
import io
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from docx import Document as DocxDocument
from openpyxl import load_workbook
from pypdf import PdfReader

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".csv", ".xlsx", ".json"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/csv",
    "application/csv",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/json",
    "text/plain",
    "application/octet-stream",
}


def compute_file_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def sanitize_filename(filename: str) -> str:
    base = Path(filename or "upload.bin").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:180] or "upload.bin"


def extract_entities_from_text(text: str, source_label: str) -> Dict[str, Any]:
    """Deterministic pattern extraction with explicit provenance for food-safety records."""
    suppliers = sorted(set(re.findall(r"(?:Supplier|Vendor)\s*[:\-]\s*([A-Za-z0-9 &.,'-]{3,80})", text, re.IGNORECASE)))
    ingredients = sorted(set(re.findall(r"(?:Ingredient|Material)\s*[:\-]\s*([A-Za-z0-9 &.,'-]{3,80})", text, re.IGNORECASE)))
    batches = sorted(set(re.findall(r"\b(?:BATCH[-_]?[A-Z0-9-]{3,20}|LOT[-_]?[A-Z0-9-]{3,20})\b", text, re.IGNORECASE)))
    temps = re.findall(r"(-?\d+(?:\.\d+)?)\s*°?\s*C\b", text)
    dates = sorted(set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", text)))
    facilities = sorted(set(re.findall(r"(?:Facility|Plant|Hub)\s*[:\-]\s*([A-Za-z0-9 &.,'-]{3,80})", text, re.IGNORECASE)))
    actions = re.findall(r"(?:Corrective Action|Action Taken|Recommendation)\s*[:\-]\s*([^\n\r]{5,240})", text, re.IGNORECASE)
    findings = re.findall(r"(?:Finding|Inspection Result|Observation|Incident)\s*[:\-]\s*([^\n\r]{5,300})", text, re.IGNORECASE)

    return {
        "suppliers": [s.strip() for s in suppliers],
        "ingredients": [i.strip() for i in ingredients],
        "batch_codes": [b.upper() for b in batches],
        "temperature_readings_c": [float(t) for t in temps[:20]],
        "dates": dates[:20],
        "facilities": [f.strip() for f in facilities],
        "corrective_actions": [a.strip() for a in actions[:10]],
        "findings": [f.strip() for f in findings[:15]],
        "source_passage_preview": text[:600].strip(),
        "provenance": source_label,
    }


def parse_document_bytes(
    *,
    filename: str,
    content: bytes,
) -> Tuple[str, Dict[str, Any], List[str], Dict[str, Any]]:
    """
    Parse uploaded bytes into (processing_status, extracted_payload, validation_errors, provenance_meta).
    Never raises uncaught parsing errors; reports actionable errors or OCR_REQUIRED.
    """
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return (
            "FAILED",
            {},
            [f"Unsupported file format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}."],
            {"filename": filename},
        )
    if not content or len(content) == 0:
        return ("FAILED", {}, ["Uploaded file is empty (0 bytes)."], {"filename": filename})

    try:
        if ext == ".pdf":
            reader = PdfReader(io.BytesIO(content))
            pages = []
            for idx, page in enumerate(reader.pages, start=1):
                txt = (page.extract_text() or "").strip()
                if txt:
                    pages.append({"page": idx, "text": txt})
            if not pages:
                return (
                    "OCR_REQUIRED",
                    {"page_count": len(reader.pages)},
                    ["PDF contains no extractable text layer; OCR is required for scanned documents."],
                    {"filename": filename, "page_count": len(reader.pages)},
                )
            combined = "\n".join(f"[Page {p['page']}] {p['text']}" for p in pages)
            extracted = extract_entities_from_text(combined, f"{filename} (pages 1-{len(reader.pages)})")
            extracted["pages"] = [{"page": p["page"], "chars": len(p["text"])} for p in pages]
            return (
                "EXTRACTED",
                extracted,
                [],
                {"filename": filename, "page_count": len(reader.pages), "format": "PDF"},
            )

        if ext == ".docx":
            doc = DocxDocument(io.BytesIO(content))
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
            table_rows = []
            for table in doc.tables:
                for row in table.rows:
                    cells = [c.text.strip() for c in row.cells if c.text.strip()]
                    if cells:
                        table_rows.append(" | ".join(cells))
            combined = "\n".join(paragraphs + table_rows)
            if not combined.strip():
                return ("FAILED", {}, ["DOCX document contains no readable text or tables."], {"filename": filename})
            extracted = extract_entities_from_text(combined, f"{filename} (DOCX)")
            return (
                "EXTRACTED",
                extracted,
                [],
                {"filename": filename, "paragraph_count": len(paragraphs), "format": "DOCX"},
            )

        if ext == ".csv":
            decoded = content.decode("utf-8-sig", errors="replace")
            reader = csv.DictReader(io.StringIO(decoded))
            rows = list(reader)
            if not rows:
                return ("FAILED", {}, ["CSV file has headers but no data rows."], {"filename": filename})
            combined = "\n".join(json.dumps(r) for r in rows[:50])
            extracted = extract_entities_from_text(combined, f"{filename} (CSV)")
            extracted["records"] = rows[:100]
            extracted["record_count"] = len(rows)
            return (
                "EXTRACTED",
                extracted,
                [],
                {"filename": filename, "row_count": len(rows), "columns": reader.fieldnames or [], "format": "CSV"},
            )

        if ext == ".xlsx":
            wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
            sheets_data: Dict[str, List[Dict[str, Any]]] = {}
            all_text_parts: List[str] = []
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                rows_iter = ws.iter_rows(values_only=True)
                headers = next(rows_iter, None)
                if not headers:
                    continue
                header_list = [str(h).strip() if h is not None else f"col_{i}" for i, h in enumerate(headers)]
                sheet_rows = []
                for row in rows_iter:
                    if any(cell is not None and str(cell).strip() != "" for cell in row):
                        row_dict = {
                            header_list[i]: (str(row[i]) if i < len(row) and row[i] is not None else "")
                            for i in range(len(header_list))
                        }
                        sheet_rows.append(row_dict)
                        all_text_parts.append(f"[{sheet_name}] " + " ".join(f"{k}: {v}" for k, v in row_dict.items() if v))
                sheets_data[sheet_name] = sheet_rows[:100]
            if not all_text_parts:
                return ("FAILED", {}, ["XLSX workbook contains no non-empty rows."], {"filename": filename})
            extracted = extract_entities_from_text("\n".join(all_text_parts), f"{filename} (XLSX)")
            extracted["sheets"] = sheets_data
            return (
                "EXTRACTED",
                extracted,
                [],
                {"filename": filename, "sheet_names": list(sheets_data.keys()), "format": "XLSX"},
            )

        if ext == ".json":
            parsed = json.loads(content.decode("utf-8"))
            if not parsed:
                return ("FAILED", {}, ["JSON file is empty."], {"filename": filename})
            text_repr = json.dumps(parsed, indent=2)
            extracted = extract_entities_from_text(text_repr, f"{filename} (JSON)")
            extracted["raw_json"] = parsed if isinstance(parsed, dict) else {"items": parsed[:100]}
            return (
                "EXTRACTED",
                extracted,
                [],
                {"filename": filename, "format": "JSON"},
            )

    except Exception as exc:
        return (
            "FAILED",
            {},
            [f"Document parsing failed ({type(exc).__name__}): {str(exc)[:200]}"],
            {"filename": filename},
        )

    return ("FAILED", {}, ["Unhandled document format."], {"filename": filename})
