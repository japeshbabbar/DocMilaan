"""Per-field accuracy report on synthetic SPECIMEN documents (local OCR).

Usage:
    python backend/tests/accuracy_report.py
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.classifier import classify_document_text
from app.extractor import extract_document_fields
from app.ocr_engine import extract_text_from_bytes
from generate_specimens import SPECIMEN_PROFILES, render_specimen_png


def _norm(val: str | None) -> str:
    if not val:
        return ""
    return " ".join(val.lower().replace(",", " ").replace(".", " ").split())


def main() -> None:
    doc_correct = 0
    doc_total = len(SPECIMEN_PROFILES)
    field_hits: dict[str, int] = defaultdict(int)
    field_totals: dict[str, int] = defaultdict(int)

    print("=== DocMilaan SPECIMEN Per-Field Accuracy Report ===")
    for profile in SPECIMEN_PROFILES:
        png = render_specimen_png(profile["lines"])
        ocr = extract_text_from_bytes(png, "image/png")
        cls = classify_document_text(ocr["raw_text"])
        expected_type = profile["document_type"]
        type_ok = cls["document_type"] == expected_type
        if type_ok:
            doc_correct += 1

        print(f"\n[{profile['id']}] type={cls['document_type']} (expected={expected_type}) ok={type_ok} engine={ocr['engine']} conf={ocr['confidence']:.2f}")

        if not cls["supported"] or not profile["expected"]:
            continue

        extracted = extract_document_fields(ocr["raw_text"], cls["document_type"])
        for field, expected_val in profile["expected"].items():
            field_totals[field] += 1
            actual_val = extracted.get(field)
            match = _norm(actual_val) == _norm(expected_val)
            if match:
                field_hits[field] += 1
            status = "PASS" if match else "MISS"
            print(f"  - {field:15s}: {status} (expected={expected_val!r}, got={actual_val!r})")

    print("\n--- Summary ---")
    print(f"Document type accuracy: {doc_correct}/{doc_total} ({doc_correct / doc_total:.0%})")
    for field in sorted(field_totals):
        hits = field_hits[field]
        total = field_totals[field]
        print(f"Field '{field:15s}': {hits}/{total} ({hits / total:.0%})")


if __name__ == "__main__":
    main()
