"""
RECTIF-AI — Master Verification Pipeline

Flow:
Upload -> Fraud Check -> OCR -> Classification -> Extraction -> Validation
      -> Smart Recommendation -> Correction Guidance -> Health Score -> Report
"""
import sys
import logging
from pathlib import Path

# Add project root to path for config
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.ocr_engine import extract_text
from modules.classifier import classify_document
from modules.extractor import extract_fields
from modules.validator import validate_documents
from modules.reporter import generate_report
from modules.fraud_detector import detect_fraud_indicators
from modules.smart_recommender import recommend_correction
from modules.correction_guide import get_correction_guidance
from modules.health_scorer import calculate_health_score
from modules.compliance_checker import check_compliance

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

def run_verification(session_id: str, file_paths: list[str]) -> dict:
    """
    Run the full verification pipeline on a set of uploaded files.

    Args:
        session_id: Unique batch/session ID.
        file_paths: List of absolute or relative paths to the document files.

    Returns:
        The final verification report JSON dictionary.
    """
    import time
    import json
    start_time = time.time()

    if not file_paths:
        return generate_report(session_id, [], [])

    extracted_data_list = []
    logger.info(f"Starting verification session {session_id} for {len(file_paths)} files.")

    # 1. Process each file individually
    for idx, fpath in enumerate(file_paths):
        logger.info(f"Processing File [{idx+1}/{len(file_paths)}]: {Path(fpath).name}")
        
        # A. Fraud Detection (runs on raw image before OCR)
        fraud_result = detect_fraud_indicators(fpath)
        logger.info(f"  -> Fraud Check: {fraud_result['risk_level']} (Score: {fraud_result['fraud_risk_score']:.0%})")

        # B. OCR
        # We catch exceptions to prevent one bad file from failing the entire batch
        try:
            ocr_res = extract_text(fpath)
            raw_text = ocr_res.get("raw_text", "")
            confidence = ocr_res.get("confidence", 0.0)
            
            if not raw_text.strip():
                logger.warning(f"  -> OCR yielded no text.")
                extracted_data_list.append({
                    "document_id": Path(fpath).name,
                    "document_type": "unknown",
                    "confidence": 0.0,
                    "fields": {},
                    "missing_fields": []
                })
                continue
            
            logger.info(f"  -> OCR Done (Conf: {confidence:.0%})")
            
            # B. Classification
            class_res = classify_document(raw_text)
            doc_type = class_res["document_type"]
            logger.info(f"  -> Classified as: {doc_type.upper()} (Conf: {class_res['confidence']:.0%})")
            
            # C. Extraction
            extract_res = extract_fields(raw_text, doc_type)
            fields = extract_res["fields"]
            missing_fields = extract_res["missing_fields"]
            logger.info(f"  -> Extracted {len(fields)} fields.")
            
            # Save to list
            extracted_data_list.append({
                "document_id": Path(fpath).name,
                "document_type": doc_type,
                "confidence": confidence,
                "fields": fields,
                "missing_fields": missing_fields,
                "fraud_analysis": fraud_result,
                "ocr_details": ocr_res.get("details", []),
            })
            
        except Exception as e:
            logger.error(f"  -> Failed to process {Path(fpath).name}: {str(e)}")
            extracted_data_list.append({
                "document_id": Path(fpath).name,
                "document_type": "error",
                "confidence": 0.0,
                "fields": {},
                "missing_fields": ["processing_failed"]
            })

    # 2. Cross-Document Validation
    logger.info("Running Cross-Document Validation...")
    flags = validate_documents(extracted_data_list)
    logger.info(f"  -> Generated {len(flags)} validation flags.")

    # 3. Smart Correction Recommendation (majority consensus)
    logger.info("Running Smart Correction Recommendation...")
    recommendations = recommend_correction(extracted_data_list, flags)
    logger.info(f"  -> Generated {len(recommendations)} recommendations.")

    # 4. Attach Correction Guidance to flags
    logger.info("Attaching Correction Guidance...")
    for rec in recommendations:
        doc_type = rec.get("incorrect_document", "")
        field = rec.get("field", "")
        guidance = get_correction_guidance(doc_type, field, {
            "found_value": rec.get("incorrect_value"),
            "expected_value": rec.get("correct_value"),
        })
        rec["correction_guidance"] = guidance

    # 5. KYC Health Score
    logger.info("Calculating KYC Health Score...")
    health_score = calculate_health_score(extracted_data_list, flags)
    logger.info(f"  -> Health Score: {health_score['score']}/100 (Grade: {health_score['grade']})")

    # 6. Delhi Government Compliance Check
    logger.info("Running Delhi Government Compliance Check...")
    compliance = check_compliance(extracted_data_list)
    logger.info(f"  -> Compliance Grade: {compliance['compliance_grade']} ({compliance['passed_checks']}/{compliance['total_checks']} checks passed)")

    # 7. Final Report Generation
    logger.info("Generating Final Report...")
    report = generate_report(session_id, extracted_data_list, flags)

    # Attach new RECTIF-AI features to report
    report["smart_recommendations"] = recommendations
    report["health_score"] = health_score
    report["compliance"] = compliance

    # Add processing time
    elapsed_ms = int((time.time() - start_time) * 1000)
    report["processing_time_ms"] = elapsed_ms

    # 7. Persist report to database
    try:
        from database import save_report
        save_report(
            session_id=session_id,
            total_documents=report.get("documents_processed", 0),
            overall_status=report.get("overall_status", "PENDING"),
            confidence_score=report.get("verification_score", 0),
            report_json=json.dumps(report)
        )
        logger.info(f"  -> Report saved to database.")
    except Exception as e:
        logger.warning(f"  -> Could not persist report: {e}")
    
    logger.info(f"Session {session_id} completed in {elapsed_ms}ms. Status: {report['overall_status']} (Score: {report['verification_score']})")
    
    return report


# ─── CLI Testing ─────────────────────────────────────────
if __name__ == "__main__":
    import json
    
    print("=" * 60)
    print("MASTER PIPELINE — Running End-to-End Verification")
    print("=" * 60)

    sample_dir = Path(__file__).resolve().parent.parent.parent / "data" / "sample_docs"
    # Find all sample pngs
    samples = [str(p) for p in sorted(sample_dir.glob("*.png"))]

    if not samples:
        print("No sample documents found. Run generate_samples.py first.")
        sys.exit(1)

    print(f"Submitting {len(samples)} documents to the pipeline...\n")
    
    report = run_verification(session_id="testing_123", file_paths=samples)
    
    print("\n" + "=" * 60)
    print("FINAL REPORT OUTPUT")
    print("=" * 60)
    print(json.dumps(report, indent=2))
