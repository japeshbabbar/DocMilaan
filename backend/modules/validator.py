"""
Validation Engine Module — Cross-checks data across documents for consistency.

Strategy:
  1. Single-Document Validation: Warn on missing required fields + low OCR confidence.
  2. Cross-Document Validation: 
     - Name consistency (RapidFuzz Levenshtein matching across all docs)
     - DOB consistency (Aadhaar vs PAN vs Passport vs Voter ID)
     - Address consistency (Aadhaar vs Sale Deed buyer address)
     - Sale Deed checks (Ensuring Seller/Buyer match ID documents)
     - Owner name checks (Encumbrance/Tax/Khata vs identity)
     - Encumbrance status warnings
"""
import sys
from pathlib import Path

# Add project root to path for config
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rapidfuzz import fuzz
from utils.text_cleaner import normalize_name, normalize_address
from config import NAME_MATCH_THRESHOLD

# ─── PRD Tech Stack: RapidFuzz-based Levenshtein matching ──
def _similarity(s1: str, s2: str) -> float:
    """Return a ratio (0.0 to 1.0) using RapidFuzz Levenshtein distance."""
    if not s1 or not s2:
        return 0.0
    s1, s2 = normalize_name(s1), normalize_name(s2)
    if s1 == s2:
        return 1.0
    # Use token_sort_ratio to handle word-order variations (e.g., "Kumar Rajesh" vs "Rajesh Kumar")
    return fuzz.token_sort_ratio(s1, s2) / 100.0


def validate_documents(extracted_data_list: list) -> list:
    """
    Validate consistency across multiple documents.
    
    Args:
        extracted_data_list: List of dicts, each with 'document_type', 'document_id', 'fields', 'missing_fields'
    
    Returns:
        list of validation flags (dicts with flag_type, severity, field, message, documents_involved)
    """
    flags = []
    
    if not extracted_data_list:
        flags.append({
            "flag_type": "missing",
            "severity": "critical",
            "field": "documents",
            "message": "No documents provided for verification.",
            "documents_involved": []
        })
        return flags

    # Group extracted data by document type for cross-checking
    docs_by_type = {}
    for d in extracted_data_list:
        doctype = d.get("document_type", "unknown")
        if doctype not in docs_by_type:
            docs_by_type[doctype] = []
        docs_by_type[doctype].append(d)

    # 1. Single-Document Checks (Missing Fields + OCR Confidence)
    for doc in extracted_data_list:
        doc_id = doc.get("document_id")
        doc_type = doc.get("document_type", "unknown")
        missing = doc.get("missing_fields", [])
        confidence = doc.get("confidence", 1.0)
        
        # FR-6 / NFR: Flag documents with OCR confidence below 70%
        if confidence < 0.70:
            flags.append({
                "flag_type": "low_confidence",
                "severity": "warning",
                "field": "ocr_confidence",
                "message": f"Low OCR confidence ({confidence:.0%}) on {doc_type}. Document may need manual review.",
                "documents_involved": [doc_id] if doc_id else []
            })
        
        # Missing required fields — info severity per PRD FR-6
        for field in missing:
            flags.append({
                "flag_type": "missing",
                "severity": "info",
                "field": field,
                "message": f"Required field '{field}' is missing from {doc_type}.",
                "documents_involved": [doc_id] if doc_id else []
            })
            
    # 2. Cross-Document Constraints
    
    # Try to find an identity baseline (Aadhaar or PAN)
    aadhaar_doc = docs_by_type.get("aadhaar", [{}])[0]
    pan_doc = docs_by_type.get("pan_card", [{}])[0]
    
    identity_name = aadhaar_doc.get("fields", {}).get("name") or pan_doc.get("fields", {}).get("name")
    
    # A. Name Consistency Check
    if identity_name:
        for doc in extracted_data_list:
            doc_type = doc.get("document_type")
            doc_id = doc.get("document_id")
            if doc_type in ["aadhaar", "pan_card"] and doc_id != aadhaar_doc.get("document_id") and doc_id != pan_doc.get("document_id"):
                continue # Only check against other types, don't check PAN against PAN
            
            check_name = doc.get("fields", {}).get("name")
            if check_name:
                sim = _similarity(identity_name, check_name)
                if sim < NAME_MATCH_THRESHOLD:
                    flags.append({
                        "flag_type": "mismatch",
                        "severity": "high",
                        "field": "name",
                        "message": f"Name mismatch detected. Identity document name '{identity_name}' does not strongly match '{check_name}' found in {doc_type}.",
                        "documents_involved": [aadhaar_doc.get("document_id", "ID"), doc_id]
                    })
                    
    # B. DOB Consistency Check (Aadhaar vs PAN, etc)
    aadhaar_dob = aadhaar_doc.get("fields", {}).get("dob")
    pan_dob = pan_doc.get("fields", {}).get("dob")
    
    if aadhaar_dob and pan_dob and aadhaar_dob != pan_dob:
        flags.append({
            "flag_type": "mismatch",
            "severity": "high",
            "field": "dob",
            "message": f"Date of Birth mismatch. Aadhaar ({aadhaar_dob}) vs PAN ({pan_dob}).",
            "documents_involved": [aadhaar_doc.get("document_id"), pan_doc.get("document_id")]
        })

    # C. Sale Deed Checks
    sale_deeds = docs_by_type.get("sale_deed", [])
    for deed in sale_deeds:
        deed_id = deed.get("document_id")
        buyer = deed.get("fields", {}).get("buyer_name")
        seller = deed.get("fields", {}).get("seller_name")
        
        # Determine if identity matches the buyer or seller
        if identity_name and buyer and seller:
            sim_buyer = _similarity(identity_name, buyer)
            sim_seller = _similarity(identity_name, seller)
            
            if sim_buyer < NAME_MATCH_THRESHOLD and sim_seller < NAME_MATCH_THRESHOLD:
                flags.append({
                    "flag_type": "fraud_warning",
                    "severity": "critical",
                    "field": "name",
                    "message": f"The person submitting identity docs ('{identity_name}') does not seem to be the Buyer or Seller on the Sale Deed.",
                    "documents_involved": [deed_id, aadhaar_doc.get("document_id")]
                })
        
        # Check if Sale amount is missing
        if "sale_amount" not in deed.get("fields", {}):
            flags.append({
                "flag_type": "missing",
                "severity": "high",
                "field": "sale_amount",
                "message": "Sale consideration amount is missing from the Sale Deed.",
                "documents_involved": [deed_id]
            })

    # C2. FR-5: Address Cross-Check (Aadhaar address vs Sale Deed buyer address)
    aadhaar_address = aadhaar_doc.get("fields", {}).get("address")
    for deed in sale_deeds:
        deed_address = deed.get("fields", {}).get("property_address")
        deed_id = deed.get("document_id")
        if aadhaar_address and deed_address:
            addr_sim = _similarity(
                normalize_address(aadhaar_address),
                normalize_address(deed_address)
            )
            if addr_sim < NAME_MATCH_THRESHOLD:
                flags.append({
                    "flag_type": "mismatch",
                    "severity": "warning",
                    "field": "address",
                    "message": f"Address on Aadhaar ('{aadhaar_address[:50]}...') differs from Sale Deed property address. Officer review recommended.",
                    "documents_involved": [aadhaar_doc.get("document_id"), deed_id]
                })

    # D. Owner Name Cross-Check for Property Documents
    #    Encumbrance, Property Tax, and Khata should list the same owner
    owner_doc_types = ["encumbrance_certificate", "property_tax_receipt", "khata_certificate"]
    for dtype in owner_doc_types:
        for doc in docs_by_type.get(dtype, []):
            doc_id = doc.get("document_id")
            owner = doc.get("fields", {}).get("owner_name")
            if identity_name and owner:
                sim = _similarity(identity_name, owner)
                if sim < NAME_MATCH_THRESHOLD:
                    dtype_display = dtype.replace("_", " ").title()
                    flags.append({
                        "flag_type": "mismatch",
                        "severity": "high",
                        "field": "owner_name",
                        "message": f"Owner name on {dtype_display} ('{owner}') does not match identity document name ('{identity_name}').",
                        "documents_involved": [doc_id, aadhaar_doc.get("document_id")]
                    })

    # E. DOB Cross-Check: Passport & Voter ID against Aadhaar/PAN baseline
    baseline_dob = aadhaar_dob or pan_dob
    for dtype in ["passport", "voter_id"]:
        for doc in docs_by_type.get(dtype, []):
            doc_dob = doc.get("fields", {}).get("dob")
            doc_id = doc.get("document_id")
            if baseline_dob and doc_dob and baseline_dob != doc_dob:
                dtype_display = dtype.replace("_", " ").title()
                flags.append({
                    "flag_type": "mismatch",
                    "severity": "high",
                    "field": "dob",
                    "message": f"DOB mismatch: {dtype_display} ({doc_dob}) vs baseline ID ({baseline_dob}).",
                    "documents_involved": [doc_id, aadhaar_doc.get("document_id") or pan_doc.get("document_id")]
                })

    # F. Encumbrance Certificate Status Warning
    for doc in docs_by_type.get("encumbrance_certificate", []):
        status = doc.get("fields", {}).get("status", "")
        if "Encumbrance Found" in status:
            flags.append({
                "flag_type": "fraud_warning",
                "severity": "critical",
                "field": "encumbrance_status",
                "message": "Encumbrance Certificate indicates the property has existing encumbrances (liens/mortgages). Property may not be eligible for registration.",
                "documents_involved": [doc.get("document_id")]
            })

    return flags


# ─── CLI Testing ─────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("VALIDATION ENGINE — Testing cross-document rules")
    print("=" * 60)
    
    # Mock data representing the 3 sample documents
    mock_extracted_data = [
        {
            "document_id": 1,
            "document_type": "aadhaar",
            "fields": {
                "name": "Rajesh Kumar Singh",
                "dob": "15/06/1985",
                "aadhaar_number": "1234 5678 9012"
            },
            "missing_fields": ["gender", "address"]
        },
        {
            "document_id": 2,
            "document_type": "pan_card",
            "fields": {
                "name": "Rajesh Singh",  # slight variation
                "dob": "15/06/1985",
                "pan_number": "ABCDE1234F"
            },
            "missing_fields": ["father_name"]
        },
        {
            "document_id": 3,
            "document_type": "sale_deed",
            "fields": {
                "seller_name": "Mohan Lal Singh",
                "buyer_name": "Rajesh Kumar Singh",
                "sale_amount": "Rs 85,00,000/-"
            },
            "missing_fields": []
        }
    ]
    
    print("Testing clean data (expecting only 'missing field' flags):")
    flags = validate_documents(mock_extracted_data)
    for flag in flags:
        print(f"[{flag['severity'].upper()}] {flag['flag_type']} -> {flag['message']}")
        
    print("\n--- Testing Mismatches ---")
    
    # Introduce conflicts
    mock_extracted_data[1]["fields"]["dob"] = "20/05/1990" # DOB mismatch
    mock_extracted_data[2]["fields"]["buyer_name"] = "Suresh Patil" # Buyer mismatch
    
    flags_with_errors = validate_documents(mock_extracted_data)
    for flag in flags_with_errors:
        print(f"[{flag['severity'].upper()}] {flag['flag_type']} -> {flag['message']}")
