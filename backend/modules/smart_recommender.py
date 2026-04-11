"""
RECTIF-AI — Smart Correction Recommendation Engine

Uses majority consensus + confidence scoring to determine which document
is most likely incorrect when a mismatch is detected.

Example:
  If Aadhaar + Passport + Voter ID all say "Rajesh Kumar" but PAN says "Rahul Kumar",
  the engine recommends: "PAN Card is likely incorrect (92% confidence)."
"""
from rapidfuzz import fuzz
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from utils.text_cleaner import normalize_name

DOC_TYPE_LABELS = {
    "aadhaar": "Aadhaar Card", "pan_card": "PAN Card", "sale_deed": "Sale Deed",
    "encumbrance_certificate": "Encumbrance Certificate", "property_tax_receipt": "Property Tax Receipt",
    "passport": "Passport", "voter_id": "Voter ID", "khata_certificate": "Khata Certificate",
}

# Fields that can be compared across multiple documents
COMPARABLE_FIELDS = {
    "name": ["name", "buyer_name", "owner_name", "seller_name", "elector_name"],
    "dob": ["dob", "date_of_birth"],
    "address": ["address"],
}


def _get_field_value(doc: dict, field_aliases: list) -> str | None:
    """Extract a field value from a document, checking multiple alias keys."""
    fields = doc.get("fields", {})
    for alias in field_aliases:
        val = fields.get(alias)
        if val:
            return val
    return None


def _cluster_values(values: list[tuple[str, str, float]]) -> list[dict]:
    """
    Cluster similar values together using fuzzy matching.
    values: list of (doc_type, value, ocr_confidence)
    Returns: list of clusters, each with {value, members, count, avg_confidence}
    """
    clusters = []
    for doc_type, value, conf in values:
        matched = False
        norm_val = normalize_name(value) if value else ""
        for cluster in clusters:
            sim = fuzz.token_sort_ratio(norm_val, normalize_name(cluster["value"])) / 100.0
            if sim > 0.75:
                cluster["members"].append({"doc_type": doc_type, "value": value, "confidence": conf})
                cluster["count"] += 1
                cluster["avg_confidence"] = sum(m["confidence"] for m in cluster["members"]) / cluster["count"]
                matched = True
                break
        if not matched:
            clusters.append({
                "value": value,
                "members": [{"doc_type": doc_type, "value": value, "confidence": conf}],
                "count": 1,
                "avg_confidence": conf,
            })
    return sorted(clusters, key=lambda c: (c["count"], c["avg_confidence"]), reverse=True)


def recommend_correction(extracted_data: list, flags: list) -> list:
    """
    Analyze extracted data from multiple documents and recommend which document
    is likely incorrect for each mismatched field.

    Returns:
        List of recommendation dicts.
    """
    recommendations = []

    if len(extracted_data) < 2:
        return recommendations

    for field_name, aliases in COMPARABLE_FIELDS.items():
        # Collect all values for this field across documents
        values = []
        for doc in extracted_data:
            doc_type = doc.get("document_type", "unknown")
            value = _get_field_value(doc, aliases)
            conf = doc.get("confidence", 0.5)
            if value:
                values.append((doc_type, value, conf))

        if len(values) < 2:
            continue

        # Cluster similar values
        clusters = _cluster_values(values)

        # If only 1 cluster, all values agree — no recommendation needed
        if len(clusters) <= 1:
            continue

        # The largest cluster is the "majority" (likely correct)
        majority = clusters[0]
        # All other clusters are "outliers" (likely incorrect)
        for outlier_cluster in clusters[1:]:
            for outlier in outlier_cluster["members"]:
                total_docs = sum(c["count"] for c in clusters)
                confidence = round((majority["count"] / total_docs) * majority["avg_confidence"], 2)
                confidence = min(0.99, confidence)

                doc_label = DOC_TYPE_LABELS.get(outlier["doc_type"], outlier["doc_type"])
                majority_label = majority["value"]

                recommendations.append({
                    "field": field_name,
                    "incorrect_document": outlier["doc_type"],
                    "incorrect_document_label": doc_label,
                    "incorrect_value": outlier["value"],
                    "correct_value": majority_label,
                    "confidence": confidence,
                    "total_docs_checked": total_docs,
                    "majority_count": majority["count"],
                    "reason": (
                        f"{majority['count']} out of {total_docs} documents agree on "
                        f"'{majority_label}' for {field_name}. "
                        f"{doc_label} shows '{outlier['value']}' instead — "
                        f"this is likely the document that needs correction."
                    ),
                })

    # Sort by confidence descending
    recommendations.sort(key=lambda r: r["confidence"], reverse=True)
    return recommendations
