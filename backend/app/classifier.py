"""Document type classifier for DocMilaan Phase 1.

Supported in Phase 1: aadhaar, pan, passport.
Recognized as planned (not supported yet): voter_id, driving_licence.
Everything else is returned as unsupported with a clear message.
"""
from __future__ import annotations

import re

_SUPPORTED_KEYWORDS: dict[str, list[tuple[str, int]]] = {
    "aadhaar": [
        ("unique identification authority", 5),
        ("uidai", 5),
        ("aadhaar", 5),
        ("aadhar", 4),
        ("mera aadhaar", 4),
        ("enrolment", 2),
        ("vid", 1),
    ],
    "pan": [
        ("permanent account number", 5),
        ("income tax department", 5),
        ("incometax", 4),
        ("pan card", 4),
        ("pan", 3),
        ("nsdl", 2),
        ("utiitsl", 2),
        ("father's name", 1),
    ],
    "passport": [
        ("republic of india", 5),
        ("passport no", 5),
        ("passport", 4),
        ("place of birth", 3),
        ("place of issue", 3),
        ("date of expiry", 3),
        ("nationality", 2),
        ("given name", 2),
        ("surname", 2),
    ],
    "driving_licence": [
        ("driving licence", 5),
        ("driving license", 5),
        ("transport department", 4),
        ("motor vehicle", 3),
        ("dl no", 4),
        ("valid till", 3),
        ("validity", 2),
    ],
}

_PLANNED_KEYWORDS: dict[str, list[tuple[str, int]]] = {
    "voter_id": [
        ("election commission of india", 5),
        ("electoral photo identity", 5),
        ("epic", 3),
        ("voter id", 4),
        ("elector's name", 3),
    ],
}

_ID_PATTERNS: dict[str, re.Pattern[str]] = {
    "aadhaar": re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b"),
    "pan": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
    "passport": re.compile(r"\b[A-Z]\d{7}\b"),
    "driving_licence": re.compile(r"\b[A-Z]{2}\s?-?\d{2}\s?-?\d{4}\s?-?\d{7}\b"),
}

_DISPLAY_LABELS = {
    "aadhaar": "Aadhaar",
    "pan": "PAN",
    "passport": "Passport",
    "voter_id": "Voter ID",
    "driving_licence": "Driving Licence",
}


def classify_document_text(raw_text: str) -> dict:
    """Classify OCR text into a Phase 1 document type or not_supported_yet."""
    if not raw_text or not raw_text.strip():
        return {
            "document_type": "unknown",
            "supported": False,
            "confidence": 0.0,
            "label": "Unknown",
            "message": "Document text could not be read. Please try a clearer image or choose the type manually.",
        }

    text_lower = raw_text.lower()
    text_upper = raw_text.upper()

    scores: dict[str, int] = {}
    for doc_type, kws in _SUPPORTED_KEYWORDS.items():
        score = sum(weight for kw, weight in kws if kw in text_lower)
        if _ID_PATTERNS[doc_type].search(text_upper):
            score += 4
        scores[doc_type] = score

    planned_scores: dict[str, int] = {}
    for doc_type, kws in _PLANNED_KEYWORDS.items():
        planned_scores[doc_type] = sum(weight for kw, weight in kws if kw in text_lower)

    best_supported, best_supported_score = max(scores.items(), key=lambda kv: kv[1])
    best_planned, best_planned_score = max(planned_scores.items(), key=lambda kv: kv[1])

    if best_planned_score >= 4 and best_planned_score > best_supported_score:
        label = _DISPLAY_LABELS[best_planned]
        return {
            "document_type": "not_supported_yet",
            "detected_hint": best_planned,
            "supported": False,
            "confidence": round(min(best_planned_score / 12.0, 0.99), 2),
            "label": label,
            "message": f"{label} is not supported yet. Supported: Aadhaar, PAN, Passport, and Driving Licence.",
        }

    if best_supported_score >= 4:
        return {
            "document_type": best_supported,
            "supported": True,
            "confidence": round(min(best_supported_score / 14.0, 0.99), 2),
            "label": _DISPLAY_LABELS[best_supported],
            "message": f"Detected as {_DISPLAY_LABELS[best_supported]}. Please confirm before continuing.",
        }

    return {
        "document_type": "not_supported_yet",
        "supported": False,
        "confidence": 0.0,
        "label": "Unsupported Document",
        "message": "This document type is not supported yet. Supported: Aadhaar, PAN, Passport, and Driving Licence.",
    }
