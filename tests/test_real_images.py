import os
import sys
from pathlib import Path
import json

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from modules.ocr_engine import extract_text
from modules.classifier import classify_document
from modules.extractor import extract_fields

test_dir = Path(__file__).resolve().parent.parent / "data" / "test"

print(f"Testing real documents in {test_dir}...\n")

if not test_dir.exists():
    print("Test directory not found.")
    sys.exit(1)

success = 0
failed = 0

for img in list(test_dir.glob("*.*"))[:5]:
    if img.suffix.lower() not in [".jpg", ".jpeg", ".png"]:
        continue
    
    print(f"\n> Processing: {img.name} ...", flush=True)
    try:
        ocr = extract_text(str(img))
        text = ocr.get("raw_text", "")
        
        classification = classify_document(text)
        doc_type = classification.get("document_type", "unknown")
        confidence = classification.get("confidence", 0.0)
        
        if doc_type != "unknown":
            extracted = extract_fields(text, doc_type)
            print(f"   [SUCCESS] Classified as: {doc_type} (conf: {confidence:.0%})")
            print(f"   [EXTRACTED] {json.dumps(extracted['fields'], indent=2)}")
            success += 1
        else:
            print(f"   [FAILED] Could not classify document (UNKNOWN)")
            print(f"   [OCR PREVIEW] {text[:100].replace(chr(10), ' ')}")
            failed += 1
            
    except Exception as e:
        print(f"   [ERROR] Processing failed: {str(e)}")
        failed += 1

print("\n" + "="*50)
print(f"TEST RUN COMPLETE")
print(f"Total Processed: {success + failed}")
print(f"Successfully Classified: {success}")
print(f"Failed to Classify: {failed}")
print("="*50)
