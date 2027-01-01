"""Tests for DocMilaan versioned rules engine, allowed domains, and honesty rules."""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app, rate_limiter
from app.rules_engine import (
    RULES_ROOT,
    TODO_MARKER,
    evaluate_document_rules,
    get_fix_steps_for_comparisons,
    get_public_rules_metadata,
    load_rules,
)
from app.security import is_allowed_external_url


def test_rule_files_have_required_metadata_and_allowed_domains() -> None:
    rules = load_rules(force_reload=True)
    assert set(rules.keys()) == {"aadhaar", "pan", "passport", "driving_licence"}

    for doc_type, data in rules.items():
        assert data["rules_version"] == "v1"
        assert data["department"]
        assert data["last_checked"]
        assert is_allowed_external_url(data["official_source_url"]), f"Bad URL in {doc_type}"

        for rule in data["format_rules"]:
            assert rule["id"]
            assert rule["department"]
            assert rule["last_checked"]
            assert is_allowed_external_url(rule["official_source_url"])

        for field, fix in data["fix_steps"].items():
            assert fix["department"]
            assert fix["last_checked"]
            assert is_allowed_external_url(fix["official_source_url"])
            assert len(fix["steps"]) >= 2


def test_todo_verify_values_never_exposed_as_facts() -> None:
    meta_json = json.dumps(get_public_rules_metadata())
    assert TODO_MARKER not in meta_json

    comparisons = [
        {
            "field": "name",
            "doc_a": "aadhaar",
            "doc_b": "pan",
            "status": "Likely mismatch",
            "reason": "Different surname detected.",
        }
    ]
    fixes = get_fix_steps_for_comparisons(comparisons)
    assert len(fixes) == 2
    fixes_json = json.dumps(fixes)
    assert TODO_MARKER not in fixes_json
    assert "fee" not in fixes_json.lower()
    assert "processing_time" not in fixes_json.lower()
    assert "update_limit" not in fixes_json.lower()


def test_honesty_language_in_rules_output() -> None:
    docs = [
        {
            "document_type": "aadhaar",
            "fields": {
                "document_number": "XXXX XXXX 2222",
                "name": "Rajesh Kumar Sharma",
                "dob": "15/06/1990",
            },
        }
    ]
    findings = evaluate_document_rules(docs)
    assert all(f["status"] == "Match" for f in findings)
    combined = json.dumps(findings).lower()
    assert "checked against published guidelines on" in combined
    for forbidden in ("verified", "genuine", "government approved"):
        assert forbidden not in combined


def test_rules_api_and_compare_include_fix_steps() -> None:
    rate_limiter.reset()

    async def _run() -> tuple[httpx.Response, httpx.Response]:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            r_rules = await client.get("/api/rules")
            r_cmp = await client.post(
                "/api/compare",
                json={
                    "documents": [
                        {
                            "document_type": "aadhaar",
                            "fields": {
                                "document_number": "XXXX XXXX 2222",
                                "name": "Anita Sharma",
                                "dob": "15/06/1990",
                            },
                        },
                        {
                            "document_type": "pan",
                            "fields": {
                                "document_number": "XXXXXXXX0Z",
                                "name": "Anita Verma",
                                "dob": "15/06/1990",
                            },
                        },
                    ]
                },
            )
            return r_rules, r_cmp

    r_rules, r_cmp = asyncio.run(_run())
    assert r_rules.status_code == 200
    assert r_rules.json()["rules_version"] == "v1"
    assert TODO_MARKER not in r_rules.text

    assert r_cmp.status_code == 200
    body = r_cmp.json()
    assert len(body["rule_checks"]) >= 4
    assert len(body["fix_steps"]) == 2
    assert TODO_MARKER not in r_cmp.text
    assert "checked_note" in body
    assert "checked against published guidelines on" in body["checked_note"].lower()
