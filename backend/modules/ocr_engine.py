"""
OCR Engine Module — Extracts text from images and PDFs.

Strategy:
  - Primary engine: EasyOCR (pure Python, no system install needed)
  - Secondary engine: Tesseract (optional, requires system install)
  - PDF handling: pdf2image for conversion, then OCR on each page
  
The engine automatically detects what's available and uses the best option.
"""
import os
import sys
from pathlib import Path
from PIL import Image

# ─── Engine Availability Detection ───────────────────────

_easyocr_reader = None  # Lazy-loaded singleton (heavy init)


def _get_easyocr_reader():
    """Lazy-load EasyOCR reader (takes ~2-3 seconds on first call)."""
    global _easyocr_reader
    if _easyocr_reader is None:
        try:
            import easyocr
            _easyocr_reader = easyocr.Reader(
                ["en"],
                gpu=False,          # CPU mode for hackathon simplicity
                verbose=False,
            )
            print("[OCR] EasyOCR engine loaded successfully.")
        except ImportError:
            print("[OCR] WARNING: EasyOCR not installed.")
            _easyocr_reader = None
    return _easyocr_reader


def _is_tesseract_available() -> bool:
    """Check if Tesseract OCR is installed on the system."""
    try:
        import pytesseract
        # Try common Windows paths
        common_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ]
        for path in common_paths:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                return True
        # Try PATH
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


# ─── Core OCR Functions ──────────────────────────────────

def _ocr_with_easyocr(image_path: str) -> dict:
    """
    Extract text using EasyOCR.
    
    EasyOCR works directly on image files and returns bounding boxes
    with text and confidence scores.
    """
    reader = _get_easyocr_reader()
    if reader is None:
        return {"raw_text": "", "confidence": 0.0, "engine": "easyocr", "error": "EasyOCR not available"}

    try:
        # EasyOCR returns list of (bbox, text, confidence)
        results = reader.readtext(image_path)

        if not results:
            return {"raw_text": "", "confidence": 0.0, "engine": "easyocr"}

        # Combine all text blocks
        texts = []
        confidences = []

        for (bbox, text, conf) in results:
            # Filter pure noise (artifacts, micro-watermarks)
            if len(text.strip()) < 2 and float(conf) < 0.2:
                continue
            texts.append(text)
            confidences.append(float(conf))

        raw_text = "\n".join(texts)
        
        # Determine average confidence by weighting against text length
        # so long, highly-confident sentences aren't dragged down by tiny 5% 1-character artifacts
        if confidences:
            weighted_sum = sum(c * len(str(t).strip()) for t, c in zip(texts, confidences))
            total_len = sum(len(str(t).strip()) for t in texts)
            avg_confidence = weighted_sum / total_len if total_len > 0 else 0.0
        else:
            avg_confidence = 0.0

        return {
            "raw_text": raw_text,
            "confidence": round(avg_confidence, 4),
            "engine": "easyocr",
            "details": [
                {
                    "text": text, 
                    "confidence": round(float(conf), 4),
                    "bbox": [[int(coord[0]), int(coord[1])] for coord in bbox]
                }
                for (bbox, text, conf) in results
            ],
        }

    except Exception as e:
        return {
            "raw_text": "",
            "confidence": 0.0,
            "engine": "easyocr",
            "error": str(e),
        }


def _ocr_with_tesseract(image_path: str) -> dict:
    """
    Extract text using Tesseract OCR.
    
    Tesseract works on image files and returns plain text
    along with detailed confidence data.
    """
    try:
        import pytesseract
        from PIL import Image

        img = Image.open(image_path)

        # Get text with confidence data
        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)

        texts = []
        confidences = []

        for i, text in enumerate(data["text"]):
            conf = int(data["conf"][i])
            if conf > 0 and text.strip():  # Filter out empty/low-confidence entries
                if len(text.strip()) < 2 and (conf / 100.0) < 0.2:
                    continue
                texts.append(text)
                confidences.append(conf / 100.0)  # Normalize to 0-1

        raw_text = " ".join(texts)
        
        if confidences:
            weighted_sum = sum(c * len(str(t).strip()) for t, c in zip(texts, confidences))
            total_len = sum(len(str(t).strip()) for t in texts)
            avg_confidence = weighted_sum / total_len if total_len > 0 else 0.0
        else:
            avg_confidence = 0.0

        return {
            "raw_text": raw_text,
            "confidence": round(avg_confidence, 4),
            "engine": "tesseract",
        }

    except Exception as e:
        return {
            "raw_text": "",
            "confidence": 0.0,
            "engine": "tesseract",
            "error": str(e),
        }


# ─── Image Preprocessing ────────────────────────────────

def _preprocess_image(image_path: str) -> str:
    """
    Preprocess image to improve OCR accuracy.
    
    Steps:
      1. Convert to grayscale
      2. Increase contrast
      3. Resize if too small
      4. Save preprocessed version
    
    Returns path to preprocessed image.
    """
    try:
        from PIL import ImageEnhance, ImageFilter

        img = Image.open(image_path)

        # Convert to RGB if needed (handles RGBA, P mode, etc.)
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")

        # Convert to grayscale
        gray = img.convert("L")

        # Increase contrast
        enhancer = ImageEnhance.Contrast(gray)
        gray = enhancer.enhance(1.8)

        # Sharpen slightly
        gray = gray.filter(ImageFilter.SHARPEN)

        # Resize if too small (OCR works better with larger images)
        width, height = gray.size
        if width < 1000:
            scale = 1000 / width
            new_width = int(width * scale)
            new_height = int(height * scale)
            gray = gray.resize((new_width, new_height), Image.LANCZOS)

        # Save preprocessed image next to original
        base, ext = os.path.splitext(image_path)
        preprocessed_path = f"{base}_preprocessed{ext}"
        gray.save(preprocessed_path)

        return preprocessed_path

    except Exception as e:
        print(f"[OCR] Preprocessing failed: {e}, using original image.")
        return image_path


# ─── PDF Handling ────────────────────────────────────────

def _pdf_to_images(pdf_path: str) -> list:
    """
    Convert a PDF to a list of image file paths.
    
    Uses pdf2image (requires poppler) or falls back to a 
    simpler Pillow-based approach for single-page PDFs.
    """
    images = []

    try:
        from pdf2image import convert_from_path

        # Try pdf2image (needs poppler installed)
        pil_images = convert_from_path(pdf_path, dpi=300)
        base_dir = os.path.dirname(pdf_path)
        base_name = Path(pdf_path).stem

        for i, pil_img in enumerate(pil_images):
            img_path = os.path.join(base_dir, f"{base_name}_page_{i + 1}.png")
            pil_img.save(img_path, "PNG")
            images.append(img_path)

        return images

    except Exception as e:
        print(f"[OCR] pdf2image failed ({e}), trying fallback...")

    # Fallback: try opening with Pillow directly (works for some PDFs)
    try:
        img = Image.open(pdf_path)
        img_path = pdf_path.replace(".pdf", "_page_1.png")
        img.save(img_path, "PNG")
        images.append(img_path)
    except Exception:
        print(f"[OCR] Could not convert PDF. Consider installing poppler.")
        print(f"       Download: https://github.com/oschwartz10612/poppler-windows/releases")

    return images


# ─── Main Extract Function ──────────────────────────────

def extract_text(file_path: str, engine: str = "auto") -> dict:
    """
    Extract text from a document file (image or PDF).
    
    This is the main entry point for the OCR module.
    
    Args:
        file_path: Path to the uploaded file (image or PDF)
        engine: OCR engine to use:
                - "auto"      → tries EasyOCR first, falls back to Tesseract
                - "easyocr"   → EasyOCR only
                - "tesseract" → Tesseract only
                - "both"      → runs both and returns the better result
    
    Returns:
        dict with keys:
          - raw_text:   Extracted text as a string
          - confidence: Average confidence score (0.0 to 1.0)
          - engine:     Which engine produced the result
          - error:      Error message (if any)
    """
    if not os.path.exists(file_path):
        return {
            "raw_text": "",
            "confidence": 0.0,
            "engine": "none",
            "error": f"File not found: {file_path}",
        }

    file_ext = Path(file_path).suffix.lower()

    # ── Handle PDFs ──
    if file_ext == ".pdf":
        page_images = _pdf_to_images(file_path)
        if not page_images:
            return {
                "raw_text": "",
                "confidence": 0.0,
                "engine": engine,
                "error": "Could not convert PDF to images.",
            }

        # OCR each page and combine
        all_texts = []
        all_confidences = []

        for page_img in page_images:
            result = _extract_from_image(page_img, engine)
            if result["raw_text"]:
                all_texts.append(result["raw_text"])
                all_confidences.append(result["confidence"])
            # Clean up temporary page images
            try:
                os.remove(page_img)
            except OSError:
                pass

        combined_text = "\n\n--- Page Break ---\n\n".join(all_texts)
        avg_conf = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0

        return {
            "raw_text": combined_text,
            "confidence": round(avg_conf, 4),
            "engine": result.get("engine", engine),
            "pages": len(page_images),
        }

    # ── Handle Images ──
    elif file_ext in {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}:
        return _extract_from_image(file_path, engine)

    else:
        return {
            "raw_text": "",
            "confidence": 0.0,
            "engine": "none",
            "error": f"Unsupported file type: {file_ext}",
        }


def _extract_from_image(image_path: str, engine: str = "auto") -> dict:
    """
    Extract text from a single image using the specified engine.
    """
    # Preprocess the image for better OCR results
    preprocessed_path = _preprocess_image(image_path)

    result = None

    if engine == "auto":
        # Try EasyOCR first (more accurate for many document types)
        result = _ocr_with_easyocr(preprocessed_path)
        if not result["raw_text"] and _is_tesseract_available():
            result = _ocr_with_tesseract(preprocessed_path)

    elif engine == "easyocr":
        result = _ocr_with_easyocr(preprocessed_path)

    elif engine == "tesseract":
        if _is_tesseract_available():
            result = _ocr_with_tesseract(preprocessed_path)
        else:
            result = {
                "raw_text": "",
                "confidence": 0.0,
                "engine": "tesseract",
                "error": "Tesseract not installed.",
            }

    elif engine == "both":
        easy_result = _ocr_with_easyocr(preprocessed_path)
        tess_result = _ocr_with_tesseract(preprocessed_path) if _is_tesseract_available() else None

        # Pick the one with higher confidence
        if tess_result and tess_result["confidence"] > easy_result["confidence"]:
            result = tess_result
        else:
            result = easy_result

    else:
        result = {
            "raw_text": "",
            "confidence": 0.0,
            "engine": "none",
            "error": f"Unknown engine: {engine}",
        }

    # Clean up preprocessed file
    if preprocessed_path != image_path:
        try:
            os.remove(preprocessed_path)
        except OSError:
            pass

    return result


# ─── CLI Testing ─────────────────────────────────────────

if __name__ == "__main__":
    """Quick test: python -m modules.ocr_engine <image_path>"""
    if len(sys.argv) < 2:
        print("Usage: python ocr_engine.py <image_path>")
        print("Testing with sample documents...")

        # Auto-test with sample docs
        sample_dir = Path(__file__).resolve().parent.parent.parent / "data" / "sample_docs"
        samples = list(sample_dir.glob("*.png"))

        if not samples:
            print("No sample documents found. Run generate_samples.py first.")
            sys.exit(1)

        for sample in samples:
            print(f"\n{'='*60}")
            print(f"File: {sample.name}")
            print(f"{'='*60}")
            result = extract_text(str(sample))
            print(f"Engine: {result['engine']}")
            print(f"Confidence: {result['confidence']:.2%}")
            print(f"Text:\n{result['raw_text'][:500]}")
            if "error" in result:
                print(f"Error: {result['error']}")
    else:
        file_path = sys.argv[1]
        result = extract_text(file_path)
        print(f"Engine: {result['engine']}")
        print(f"Confidence: {result['confidence']:.2%}")
        print(f"Text:\n{result['raw_text']}")
