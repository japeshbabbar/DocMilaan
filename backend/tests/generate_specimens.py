"""Synthetic SPECIMEN document generator for DocMilaan tests.

Every generated image is clearly marked SPECIMEN, contains NO real personal
data, and uses NO government emblems.
"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

SPECIMEN_DIR = Path(__file__).resolve().parent / "specimens"

SPECIMEN_PROFILES: list[dict[str, Any]] = [
    {
        "id": "profile_01_aadhaar",
        "document_type": "aadhaar",
        "lines": [
            "SPECIMEN - NOT A REAL DOCUMENT",
            "UNIQUE IDENTIFICATION AUTHORITY (SPECIMEN)",
            "Aadhaar Card Sample",
            "Name: Rajesh Kumar Sharma",
            "DOB: 15/06/1990",
            "Gender: Male",
            "Address: 12 MG Road, Sector 4",
            "New Delhi 110001",
            "0000 1111 2222",
        ],
        "expected": {
            "document_number": "XXXX XXXX 2222",
            "name": "Rajesh Kumar Sharma",
            "dob": "15/06/1990",
            "gender": "Male",
            "address": "12 MG Road, Sector 4, New Delhi 110001",
        },
    },
    {
        "id": "profile_01_pan",
        "document_type": "pan",
        "lines": [
            "SPECIMEN - NOT A REAL DOCUMENT",
            "INCOME TAX DEPARTMENT (SPECIMEN)",
            "Permanent Account Number Card",
            "ZZZPS0000Z",
            "Name: Rajesh Kumar Sharma",
            "Father's Name: Mohan Lal Sharma",
            "Date of Birth: 15/06/1990",
        ],
        "expected": {
            "document_number": "XXXXXXXX0Z",
            "name": "Rajesh Kumar Sharma",
            "father_name": "Mohan Lal Sharma",
            "dob": "15/06/1990",
        },
    },
    {
        "id": "profile_01_passport",
        "document_type": "passport",
        "lines": [
            "SPECIMEN - NOT A REAL DOCUMENT",
            "REPUBLIC OF INDIA (SPECIMEN)",
            "Passport No: Z0000001",
            "Surname: Sharma",
            "Given Name: Rajesh Kumar",
            "Date of Birth: 15/06/1990",
            "Gender: Male",
            "Address: 12 MG Road, Sector 4",
            "New Delhi 110001",
        ],
        "expected": {
            "document_number": "XXXXXX01",
            "name": "Rajesh Kumar Sharma",
            "dob": "15/06/1990",
            "gender": "Male",
            "address": "12 MG Road, Sector 4, New Delhi 110001",
        },
    },
    {
        "id": "profile_02_aadhaar",
        "document_type": "aadhaar",
        "lines": [
            "SPECIMEN - NOT A REAL DOCUMENT",
            "UNIQUE IDENTIFICATION AUTHORITY (SPECIMEN)",
            "Aadhaar Card Sample",
            "Name: Meena Kumari",
            "DOB: 08/11/1994",
            "Gender: Female",
            "Address: 45 Park Street, Indiranagar",
            "Bengaluru 560038",
            "0000 3333 4444",
        ],
        "expected": {
            "document_number": "XXXX XXXX 4444",
            "name": "Meena Kumari",
            "dob": "08/11/1994",
            "gender": "Female",
            "address": "45 Park Street, Indiranagar, Bengaluru 560038",
        },
    },
    {
        "id": "profile_02_pan",
        "document_type": "pan",
        "lines": [
            "SPECIMEN - NOT A REAL DOCUMENT",
            "INCOME TAX DEPARTMENT (SPECIMEN)",
            "Permanent Account Number Card",
            "AAAPK1234A",
            "Name: Meena Kumari",
            "Father's Name: Suresh Prasad",
            "Date of Birth: 08/11/1994",
        ],
        "expected": {
            "document_number": "XXXXXXXX4A",
            "name": "Meena Kumari",
            "father_name": "Suresh Prasad",
            "dob": "08/11/1994",
        },
    },
    {
        "id": "profile_03_voter_unsupported",
        "document_type": "not_supported_yet",
        "lines": [
            "SPECIMEN - NOT A REAL DOCUMENT",
            "ELECTION COMMISSION OF INDIA (SPECIMEN)",
            "Electoral Photo Identity Card",
            "EPIC: XYZ0000001",
            "Elector's Name: Priya Nair",
        ],
        "expected": {},
    },
]


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in ("arial.ttf", "DejaVuSans.ttf", "C:\\Windows\\Fonts\\arial.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_specimen_png(lines: list[str], width: int = 1100, height: int = 620) -> bytes:
    """Render a clean, watermarked SPECIMEN PNG image in memory."""
    img = Image.new("RGB", (width, height), color=(248, 250, 252))
    draw = ImageDraw.Draw(img)

    # Teal border (no government colors or emblems)
    draw.rectangle([(12, 12), (width - 12, height - 12)], outline=(15, 118, 110), width=4)
    # Header banner
    draw.rectangle([(16, 16), (width - 16, 84)], fill=(15, 23, 42))

    header_font = _load_font(28)
    body_font = _load_font(26)
    watermark_font = _load_font(72)

    # Subtle diagonal-ish SPECIMEN watermark in light grey
    draw.text((280, 260), "SPECIMEN", fill=(226, 232, 240), font=watermark_font)

    y = 36
    for idx, line in enumerate(lines):
        if idx == 0:
            draw.text((38, y), line, fill=(94, 234, 212), font=header_font)
            y = 118
        else:
            draw.text((48, y), line, fill=(15, 23, 42), font=body_font)
            y += 52

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_all_specimens(output_dir: Path = SPECIMEN_DIR) -> list[Path]:
    """Generate all SPECIMEN PNG fixtures onto disk for inspection/testing."""
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for item in SPECIMEN_PROFILES:
        out = output_dir / f"{item['id']}.png"
        out.write_bytes(render_specimen_png(item["lines"]))
        paths.append(out)
    return paths


if __name__ == "__main__":
    created = generate_all_specimens()
    print(f"Generated {len(created)} SPECIMEN fixtures in {SPECIMEN_DIR}")
