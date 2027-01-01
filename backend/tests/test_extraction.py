"""Unit tests for DocMilaan classifier, field extractor, and compare endpoint."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.classifier import classify_document_text
from app.extractor import extract_document_fields
from app.main import app, rate_limiter


def test_classifier_phase1_and_not_supported_yet() -> None:
    aadhaar_text = "UNIQUE IDENTIFICATION AUTHORITY\nAadhaar\n0000 1111 2222\nName: Rajesh Sharma"
    res_a = classify_document_text(aadhaar_text)
    assert res_a["document_type"] == "aadhaar"
    assert res_a["supported"] is True

    pan_text = "INCOME TAX DEPARTMENT\nPermanent Account Number\nZZZPS0000Z"
    res_p = classify_document_text(pan_text)
    assert res_p["document_type"] == "pan"
    assert res_p["supported"] is True

    passport_text = "REPUBLIC OF INDIA\nPassport No: Z0000001\nGiven Name: Rajesh"
    res_pp = classify_document_text(passport_text)
    assert res_pp["document_type"] == "passport"
    assert res_pp["supported"] is True

    voter_text = "ELECTION COMMISSION OF INDIA\nElectoral Photo Identity Card\nEPIC: XYZ0000001"
    res_v = classify_document_text(voter_text)
    assert res_v["document_type"] == "not_supported_yet"
    assert res_v["supported"] is False
    assert "not supported yet" in res_v["message"].lower()

    dl_text = "TRANSPORT DEPARTMENT\nDriving Licence\nDL No: DL0120200000001"
    res_dl = classify_document_text(dl_text)
    assert res_dl["document_type"] == "driving_licence"
    assert res_dl["supported"] is True

    random_res = classify_document_text("Grocery receipt tomato potato total 120")
    assert random_res["document_type"] == "not_supported_yet"
    assert random_res["supported"] is False


def test_extractor_masks_all_document_numbers() -> None:
    aadhaar = extract_document_fields(
        "Name: Rajesh Kumar Sharma\nDOB: 15/06/1990\nGender: Male\n"
        "Address: 12 MG Road\nNew Delhi 110001\n0000 1111 2222",
        "aadhaar",
    )
    assert aadhaar["document_number"] == "XXXX XXXX 2222"
    assert aadhaar["name"] == "Rajesh Kumar Sharma"
    assert aadhaar["dob"] == "15/06/1990"
    assert aadhaar["gender"] == "Male"
    assert aadhaar["address"] == "12 MG Road, New Delhi 110001"

    pan = extract_document_fields(
        "ZZZPS0000Z\nName: Rajesh Kumar Sharma\nFather's Name: Mohan Lal Sharma\nDate of Birth: 15/06/1990",
        "pan",
    )
    assert pan["document_number"] == "XXXXXXXX0Z"
    assert pan["name"] == "Rajesh Kumar Sharma"
    assert pan["father_name"] == "Mohan Lal Sharma"
    assert pan["dob"] == "15/06/1990"

    passport = extract_document_fields(
        "Passport No: Z0000001\nSurname: Sharma\nGiven Name: Rajesh Kumar\n"
        "Date of Birth: 15/06/1990\nGender: Male\nAddress: 12 MG Road\nNew Delhi 110001",
        "passport",
    )
    assert passport["document_number"] == "XXXXXX01"
    assert passport["name"] == "Rajesh Kumar Sharma"
    assert passport["dob"] == "15/06/1990"
    assert passport["gender"] == "Male"


def test_compare_requires_aadhaar_reference_and_check_validity() -> None:
    rate_limiter.reset()

    async def _run() -> tuple[httpx.Response, httpx.Response, httpx.Response]:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            r_no_aadhaar = await client.post(
                "/api/compare",
                json={
                    "documents": [
                        {"document_type": "pan", "fields": {"name": "Anita Sharma"}},
                        {"document_type": "passport", "fields": {"name": "Anita Sharma"}},
                    ]
                },
            )
            r_expired = await client.post(
                "/api/check",
                json={
                    "document": {
                        "document_type": "driving_licence",
                        "fields": {
                            "document_number": "DL0120200001234",
                            "name": "Rajesh Sharma",
                            "expiry_date": "01/01/2020",
                        },
                    }
                },
            )
            r_valid = await client.post(
                "/api/check",
                json={
                    "document": {
                        "document_type": "passport",
                        "fields": {
                            "document_number": "Z0000001",
                            "name": "Rajesh Sharma",
                            "dob": "15/06/1990",
                            "expiry_date": "01/01/2035",
                        },
                    }
                },
            )
            return r_no_aadhaar, r_expired, r_valid

    r_no_aadhaar, r_expired, r_valid = asyncio.run(_run())
    assert r_no_aadhaar.status_code == 400
    assert "aadhaar" in r_no_aadhaar.json()["detail"].lower()

    assert r_expired.status_code == 200
    exp_body = r_expired.json()
    assert exp_body["validity"]["state"] == "expired"
    assert exp_body["validity"]["status"] == "Likely mismatch"
    assert len(exp_body["fix_steps"]) == 1
    assert exp_body["document"]["fields"]["document_number"] == "XXXXXXXXXXX1234"

    assert r_valid.status_code == 200
    assert r_valid.json()["validity"]["state"] == "within_validity"
    assert r_valid.json()["validity"]["status"] == "Match"


def test_compare_endpoint_masks_and_returns_reasons() -> None:
    rate_limiter.reset()

    async def _run() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.post(
                "/api/compare",
                json={
                    "documents": [
                        {
                            "document_type": "aadhaar",
                            "fields": {
                                "document_number": "0000 1111 2222",
                                "name": "Anita Sharma",
                                "dob": "15/06/1990",
                                "gender": "Female",
                            },
                        },
                        {
                            "document_type": "pan",
                            "fields": {
                                "document_number": "ZZZPS0000Z",
                                "name": "Anita Verma",
                                "dob": "15/06/1990",
                            },
                        },
                    ]
                },
            )

    res = asyncio.run(_run())
    assert res.status_code == 200
    body = res.json()
    assert body["stored"] is False
    assert body["documents"][0]["fields"]["document_number"] == "XXXX XXXX 2222"
    assert body["documents"][1]["fields"]["document_number"] == "XXXXXXXX0Z"
    assert body["summary"]["match"] == 1
    assert body["summary"]["likely_mismatch"] == 1
    name_cmp = next(c for c in body["comparisons"] if c["field"] == "name")
    assert name_cmp["status"] == "Likely mismatch"
    assert "surname" in name_cmp["reason"].lower()
