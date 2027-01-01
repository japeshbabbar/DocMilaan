"""Security utilities for DocMilaan.

Covers:
- In-memory upload reading with streaming size cap
- Magic-byte file type detection (PNG, JPEG, PDF)
- Display filename sanitization
- ID number masking (Aadhaar, PAN, Passport)
- HTML/text escaping for safe output
- Allowed external link domain checking
- In-memory sliding-window rate limiter
- PII-free logging filter helper
"""
from __future__ import annotations

import html
import re
import threading
import time
from collections import deque
from pathlib import Path
from typing import Deque
from urllib.parse import urlparse

from fastapi import HTTPException, UploadFile

from app.config import settings

# File magic signatures
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"
PDF_MAGIC = b"%PDF-"

_READ_CHUNK_SIZE = 64 * 1024  # 64 KiB


def detect_mime_from_bytes(data: bytes) -> str | None:
    """Detect supported MIME type strictly from file magic bytes."""
    if data.startswith(PNG_MAGIC):
        return "image/png"
    if data.startswith(JPEG_MAGIC):
        return "image/jpeg"
    if data.startswith(PDF_MAGIC):
        return "application/pdf"
    return None


def sanitize_filename(filename: str | None) -> str:
    """Return a safe display label without path traversal characters."""
    if not filename:
        return "document"
    name = Path(filename.replace("\\", "/")).name
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip()
    return (name[:80] or "document")


async def read_and_validate_upload(file: UploadFile, max_bytes: int | None = None) -> tuple[bytes, str, str]:
    """Read an uploaded file entirely in memory with strict size and magic-byte checks.

    Returns:
        (raw_bytes, detected_mime, safe_display_name)
    """
    limit = max_bytes if max_bytes is not None else settings.max_file_size_bytes
    safe_name = sanitize_filename(file.filename)
    ext = Path(safe_name).suffix.lower()

    if ext not in settings.allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file extension. Allowed: PNG, JPG, JPEG, PDF.",
        )

    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(_READ_CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            chunks.clear()
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds maximum allowed size of {limit // (1024 * 1024)} MB.",
            )
        chunks.append(chunk)

    await file.close()
    raw = b"".join(chunks)
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    detected_mime = detect_mime_from_bytes(raw)
    if detected_mime not in settings.allowed_mime_types:
        raise HTTPException(
            status_code=400,
            detail="File content does not match an allowed image or PDF format.",
        )

    # Reject mismatched extension vs magic bytes (e.g., PNG disguised as PDF)
    ext_to_mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".pdf": "application/pdf",
    }
    if ext_to_mime.get(ext) != detected_mime:
        raise HTTPException(
            status_code=400,
            detail="File extension does not match the actual file content.",
        )

    return raw, detected_mime, safe_name


def mask_aadhaar(value: str | None) -> str | None:
    """Mask a 12-digit Aadhaar number so only the last 4 digits remain."""
    if not value:
        return None
    digits = re.sub(r"\D", "", value)
    if len(digits) < 4:
        return "XXXX"
    return f"XXXX XXXX {digits[-4:]}"


def mask_pan(value: str | None) -> str | None:
    """Mask a 10-character PAN number, keeping only the last 2 characters."""
    if not value:
        return None
    cleaned = re.sub(r"\s+", "", value).upper()
    if len(cleaned) < 2:
        return "XXXXXXXXXX"
    return f"{'X' * (len(cleaned) - 2)}{cleaned[-2:]}"


def mask_passport(value: str | None) -> str | None:
    """Mask a passport number, keeping only the last 2 characters."""
    if not value:
        return None
    cleaned = re.sub(r"\s+", "", value).upper()
    if len(cleaned) < 2:
        return "XXXXXXXX"
    return f"{'X' * (len(cleaned) - 2)}{cleaned[-2:]}"


def mask_driving_licence(value: str | None) -> str | None:
    """Mask a driving licence number, keeping only the last 4 characters."""
    if not value:
        return None
    cleaned = re.sub(r"[\s-]+", "", value).upper()
    if len(cleaned) < 4:
        return "XXXXXXXXXXXX"
    return f"{'X' * (len(cleaned) - 4)}{cleaned[-4:]}"


def mask_id_number(doc_type: str, value: str | None) -> str | None:
    """Mask an identity number according to document type."""
    if doc_type == "aadhaar":
        return mask_aadhaar(value)
    if doc_type == "pan":
        return mask_pan(value)
    if doc_type == "passport":
        return mask_passport(value)
    if doc_type == "driving_licence":
        return mask_driving_licence(value)
    if not value:
        return None
    return "XXXX"


def escape_text(value: str | None) -> str:
    """Escape extracted/untrusted text for safe HTML rendering."""
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def is_allowed_external_url(url: str) -> bool:
    """Allow only HTTPS links pointing to explicitly whitelisted official domains."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    if parsed.scheme != "https" or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    return any(host == domain or host.endswith(f".{domain}") for domain in settings.allowed_link_domains)


class InMemoryRateLimiter:
    """Thread-safe sliding-window rate limiter keyed by client IP."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, Deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._hits.get(key)
            if bucket is None:
                bucket = deque()
                self._hits[key] = bucket
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                return False
            bucket.append(now)
            # Light cleanup to avoid unbounded memory growth
            if len(self._hits) > 10_000:
                stale = [k for k, q in self._hits.items() if not q or q[-1] <= cutoff]
                for k in stale:
                    del self._hits[k]
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
