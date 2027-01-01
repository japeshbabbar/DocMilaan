"""Field extraction for Aadhaar, PAN, and Passport (Phase 1).

Extracts name, dob, gender, father_name, address, and masked document_number
from local OCR text. Never logs extracted personal data.
"""
from __future__ import annotations

import re
from typing import Any

from app.security import mask_id_number

_DATE_PATTERN = re.compile(r"\b(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}[/-]\d{2}[/-]\d{2})\b")
_YEAR_ONLY_PATTERN = re.compile(r"(?:year of birth|yob)\s*[:\-]?\s*(\d{4})", re.IGNORECASE)
_AADHAAR_PATTERN = re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b")
_PAN_PATTERN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_PASSPORT_PATTERN = re.compile(r"\b[A-Z]\d{7}\b")
_DL_PATTERN = re.compile(r"\b[A-Z]{2}\s?-?\d{2}\s?-?\d{4}\s?-?\d{7}\b")
_GENDER_PATTERN = re.compile(r"\b(male|female|transgender)\b", re.IGNORECASE)


def _clean_value(value: str | None) -> str | None:
    if not value:
        return None
    cleaned = re.sub(r"\s+", " ", value).strip(" :;,-_|")
    return cleaned or None


def _normalize_date(raw_date: str | None) -> str | None:
    if not raw_date:
        return None
    s = raw_date.strip().replace("-", "/")
    # Convert YYYY/MM/DD to DD/MM/YYYY for consistent display
    if re.match(r"^\d{4}/\d{2}/\d{2}$", s):
        y, m, d = s.split("/")
        return f"{d}/{m}/{y}"
    return s


def _extract_after_labels(lines: list[str], labels: tuple[str, ...]) -> str | None:
    for idx, line in enumerate(lines):
        low = line.lower().strip()
        for label in labels:
            pattern = rf"(?:^|\s){re.escape(label)}\s*[:\-]?\s*(.*)$"
            match = re.search(pattern, low)
            if match:
                start = match.start(1)
                remainder = _clean_value(line[start:])
                if remainder and remainder.lower() not in {"date of birth", "dob", "name", "gender"}:
                    return remainder
                if idx + 1 < len(lines):
                    nxt = _clean_value(lines[idx + 1])
                    if nxt:
                        return nxt
    return None


def _extract_address_block(lines: list[str]) -> str | None:
    stop_markers = (
        "specimen",
        "uidai",
        "aadhaar",
        "passport",
        "date of issue",
        "date of expiry",
        "place of issue",
        "income tax",
        "signature",
        "note:",
        "not a real",
    )
    capturing = False
    collected: list[str] = []
    for line in lines:
        low = line.lower()
        if not capturing:
            match = re.search(r"\baddress\s*[:\-]?\s*(.*)$", low)
            if match:
                capturing = True
                rem = _clean_value(line[match.start(1) :])
                if rem:
                    collected.append(rem)
            continue

        stripped = line.strip()
        if not stripped:
            if collected:
                break
            continue
        if any(marker in low for marker in stop_markers):
            break
        if _AADHAAR_PATTERN.search(stripped):
            break
        collected.append(_clean_value(stripped) or "")
        # Stop after a 6-digit PIN code line
        if re.search(r"\b\d{6}\b", stripped):
            break
        if len(collected) >= 4:
            break

    joined = ", ".join(part for part in collected if part)
    return _clean_value(joined)


def _extract_dob(raw_text: str, lines: list[str]) -> str | None:
    after = _extract_after_labels(lines, ("date of birth", "dob"))
    if after:
        m = _DATE_PATTERN.search(after)
        if m:
            return _normalize_date(m.group(1))
    m_any = _DATE_PATTERN.search(raw_text)
    if m_any:
        return _normalize_date(m_any.group(1))
    m_yob = _YEAR_ONLY_PATTERN.search(raw_text)
    if m_yob:
        return m_yob.group(1)
    return None


def _extract_gender(raw_text: str, lines: list[str]) -> str | None:
    after = _extract_after_labels(lines, ("gender", "sex"))
    if after:
        low = after.lower()
        if low.startswith("f"):
            return "Female"
        if low.startswith("m"):
            return "Male"
        if low.startswith("t"):
            return "Transgender"
    m = _GENDER_PATTERN.search(raw_text)
    if m:
        return m.group(1).capitalize()
    return None


def _extract_aadhaar(raw_text: str, lines: list[str]) -> dict[str, Any]:
    num_match = _AADHAAR_PATTERN.search(raw_text)
    raw_num = num_match.group(0) if num_match else None
    return {
        "document_number": mask_id_number("aadhaar", raw_num),
        "name": _extract_after_labels(lines, ("name",)),
        "dob": _extract_dob(raw_text, lines),
        "gender": _extract_gender(raw_text, lines),
        "father_name": _extract_after_labels(lines, ("father's name", "father name", "s/o", "d/o", "c/o")),
        "address": _extract_address_block(lines),
    }


def _extract_pan(raw_text: str, lines: list[str]) -> dict[str, Any]:
    num_match = _PAN_PATTERN.search(raw_text.upper())
    raw_num = num_match.group(0) if num_match else None
    # Check father's name first so "Father's Name" does not interfere with "Name".
    father_name = _extract_after_labels(lines, ("father's name", "fathers name", "father name"))
    name: str | None = None
    for idx, line in enumerate(lines):
        low = line.lower().strip()
        if "father" in low:
            continue
        match = re.search(r"(?:^|\s)name\s*[:\-]?\s*(.*)$", low)
        if match:
            rem = _clean_value(line[match.start(1) :])
            if rem:
                name = rem
                break
            if idx + 1 < len(lines):
                name = _clean_value(lines[idx + 1])
                break

    return {
        "document_number": mask_id_number("pan", raw_num),
        "name": name,
        "dob": _extract_dob(raw_text, lines),
        "gender": None,
        "father_name": father_name,
        "address": None,
    }


def _extract_expiry_date(lines: list[str]) -> str | None:
    after = _extract_after_labels(
        lines,
        ("date of expiry", "valid till", "valid upto", "valid up to", "expiry date", "expires"),
    )
    if after:
        m = _DATE_PATTERN.search(after)
        if m:
            return _normalize_date(m.group(1))
    return None


def _extract_passport(raw_text: str, lines: list[str]) -> dict[str, Any]:
    num_match = _PASSPORT_PATTERN.search(raw_text.upper())
    raw_num = num_match.group(0) if num_match else None

    surname = _extract_after_labels(lines, ("surname",))
    given_name = _extract_after_labels(lines, ("given name(s)", "given names", "given name"))
    if given_name and surname:
        full_name = f"{given_name} {surname}"
    else:
        full_name = _extract_after_labels(lines, ("name",)) or given_name or surname

    return {
        "document_number": mask_id_number("passport", raw_num),
        "name": _clean_value(full_name),
        "dob": _extract_dob(raw_text, lines),
        "gender": _extract_gender(raw_text, lines),
        "father_name": _extract_after_labels(lines, ("name of father", "father's name", "father name")),
        "address": _extract_address_block(lines),
        "expiry_date": _extract_expiry_date(lines),
    }


def _extract_driving_licence(raw_text: str, lines: list[str]) -> dict[str, Any]:
    num_match = _DL_PATTERN.search(raw_text.upper())
    raw_num = num_match.group(0) if num_match else None
    return {
        "document_number": mask_id_number("driving_licence", raw_num),
        "name": _extract_after_labels(lines, ("name", "holder name")),
        "dob": _extract_dob(raw_text, lines),
        "gender": _extract_gender(raw_text, lines),
        "father_name": _extract_after_labels(lines, ("father's name", "father name", "s/d/w of", "son/daughter/wife of")),
        "address": _extract_address_block(lines),
        "expiry_date": _extract_expiry_date(lines),
    }


def extract_document_fields(raw_text: str, document_type: str) -> dict[str, Any]:
    """Extract normalized fields with masked ID numbers for a supported document type."""
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    if document_type == "aadhaar":
        fields = _extract_aadhaar(raw_text, lines)
        fields.setdefault("expiry_date", None)
    elif document_type == "pan":
        fields = _extract_pan(raw_text, lines)
        fields.setdefault("expiry_date", None)
    elif document_type == "passport":
        fields = _extract_passport(raw_text, lines)
    elif document_type == "driving_licence":
        fields = _extract_driving_licence(raw_text, lines)
    else:
        fields = {
            "document_number": None,
            "name": None,
            "dob": None,
            "gender": None,
            "father_name": None,
            "address": None,
            "expiry_date": None,
        }

    # Drop empty strings consistently to None
    return {k: (v if v else None) for k, v in fields.items()}
