"""
Unit tests for RegistryAI modules.
Will be expanded as each module is implemented.
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))


def test_config_imports():
    """Test that config loads without errors."""
    from config import DOCUMENT_TYPES, REQUIRED_FIELDS, ALLOWED_EXTENSIONS
    assert len(DOCUMENT_TYPES) > 0
    assert "aadhaar" in DOCUMENT_TYPES
    assert ".pdf" in ALLOWED_EXTENSIONS
    print("[PASS] Config test passed")


def test_file_handler():
    """Test file validation logic."""
    from utils.file_handler import validate_file, get_file_type

    # Valid file
    valid, msg = validate_file("test.pdf", 1024)
    assert valid is True

    # Invalid extension
    valid, msg = validate_file("test.exe", 1024)
    assert valid is False

    # File type detection
    assert get_file_type("doc.pdf") == "pdf"
    assert get_file_type("photo.jpg") == "image"

    print("[PASS] File handler test passed")


def test_text_cleaner():
    """Test text cleaning utilities."""
    from utils.text_cleaner import normalize_name, normalize_address

    assert normalize_name("Mr. Rajesh Kumar") == "rajesh kumar"
    assert normalize_name("Smt. Priya Sharma") == "priya sharma"

    print("[PASS] Text cleaner test passed")


def test_ocr_engine():
    """Test OCR extraction on sample documents."""
    from modules.ocr_engine import extract_text
    from pathlib import Path

    sample_dir = Path(os.path.dirname(__file__)).parent / "data" / "sample_docs"

    # Test Aadhaar
    aadhaar_path = sample_dir / "sample_aadhaar.png"
    if aadhaar_path.exists():
        result = extract_text(str(aadhaar_path))
        assert result["raw_text"], "Aadhaar OCR returned empty text"
        assert result["confidence"] > 0.3, f"Aadhaar confidence too low: {result['confidence']}"
        # Check key fields were extracted
        text_lower = result["raw_text"].lower()
        assert "rajesh" in text_lower, "Name not found in Aadhaar OCR"
        assert "1234" in result["raw_text"], "Aadhaar number not found"
        print(f"[PASS] Aadhaar OCR test passed (confidence: {result['confidence']:.0%})")
    else:
        print("[SKIP] Aadhaar sample not found")

    # Test PAN
    pan_path = sample_dir / "sample_pan.png"
    if pan_path.exists():
        result = extract_text(str(pan_path))
        assert result["raw_text"], "PAN OCR returned empty text"
        text_lower = result["raw_text"].lower()
        assert "rajesh" in text_lower, "Name not found in PAN OCR"
        assert "ABCDE1234F" in result["raw_text"], "PAN number not found"
        print(f"[PASS] PAN Card OCR test passed (confidence: {result['confidence']:.0%})")
    else:
        print("[SKIP] PAN sample not found")

    # Test Sale Deed
    deed_path = sample_dir / "sample_sale_deed.png"
    if deed_path.exists():
        result = extract_text(str(deed_path))
        assert result["raw_text"], "Sale Deed OCR returned empty text"
        text_lower = result["raw_text"].lower()
        assert "sale" in text_lower, "'sale' not found in Sale Deed OCR"
        assert "rajesh" in text_lower, "Buyer name not found in Sale Deed OCR"
        print(f"[PASS] Sale Deed OCR test passed (confidence: {result['confidence']:.0%})")
    else:
        print("[SKIP] Sale Deed sample not found")

    # Test non-existent file
    result = extract_text("nonexistent_file.png")
    assert result["confidence"] == 0.0
    assert "error" in result
    print("[PASS] Error handling test passed")


def test_classifier():
    """Test document classification logic."""
    from modules.classifier import classify_document

    tests = [
        ("This is an Aadhaar card. Aadhaar No: 1234 5678 9012.", "aadhaar"),
        ("Permanent Account Number PAN: ABCDE1234F.", "pan_card"),
        ("SALE DEED executed. Consideration Rs. 50,00,000/-", "sale_deed"),
        ("Electoral Photo Identity Card. Voter ID.", "voter_id"),
        ("Property Tax Receipt. Ward number 10.", "property_tax_receipt"),
        ("Just some random text without keywords.", "unknown")
    ]

    for text, expected in tests:
        result = classify_document(text)
        assert result["document_type"] == expected, f"Expected {expected}, got {result['document_type']}"

    print("[PASS] Classifier test passed")


def test_extractor():
    """Test document data extraction logic."""
    from modules.extractor import extract_fields

    # Aadhaar test
    aadhaar_text = "Name: Rajesh Kumar\nDOB 15/06/1985\nGender: Male\n1234 5678 9012\nAddress: 42 MG Road, Bangalore\nIndia"
    res = extract_fields(aadhaar_text, "aadhaar")
    assert res["fields"]["name"] == "Rajesh Kumar", f"Expected 'Rajesh Kumar', got {res['fields'].get('name')}"
    assert res["fields"]["aadhaar_number"] == "1234 5678 9012"
    assert res["fields"]["dob"] == "15/06/1985"
    assert res["fields"]["gender"] == "Male"

    # PAN test
    pan_text = "Name: Priya Sharma\nFather's Name: Rakesh Sharma\nDOB: 20-05-1990\nPAN: ABCDE1234F"
    res = extract_fields(pan_text, "pan_card")
    assert res["fields"]["name"] == "Priya Sharma"
    assert res["fields"]["pan_number"] == "ABCDE1234F"

    print("[PASS] Extractor test passed")


def test_validator():
    """Test validation engine logic."""
    from modules.validator import validate_documents

    mock_data = [
        {"document_id": 1, "document_type": "aadhaar", "fields": {"name": "Rajesh Kumar", "dob": "10/10/1990"}},
        {"document_id": 2, "document_type": "pan_card", "fields": {"name": "Rajesh", "dob": "10/10/1990"}}, # partial name match
        {"document_id": 3, "document_type": "sale_deed", "fields": {"buyer_name": "Rajesh Kumar", "seller_name": "Suresh", "sale_amount": "1000"}}
    ]

    flags = validate_documents(mock_data)
    # Should only complain about missing fields
    error_flags = [f for f in flags if f["flag_type"] != "missing"]
    assert len(error_flags) == 0, f"Expected no error flags, got {error_flags}"

    # Introduce critical error
    mock_data[1]["fields"]["dob"] = "11/11/1991"
    flags = validate_documents(mock_data)
    mismatches = [f for f in flags if f["flag_type"] == "mismatch" and f["field"] == "dob"]
    assert len(mismatches) == 1, "Expected a dob mismatch flag"

    print("[PASS] Validator test passed")


def test_reporter():
    """Test reporting summary generator logic."""
    from modules.reporter import generate_report

    mock_docs = [{"confidence": 0.95}, {"confidence": 0.85}] # avg 0.90 => 90 start score
    flags = [
        {"severity": "low", "message": "minor issue"},        # -5
        {"severity": "medium", "message": "missing field"}    # -15 -> score 70 -> REVIEW_REQUIRED
    ]
    report = generate_report("sess_123", mock_docs, flags)
    
    assert report["overall_status"] == "REVIEW_REQUIRED", f"Expected REVIEW_REQUIRED, got {report['overall_status']}"
    assert report["verification_score"] == 70, f"Expected 70, got {report['verification_score']}"

    # Critical flag
    flags.append({"severity": "critical", "message": "fraud!"})
    report2 = generate_report("sess_123", mock_docs, flags)
    assert report2["overall_status"] == "REJECTED"

    print("[PASS] Reporter test passed")


if __name__ == "__main__":
    test_config_imports()
    test_file_handler()
    test_text_cleaner()
    print("\n--- OCR Tests (may take 30-60 seconds on first run) ---")
    test_ocr_engine()
    print("\n--- Classifier Tests ---")
    test_classifier()
    print("\n--- Extractor Tests ---")
    test_extractor()
    print("\n--- Validator Tests ---")
    test_validator()
    print("\n--- Reporter Tests ---")
    test_reporter()
    print("\nAll tests passed!")
