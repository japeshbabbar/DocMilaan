"""
RECTIF-AI — FastAPI Main Application
AI-Powered Document Verification & Correction Platform
"""
import uuid
import os
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
from typing import List

from config import UPLOAD_DIR
from database import (init_db, insert_document, get_session_documents,
                      get_session_flags, save_report, get_report, get_all_sessions)
from utils.file_handler import validate_file, save_uploaded_file, get_file_type
from modules.ocr_engine import extract_text
from modules.classifier import classify_document
from modules.extractor import extract_fields
from modules.validator import validate_documents
from modules.reporter import generate_report

# ─── Initialize App ──────────────────────────────────────
app = FastAPI(
    title="RECTIF-AI — Document Verification & Correction Platform",
    description="AI-Powered Document Verification, Fraud Detection & Correction Guidance",
    version="3.0.0",
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup is handled in start_background_tasks# ─── API Endpoints ────────────────────────────────────────

@app.post("/api/session/create")
def create_session():
    """Create a new verification session."""
    session_id = uuid.uuid4().hex[:12]
    return {"session_id": session_id}


@app.post("/api/upload/{session_id}")
async def upload_document(session_id: str, file: UploadFile = File(...)):
    """Upload a single document to a session."""
    # Read file content
    content = await file.read()
    file_size = len(content)
    
    # Validate file
    is_valid, error_msg = validate_file(file.filename, file_size)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # Save file
    file_path = save_uploaded_file(content, file.filename, session_id)
    file_type = get_file_type(file.filename)
    
    # Insert into database
    doc_id = insert_document(
        session_id=session_id,
        filename=file.filename,
        file_path=file_path,
        file_type=file_type,
        file_size=file_size,
    )
    
    return {
        "id": doc_id,
        "filename": file.filename,
        "file_type": file_type,
        "file_size": file_size,
        "status": "uploaded",
        "message": f"Document '{file.filename}' uploaded successfully.",
    }


@app.post("/api/upload-multiple/{session_id}")
async def upload_multiple(session_id: str, files: List[UploadFile] = File(...)):
    """Upload multiple documents to a session."""
    results = []
    for file in files:
        content = await file.read()
        file_size = len(content)
        
        is_valid, error_msg = validate_file(file.filename, file_size)
        if not is_valid:
            results.append({"filename": file.filename, "status": "error", "error": error_msg})
            continue
        
        file_path = save_uploaded_file(content, file.filename, session_id)
        file_type = get_file_type(file.filename)
        doc_id = insert_document(session_id, file.filename, file_path, file_type, file_size)
        
        results.append({
            "id": doc_id,
            "filename": file.filename,
            "file_type": file_type,
            "status": "uploaded",
        })
    
    return {
        "session_id": session_id,
        "total_uploaded": sum(1 for r in results if r["status"] == "uploaded"),
        "total_errors": sum(1 for r in results if r["status"] == "error"),
        "results": results,
    }


@app.get("/api/session/{session_id}/documents")
def get_documents(session_id: str):
    """Get all documents in a session."""
    docs = get_session_documents(session_id)
    return {"session_id": session_id, "documents": docs}


@app.post("/api/verify/{session_id}")
def verify_session(session_id: str):
    """
    Run the full verification pipeline on all documents in a session.
    Pipeline: OCR → Classify → Extract → Validate → Report
    """
    from modules.verify_pipeline import run_verification

    documents = get_session_documents(session_id)
    if not documents:
        raise HTTPException(status_code=404, detail="No documents found for this session.")
    
    file_paths = [doc["file_path"] for doc in documents]
    
    # Run the master pipeline
    report = run_verification(session_id, file_paths)
    
    return report


@app.get("/api/sessions")
def list_sessions():
    """Get all past verification sessions for the dashboard."""
    sessions = get_all_sessions()
    return {"sessions": sessions}


@app.get("/api/session/{session_id}/report")
def get_session_report(session_id: str):
    """Retrieve a stored verification report for a session."""
    report = get_report(session_id)
    if not report:
        raise HTTPException(status_code=404, detail="No report found for this session.")
    return report.get("report_data", {})


@app.get("/api/report/{session_id}/pdf")
def download_pdf_report(session_id: str):
    """Generate and download a PDF verification report."""
    report = get_report(session_id)
    if not report:
        raise HTTPException(status_code=404, detail="No report found for this session.")

    report_data = report.get("report_data", {})

    from modules.pdf_generator import generate_pdf
    pdf_path = generate_pdf(report_data)

    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=500, detail="PDF generation failed.")

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"RegistryAI_Report_{session_id}.pdf",
    )


# ─── FR-3: Manual override endpoint ──────────────────────
from pydantic import BaseModel
class OverrideRequest(BaseModel):
    document_type: str

@app.post("/api/document/{doc_id}/override_classification")
def override_classification(doc_id: int, request: OverrideRequest):
    """Allow officer to manually override an incorrect classification."""
    from database import get_connection
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE classifications SET document_type = ?, confidence = 1.0 WHERE document_id = ?",
        (request.document_type, doc_id)
    )
    conn.commit()
    conn.close()
    return {"status": "success", "message": f"Document {doc_id} classified as {request.document_type}"}


# ─── NFR Background Cleanup Task ─────────────────────────
import asyncio

async def auto_delete_old_documents():
    """Background task to delete documents older than 24 hours per Privacy NFR."""
    from database import get_expired_documents, delete_document_record
    while True:
        try:
            expired_docs = get_expired_documents(hours=24)
            for doc in expired_docs:
                file_path = doc["file_path"]
                doc_id = doc["id"]
                if os.path.exists(file_path):
                    try:
                        os.remove(file_path)
                    except Exception as e:
                        print(f"Failed to delete file {file_path}: {e}")
                delete_document_record(doc_id)
            if expired_docs:
                print(f"[CLEANUP] Deleted {len(expired_docs)} expired documents.")
        except Exception as e:
            print(f"[CLEANUP ERROR] {e}")
        # Run check every hour
        await asyncio.sleep(3600)

@app.on_event("startup")
async def start_background_tasks():
    init_db()
    asyncio.create_task(auto_delete_old_documents())


# ─── Chatbot Endpoint ───────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    language: str = "en"

@app.post("/api/chat")
def chat_endpoint(request: ChatRequest):
    """Chat with the RECTIF-AI assistant powered by Gemini."""
    from modules.chatbot import chat
    session_context = None
    if request.session_id:
        report = get_report(request.session_id)
        if report:
            session_context = report.get("report_data", {})
    result = chat(request.message, session_context, request.language)
    return result


# ─── Correction Tracking Endpoints ───────────────────────
class TrackingCreate(BaseModel):
    session_id: str
    document_type: str
    field: str
    portal_used: str = None
    application_number: str = None
    notes: str = None

class TrackingUpdate(BaseModel):
    correction_status: str
    application_number: str = None
    notes: str = None

@app.post("/api/tracking/create")
def create_tracking(request: TrackingCreate):
    """Log a new correction submission."""
    from database import get_connection
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO correction_tracking 
           (session_id, document_type, field, correction_status, portal_used, application_number, notes)
           VALUES (?, ?, ?, 'submitted', ?, ?, ?)""",
        (request.session_id, request.document_type, request.field,
         request.portal_used, request.application_number, request.notes)
    )
    conn.commit()
    track_id = cursor.lastrowid
    conn.close()
    return {"status": "success", "tracking_id": track_id}

@app.get("/api/tracking/{session_id}")
def get_tracking(session_id: str):
    """Get all tracked corrections for a session."""
    from database import get_connection
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM correction_tracking WHERE session_id = ? ORDER BY updated_at DESC", (session_id,))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"tracking": rows}

@app.put("/api/tracking/{track_id}")
def update_tracking(track_id: int, request: TrackingUpdate):
    """Update correction status."""
    from database import get_connection
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """UPDATE correction_tracking 
           SET correction_status = ?, application_number = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ?""",
        (request.correction_status, request.application_number, request.notes, track_id)
    )
    conn.commit()
    conn.close()
    return {"status": "success"}


# ─── Correction Guidance Endpoint ────────────────────────
@app.get("/api/correction-guide/{doc_type}/{field}")
def correction_guide(doc_type: str, field: str):
    """Get official correction guidance for a document field."""
    from modules.correction_guide import get_correction_guidance
    return get_correction_guidance(doc_type, field)


# ─── Delhi Government Guidelines Endpoint ────────────────
@app.get("/api/delhi-guidelines")
def get_delhi_guidelines():
    """Serve the official Delhi Government registration guidelines."""
    import json
    guidelines_path = os.path.join(os.path.dirname(__file__), "data", "delhi_govt_guidelines.json")
    try:
        with open(guidelines_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Delhi guidelines file not found")


# Mount the static frontend directory (must be AFTER API routes)
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
else:
    @app.get("/")
    def root():
        return {"message": "RECTIF-AI API is running, but frontend folder was not found."}

# ─── Run the server ──────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
