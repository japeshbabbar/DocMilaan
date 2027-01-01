"""DocMilaan FastAPI application (Phase 1 security skeleton)."""
from __future__ import annotations

import logging
from typing import Callable

from fastapi import FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.classifier import classify_document_text
from app.config import settings
from app.extractor import extract_document_fields
from app.matcher import compare_against_reference
from app.ocr_engine import extract_text_from_bytes
from app.rules_engine import (
    check_document_validity,
    evaluate_document_rules,
    get_fix_steps_for_comparisons,
    get_public_rules_metadata,
)
from app.schemas import CheckDocumentRequest, CompareRequest
from app.security import InMemoryRateLimiter, mask_id_number, read_and_validate_upload

# PII-free logging: log only event names, status codes, and sizes — never filenames or field values.
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("docmilaan")

app = FastAPI(
    title="DocMilaan API",
    description=(
        "Independent, privacy-first identity document mismatch checker. "
        "DocMilaan is not a government service. All processing happens in memory "
        "with no third-party API calls and no file storage."
    ),
    version=settings.app_version,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)

rate_limiter = InMemoryRateLimiter(
    max_requests=settings.rate_limit_requests,
    window_seconds=settings.rate_limit_window_seconds,
)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next: Callable) -> Response:
    # Apply rate limit to API endpoints (exclude liveness probe)
    if request.url.path.startswith("/api/") and request.url.path != "/api/health":
        client_ip = request.client.host if request.client else "unknown"
        if not rate_limiter.allow(client_ip):
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please wait and try again."},
            )

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data: blob:; "
        "style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'"
    )
    return response


@app.get("/api/health")
def health_check() -> dict:
    """Liveness check exposing no personal or session data."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "independent_service": True,
        "supported_documents": list(settings.supported_document_types),
        "planned_documents": list(settings.planned_document_types),
    }


@app.post("/api/validate-upload")
async def validate_upload_endpoint(file: UploadFile = File(...)) -> dict:
    """Phase 1 endpoint: validates upload strictly in memory and discards bytes immediately."""
    raw, detected_mime, safe_name = await read_and_validate_upload(file)
    size_bytes = len(raw)
    # Explicitly drop reference to uploaded bytes immediately after validation.
    del raw
    logger.info("Validated upload in memory (mime=%s, size_bytes=%d)", detected_mime, size_bytes)
    return {
        "status": "accepted_in_memory",
        "detected_mime": detected_mime,
        "size_bytes": size_bytes,
        "display_name": safe_name,
        "stored": False,
    }


@app.post("/api/extract")
async def extract_document_endpoint(file: UploadFile = File(...)) -> dict:
    """Read file in memory, run local OCR, classify, extract masked fields, discard bytes."""
    raw, detected_mime, safe_name = await read_and_validate_upload(file)
    size_bytes = len(raw)

    ocr_result = extract_text_from_bytes(raw, detected_mime)
    # Immediately drop raw uploaded bytes from memory.
    del raw

    if ocr_result.get("error"):
        logger.warning("OCR error (mime=%s, size_bytes=%d)", detected_mime, size_bytes)
        raise HTTPException(status_code=422, detail=ocr_result["error"])

    classification = classify_document_text(ocr_result["raw_text"])
    fields = (
        extract_document_fields(ocr_result["raw_text"], classification["document_type"])
        if classification["supported"]
        else {
            "document_number": None,
            "name": None,
            "dob": None,
            "gender": None,
            "father_name": None,
            "address": None,
        }
    )

    logger.info(
        "Extracted document in memory (type=%s, supported=%s, engine=%s, size_bytes=%d)",
        classification["document_type"],
        classification["supported"],
        ocr_result["engine"],
        size_bytes,
    )

    return {
        "display_name": safe_name,
        "detected_mime": detected_mime,
        "document_type": classification["document_type"],
        "detected_hint": classification.get("detected_hint"),
        "supported": classification["supported"],
        "label": classification["label"],
        "message": classification["message"],
        "classification_confidence": classification["confidence"],
        "ocr_confidence": ocr_result["confidence"],
        "ocr_engine": ocr_result["engine"],
        "fields": fields,
        "stored": False,
    }


@app.post("/api/compare")
def compare_documents_endpoint(payload: CompareRequest) -> dict:
    """Compare user-confirmed documents against the mandatory Aadhaar reference document."""
    docs = []
    for doc in payload.documents:
        field_dict = doc.fields.model_dump()
        # Defense-in-depth: always mask document numbers in responses.
        if field_dict.get("document_number"):
            field_dict["document_number"] = mask_id_number(doc.document_type, field_dict["document_number"])
        docs.append({"document_type": doc.document_type, "fields": field_dict})

    # Aadhaar is mandatory as the reference document in Compare mode.
    aadhaar_idx = next((i for i, d in enumerate(docs) if d["document_type"] == "aadhaar"), None)
    if aadhaar_idx is None:
        raise HTTPException(
            status_code=400,
            detail="Aadhaar is required as the reference document to compare other documents.",
        )

    reference_doc = docs[aadhaar_idx]
    other_docs = [d for i, d in enumerate(docs) if i != aadhaar_idx]
    comparisons = compare_against_reference(reference_doc, other_docs)
    rule_checks = evaluate_document_rules(docs)
    fix_steps = get_fix_steps_for_comparisons(comparisons)
    checked_dates = sorted({r["last_checked"] for r in rule_checks if r.get("last_checked")})
    checked_note = (
        f"Checked against published guidelines on {checked_dates[-1]}"
        if checked_dates
        else "Checked against published guidelines"
    )
    summary = {
        "match": sum(1 for c in comparisons if c["status"] == "Match"),
        "likely_mismatch": sum(1 for c in comparisons if c["status"] == "Likely mismatch"),
        "check_manually": sum(1 for c in comparisons if c["status"] == "Check manually"),
    }
    return {
        "reference_document_type": "aadhaar",
        "comparisons": comparisons,
        "rule_checks": rule_checks,
        "fix_steps": fix_steps,
        "checked_note": checked_note,
        "summary": summary,
        "documents": docs,
        "independent_service": True,
        "authenticity_note": "DocMilaan checks consistency and published format rules only; it cannot confirm document authenticity.",
        "stored": False,
    }


@app.post("/api/check")
def check_single_document_endpoint(payload: CheckDocumentRequest) -> dict:
    """Check one document against published format rules and printed expiry/validity date."""
    doc = payload.document
    field_dict = doc.fields.model_dump()
    if field_dict.get("document_number"):
        field_dict["document_number"] = mask_id_number(doc.document_type, field_dict["document_number"])
    normalized_doc = {"document_type": doc.document_type, "fields": field_dict}

    validity = check_document_validity(normalized_doc)
    rule_checks = evaluate_document_rules([normalized_doc])
    fix_trigger = []
    if validity["status"] != "Match":
        fix_trigger.append(
            {
                "field": "expiry_date",
                "doc_a": doc.document_type,
                "doc_b": None,
                "status": validity["status"],
                "reason": validity["reason"],
            }
        )
    fix_steps = get_fix_steps_for_comparisons(fix_trigger)
    checked_dates = sorted({r["last_checked"] for r in rule_checks if r.get("last_checked")})
    checked_note = (
        f"Checked against published guidelines on {checked_dates[-1]}"
        if checked_dates
        else "Checked against published guidelines"
    )
    return {
        "document": normalized_doc,
        "validity": validity,
        "rule_checks": rule_checks,
        "fix_steps": fix_steps,
        "checked_note": checked_note,
        "authenticity_note": (
            "DocMilaan checks printed validity dates and published format rules only. "
            "It cannot confirm whether a physical document is authentic."
        ),
        "independent_service": True,
        "stored": False,
    }


@app.get("/api/rules")
def rules_endpoint() -> dict:
    """Return versioned rule metadata with TODO_VERIFY values stripped."""
    return get_public_rules_metadata()


@app.get("/api/sessions")
def sessions_removed() -> None:
    """Public session listing is intentionally disabled for privacy."""
    raise HTTPException(status_code=404, detail="Not found")
