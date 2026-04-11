"""
Text Cleaner Utilities — Preprocessing for OCR output.
"""
import re


def clean_ocr_text(text: str) -> str:
    """
    Clean raw OCR text by removing noise and normalizing whitespace.
    """
    if not text:
        return ""
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters that are typically OCR noise
    text = re.sub(r'[|\\~`]', '', text)
    
    # Fix common OCR mistakes ONLY in word contexts (not in numbers)
    # Replace 'O' that appears between digits (e.g., "1O23" → "1023")
    text = re.sub(r'(?<=\d)O(?=\d)', '0', text)
    # Replace '0' that appears between letters (e.g., "G0VERN" → "GOVERN")
    text = re.sub(r'(?<=[A-Za-z])0(?=[A-Za-z])', 'O', text)
    
    return text.strip()


def normalize_name(name: str) -> str:
    """Normalize a person's name for comparison."""
    if not name:
        return ""
    # Remove titles (strip punctuation so "Mr." matches "mr")
    titles = {"mr", "mrs", "ms", "dr", "shri", "smt", "sri", "kumari"}
    words = name.lower().strip().split()
    words = [w for w in words if w.strip(".,()/") not in titles]
    return " ".join(words)


def normalize_address(address: str) -> str:
    """Normalize an address for comparison."""
    if not address:
        return ""
    address = address.lower().strip()
    # Common abbreviation normalization
    replacements = {
        "rd": "road", "st": "street", "ave": "avenue",
        "blvd": "boulevard", "dr": "drive", "ln": "lane",
        "no.": "number", "dist": "district", "tal": "taluk",
    }
    for abbr, full in replacements.items():
        address = re.sub(rf'\b{abbr}\b', full, address)
    return re.sub(r'\s+', ' ', address)
