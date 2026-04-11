"""
Pydantic data models for request/response validation.
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class DocumentUploadResponse(BaseModel):
    """Response after a document is uploaded."""
    id: int
    filename: str
    file_path: str
    status: str = "uploaded"
    uploaded_at: str


class OCRResult(BaseModel):
    """Result from OCR text extraction."""
    document_id: int
    raw_text: str
    confidence: float
    ocr_engine: str  # "tesseract" or "easyocr"


class ClassificationResult(BaseModel):
    """Result from document classification."""
    document_id: int
    document_type: str
    confidence: float
    keywords_found: list[str] = []


class ExtractedData(BaseModel):
    """Structured data extracted from a document."""
    document_id: int
    document_type: str
    fields: dict  # key-value pairs of extracted fields
    missing_fields: list[str] = []


class ValidationFlag(BaseModel):
    """A single validation issue/flag."""
    flag_type: str        # "missing", "mismatch", "suspicious", "format_error"
    severity: str         # "low", "medium", "high", "critical"
    field: str            # Which field has the issue
    message: str          # Human-readable description
    documents_involved: list[str] = []


class VerificationReport(BaseModel):
    """Complete verification report for a session."""
    session_id: str
    total_documents: int
    documents: list[dict]
    extracted_data: list[ExtractedData]
    flags: list[ValidationFlag]
    overall_status: str   # "verified", "needs_review", "rejected"
    confidence_score: float
    created_at: str
