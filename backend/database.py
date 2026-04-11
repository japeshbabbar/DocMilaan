"""
SQLite database setup and operations for RECTIF-AI.
"""
import sqlite3
import json
from datetime import datetime
from config import DATABASE_PATH


def get_connection():
    """Get a database connection with row_factory enabled."""
    conn = sqlite3.connect(str(DATABASE_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database tables."""
    conn = get_connection()
    cursor = conn.cursor()

    # Documents table — stores uploaded file metadata
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_type TEXT,
            file_size INTEGER,
            status TEXT DEFAULT 'uploaded',
            uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # OCR Results table — stores extracted text
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ocr_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            raw_text TEXT,
            confidence REAL,
            ocr_engine TEXT,
            processed_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (document_id) REFERENCES documents(id)
        )
    """)

    # Classification table — stores document type predictions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS classifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            document_type TEXT,
            confidence REAL,
            keywords_found TEXT,
            classified_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (document_id) REFERENCES documents(id)
        )
    """)

    # Extracted data table — stores structured key-value fields
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS extracted_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            document_type TEXT,
            fields_json TEXT,
            missing_fields_json TEXT,
            extracted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (document_id) REFERENCES documents(id)
        )
    """)

    # Validation flags table — stores issues found
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS validation_flags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            document_id INTEGER,
            flag_type TEXT,
            severity TEXT,
            field TEXT,
            message TEXT,
            documents_involved TEXT,
            flagged_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (document_id) REFERENCES documents(id)
        )
    """)

    # Verification reports table — stores final reports
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT UNIQUE NOT NULL,
            total_documents INTEGER,
            overall_status TEXT,
            confidence_score REAL,
            report_json TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Correction tracking table — tracks user correction submissions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS correction_tracking (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            document_type TEXT NOT NULL,
            field TEXT NOT NULL,
            correction_status TEXT DEFAULT 'not_started',
            portal_used TEXT,
            application_number TEXT,
            submitted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            notes TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()
    print("[SUCCESS] RECTIF-AI Database initialized successfully.")


# ─── CRUD Operations ──────────────────────────────────────

def insert_document(session_id: str, filename: str, file_path: str,
                    file_type: str, file_size: int) -> int:
    """Insert a document record and return its ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO documents (session_id, filename, file_path, file_type, file_size)
           VALUES (?, ?, ?, ?, ?)""",
        (session_id, filename, file_path, file_type, file_size)
    )
    doc_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return doc_id


def insert_ocr_result(document_id: int, raw_text: str,
                      confidence: float, ocr_engine: str):
    """Store OCR extraction result."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO ocr_results (document_id, raw_text, confidence, ocr_engine)
           VALUES (?, ?, ?, ?)""",
        (document_id, raw_text, confidence, ocr_engine)
    )
    conn.commit()
    conn.close()


def insert_classification(document_id: int, document_type: str,
                          confidence: float, keywords: list):
    """Store classification result."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO classifications (document_id, document_type, confidence, keywords_found)
           VALUES (?, ?, ?, ?)""",
        (document_id, document_type, confidence, json.dumps(keywords))
    )
    conn.commit()
    conn.close()


def insert_extracted_data(document_id: int, document_type: str,
                          fields: dict, missing_fields: list):
    """Store extracted structured data."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO extracted_data (document_id, document_type, fields_json, missing_fields_json)
           VALUES (?, ?, ?, ?)""",
        (document_id, document_type, json.dumps(fields), json.dumps(missing_fields))
    )
    conn.commit()
    conn.close()


def insert_flag(session_id: str, document_id: int, flag_type: str,
                severity: str, field: str, message: str, docs_involved: list):
    """Store a validation flag."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO validation_flags 
           (session_id, document_id, flag_type, severity, field, message, documents_involved)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (session_id, document_id, flag_type, severity, field, message, json.dumps(docs_involved))
    )
    conn.commit()
    conn.close()


def get_session_documents(session_id: str) -> list:
    """Get all documents for a session."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM documents WHERE session_id = ?", (session_id,))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows


def get_session_flags(session_id: str) -> list:
    """Get all flags for a session."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM validation_flags WHERE session_id = ?", (session_id,))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows


def save_report(session_id: str, total_documents: int, overall_status: str,
                confidence_score: float, report_json: str):
    """Save or update a verification report for a session."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT OR REPLACE INTO reports 
           (session_id, total_documents, overall_status, confidence_score, report_json)
           VALUES (?, ?, ?, ?, ?)""",
        (session_id, total_documents, overall_status, confidence_score, report_json)
    )
    conn.commit()
    conn.close()


def get_report(session_id: str) -> dict | None:
    """Retrieve a stored verification report."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM reports WHERE session_id = ?", (session_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        result = dict(row)
        if result.get("report_json"):
            result["report_data"] = json.loads(result["report_json"])
        return result
    return None


def get_all_sessions() -> list:
    """Get all verification sessions with their status for the dashboard."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            d.session_id,
            COUNT(d.id) as total_documents,
            MIN(d.uploaded_at) as created_at,
            r.overall_status,
            r.confidence_score
        FROM documents d
        LEFT JOIN reports r ON d.session_id = r.session_id
        GROUP BY d.session_id
        ORDER BY MIN(d.uploaded_at) DESC
        LIMIT 50
    """)
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows


def get_expired_documents(hours: int = 24) -> list:
    """Retrieve documents older than X hours for auto-deletion."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, file_path FROM documents 
        WHERE uploaded_at < datetime('now', ?)
    """, (f'-{hours} hours',))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows

def delete_document_record(doc_id: int):
    """Delete a document record entirely."""
    conn = get_connection()
    cursor = conn.cursor()
    # Cascade delete is handled if PRAGMA foreign_keys = ON is set, but let's be explicitly safe
    cursor.execute("DELETE FROM ocr_results WHERE document_id = ?", (doc_id,))
    cursor.execute("DELETE FROM classifications WHERE document_id = ?", (doc_id,))
    cursor.execute("DELETE FROM extracted_data WHERE document_id = ?", (doc_id,))
    cursor.execute("DELETE FROM validation_flags WHERE document_id = ?", (doc_id,))
    cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    conn.commit()
    conn.close()

# Run initialization when imported
if __name__ == "__main__":
    init_db()
