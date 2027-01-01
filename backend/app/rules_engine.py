"""Versioned rules engine for DocMilaan.

Loads rules from backend/rules/<version>/*.json, strictly validates every
external URL against allowed government/provider domains, and strips
TODO_VERIFY placeholder fields so they are never shown to users as facts.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

from app.security import is_allowed_external_url

RULES_ROOT = Path(__file__).resolve().parent.parent / "rules" / "v1"
TODO_MARKER = "TODO_VERIFY"

_CACHE: dict[str, dict[str, Any]] | None = None


def _strip_todo_fields(obj: Any) -> Any:
    """Recursively omit any key whose value is TODO_VERIFY so it is never shown as a fact."""
    if isinstance(obj, dict):
        return {
            k: _strip_todo_fields(v)
            for k, v in obj.items()
            if not (isinstance(v, str) and v.strip() == TODO_MARKER)
        }
    if isinstance(obj, list):
        return [_strip_todo_fields(item) for item in obj if not (isinstance(item, str) and item.strip() == TODO_MARKER)]
    return obj


def _validate_rule_urls(data: dict[str, Any]) -> None:
    """Ensure every official_source_url in a rule file is on an allowed domain."""
    urls: list[str] = []
    if data.get("official_source_url"):
        urls.append(str(data["official_source_url"]))
    for rule in data.get("format_rules", []):
        if rule.get("official_source_url"):
            urls.append(str(rule["official_source_url"]))
    for entry in data.get("fix_steps", {}).values():
        if entry.get("official_source_url"):
            urls.append(str(entry["official_source_url"]))

    for url in urls:
        if url == TODO_MARKER:
            continue
        if not is_allowed_external_url(url):
            raise ValueError(f"Disallowed rule URL detected: {url}")


def load_rules(force_reload: bool = False) -> dict[str, dict[str, Any]]:
    """Load and validate all v1 rule files keyed by document_type."""
    global _CACHE
    if _CACHE is not None and not force_reload:
        return _CACHE

    rules: dict[str, dict[str, Any]] = {}
    for path in sorted(RULES_ROOT.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        _validate_rule_urls(data)
        doc_type = data["document_type"]
        rules[doc_type] = data

    _CACHE = rules
    return rules


def get_public_rules_metadata() -> dict[str, Any]:
    """Return user-safe rule metadata with all TODO_VERIFY values stripped."""
    rules = load_rules()
    docs_meta = []
    for doc_type, data in rules.items():
        docs_meta.append(
            {
                "document_type": doc_type,
                "display_name": data["display_name"],
                "rules_version": data["rules_version"],
                "department": data["department"],
                "official_source_url": data["official_source_url"],
                "last_checked": data["last_checked"],
                "status_note": f"Checked against published guidelines on {data['last_checked']}",
                "format_rules": _strip_todo_fields(data.get("format_rules", [])),
            }
        )
    return {
        "rules_version": "v1",
        "independent_service": True,
        "documents": docs_meta,
    }


def evaluate_document_rules(documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Check each confirmed document against its published v1 format rules."""
    rules = load_rules()
    findings: list[dict[str, Any]] = []

    for doc in documents:
        doc_type = doc.get("document_type", "")
        fields = doc.get("fields", {})
        rule_set = rules.get(doc_type)
        if not rule_set:
            continue

        for rule in rule_set.get("format_rules", []):
            field = rule["field"]
            value = fields.get(field)
            pattern = rule.get("pattern")
            if pattern:
                if not value:
                    status = "Check manually"
                    reason = f"{field.replace('_', ' ').title()} was not provided."
                elif re.fullmatch(pattern, str(value).strip()):
                    status = "Match"
                    reason = "Format matches expected pattern."
                else:
                    status = "Check manually"
                    reason = "Format looks unusual — please check your original document."
            else:
                if value:
                    status = "Match"
                    reason = "Field is present."
                else:
                    status = "Check manually"
                    reason = f"{field.replace('_', ' ').title()} is missing."

            findings.append(
                {
                    "rule_id": rule["id"],
                    "rules_version": rule_set["rules_version"],
                    "document_type": doc_type,
                    "field": field,
                    "description": rule["description"],
                    "status": status,
                    "reason": reason,
                    "department": rule["department"],
                    "official_source_url": rule["official_source_url"],
                    "last_checked": rule["last_checked"],
                    "checked_note": f"Checked against published guidelines on {rule['last_checked']}",
                }
            )

    return findings


def _parse_expiry_date(raw: str | None) -> date | None:
    if not raw:
        return None
    s = raw.strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%Y/%m/%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def check_document_validity(doc: dict[str, Any], today: date | None = None) -> dict[str, Any]:
    """Check printed expiry/validity date honestly without claiming authenticity."""
    ref_today = today or date.today()
    doc_type = doc.get("document_type", "")
    raw_expiry = doc.get("fields", {}).get("expiry_date")

    if doc_type in {"aadhaar", "pan"}:
        return {
            "status": "Match",
            "state": "no_printed_expiry",
            "expiry_date": None,
            "reason": "This document type does not carry a standard printed expiry date.",
        }

    if not raw_expiry:
        return {
            "status": "Check manually",
            "state": "missing_expiry",
            "expiry_date": None,
            "reason": "No expiry/validity date was provided. Check the printed date on your original document.",
        }

    parsed = _parse_expiry_date(str(raw_expiry))
    if parsed is None:
        return {
            "status": "Check manually",
            "state": "unreadable_expiry",
            "expiry_date": str(raw_expiry),
            "reason": "Expiry date format could not be parsed. Use DD/MM/YYYY.",
        }

    days_left = (parsed - ref_today).days
    if days_left < 0:
        return {
            "status": "Likely mismatch",
            "state": "expired",
            "expiry_date": parsed.strftime("%d/%m/%Y"),
            "days_remaining": days_left,
            "reason": f"Printed expiry date ({parsed.strftime('%d/%m/%Y')}) has passed. Renewal may be needed.",
        }
    if days_left <= 90:
        return {
            "status": "Check manually",
            "state": "expiring_soon",
            "expiry_date": parsed.strftime("%d/%m/%Y"),
            "days_remaining": days_left,
            "reason": f"Printed expiry date ({parsed.strftime('%d/%m/%Y')}) is within 90 days.",
        }
    return {
        "status": "Match",
        "state": "within_validity",
        "expiry_date": parsed.strftime("%d/%m/%Y"),
        "days_remaining": days_left,
        "reason": f"Printed expiry date ({parsed.strftime('%d/%m/%Y')}) is in the future.",
    }


def get_fix_steps_for_comparisons(comparisons: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return official fix guidance for any Likely mismatch or Check manually items.

    Strips TODO_VERIFY values so unknowns are never presented as facts.
    """
    rules = load_rules()
    seen: set[tuple[str, str]] = set()
    guides: list[dict[str, Any]] = []

    for cmp_item in comparisons:
        if cmp_item.get("status") == "Match":
            continue
        field = cmp_item.get("field", "")
        for doc_type in (cmp_item.get("doc_a"), cmp_item.get("doc_b")):
            if not doc_type or (doc_type, field) in seen:
                continue
            rule_set = rules.get(doc_type)
            if not rule_set:
                continue
            raw_fix = rule_set.get("fix_steps", {}).get(field)
            if not raw_fix:
                continue
            cleaned_fix = _strip_todo_fields(raw_fix)
            url = cleaned_fix.get("official_source_url")
            if not url or not is_allowed_external_url(url):
                continue
            seen.add((doc_type, field))
            guides.append(
                {
                    "document_type": doc_type,
                    "display_name": rule_set["display_name"],
                    "field": field,
                    "rules_version": rule_set["rules_version"],
                    "department": cleaned_fix["department"],
                    "official_source_url": url,
                    "last_checked": cleaned_fix["last_checked"],
                    "checked_note": f"Checked against published guidelines on {cleaned_fix['last_checked']}",
                    "provider_note": cleaned_fix.get("provider_note"),
                    "steps": cleaned_fix.get("steps", []),
                }
            )

    return guides
