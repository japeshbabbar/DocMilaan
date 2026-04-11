"""
RECTIF-AI — KYC Health / Document Readiness Score Engine

Generates a composite score (0-100) with grade and improvement suggestions.
ONLY evaluates what the user uploaded — never penalizes missing document types.

Score components:
  - Completeness (25%): Are uploaded documents complete with all their fields?
  - Consistency (30%): How few cross-doc mismatches exist?
  - OCR Quality (25%): Average OCR confidence across docs
  - Field Coverage (20%): Percentage of required fields extracted
"""

DOC_TYPE_LABELS = {
    "aadhaar": "Aadhaar Card",
    "pan_card": "PAN Card",
    "sale_deed": "Sale Deed",
    "encumbrance_certificate": "Encumbrance Certificate",
    "property_tax_receipt": "Property Tax Receipt",
    "passport": "Passport",
    "voter_id": "Voter ID",
    "khata_certificate": "Khata Certificate",
    "driving_license": "Driving License",
}


def calculate_health_score(extracted_data: list, flags: list) -> dict:
    """
    Calculate a Document Health Score based ONLY on uploaded documents.
    
    Does NOT penalize for missing document types — only evaluates 
    the quality, completeness, and consistency of what was uploaded.

    Args:
        extracted_data: List of extracted document dicts from the pipeline.
        flags: List of validation flag dicts.

    Returns:
        dict with score, grade, breakdown, and suggestions.
    """
    if not extracted_data:
        return {
            "score": 0, "grade": "F",
            "breakdown": {"completeness": 0, "consistency": 0, "ocr_quality": 0, "field_coverage": 0},
            "suggestions": ["Upload at least 2 documents to start verification."]
        }

    # --- 1. Completeness Score (25%) ---
    # Based on how complete each uploaded document is (fields filled vs expected)
    doc_completeness_scores = []
    for doc in extracted_data:
        fields = doc.get("fields", {})
        missing = doc.get("missing_fields", [])
        total = len(fields) + len(missing)
        if total > 0:
            filled = len([v for v in fields.values() if v and str(v).strip()])
            doc_completeness_scores.append((filled / total) * 100)
        else:
            doc_completeness_scores.append(50)  # Can't determine, give neutral

    completeness = sum(doc_completeness_scores) / max(1, len(doc_completeness_scores))

    # --- 2. Consistency Score (30%) ---
    # Only penalize for actual mismatches found between uploaded docs
    severity_weights = {"critical": 40, "high": 20, "warning": 10, "medium": 8, "info": 2, "low": 2}
    # Only count mismatch/fraud flags, not "missing" flags
    mismatch_flags = [f for f in flags if f.get("flag_type") in ("mismatch", "fraud_warning", "low_confidence")]
    total_penalty = sum(severity_weights.get(f.get("severity", "low"), 0) for f in mismatch_flags)
    consistency = max(0, 100 - total_penalty)

    # --- 3. OCR Quality Score (25%) ---
    confidences = [d.get("confidence", 0.0) for d in extracted_data]
    ocr_quality = (sum(confidences) / len(confidences)) * 100 if confidences else 0

    # --- 4. Field Coverage Score (20%) ---
    total_fields = 0
    filled_fields = 0
    for doc in extracted_data:
        fields = doc.get("fields", {})
        missing = doc.get("missing_fields", [])
        total_fields += len(fields) + len(missing)
        filled_fields += len([v for v in fields.values() if v and str(v).strip()])
    field_coverage = (filled_fields / max(1, total_fields)) * 100

    # --- Composite Score ---
    score = round(
        completeness * 0.25 +
        consistency * 0.30 +
        ocr_quality * 0.25 +
        field_coverage * 0.20
    )
    score = max(0, min(100, score))

    # --- Grade ---
    if score >= 90:
        grade = "A+"
    elif score >= 80:
        grade = "A"
    elif score >= 70:
        grade = "B+"
    elif score >= 60:
        grade = "B"
    elif score >= 50:
        grade = "C"
    else:
        grade = "F"

    # --- Suggestions (only about improving what was uploaded) ---
    suggestions = []

    # Mismatch suggestions
    mismatch_detail_flags = [f for f in flags if f.get("flag_type") in ("mismatch", "fraud_warning")]
    for f in mismatch_detail_flags[:3]:
        suggestions.append(f"Fix: {f.get('message', 'Resolve detected mismatch.')}")

    if ocr_quality < 70:
        suggestions.append("Re-upload clearer scans to improve OCR accuracy and field accuracy.")

    if field_coverage < 60:
        suggestions.append("Some documents have poor field extraction. Ensure text is clear and unobstructed.")

    if not suggestions:
        suggestions.append("All uploaded documents look great! Fields are matching and complete.")

    return {
        "score": score,
        "grade": grade,
        "breakdown": {
            "completeness": round(completeness),
            "consistency": round(consistency),
            "ocr_quality": round(ocr_quality),
            "field_coverage": round(field_coverage),
        },
        "suggestions": suggestions,
    }

