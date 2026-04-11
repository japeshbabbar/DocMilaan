"""Quick verification of all new modules."""
import sys
sys.path.insert(0, "backend")

print("=" * 60)
print("RegistryAI — Quick Verification Test")
print("=" * 60)

# Test 1: Classifier
from modules.classifier import classify_document
tests = [
    ("This is an Aadhaar card. Aadhaar No: 1234 5678 9012.", "aadhaar"),
    ("Permanent Account Number PAN: ABCDE1234F.", "pan_card"),
    ("SALE DEED executed. Consideration Rs. 50,00,000/-", "sale_deed"),
    ("Encumbrance Certificate. Free from encumbrance.", "encumbrance_certificate"),
    ("Property Tax Receipt. Ward number 10.", "property_tax_receipt"),
    ("Passport No: A1234567. Republic of India", "passport"),
    ("Electoral Photo Identity Card. Voter ID.", "voter_id"),
    ("Khata Certificate. Khata Number 123.", "khata_certificate"),
]

print("\n1. CLASSIFIER TESTS:")
all_pass = True
for text, expected in tests:
    result = classify_document(text)
    status = "PASS" if result["document_type"] == expected else "FAIL"
    if status == "FAIL":
        all_pass = False
    print(f"  [{status}] Expected '{expected}', Got '{result['document_type']}' ({result['confidence']:.0%})")

# Test 2: Extractors (new types)
from modules.extractor import extract_fields
print("\n2. EXTRACTOR TESTS (new document types):")

ec_text = "Owner Name: Rajesh Kumar\nProperty Description: Plot 42 MG Road\nPeriod: 2020-2025\nFree from encumbrance"
ec = extract_fields(ec_text, "encumbrance_certificate")
print(f"  Encumbrance: {ec['fields']}")

pt_text = "Owner Name: Rajesh Kumar\nAssessment No: PID-12345\nRs. 15,000/-\nFinancial Year: 2024-2025\n01/04/2024"
pt = extract_fields(pt_text, "property_tax_receipt")
print(f"  Property Tax: {pt['fields']}")

pp_text = "Given Name: Rajesh Kumar\nPassport No: A1234567\nDOB: 15/06/1985\nNationality: Indian\nAddress: 42 MG Road"
pp = extract_fields(pp_text, "passport")
print(f"  Passport: {pp['fields']}")

kh_text = "Owner Name: Rajesh Kumar\nKhata Number: 456\nAddress: MG Road, Bangalore\nArea: 2400 sq ft"
kh = extract_fields(kh_text, "khata_certificate")
print(f"  Khata: {kh['fields']}")

# Test 3: Validator (new cross-checks)
from modules.validator import validate_documents
print("\n3. VALIDATOR TESTS (cross-document checks):")

mock_data = [
    {"document_id": 1, "document_type": "aadhaar", "fields": {"name": "Rajesh Kumar", "dob": "10/10/1990"}, "missing_fields": []},
    {"document_id": 2, "document_type": "pan_card", "fields": {"name": "Rajesh Kumar", "dob": "10/10/1990"}, "missing_fields": []},
    {"document_id": 3, "document_type": "encumbrance_certificate", "fields": {"owner_name": "Rajesh Kumar", "status": "Free from Encumbrance"}, "missing_fields": []},
    {"document_id": 4, "document_type": "property_tax_receipt", "fields": {"owner_name": "Someone Else"}, "missing_fields": []},
]
flags = validate_documents(mock_data)
for f in flags:
    print(f"  [{f['severity'].upper()}] {f['flag_type']}: {f['message']}")

# Test encumbrance warning
mock_data2 = [
    {"document_id": 1, "document_type": "aadhaar", "fields": {"name": "Rajesh Kumar"}, "missing_fields": []},
    {"document_id": 2, "document_type": "encumbrance_certificate", "fields": {"owner_name": "Rajesh Kumar", "status": "Encumbrance Found"}, "missing_fields": []},
]
flags2 = validate_documents(mock_data2)
encumbrance_flags = [f for f in flags2 if "encumbrance" in f.get("field", "").lower()]
print(f"  Encumbrance warning triggered: {'YES' if encumbrance_flags else 'NO'}")

# Test 4: Reporter
from modules.reporter import generate_report
print("\n4. REPORTER TEST:")
report = generate_report("test_session", mock_data, flags)
print(f"  Status: {report['overall_status']} | Score: {report['verification_score']}%")

# Test 5: PDF Generator
from modules.pdf_generator import generate_pdf
print("\n5. PDF GENERATOR TEST:")
report["processing_time_ms"] = 1234
pdf_path = generate_pdf(report)
print(f"  PDF generated: {pdf_path}")

import os
print(f"  File size: {os.path.getsize(pdf_path)} bytes")

print("\n" + "=" * 60)
print("All verification tests completed!")
print("=" * 60)
