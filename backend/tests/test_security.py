"""Phase 1 security and cleanup tests for DocMilaan."""
from __future__ import annotations

import asyncio
import io
import sys
from pathlib import Path

import httpx
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.main import app, rate_limiter
from app.security import (
    detect_mime_from_bytes,
    escape_text,
    is_allowed_external_url,
    mask_aadhaar,
    mask_id_number,
    mask_pan,
    mask_passport,
    sanitize_filename,
)

def _request(method: str, path: str, **kwargs) -> httpx.Response:
    async def _run() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(_run())


class _SyncClient:
    def get(self, path: str, **kwargs) -> httpx.Response:
        return _request("GET", path, **kwargs)

    def post(self, path: str, **kwargs) -> httpx.Response:
        return _request("POST", path, **kwargs)


client = _SyncClient()


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (16, 16), color=(15, 23, 42))
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (16, 16), color=(15, 23, 42))
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_health_and_security_headers() -> None:
    rate_limiter.reset()
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["service"] == "DocMilaan"
    assert body["independent_service"] is True
    assert body["supported_documents"] == ["aadhaar", "pan", "passport", "driving_licence"]
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert res.headers["referrer-policy"] == "no-referrer"
    assert res.headers["cache-control"] == "no-store"


def test_no_public_session_list() -> None:
    rate_limiter.reset()
    res = client.get("/api/sessions")
    assert res.status_code == 404


def test_no_legacy_branding_or_third_party_ai_imports() -> None:
    repo_root = BACKEND_DIR.parent
    forbidden = ("RECTIF-AI", "RegistryAI", "VIHAN", "google.generativeai", "gemini_vision")
    scanned = 0
    for path in repo_root.rglob("*"):
        if any(part in {".git", "__pycache__", ".pytest_cache", "node_modules"} for part in path.parts):
            continue
        if not path.is_file() or path.name == "test_security.py":
            continue
        if path.suffix.lower() not in {".py", ".txt", ".md", ".json", ".yml", ".yaml", ".ts", ".tsx", ".js", ".html", ".css"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        scanned += 1
        for token in forbidden:
            assert token.lower() not in text.lower(), f"Found forbidden token '{token}' in {path}"
    assert scanned > 0


def test_validate_upload_accepts_valid_png_and_jpeg_in_memory() -> None:
    rate_limiter.reset()
    res_png = client.post(
        "/api/validate-upload",
        files={"file": ("specimen.png", _make_png_bytes(), "image/png")},
    )
    assert res_png.status_code == 200
    assert res_png.json()["detected_mime"] == "image/png"
    assert res_png.json()["stored"] is False

    res_jpg = client.post(
        "/api/validate-upload",
        files={"file": ("specimen.jpg", _make_jpeg_bytes(), "image/jpeg")},
    )
    assert res_jpg.status_code == 200
    assert res_jpg.json()["detected_mime"] == "image/jpeg"
    assert res_jpg.json()["stored"] is False


def test_validate_upload_rejects_spoofed_extension_and_invalid_type() -> None:
    rate_limiter.reset()
    # PNG bytes disguised as PDF
    res_spoof = client.post(
        "/api/validate-upload",
        files={"file": ("fake.pdf", _make_png_bytes(), "application/pdf")},
    )
    assert res_spoof.status_code == 400

    # Executable / arbitrary bytes
    res_exe = client.post(
        "/api/validate-upload",
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert res_exe.status_code == 400

    # Empty PNG
    res_empty = client.post(
        "/api/validate-upload",
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert res_empty.status_code == 400


def test_validate_upload_enforces_size_limit() -> None:
    rate_limiter.reset()
    oversized = b"\x89PNG\r\n\x1a\n" + (b"0" * (settings.max_file_size_bytes + 1))
    res = client.post(
        "/api/validate-upload",
        files={"file": ("huge.png", oversized, "image/png")},
    )
    assert res.status_code == 413


def test_rate_limiter_blocks_excess_requests() -> None:
    rate_limiter.reset()
    original_max = rate_limiter.max_requests
    rate_limiter.max_requests = 3
    try:
        for _ in range(3):
            r = client.post(
                "/api/validate-upload",
                files={"file": ("ok.png", _make_png_bytes(), "image/png")},
            )
            assert r.status_code == 200
        blocked = client.post(
            "/api/validate-upload",
            files={"file": ("ok.png", _make_png_bytes(), "image/png")},
        )
        assert blocked.status_code == 429
    finally:
        rate_limiter.max_requests = original_max
        rate_limiter.reset()


def test_id_masking() -> None:
    assert mask_aadhaar("1234 5678 9012") == "XXXX XXXX 9012"
    assert mask_pan("ABCDE1234F") == "XXXXXXXX4F"
    assert mask_passport("A1234567") == "XXXXXX67"
    assert mask_id_number("aadhaar", "987654321012") == "XXXX XXXX 1012"
    assert mask_id_number("pan", "PQRSX9999K") == "XXXXXXXX9K"
    assert mask_id_number("passport", "Z9876543") == "XXXXXX43"
    assert mask_id_number("aadhaar", None) is None


def test_escaping_and_filename_sanitization() -> None:
    escaped = escape_text('<script>alert("x")</script>')
    assert "<script>" not in escaped
    assert "&lt;script&gt;" in escaped
    assert ".." not in sanitize_filename("../../etc/passwd.png")
    assert sanitize_filename(r"C:\secret\my doc?.png") == "my doc_.png"


def test_magic_byte_detection() -> None:
    assert detect_mime_from_bytes(_make_png_bytes()) == "image/png"
    assert detect_mime_from_bytes(_make_jpeg_bytes()) == "image/jpeg"
    assert detect_mime_from_bytes(b"%PDF-1.7\n") == "application/pdf"
    assert detect_mime_from_bytes(b"GIF89a") is None


def test_allowed_external_url_policy() -> None:
    assert is_allowed_external_url("https://uidai.gov.in") is True
    assert is_allowed_external_url("https://myaadhaar.uidai.gov.in/") is True
    assert is_allowed_external_url("https://www.incometax.gov.in/iec/foportal/") is True
    assert is_allowed_external_url("https://passportindia.gov.in/") is True
    assert is_allowed_external_url("http://uidai.gov.in") is False  # HTTP disallowed
    assert is_allowed_external_url("https://uidai.gov.in.evil.example/") is False
    assert is_allowed_external_url("https://example.com/") is False
