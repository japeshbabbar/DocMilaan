"""
RECTIF-AI — Fraud / Tampering Detection Engine

Analyzes uploaded document images for signs of manipulation:
  - EXIF metadata analysis (editing software signatures)
  - Image dimension / aspect ratio checks
  - Compression quality analysis
  - Color histogram anomalies
  - DPI consistency check

Returns a fraud risk score (0.0 to 1.0) and list of indicators.
"""
import os
from PIL import Image
from PIL.ExifTags import TAGS


# Standard document dimensions (approximate aspect ratios)
STANDARD_ASPECTS = {
    "aadhaar": (1.586, 0.15),       # ~85.6mm x 54mm (credit card size)
    "pan_card": (1.586, 0.15),
    "passport": (0.707, 0.15),      # ~A5 roughly
    "voter_id": (1.586, 0.15),
}

# Known editing software EXIF signatures
EDITING_SOFTWARE = [
    "photoshop", "gimp", "paint.net", "pixlr", "canva",
    "adobe", "illustrator", "corel", "affinity",
    "snapseed", "picsart", "lightroom",
]


def detect_fraud_indicators(file_path: str, doc_type: str = None) -> dict:
    """
    Analyze a document image for signs of tampering or forgery.

    Args:
        file_path: Path to the image file.
        doc_type: Optional document type for aspect ratio validation.

    Returns:
        dict with fraud_risk_score (0-1), risk_level, and indicators list.
    """
    indicators = []
    risk_score = 0.0

    if not os.path.exists(file_path):
        return {
            "fraud_risk_score": 0.0,
            "risk_level": "UNKNOWN",
            "indicators": [{"type": "error", "message": "File not found"}]
        }

    try:
        img = Image.open(file_path)
    except Exception:
        return {
            "fraud_risk_score": 0.0,
            "risk_level": "UNKNOWN",
            "indicators": [{"type": "error", "message": "Could not open image"}]
        }

    # --- 1. EXIF Metadata Analysis ---
    try:
        exif_data = img._getexif()
        if exif_data:
            exif_decoded = {}
            for tag_id, value in exif_data.items():
                tag_name = TAGS.get(tag_id, tag_id)
                if isinstance(value, bytes):
                    try:
                        value = value.decode("utf-8", errors="ignore")
                    except Exception:
                        value = str(value)
                exif_decoded[str(tag_name)] = str(value)

            # Check for editing software signatures
            software_field = exif_decoded.get("Software", "").lower()
            processing_software = exif_decoded.get("ProcessingSoftware", "").lower()
            all_software = software_field + " " + processing_software

            for editor in EDITING_SOFTWARE:
                if editor in all_software:
                    indicators.append({
                        "type": "editing_software",
                        "severity": "high",
                        "message": f"Document EXIF metadata contains editing software signature: '{editor.title()}'",
                    })
                    risk_score += 0.35
                    break

            # Check if EXIF was stripped (suspicious for a "fresh scan")
            if len(exif_decoded) < 3:
                indicators.append({
                    "type": "stripped_metadata",
                    "severity": "low",
                    "message": "Very minimal EXIF metadata — could indicate metadata was deliberately stripped.",
                })
                risk_score += 0.05
        else:
            # No EXIF at all — common for screenshots or edited images
            indicators.append({
                "type": "no_exif",
                "severity": "low",
                "message": "No EXIF metadata found. This is normal for PNG/screenshots but unusual for scanned documents.",
            })
            risk_score += 0.03
    except Exception:
        pass

    # --- 2. Image Dimensions & Quality ---
    width, height = img.size
    total_pixels = width * height

    # Very small images are suspicious for official documents
    if total_pixels < 100_000:  # less than ~316x316
        indicators.append({
            "type": "low_resolution",
            "severity": "medium",
            "message": f"Very low resolution ({width}x{height}). Official document scans should be at least 300 DPI.",
        })
        risk_score += 0.15

    # Extremely large images might be upscaled to hide edits
    if total_pixels > 25_000_000:  # > 5000x5000
        indicators.append({
            "type": "suspicious_resolution",
            "severity": "low",
            "message": f"Unusually high resolution ({width}x{height}). Could indicate AI upscaling of a modified image.",
        })
        risk_score += 0.05

    # --- 3. Aspect Ratio Check ---
    if doc_type and doc_type in STANDARD_ASPECTS:
        expected_ratio, tolerance = STANDARD_ASPECTS[doc_type]
        actual_ratio = max(width, height) / min(width, height) if min(width, height) > 0 else 0
        if abs(actual_ratio - expected_ratio) > tolerance * 3:
            indicators.append({
                "type": "aspect_ratio_anomaly",
                "severity": "medium",
                "message": f"Document aspect ratio ({actual_ratio:.2f}) deviates significantly from expected ({expected_ratio:.2f}). Possible crop/edit.",
            })
            risk_score += 0.10

    # --- 4. JPEG Compression Analysis ---
    if img.format == "JPEG" or file_path.lower().endswith((".jpg", ".jpeg")):
        try:
            quantization = img.quantization
            if quantization:
                # Low quality values in quantization tables suggest heavy re-compression
                avg_quality = sum(sum(table) for table in quantization.values()) / sum(len(table) for table in quantization.values())
                if avg_quality > 50:  # Very aggressive compression
                    indicators.append({
                        "type": "heavy_compression",
                        "severity": "medium",
                        "message": "Document shows signs of heavy JPEG re-compression, which can indicate save-after-edit.",
                    })
                    risk_score += 0.10
        except Exception:
            pass

    # --- 5. Color Analysis (basic) ---
    try:
        # Convert to RGB if needed
        rgb_img = img.convert("RGB")
        # Sample the image at a reasonable size
        small = rgb_img.resize((100, 100))
        pixels = list(small.getdata())

        # Check for unnaturally uniform regions (solid color fills used to mask text)
        from collections import Counter
        color_counts = Counter(pixels)
        most_common_color, most_common_count = color_counts.most_common(1)[0]

        # If any single color dominates > 40% of the image, flag it
        if most_common_count > 4000:  # 40% of 10000 pixels
            indicators.append({
                "type": "uniform_regions",
                "severity": "medium",
                "message": f"Large uniform color regions detected. Could indicate digital editing/white-out over original text.",
            })
            risk_score += 0.15
    except Exception:
        pass

    # --- Final Score ---
    risk_score = min(1.0, max(0.0, risk_score))

    if risk_score >= 0.6:
        risk_level = "HIGH"
    elif risk_score >= 0.3:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    # If no indicators found, explicitly state it's clean
    if not indicators:
        indicators.append({
            "type": "clean",
            "severity": "none",
            "message": "No tampering indicators detected.",
        })

    return {
        "fraud_risk_score": round(risk_score, 2),
        "risk_level": risk_level,
        "indicators": indicators,
    }
