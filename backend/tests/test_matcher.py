"""Unit tests for DocMilaan's 3-tier matching engine."""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.matcher import (
    CHECK_MANUALLY,
    LIKELY_MISMATCH,
    MATCH,
    compare_addresses,
    compare_dob,
    compare_documents,
    compare_gender,
    compare_names,
    tokenize_name,
)


def test_exact_match_and_leading_titles() -> None:
    res = compare_names("Mr. Rajesh Kumar Sharma", "Rajesh Kumar Sharma")
    assert res["status"] == MATCH
    assert compare_names("Smt. Priya Nair", "Ms Priya Nair")["status"] == MATCH
    assert compare_names("Dr. Anil Verma", "Anil Verma")["status"] == MATCH
    assert compare_names("Shri Mohan Lal", "Mohan Lal")["status"] == MATCH


def test_word_order_variation() -> None:
    res = compare_names("Sharma Rajesh Kumar", "Rajesh Kumar Sharma")
    assert res["status"] == MATCH
    assert "order" in res["reason"].lower()


def test_initials_and_middle_name() -> None:
    res_init = compare_names("R. K. Sharma", "Rajesh Kumar Sharma")
    assert res_init["status"] == CHECK_MANUALLY
    assert "initial" in res_init["reason"].lower()

    res_mid_init = compare_names("Rajesh K. Sharma", "Rajesh Kumar Sharma")
    assert res_mid_init["status"] == CHECK_MANUALLY

    res_mid_omit = compare_names("Rajesh Kumar Sharma", "Rajesh Sharma")
    assert res_mid_omit["status"] == CHECK_MANUALLY
    assert "middle name" in res_mid_omit["reason"].lower()


def test_never_strip_kumari() -> None:
    assert "kumari" in tokenize_name("Meena Kumari")
    assert "kumari" in tokenize_name("Kumari Anjali Verma")

    res_end = compare_names("Meena Kumari", "Meena")
    assert res_end["status"] != MATCH
    assert "kumari" in res_end["reason"].lower()

    res_start = compare_names("Kumari Anjali Verma", "Anjali Verma")
    assert res_start["status"] == CHECK_MANUALLY
    assert "kumari" in res_start["reason"].lower()

    # If both have Kumari, exact match still works
    assert compare_names("Meena Kumari", "Meena Kumari")["status"] == MATCH

    # Kumari + different surname is Likely mismatch
    res_diff = compare_names("Kumari Anjali Verma", "Anjali Sharma")
    assert res_diff["status"] == LIKELY_MISMATCH


def test_different_surname_is_never_a_match() -> None:
    res = compare_names("Anita Sharma", "Anita Verma")
    assert res["status"] == LIKELY_MISMATCH
    assert "surname" in res["reason"].lower()

    # Even a 1-letter surname difference must NOT be Match
    res_typo = compare_names("Rajesh Sharma", "Rajesh Shrama")
    assert res_typo["status"] != MATCH
    assert res_typo["status"] == CHECK_MANUALLY


def test_dob_comparison() -> None:
    assert compare_dob("15/06/1990", "1990-06-15")["status"] == MATCH
    assert compare_dob("15-06-1990", "15/06/1990")["status"] == MATCH
    assert compare_dob("15/06/1990", "16/06/1990")["status"] == LIKELY_MISMATCH
    assert compare_dob("1990", "15/06/1990")["status"] == CHECK_MANUALLY
    assert compare_dob("1989", "15/06/1990")["status"] == LIKELY_MISMATCH


def test_gender_comparison() -> None:
    assert compare_gender("M", "Male")["status"] == MATCH
    assert compare_gender("Female", "f")["status"] == MATCH
    assert compare_gender("Male", "Female")["status"] == LIKELY_MISMATCH
    assert compare_gender("Unknown", "Male")["status"] == CHECK_MANUALLY


def test_address_comparison() -> None:
    a = "12 MG Rd, Sector 4, New Delhi 110001"
    b = "12 MG Road, Sector 4, New Delhi 110001"
    assert compare_addresses(a, b)["status"] == MATCH

    c = "99 Civil Lines, New Delhi 110054"
    res_pin = compare_addresses(a, c)
    assert res_pin["status"] == LIKELY_MISMATCH
    assert "pin" in res_pin["reason"].lower()


def test_compare_documents_only_compares_shared_fields() -> None:
    docs = [
        {
            "document_type": "aadhaar",
            "fields": {
                "name": "Rajesh Kumar Sharma",
                "dob": "15/06/1990",
                "gender": "Male",
                "address": "12 MG Road, New Delhi 110001",
            },
        },
        {
            "document_type": "pan",
            "fields": {
                "name": "Rajesh Kumar Sharma",
                "dob": "15/06/1990",
                "father_name": "Mohan Lal Sharma",
            },
        },
    ]
    results = compare_documents(docs)
    fields_compared = {r["field"] for r in results}
    assert fields_compared == {"name", "dob"}
    assert all(r["status"] == MATCH for r in results)
