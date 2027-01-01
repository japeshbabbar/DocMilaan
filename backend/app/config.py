"""DocMilaan backend configuration.

All processing is strictly in-memory with zero third-party AI/API calls.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field


def _parse_origins(raw: str | None) -> list[str]:
    if not raw:
        return [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ]
    return [origin.strip() for origin in raw.split(",") if origin.strip() and origin.strip() != "*"]


@dataclass(frozen=True)
class Settings:
    app_name: str = "DocMilaan"
    app_version: str = "0.1.0"
    supported_document_types: tuple[str, ...] = ("aadhaar", "pan", "passport", "driving_licence")
    planned_document_types: tuple[str, ...] = ("voter_id",)

    # Upload limits
    max_file_size_bytes: int = int(os.getenv("DOCMILAAN_MAX_FILE_MB", "10")) * 1024 * 1024
    allowed_mime_types: frozenset[str] = frozenset({"image/png", "image/jpeg", "application/pdf"})
    allowed_extensions: frozenset[str] = frozenset({".png", ".jpg", ".jpeg", ".pdf"})

    # Rate limiting (per client IP, sliding window)
    rate_limit_requests: int = int(os.getenv("DOCMILAAN_RATE_LIMIT_REQUESTS", "30"))
    rate_limit_window_seconds: int = int(os.getenv("DOCMILAAN_RATE_LIMIT_WINDOW_S", "60"))

    # Strict CORS origins (never wildcard with credentials)
    cors_origins: list[str] = field(default_factory=lambda: _parse_origins(os.getenv("DOCMILAAN_CORS_ORIGINS")))

    # Strictly allowed external government/provider link domains
    allowed_link_domains: tuple[str, ...] = (
        "uidai.gov.in",
        "incometax.gov.in",
        "passportindia.gov.in",
        "voters.eci.gov.in",
        "parivahan.gov.in",
        "onlineservices.nsdl.com",
        "proteantech.in",
        "pan.utiitsl.com",
    )


settings = Settings()
