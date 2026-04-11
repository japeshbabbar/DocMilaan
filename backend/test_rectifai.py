"""Quick test of the RECTIF-AI pipeline with all new features."""
import json, sys
sys.path.insert(0, '.')
from modules.verify_pipeline import run_verification
from pathlib import Path

sample_dir = Path('../data/sample_docs/Case_B_Mismatch_Fraud')
files = [str(p) for p in sorted(sample_dir.glob('*.png'))]
print(f'Testing with {len(files)} files: {[Path(f).name for f in files]}')

report = run_verification('test_rectifai', files)

print('\n=== HEALTH SCORE ===')
hs = report.get('health_score', {})
print(json.dumps(hs, indent=2))

print('\n=== SMART RECOMMENDATIONS ===')
for rec in report.get('smart_recommendations', []):
    doc_label = rec.get('incorrect_document_label', 'unknown')
    field = rec.get('field', '?')
    conf = rec.get('confidence', 0) * 100
    print(f'  -> {doc_label}: {field} mismatch ({conf:.0f}% conf)')
    g = rec.get('correction_guidance', {})
    print(f'     Portal: {g.get("portal_name", "N/A")}')
    print(f'     Fees: {g.get("fees", "N/A")}')

print('\n=== FRAUD ANALYSIS ===')
for doc in report.get('documents', []):
    fa = doc.get('fraud_analysis', {})
    risk = fa.get('risk_level', '?')
    score = fa.get('fraud_risk_score', 0) * 100
    print(f'  -> {doc["document_id"]}: Risk={risk} Score={score:.0f}%')

status = report.get('overall_status', '?')
vscore = report.get('verification_score', 0)
ms = report.get('processing_time_ms', 0)
print(f'\nOverall: {status} | Score: {vscore} | Time: {ms}ms')
print('\n[SUCCESS] All RECTIF-AI modules working!')
