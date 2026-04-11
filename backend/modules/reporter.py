"""
Reporter Module — Generates final verification reports.

Strategy:
  1. Aggregate extracted data and validation flags.
  2. Compute an overall verification score based on OCR confidence and flag severities.
  3. Determine final status:
     - APPROVED: No high/critical flags, high confidence.
     - REVIEW_REQUIRED: Medium flags or low confidence.
     - REJECTED: Critical fraud flags.
  4. Format output as JSON ready for the frontend.
"""
import uuid
from datetime import datetime

# Define penalty scores for flags
FLAG_PENALTIES = {
    "low": 5,
    "medium": 15,
    "high": 30,
    "critical": 100,  # Automatic rejection
}

def generate_report(session_id: str, extracted_data: list, flags: list) -> dict:
    """
    Generate a final reporting summary for a verification session.

    Args:
        session_id: The unique ID for this verification batch.
        extracted_data: List of extracted document dicts (with OCR confidence).
        flags: List of validation flag dicts.
    
    Returns:
        A dict containing the final structured report.
    """
    from datetime import timezone
    report = {
        "report_id": f"REP-{uuid.uuid4().hex[:8].upper()}",
        "session_id": session_id,
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "documents_processed": len(extracted_data),
        "overall_status": "PENDING",
        "verification_score": 100, # Start at 100, deduct based on flags
        "summary_message": "",
        "documents": [],
        "flags": flags
    }

    if not extracted_data:
        report["overall_status"] = "REJECTED"
        report["summary_message"] = "No documents were successfully processed."
        report["verification_score"] = 0
        return report

    # Process document-level info
    avg_confidence = 0
    for doc in extracted_data:
        conf = doc.get("confidence", 0.0)
        avg_confidence += conf
        
        # Clean up the doc record for the report
        clean_doc = {
            "document_id": doc.get("document_id"),
            "document_type": doc.get("document_type"),
            "confidence": conf,
            "fields": doc.get("fields", {}),
            "missing_fields": doc.get("missing_fields", []),
            "fraud_analysis": doc.get("fraud_analysis", {}),
        }
        report["documents"].append(clean_doc)
        
    avg_confidence = avg_confidence / len(extracted_data)
    
    # Base score is influenced heavily by OCR confidence
    # (e.g., if OCR confidence is 0.70, max score is 85ish to allow for doubt)
    report["verification_score"] = round(avg_confidence * 100)

    # Deduct points for flags
    critical_count = 0
    high_count = 0
    
    for flag in flags:
        severity = flag.get("severity", "low")
        penalty = FLAG_PENALTIES.get(severity, 0)
        report["verification_score"] -= penalty
        
        if severity == "critical":
            critical_count += 1
        elif severity == "high":
            high_count += 1
            
    # Clamp score to 0-100
    report["verification_score"] = max(0, min(100, report["verification_score"]))

    # Determine Overall Status
    if critical_count > 0:
        report["overall_status"] = "REJECTED"
        report["summary_message"] = f"Verification failed. {critical_count} critical issues detected."
    elif high_count > 0 or report["verification_score"] < 80:
        report["overall_status"] = "REVIEW_REQUIRED"
        report["summary_message"] = "Manual review required. Inconsistencies or low confidence detected."
    else:
        report["overall_status"] = "APPROVED"
        report["summary_message"] = "All documents verified successfully."

    return report


# ─── CLI Testing ─────────────────────────────────────────
if __name__ == "__main__":
    import json
    
    print("=" * 60)
    print("REPORTER — Testing report generation")
    print("=" * 60)

    # Mock Data
    mock_extracted = [
        {
            "document_id": "doc_1",
            "document_type": "aadhaar",
            "confidence": 0.92,
            "fields": {"name": "Rajesh Kumar", "dob": "10/10/1990"}
        },
        {
            "document_id": "doc_2",
            "document_type": "pan_card",
            "confidence": 0.88,
            "fields": {"name": "Rajesh Kumar", "dob": "10/10/1990"}
        }
    ]
    
    mock_flags_clean = []
    
    mock_flags_warnings = [
        {"severity": "medium", "message": "Missing gender.", "flag_type": "missing"}
    ]
    
    mock_flags_critical = [
        {"severity": "critical", "message": "Sale Deed buyer mismatch.", "flag_type": "fraud_warning"}
    ]

    print("1. Testing Clean Report:")
    r1 = generate_report("session_xyz", mock_extracted, mock_flags_clean)
    print(f"Status: {r1['overall_status']} | Score: {r1['verification_score']} | Msg: {r1['summary_message']}")
    
    print("\n2. Testing Warning Report:")
    r2 = generate_report("session_xyz", mock_extracted, mock_flags_warnings)
    print(f"Status: {r2['overall_status']} | Score: {r2['verification_score']} | Msg: {r2['summary_message']}")

    print("\n3. Testing Critical Report:")
    r3 = generate_report("session_xyz", mock_extracted, mock_flags_critical)
    print(f"Status: {r3['overall_status']} | Score: {r3['verification_score']} | Msg: {r3['summary_message']}")
    
    # print("\nFull JSON Structure for frontend:")
    # print(json.dumps(r1, indent=2))
