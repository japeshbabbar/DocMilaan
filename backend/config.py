"""
Configuration & Constants for RegistryAI
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ─── Paths ───────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
UPLOAD_DIR = BASE_DIR / "uploads"
DATABASE_DIR = PROJECT_ROOT / "database"
DATABASE_PATH = DATABASE_DIR / "registryai.db"
SAMPLE_DOCS_DIR = PROJECT_ROOT / "data" / "sample_docs"

# Create directories if they don't exist
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_DIR.mkdir(parents=True, exist_ok=True)
SAMPLE_DOCS_DIR.mkdir(parents=True, exist_ok=True)

# ─── Supported Document Types ────────────────────────────
DOCUMENT_TYPES = [
    "aadhaar",
    "pan_card",
    "sale_deed",
    "encumbrance_certificate",
    "property_tax_receipt",
    "passport",
    "voter_id",
    "khata_certificate",
    "unknown",
]

# ─── Required Fields per Document Type ────────────────────
REQUIRED_FIELDS = {
    "aadhaar": ["name", "aadhaar_number", "dob", "gender", "address"],
    "pan_card": ["name", "pan_number", "dob", "father_name"],
    "sale_deed": ["seller_name", "buyer_name", "property_address", "sale_amount", "date"],
    "encumbrance_certificate": ["property_description", "owner_name", "period", "status"],
    "property_tax_receipt": ["owner_name", "property_id", "amount", "period", "payment_date"],
    "passport": ["name", "passport_number", "dob", "nationality", "address"],
    "voter_id": ["name", "voter_id_number", "dob", "address", "father_name"],
    "khata_certificate": ["owner_name", "property_number", "address", "area"],
}

# ─── Allowed File Types ──────────────────────────────────
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp"}
MAX_FILE_SIZE_MB = 10

# ─── OCR Configuration ──────────────────────────────────
OCR_LANGUAGE = "eng"  # Tesseract language code
EASYOCR_LANGUAGES = ["en"]  # EasyOCR language list

# ─── Validation Thresholds ───────────────────────────────
NAME_MATCH_THRESHOLD = 0.85  # Fuzzy match threshold for names
CONFIDENCE_THRESHOLD = 0.6   # Minimum confidence for classification
