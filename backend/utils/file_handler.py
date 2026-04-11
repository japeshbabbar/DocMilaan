"""
File Handler Utilities — Handles file uploads, validation, and storage.
"""
import os
import uuid
from pathlib import Path
from config import UPLOAD_DIR, ALLOWED_EXTENSIONS, MAX_FILE_SIZE_MB


def validate_file(filename: str, file_size: int) -> tuple[bool, str]:
    """
    Validate an uploaded file's extension and size.
    
    Returns:
        (is_valid, error_message)
    """
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"File type '{ext}' not allowed. Allowed: {ALLOWED_EXTENSIONS}"
    
    max_bytes = MAX_FILE_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        return False, f"File too large ({file_size / 1024 / 1024:.1f}MB). Max: {MAX_FILE_SIZE_MB}MB"
    
    return True, ""


def save_uploaded_file(file_content: bytes, original_filename: str,
                       session_id: str) -> str:
    """
    Save an uploaded file to disk with a unique name.
    
    Returns:
        The full path to the saved file.
    """
    # Create session folder
    session_dir = UPLOAD_DIR / session_id
    session_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filename to prevent collisions
    ext = Path(original_filename).suffix.lower()
    unique_name = f"{uuid.uuid4().hex[:8]}_{original_filename}"
    save_path = session_dir / unique_name
    
    with open(save_path, "wb") as f:
        f.write(file_content)
    
    return str(save_path)


def get_file_type(filename: str) -> str:
    """Get the file type category from extension."""
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return "pdf"
    elif ext in {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}:
        return "image"
    return "unknown"
