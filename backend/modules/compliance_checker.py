"""
RECTIF-AI — Delhi Government Compliance Checker

Validates uploaded documents against official Delhi Government rules & regulations.
Checks:
  - Document validity / expiry
  - Format compliance (PAN format, Aadhaar format, etc.)
  - Name consistency across uploaded documents
  - Completeness of fields per Delhi registration requirements
  - Stamp duty and circle rate compliance
  - PAN-Aadhaar linkage requirement
"""
import json
import re
import os
from datetime import datetime, timedelta
from pathlib import Path

# Load Delhi Government guidelines
GUIDELINES_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "data", "delhi_govt_guidelines.json"
)

def _load_guidelines():
    """Load the Delhi Government guidelines from the JSON file."""
    try:
        with open(GUIDELINES_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

GUIDELINES = _load_guidelines()


def check_compliance(extracted_data: list) -> dict:
    """
    Run Delhi Government compliance checks on all uploaded documents.
    
    Only validates what the user uploaded — does NOT flag missing documents.
    
    Args:
        extracted_data: List of extracted document dicts from the pipeline.
    
    Returns:
        dict with compliance results, per-document status, and overall compliance grade.
    """
    results = {
        "compliant": True,
        "compliance_grade": "A",
        "total_checks": 0,
        "passed_checks": 0,
        "failed_checks": 0,
        "warnings": 0,
        "document_compliance": [],
        "overall_issues": [],
        "delhi_specific_notes": [],
    }

    doc_rules = GUIDELINES.get("document_rules", {})

    for doc in extracted_data:
        doc_type = doc.get("document_type", "unknown")
        fields = doc.get("fields", {})
        doc_id = doc.get("document_id", "unknown")

        if doc_type == "unknown" or doc_type == "error":
            results["document_compliance"].append({
                "document_id": doc_id,
                "document_type": doc_type,
                "status": "skipped",
                "reason": "Could not classify document",
                "checks": [],
            })
            continue

        rules = doc_rules.get(doc_type, {})
        checking_rules = rules.get("checking_rules", [])
        format_rules = rules.get("format_rules", {})
        
        doc_checks = []

        # ─── Format Validation ───
        if doc_type == "pan_card":
            doc_checks.extend(_check_pan_format(fields, format_rules))
        elif doc_type == "aadhaar":
            doc_checks.extend(_check_aadhaar_format(fields, format_rules))
        elif doc_type == "passport":
            doc_checks.extend(_check_passport_format(fields, format_rules))
        elif doc_type == "sale_deed":
            doc_checks.extend(_check_sale_deed_compliance(fields, format_rules))

        # ─── Field Completeness ───
        doc_checks.extend(_check_field_completeness(doc_type, fields))

        # ─── Expiry Check ───
        doc_checks.extend(_check_validity(doc_type, fields))

        # Track results
        passed = sum(1 for c in doc_checks if c["status"] == "pass")
        failed = sum(1 for c in doc_checks if c["status"] == "fail")
        warned = sum(1 for c in doc_checks if c["status"] == "warning")

        results["total_checks"] += len(doc_checks)
        results["passed_checks"] += passed
        results["failed_checks"] += failed
        results["warnings"] += warned

        doc_status = "compliant" if failed == 0 else "non_compliant"
        if failed == 0 and warned > 0:
            doc_status = "compliant_with_warnings"

        results["document_compliance"].append({
            "document_id": doc_id,
            "document_type": doc_type,
            "display_name": rules.get("display_name", doc_type),
            "status": doc_status,
            "passed": passed,
            "failed": failed,
            "warnings": warned,
            "checks": doc_checks,
            "delhi_rules_applied": checking_rules[:5],  # Show first 5 applicable rules
        })

    # ─── Cross-Document Checks ───
    cross_checks = _check_cross_document_compliance(extracted_data)
    results["overall_issues"] = cross_checks
    results["failed_checks"] += sum(1 for c in cross_checks if c["status"] == "fail")
    results["total_checks"] += len(cross_checks)

    # ─── Delhi Specific Notes ───
    results["delhi_specific_notes"] = _get_delhi_notes(extracted_data)

    # ─── Calculate Grade ───
    if results["total_checks"] > 0:
        pass_rate = results["passed_checks"] / results["total_checks"]
    else:
        pass_rate = 1.0

    if results["failed_checks"] > 0:
        results["compliant"] = False

    if pass_rate >= 0.95:
        results["compliance_grade"] = "A"
    elif pass_rate >= 0.80:
        results["compliance_grade"] = "B"
    elif pass_rate >= 0.60:
        results["compliance_grade"] = "C"
    else:
        results["compliance_grade"] = "F"

    return results


def _check_pan_format(fields: dict, format_rules: dict) -> list:
    """Validate PAN card format per Delhi/India rules."""
    checks = []
    pan = fields.get("pan_number", "")

    if pan:
        # PAN format: XXXXX0000X (5 letters + 4 digits + 1 letter)
        pan_clean = re.sub(r'[\s\-]', '', pan.upper())
        pattern = r'^[A-Z]{5}[0-9]{4}[A-Z]$'
        if re.match(pattern, pan_clean):
            checks.append({"rule": "PAN Format Valid", "status": "pass", "detail": f"PAN {pan_clean} follows correct format"})
            # Check 4th character
            if pan_clean[3] == 'P':
                checks.append({"rule": "Individual PAN Type", "status": "pass", "detail": "4th character is 'P' (Individual)"})
            else:
                checks.append({"rule": "PAN Type Check", "status": "warning", "detail": f"4th character is '{pan_clean[3]}' — not Individual ('P'). Verify if buyer is a company/firm."})
        else:
            checks.append({"rule": "PAN Format Valid", "status": "fail", "detail": f"PAN '{pan}' does not match required format XXXXX0000X"})
    else:
        checks.append({"rule": "PAN Number Present", "status": "fail", "detail": "PAN number not found on document"})

    return checks


def _check_aadhaar_format(fields: dict, format_rules: dict) -> list:
    """Validate Aadhaar card format."""
    checks = []
    aadhaar = fields.get("aadhaar_number", "")

    if aadhaar:
        # Aadhaar: 12 digits (may be masked: XXXX XXXX 1234)
        digits = re.sub(r'[\s\-X*x]', '', aadhaar)
        if len(digits) >= 4:  # At least last 4 visible (masked)
            checks.append({"rule": "Aadhaar Number Present", "status": "pass", "detail": "Aadhaar number detected"})
        else:
            checks.append({"rule": "Aadhaar Number Present", "status": "fail", "detail": "Aadhaar number format invalid"})
    else:
        checks.append({"rule": "Aadhaar Number Present", "status": "fail", "detail": "Aadhaar number not detected"})

    # Name check
    name = fields.get("name", "")
    if name and len(name.strip()) >= 3:
        checks.append({"rule": "Name on Aadhaar", "status": "pass", "detail": f"Name found: {name}"})
    else:
        checks.append({"rule": "Name on Aadhaar", "status": "warning", "detail": "Name could not be clearly extracted — OCR may need better image"})

    return checks


def _check_passport_format(fields: dict, format_rules: dict) -> list:
    """Validate Passport format."""
    checks = []
    passport_num = fields.get("passport_number", "")

    if passport_num:
        pattern = r'^[A-Z][0-9]{7}$'
        clean = re.sub(r'\s', '', passport_num.upper())
        if re.match(pattern, clean):
            checks.append({"rule": "Passport Format", "status": "pass", "detail": f"Passport {clean} format valid"})
        else:
            checks.append({"rule": "Passport Format", "status": "warning", "detail": f"Passport '{passport_num}' format may be incorrect"})

    return checks


def _check_sale_deed_compliance(fields: dict, format_rules: dict) -> list:
    """Check Sale Deed against Delhi property registration rules."""
    checks = []

    # Buyer and seller names
    buyer = fields.get("buyer_name", "")
    seller = fields.get("seller_name", "")

    if buyer:
        checks.append({"rule": "Buyer Name Present", "status": "pass", "detail": f"Buyer: {buyer}"})
    else:
        checks.append({"rule": "Buyer Name Present", "status": "fail", "detail": "Buyer name not found in Sale Deed"})

    if seller:
        checks.append({"rule": "Seller Name Present", "status": "pass", "detail": f"Seller: {seller}"})
    else:
        checks.append({"rule": "Seller Name Present", "status": "warning", "detail": "Seller name not clearly extracted"})

    # Property value vs circle rate
    consideration = fields.get("sale_consideration", "")
    if consideration:
        checks.append({"rule": "Sale Consideration", "status": "pass", "detail": f"Sale value: {consideration}"})
        checks.append({
            "rule": "Circle Rate Compliance",
            "status": "warning",
            "detail": "Verify that sale consideration is ≥ applicable circle rate for the property area category (A-H). Check at revenue.delhi.gov.in"
        })
    else:
        checks.append({"rule": "Sale Consideration", "status": "warning", "detail": "Sale value not detected — verify manually"})

    # Survey number
    survey = fields.get("survey_number", "")
    if survey:
        checks.append({"rule": "Property Survey/Plot Number", "status": "pass", "detail": f"Survey/Plot: {survey}"})
    else:
        checks.append({"rule": "Property Survey/Plot Number", "status": "warning", "detail": "Survey/plot number not clearly extracted"})

    return checks


def _check_field_completeness(doc_type: str, fields: dict) -> list:
    """Check if key fields are present for a given document type."""
    checks = []
    required_fields = {
        "aadhaar": ["name", "aadhaar_number"],
        "pan_card": ["name", "pan_number"],
        "sale_deed": ["buyer_name"],
        "passport": ["name"],
        "voter_id": ["name"],
        "driving_license": ["name"],
    }

    for field in required_fields.get(doc_type, []):
        val = fields.get(field, "")
        if val and str(val).strip():
            checks.append({"rule": f"Field: {field}", "status": "pass", "detail": f"Found: {val}"})
        else:
            checks.append({"rule": f"Field: {field}", "status": "fail", "detail": f"'{field}' is missing or empty"})

    return checks


def _check_validity(doc_type: str, fields: dict) -> list:
    """Check if document is expired based on Delhi rules."""
    checks = []
    validity = GUIDELINES.get("validity_periods", {}).get(doc_type, {})

    if not validity:
        return checks

    years = validity.get("years")
    if years is None:
        # Lifetime validity
        checks.append({
            "rule": "Document Validity",
            "status": "pass",
            "detail": f"This document type has lifetime validity. {validity.get('notes', '')}"
        })
    else:
        # Check expiry if date fields available
        expiry = fields.get("expiry_date", "") or fields.get("valid_till", "")
        if expiry:
            try:
                exp_date = datetime.strptime(expiry, "%d/%m/%Y")
                if exp_date < datetime.now():
                    checks.append({"rule": "Document Validity", "status": "fail", "detail": f"EXPIRED on {expiry}. Renew before using for registration."})
                elif exp_date < datetime.now() + timedelta(days=90):
                    checks.append({"rule": "Document Validity", "status": "warning", "detail": f"Expires soon: {expiry}. Consider renewing."})
                else:
                    checks.append({"rule": "Document Validity", "status": "pass", "detail": f"Valid until {expiry}"})
            except ValueError:
                checks.append({"rule": "Document Validity", "status": "warning", "detail": f"Could not parse expiry date: {expiry}"})
        else:
            checks.append({
                "rule": "Document Validity",
                "status": "warning",
                "detail": f"Validity period: {years} years. Expiry date not detected — verify manually."
            })

    return checks


def _check_cross_document_compliance(extracted_data: list) -> list:
    """Cross-document compliance checks per Delhi rules."""
    checks = []
    doc_types_present = [d.get("document_type") for d in extracted_data if d.get("document_type") not in ("unknown", "error")]

    # Check PAN-Aadhaar linkage requirement
    has_pan = "pan_card" in doc_types_present
    has_aadhaar = "aadhaar" in doc_types_present
    if has_pan and has_aadhaar:
        checks.append({
            "rule": "PAN-Aadhaar Linkage",
            "status": "warning",
            "detail": "Per Section 139AA of Income Tax Act, PAN must be linked with Aadhaar. Verify linkage at incometax.gov.in/iec/foportal"
        })

    # Check if sale deed value compliance
    has_sale_deed = "sale_deed" in doc_types_present
    if has_sale_deed and not has_pan:
        # PAN is mandatory for transactions > 5 lakh
        checks.append({
            "rule": "PAN Required for Property Transaction",
            "status": "warning",
            "detail": "Delhi rules: PAN is mandatory for property transactions above ₹5 lakh. Upload PAN if applicable."
        })

    # Name consistency across all documents
    names = {}
    for doc in extracted_data:
        doc_type = doc.get("document_type", "unknown")
        fields = doc.get("fields", {})
        name = fields.get("name") or fields.get("buyer_name") or fields.get("owner_name", "")
        if name and name.strip():
            names[doc_type] = name.strip()

    if len(names) >= 2:
        name_values = list(names.values())
        all_match = all(n.lower() == name_values[0].lower() for n in name_values)
        if all_match:
            checks.append({
                "rule": "Name Consistency",
                "status": "pass",
                "detail": f"All documents show consistent name: '{name_values[0]}'"
            })
        else:
            mismatch_detail = ", ".join([f"{k}: '{v}'" for k, v in names.items()])
            checks.append({
                "rule": "Name Consistency",
                "status": "fail",
                "detail": f"Name mismatch across documents: {mismatch_detail}. Delhi SRO will likely reject registration."
            })

    return checks


def _get_delhi_notes(extracted_data: list) -> list:
    """Return Delhi-specific informational notes based on uploaded documents."""
    notes = []
    doc_types = [d.get("document_type") for d in extracted_data]

    notes.append("All property registrations in Delhi require visit to Sub-Registrar Office (book via srams.delhi.gov.in)")

    if "sale_deed" in doc_types:
        notes.append("Stamp Duty in Delhi: 6% (Male) / 4% (Female) / 5% (Joint) + 1% Registration Fee")
        notes.append("Sale Deed must be registered within 4 months of execution to avoid 10x penalty")
        notes.append("Calculate correct stamp duty using DORIS portal: doris.delhigovt.nic.in")

    if "aadhaar" in doc_types:
        notes.append("Aadhaar biometric verification is mandatory at Delhi SROs since 2018")

    notes.append("For circle rates, visit: revenue.delhi.gov.in (Delhi is divided into categories A-H)")

    return notes
