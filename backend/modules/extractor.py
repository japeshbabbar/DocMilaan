"""
Data Extractor Module — Pulls structured fields from classified documents.

Strategy:
  1. Use Regex for structured data (dates, IDs, amounts).
  2. Use keyword-anchor heuristics for semi-structured data (names, addresses).
     (e.g., look for "Name:" and take the text following it).
  3. Clean and format the extracted values.
"""
import re
import sys
from pathlib import Path

# Add project root to path for config
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import REQUIRED_FIELDS
from utils.text_cleaner import normalize_name, normalize_address


# ─── Common Extraction Utilities ─────────────────────────

def _extract_by_regex(text: str, pattern: str) -> str | None:
    """Find the first matching pattern in text."""
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(0).strip() if match else None


def _extract_after_keyword(text: str, keywords: list[str]) -> str | None:
    """Find a keyword and extract the text following it on the same line or next line."""
    lines = text.split('\n')
    for i, line in enumerate(lines):
        line_lower = line.lower()
        for kw in keywords:
            if kw in line_lower:
                # Strip the keyword and any leading colons/semicolons/spaces
                idx = line_lower.find(kw) + len(kw)
                remainder = line[idx:].strip(" :;,-_")
                if remainder:
                    return remainder
                # If nothing on the same line, try the next line
                if i + 1 < len(lines):
                    next_line = lines[i+1].strip(" :;,-_")
                    if next_line:
                        return next_line
    return None

def _extract_date(text: str) -> str | None:
    """Extract standard date formats."""
    # Matches DD/MM/YYYY, DD-MM-YYYY
    return _extract_by_regex(text, r"\b\d{2}[/-]\d{2}[/-]\d{4}\b")

# ─── Document-Specific Extractors ────────────────────────

def _mask_aadhaar(number: str) -> str:
    """Mask Aadhaar number to show only last 4 digits (PRD FR-4 + NFR Privacy)."""
    if not number:
        return None
    digits = number.replace(" ", "")
    if len(digits) >= 4:
        return "XXXX XXXX " + digits[-4:]
    return number


def _extract_aadhaar(text: str) -> dict:
    fields = {}
    raw_aadhaar = _extract_by_regex(text, r"\b\d{4}\s?\d{4}\s?\d{4}\b")
    fields["aadhaar_number"] = _mask_aadhaar(raw_aadhaar)
    fields["dob"] = _extract_date(text)
    
    gender_match = re.search(r"\b([mM]ale|[fF]emale|[tT]ransgender|[iI]ale)\b", text, re.IGNORECASE)
    if gender_match:
        val = gender_match.group(1).capitalize()
        fields["gender"] = "Male" if val == "Iale" else val
        
    fields["name"] = _extract_after_keyword(text, ["name:", "name;", "name "])
    
    # Address heuristic
    lines = text.split('\n')
    address_lines = []
    capture = False
    for line in lines:
        if "address" in line.lower() or "add:" in line.lower() or "pddiess" in line.lower():
            capture = True
            kw_idx = max(line.lower().find("address"), line.lower().find("add:"), line.lower().find("pddiess"))
            rem = line[kw_idx + 7:].strip(" :;")
            if rem: address_lines.append(rem)
            continue
        if capture:
            if not line.strip() or "pin" in line.lower() or "india" in line.lower() or "aadhaar" in line.lower():
                # Add one last line if it exists
                if line.strip() and "india" not in line.lower() and "aadhaar" not in line.lower():
                    address_lines.append(line.strip())
                break
            address_lines.append(line.strip(" _"))
            
    if address_lines:
        fields["address"] = ", ".join([al for al in address_lines if al]).strip()

    return fields


def _extract_pan(text: str) -> dict:
    fields = {}
    fields["pan_number"] = _extract_by_regex(text, r"\b[A-Z]{5}\d{4}[A-Z]\b")
    fields["dob"] = _extract_date(text)
    fields["name"] = _extract_after_keyword(text, ["name", "name:"])
    fields["father_name"] = _extract_after_keyword(text, ["father's name", "father name", "father"])
    return fields


def _extract_sale_deed(text: str) -> dict:
    fields = {}
    fields["seller_name"] = _extract_after_keyword(text, ["seller:", "seller", "vendor:"])
    fields["buyer_name"] = _extract_after_keyword(text, ["buyer:", "buyer", "vendee:"])
    fields["sale_amount"] = _extract_by_regex(text, r"\bRs\.?\s*[\d,]+/-")
    fields["date"] = _extract_date(text)
    
    # FR-4: Survey Number extraction
    fields["survey_number"] = _extract_by_regex(text, r"(?:Survey\s*(?:No\.?|Number)\s*)[:\s]*(\S+(?:/\S+)?)") or \
                              _extract_after_keyword(text, ["survey no", "survey number", "sy. no"])
    
    # Property address heuristic
    fields["property_address"] = _extract_after_keyword(text, ["property situated at", "property details", "schedule property"])
    
    return fields

def _extract_voter_id(text: str) -> dict:
    fields = {}
    fields["voter_id_number"] = _extract_by_regex(text, r"\b[A-Z]{3}\d{7}\b")
    fields["dob"] = _extract_date(text)
    fields["name"] = _extract_after_keyword(text, ["name", "elector's name"])
    fields["father_name"] = _extract_after_keyword(text, ["father's name", "husband's name"])
    fields["address"] = _extract_after_keyword(text, ["address"])
    return fields


def _extract_encumbrance(text: str) -> dict:
    """Extract fields from Encumbrance Certificate."""
    fields = {}
    fields["owner_name"] = _extract_after_keyword(text, ["owner name", "owner:", "name of owner", "registered owner"])
    fields["property_description"] = _extract_after_keyword(text, [
        "property description", "description of property", "schedule property",
        "property situated", "property details"
    ])
    fields["period"] = _extract_after_keyword(text, ["period:", "period of search", "from", "duration"])
    # Status: free from encumbrance or encumbered
    text_lower = text.lower()
    if "free from encumbrance" in text_lower or "nil encumbrance" in text_lower or "no encumbrance" in text_lower:
        fields["status"] = "Free from Encumbrance"
    elif "encumbrance found" in text_lower or "mortgage" in text_lower or "lien" in text_lower:
        fields["status"] = "Encumbrance Found"
    return fields


def _extract_property_tax(text: str) -> dict:
    """Extract fields from Property Tax Receipt."""
    fields = {}
    fields["owner_name"] = _extract_after_keyword(text, ["owner name", "owner:", "name of owner", "assessee"])
    fields["property_id"] = _extract_after_keyword(text, ["property id", "pid", "assessment no", "property number", "khata no"])
    fields["amount"] = _extract_by_regex(text, r"(?:Rs\.?|₹)\s*[\d,]+(?:\.\d{2})?(?:/-)?")
    fields["period"] = _extract_after_keyword(text, ["period:", "assessment year", "financial year", "for the year"])
    fields["payment_date"] = _extract_date(text)
    return fields


def _extract_passport(text: str) -> dict:
    """Extract fields from Passport."""
    fields = {}
    fields["passport_number"] = _extract_by_regex(text, r"\b[A-Z]\d{7}\b")
    fields["name"] = _extract_after_keyword(text, ["given name", "name:", "surname"])
    fields["dob"] = _extract_date(text)
    # Nationality
    text_lower = text.lower()
    if "indian" in text_lower or "india" in text_lower:
        fields["nationality"] = "Indian"
    else:
        fields["nationality"] = _extract_after_keyword(text, ["nationality"])
    fields["address"] = _extract_after_keyword(text, ["address", "present address", "permanent address"])
    return fields


def _extract_khata(text: str) -> dict:
    """Extract fields from Khata Certificate."""
    fields = {}
    fields["owner_name"] = _extract_after_keyword(text, ["owner name", "owner:", "name of owner", "khatedar"])
    fields["property_number"] = _extract_after_keyword(text, [
        "property number", "property no", "site number", "site no",
        "khata number", "khata no"
    ])
    fields["address"] = _extract_after_keyword(text, ["address", "situated at", "location"])
    fields["area"] = _extract_after_keyword(text, ["area:", "extent:", "measurement", "dimension", "total area"])
    return fields


# ─── Main Extractor Function ─────────────────────────────

def extract_fields(text: str, document_type: str) -> dict:
    """
    Extract key-value fields from document text based on its type.
    
    Args:
        text: Raw OCR text
        document_type: Classified document type (e.g., "aadhaar", "pan_card")
    
    Returns:
        dict with keys: fields (dict), missing_fields (list)
    """
    fields = {}
    
    if not text:
        return {"fields": {}, "missing_fields": REQUIRED_FIELDS.get(document_type, [])}

    # Dispatch to specific extractor
    if document_type == "aadhaar":
        fields = _extract_aadhaar(text)
    elif document_type == "pan_card":
        fields = _extract_pan(text)
    elif document_type == "sale_deed":
        fields = _extract_sale_deed(text)
    elif document_type == "voter_id":
        fields = _extract_voter_id(text)
    elif document_type == "encumbrance_certificate":
        fields = _extract_encumbrance(text)
    elif document_type == "property_tax_receipt":
        fields = _extract_property_tax(text)
    elif document_type == "passport":
        fields = _extract_passport(text)
    elif document_type == "khata_certificate":
        fields = _extract_khata(text)
    else:
        # Generic fallback for unhandled types
        fields["date_found"] = _extract_date(text)

    # Clean up empty values
    fields = {k: v for k, v in fields.items() if v}

    # Determine missing fields based on REQUIRED_FIELDS
    required = REQUIRED_FIELDS.get(document_type, [])
    missing = [req for req in required if req not in fields]

    return {
        "fields": fields,
        "missing_fields": missing,
        "raw_text": text[:500] if text else "",  # PRD Risk Mitigation: raw text fallback
    }


# ─── CLI Testing ─────────────────────────────────────────
if __name__ == "__main__":
    from ocr_engine import extract_text
    from classifier import classify_document
    
    print("=" * 60)
    print("DATA EXTRACTOR — Testing with sample documents")
    print("=" * 60)

    sample_dir = Path(__file__).resolve().parent.parent.parent / "data" / "sample_docs"
    samples = sorted(sample_dir.glob("*.png"))

    for sample in samples:
        print(f"\nFile: {sample.name}")
        print("-" * 40)

        # 1. OCR
        ocr_result = extract_text(str(sample))
        text = ocr_result["raw_text"]

        # 2. Classify
        class_result = classify_document(text)
        doc_type = class_result["document_type"]
        print(f"Detected Type: {doc_type}")

        # 3. Extract
        ext_result = extract_fields(text, doc_type)
        
        print(f"Extracted Fields:")
        for k, v in ext_result["fields"].items():
            print(f"  {k:15s}: {v}")
            
        if ext_result["missing_fields"]:
            print(f"Missing Fields : {', '.join(ext_result['missing_fields'])}")
