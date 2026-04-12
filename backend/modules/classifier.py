"""
Document Classifier Module — Identifies document type from OCR text.

Strategy:
  1. Keyword-based scoring (primary) — fast, interpretable, no training needed
  2. Regex pattern matching (boost) — detects ID number formats for confirmation
  
Each document type has a set of keywords with weights. The classifier
scores the text against each type and returns the best match with
confidence.

Supported document types:
  - aadhaar           (Aadhaar Card)
  - pan_card          (PAN Card)
  - sale_deed         (Sale Deed / Title Deed)
  - encumbrance_certificate
  - property_tax_receipt
  - passport
  - voter_id          (Voter ID / EPIC)
  - khata_certificate
"""
import re
from typing import Optional


# ─── Keyword Dictionaries ────────────────────────────────
# Each document type has keywords with weights:
#   - High weight (3): Very specific to this document type
#   - Medium weight (2): Commonly found but not exclusive
#   - Low weight (1): Weak indicators

KEYWORD_PROFILES = {
    "aadhaar": {
        # High specificity
        "aadhaar": 3, "aadhar": 3, "uidai": 3,
        "unique identification": 3, "maadhaar": 3,
        "enrollment": 2, "vid": 2,
        # Medium
        "government of india": 2, "identity": 1,
        "biometric": 2, "iris": 2,
        # Common fields
        "dob": 1, "male": 1, "female": 1, "gender": 1,
        "address": 1, "name": 1,
    },

    "pan_card": {
        # High specificity
        "permanent account number": 3, "pan": 3,
        "income tax": 3, "income tax department": 3,
        "nsdl": 2, "utiitsl": 2,
        # Medium
        "govt of india": 2, "government of india": 1,
        "father": 2, "father's name": 2,
        "signature": 1, "date of birth": 1,
    },

    "sale_deed": {
        # High specificity
        "sale deed": 3, "deed of sale": 3,
        "conveyance deed": 3, "title deed": 3,
        "sub registrar": 3, "sub-registrar": 3,
        "registration": 2, "registered": 2,
        "agreement for sale": 3, "agreement to sell": 3,
        "registry": 3, "e-stamp": 2, "certificate of stamp": 2,
        # Medium
        "seller": 3, "buyer": 3, "vendor": 2, "vendee": 2,
        "purchaser": 2, "transferor": 2, "transferee": 2,
        "sale consideration": 3, "consideration amount": 3,
        "property": 2, "schedule property": 3,
        "survey number": 2, "survey no": 2,
        "executed": 2, "hereby": 1, "witnesseth": 2,
        "stamp duty": 2, "stamp paper": 2,
        "square feet": 1, "sq ft": 1, "sq. ft": 1,
        "measurement": 1, "boundaries": 2,
    },

    "encumbrance_certificate": {
        # High specificity
        "encumbrance": 3, "encumbrance certificate": 3,
        "ec certificate": 3, "non-encumbrance": 3,
        # Medium
        "mortgage": 2, "lien": 2, "charge": 1,
        "registrar": 2, "registration": 1,
        "free from encumbrance": 3,
        "period": 1, "property": 1,
        "document number": 1, "book number": 2,
    },

    "property_tax_receipt": {
        # High specificity
        "property tax": 3, "tax receipt": 3,
        "municipal": 3, "municipality": 3,
        "corporation": 2, "bbmp": 3, "bmc": 3,
        "civic body": 2, "nagar palika": 3,
        # Medium
        "assessment": 2, "tax assessment": 2,
        "ward": 2, "zone": 1,
        "payment": 2, "receipt": 2,
        "annual": 1, "half yearly": 1, "quarterly": 1,
        "property id": 2, "pid": 1,
        "demand": 1, "collection": 1,
    },

    "passport": {
        # High specificity
        "passport": 3, "republic of india": 3,
        "passport no": 3, "passport number": 3,
        "travel document": 2,
        # Medium
        "nationality": 2, "indian": 1,
        "place of birth": 2, "place of issue": 2,
        "date of issue": 2, "date of expiry": 2,
        "emigration": 2, "ecr": 1, "ecnr": 1,
        "immigration": 1, "visa": 1,
        "given name": 2, "surname": 2,
        "type": 1, "country code": 1, "ind": 1,
    },

    "voter_id": {
        # High specificity
        "voter": 3, "voter id": 3, "voter identity": 3,
        "election commission": 3, "epic": 3,
        "electoral": 3, "elector": 2,
        "electors photo identity": 3,
        # Medium
        "constituency": 2, "polling station": 2,
        "part number": 1, "serial number": 1,
        "assembly": 1, "parliamentary": 1,
        "photo": 1,
    },

    "khata_certificate": {
        # High specificity
        "khata": 3, "khatha": 3,
        "khata certificate": 3, "khata extract": 3,
        "a khata": 3, "b khata": 3,
        # Medium
        "revenue": 2, "revenue department": 2,
        "property number": 2, "property tax": 1,
        "site number": 2, "ward number": 1,
        "dimension": 1, "area": 1,
        "owner": 1, "municipal": 1,
    },
}

# ─── Load Learned Kaggle Patterns ────────────────────────
import json
from pathlib import Path

try:
    _patterns_file = Path(__file__).resolve().parent.parent / "data" / "learned_patterns.json"
    if _patterns_file.exists():
        with open(_patterns_file, "r") as f:
            _learned_data = json.load(f)
            for _doc_type, _data in _learned_data.items():
                if _doc_type in KEYWORD_PROFILES:
                    _top_keywords = _data.get("top_keywords", [])
                    for _kw in _top_keywords:
                        if _kw not in KEYWORD_PROFILES[_doc_type]:
                            # Assign default medium weight to learned tokens
                            KEYWORD_PROFILES[_doc_type][_kw] = 1
                            
except Exception as e:
    pass


# ─── Regex Patterns for ID Formats ──────────────────────
# These give a confidence boost when matched.

ID_PATTERNS = {
    "aadhaar": [
        r"\b\d{4}\s?\d{4}\s?\d{4}\b",           # 1234 5678 9012
    ],
    "pan_card": [
        r"\b[A-Z]{5}\d{4}[A-Z]\b",               # ABCDE1234F
    ],
    "passport": [
        r"\b[A-Z]\d{7}\b",                        # J1234567
    ],
    "voter_id": [
        r"\b[A-Z]{3}\d{7}\b",                     # ABC1234567
    ],
    "sale_deed": [
        r"\bRs\.?\s*[\d,]+/-",                    # Rs. 85,00,000/-
        r"\b\d{2}/\d{2}/\d{4}\b",                # 10/01/2024
    ],
}


# ─── Classification Engine ───────────────────────────────

def classify_document(text: str) -> dict:
    """
    Classify a document based on its extracted OCR text.

    The algorithm:
      1. Normalize the text (lowercase, clean whitespace)
      2. Score each document type by counting weighted keyword matches
      3. Boost score if regex ID patterns match
      4. Return the type with highest score + confidence

    Args:
        text: Raw OCR text from the document

    Returns:
        dict with keys:
          - document_type:  Predicted type string
          - confidence:     Score from 0.0 to 1.0
          - keywords_found: List of matched keywords
          - all_scores:     Scores for all types (for debugging)
    """
    if not text or not text.strip():
        return {
            "document_type": "unknown",
            "confidence": 0.0,
            "keywords_found": [],
            "all_scores": {},
        }

    # Normalize text
    text_lower = text.lower()
    text_clean = re.sub(r"\s+", " ", text_lower).strip()

    scores = {}
    matched_keywords = {}

    # ── Step 1: Keyword scoring ──
    for doc_type, keywords in KEYWORD_PROFILES.items():
        score = 0
        found = []

        for keyword, weight in keywords.items():
            # Count occurrences of keyword in text
            count = text_clean.count(keyword.lower())
            if count > 0:
                # Score = weight × min(count, 3) to cap repeated matches
                score += weight * min(count, 3)
                found.append(keyword)

        scores[doc_type] = score
        matched_keywords[doc_type] = found

    # ── Step 2: Pattern matching boost ──
    for doc_type, patterns in ID_PATTERNS.items():
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                # Each pattern match adds a significant boost
                scores[doc_type] = scores.get(doc_type, 0) + (5 * len(matches))
                matched_keywords.setdefault(doc_type, []).append(
                    f"[pattern: {matches[0]}]"
                )

    # ── Step 3: Find best match ──
    if not scores or max(scores.values()) == 0:
        return {
            "document_type": "unknown",
            "confidence": 0.0,
            "keywords_found": [],
            "all_scores": scores,
        }

    best_type = max(scores, key=scores.get)
    best_score = scores[best_type]

    # Calculate confidence:
    # A score of ~18 points represents a very strong text match
    max_possible = 18.0
    raw_confidence = min(1.0, best_score / max_possible)

    # Also factor in margin over second-best (disambiguation)
    sorted_scores = sorted(scores.values(), reverse=True)
    if len(sorted_scores) > 1 and sorted_scores[0] > 0:
        margin = (sorted_scores[0] - sorted_scores[1]) / sorted_scores[0]
        # Blend: 70% raw confidence + 30% margin
        confidence = 0.7 * raw_confidence + 0.3 * margin
    else:
        confidence = raw_confidence

    # Clamp to [0, 1]
    confidence = max(0.0, min(1.0, confidence))

    # If confidence is very low, might be unknown
    if confidence < 0.1 and best_score < 3:
        best_type = "unknown"

    return {
        "document_type": best_type,
        "confidence": round(confidence, 4),
        "keywords_found": matched_keywords.get(best_type, []),
        "all_scores": {k: round(v, 2) for k, v in sorted(
            scores.items(), key=lambda x: x[1], reverse=True
        )},
    }


# ─── Batch Classification ────────────────────────────────

def classify_multiple(texts: list[str]) -> list[dict]:
    """
    Classify multiple documents at once.

    Args:
        texts: List of raw OCR text strings

    Returns:
        List of classification result dicts
    """
    return [classify_document(text) for text in texts]


# ─── Utility: Get Document Type Display Name ─────────────

DOC_TYPE_NAMES = {
    "aadhaar": "Aadhaar Card",
    "pan_card": "PAN Card",
    "sale_deed": "Sale Deed",
    "encumbrance_certificate": "Encumbrance Certificate",
    "property_tax_receipt": "Property Tax Receipt",
    "passport": "Passport",
    "voter_id": "Voter ID (EPIC)",
    "khata_certificate": "Khata Certificate",
    "unknown": "Unknown Document",
}


def get_display_name(doc_type: str) -> str:
    """Get human-readable name for a document type."""
    return DOC_TYPE_NAMES.get(doc_type, doc_type.replace("_", " ").title())


# ─── CLI Testing ─────────────────────────────────────────

if __name__ == "__main__":
    import sys
    import os
    from pathlib import Path

    # Add parent to path for imports
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

    from modules.ocr_engine import extract_text

    print("=" * 60)
    print("DOCUMENT CLASSIFIER — Testing with sample documents")
    print("=" * 60)

    sample_dir = Path(__file__).resolve().parent.parent.parent / "data" / "sample_docs"
    samples = sorted(sample_dir.glob("*.png"))

    if not samples:
        print("No sample documents found. Run generate_samples.py first.")
        sys.exit(1)

    for sample in samples:
        print(f"\nFile: {sample.name}")
        print("-" * 40)

        # OCR
        ocr_result = extract_text(str(sample))
        text = ocr_result["raw_text"]

        # Classify
        result = classify_document(text)

        print(f"  Type:       {get_display_name(result['document_type'])}")
        print(f"  Confidence: {result['confidence']:.0%}")
        print(f"  Keywords:   {', '.join(result['keywords_found'][:8])}")
        print(f"  All scores: {result['all_scores']}")

    # Test with synthetic texts
    print("\n" + "=" * 60)
    print("SYNTHETIC TEXT TESTS")
    print("=" * 60)

    test_cases = [
        ("This is an Aadhaar card. Aadhaar No: 1234 5678 9012. "
         "UIDAI Government of India Unique Identification Authority",
         "aadhaar"),

        ("INCOME TAX DEPARTMENT GOVT OF INDIA. "
         "Permanent Account Number PAN: ABCDE1234F. "
         "Father's Name: Mohan Kumar",
         "pan_card"),

        ("SALE DEED executed at Sub Registrar Office. "
         "SELLER: Ram Kumar. BUYER: Shyam Singh. "
         "Sale Consideration Rs. 50,00,000/- Property Survey No 45",
         "sale_deed"),

        ("Election Commission of India. "
         "Voter ID EPIC number. Electoral Photo Identity Card. "
         "Constituency: Bangalore South",
         "voter_id"),

        ("Random text with no document keywords whatsoever. "
         "The weather is nice today.",
         "unknown"),
    ]

    for text, expected_type in test_cases:
        result = classify_document(text)
        status = "PASS" if result["document_type"] == expected_type else "FAIL"
        print(f"\n  [{status}] Expected: {expected_type:30s} Got: {result['document_type']:20s} "
              f"(conf: {result['confidence']:.0%})")
        if status == "FAIL":
            print(f"         Scores: {result['all_scores']}")
