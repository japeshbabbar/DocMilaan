"""Local in-memory OCR engine for DocMilaan.

Processes image and PDF bytes strictly in memory without saving files to disk
or calling any third-party API.
"""
from __future__ import annotations

import io
import logging
from typing import Any

from PIL import Image, ImageOps

logger = logging.getLogger("docmilaan.ocr")

_easyocr_reader: Any = None


def _get_easyocr_reader() -> Any:
    """Lazy-load EasyOCR CPU reader once."""
    global _easyocr_reader
    if _easyocr_reader is None:
        try:
            import easyocr

            _easyocr_reader = easyocr.Reader(["en"], gpu=False, verbose=False)
            logger.info("Local EasyOCR reader initialized")
        except Exception:
            logger.warning("EasyOCR unavailable")
            _easyocr_reader = False
    return _easyocr_reader or None


def _tesseract_available() -> bool:
    try:
        import pytesseract

        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def _preprocess_image(image: Image.Image) -> Image.Image:
    """Basic in-memory preprocessing for clearer OCR."""
    rgb = ImageOps.exif_transpose(image).convert("RGB")
    # Upscale small images moderately so OCR reads small text better
    width, height = rgb.size
    if max(width, height) < 1000:
        scale = 2 if max(width, height) < 600 else 1.5
        rgb = rgb.resize((int(width * scale), int(height * scale)), Image.Resampling.LANCZOS)
    return rgb


def _image_from_pdf_bytes(raw_bytes: bytes, max_pages: int = 2) -> list[Image.Image]:
    """Render PDF pages in memory using pypdfium2 when installed."""
    try:
        import pypdfium2 as pdfium
    except ImportError as exc:
        raise RuntimeError(
            "PDF processing requires pypdfium2 to be installed. Please upload a PNG or JPEG image."
        ) from exc

    doc = pdfium.PdfDocument(raw_bytes)
    images: list[Image.Image] = []
    try:
        page_count = min(len(doc), max_pages)
        for index in range(page_count):
            page = doc[index]
            bitmap = page.render(scale=2.0)
            images.append(bitmap.to_pil().convert("RGB"))
            page.close()
    finally:
        doc.close()
    return images


def _run_easyocr_on_image(image: Image.Image) -> tuple[str, float]:
    reader = _get_easyocr_reader()
    if reader is None:
        return "", 0.0

    import numpy as np

    arr = np.asarray(image)
    results = reader.readtext(arr, detail=1, paragraph=False)
    if not results:
        return "", 0.0

    # Group text detections into approximate horizontal lines using vertical center.
    items: list[tuple[float, float, str, float]] = []
    for bbox, text, conf in results:
        cleaned = str(text).strip()
        if not cleaned:
            continue
        ys = [pt[1] for pt in bbox]
        xs = [pt[0] for pt in bbox]
        y_center = sum(ys) / len(ys)
        x_left = min(xs)
        height = max(max(ys) - min(ys), 10.0)
        items.append((y_center, x_left, cleaned, float(conf), height))  # type: ignore[misc]

    if not items:
        return "", 0.0

    items.sort(key=lambda t: (t[0], t[1]))
    lines: list[list[tuple[float, float, str, float, float]]] = []
    for item in items:
        y_center, _, _, _, height = item  # type: ignore[misc]
        if not lines:
            lines.append([item])  # type: ignore[arg-type]
            continue
        prev_y = sum(x[0] for x in lines[-1]) / len(lines[-1])
        tol = max(height, lines[-1][0][4]) * 0.6
        if abs(y_center - prev_y) <= tol:
            lines[-1].append(item)  # type: ignore[arg-type]
        else:
            lines.append([item])  # type: ignore[arg-type]

    line_texts: list[str] = []
    weighted_conf = 0.0
    total_chars = 0
    for line in lines:
        line.sort(key=lambda t: t[1])
        joined = " ".join(t[2] for t in line)
        line_texts.append(joined)
        for t in line:
            weighted_conf += t[3] * len(t[2])
            total_chars += len(t[2])

    avg_conf = (weighted_conf / total_chars) if total_chars else 0.0
    return "\n".join(line_texts), round(avg_conf, 4)


def _run_tesseract_on_image(image: Image.Image) -> tuple[str, float]:
    import pytesseract

    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    words: list[str] = []
    confs: list[float] = []
    for text, conf in zip(data.get("text", []), data.get("conf", [])):
        cleaned = str(text).strip()
        try:
            c = int(conf)
        except ValueError:
            c = -1
        if cleaned and c > 0:
            words.append(cleaned)
            confs.append(c / 100.0)
    raw = pytesseract.image_to_string(image)
    avg = (sum(confs) / len(confs)) if confs else 0.0
    return raw.strip(), round(avg, 4)


def extract_text_from_bytes(raw_bytes: bytes, mime_type: str) -> dict[str, Any]:
    """Extract text locally from image or PDF bytes without writing to disk.

    Returns:
        dict with keys: raw_text, confidence, engine, pages, error (optional)
    """
    if mime_type == "application/pdf":
        try:
            pages = _image_from_pdf_bytes(raw_bytes)
        except RuntimeError as exc:
            return {
                "raw_text": "",
                "confidence": 0.0,
                "engine": "none",
                "pages": 0,
                "error": str(exc),
            }
    else:
        with Image.open(io.BytesIO(raw_bytes)) as opened:
            pages = [_preprocess_image(opened)]

    if not pages:
        return {"raw_text": "", "confidence": 0.0, "engine": "none", "pages": 0, "error": "No pages found."}

    page_texts: list[str] = []
    page_confs: list[float] = []
    engine_used = "none"

    for page in pages:
        processed = _preprocess_image(page) if mime_type == "application/pdf" else page
        text, conf = _run_easyocr_on_image(processed)
        if text:
            engine_used = "easyocr"
        elif _tesseract_available():
            text, conf = _run_tesseract_on_image(processed)
            if text:
                engine_used = "tesseract"
        if text:
            page_texts.append(text)
            page_confs.append(conf)

    combined = "\n\n".join(page_texts)
    avg_conf = round(sum(page_confs) / len(page_confs), 4) if page_confs else 0.0
    return {
        "raw_text": combined,
        "confidence": avg_conf,
        "engine": engine_used,
        "pages": len(pages),
    }
