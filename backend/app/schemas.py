"""Pydantic schemas for DocMilaan API."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

SupportedDocType = Literal["aadhaar", "pan", "passport", "driving_licence"]


class ExtractedFields(BaseModel):
    document_number: Optional[str] = None
    name: Optional[str] = None
    dob: Optional[str] = None
    gender: Optional[str] = None
    father_name: Optional[str] = None
    address: Optional[str] = None
    expiry_date: Optional[str] = None


class ConfirmedDocument(BaseModel):
    document_type: SupportedDocType
    fields: ExtractedFields = Field(default_factory=ExtractedFields)


class CompareRequest(BaseModel):
    documents: list[ConfirmedDocument] = Field(..., min_length=2, max_length=6)


class CheckDocumentRequest(BaseModel):
    document: ConfirmedDocument
