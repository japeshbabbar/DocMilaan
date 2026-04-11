# RegistryAI: AI-Powered Document Verification System
## Project Analysis & Detailed Documentation

### 1. Project Mission & Overview
**RegistryAI** is a specialized AI-powered platform designed to automate the document verification process for property registration in India. The system replaces the slow, error-prone manual checking of legal documents with a high-speed, automated pipeline that detects fraud, inconsistencies, and missing information — processing a full document batch in under 5 seconds.

### 2. The Problem Statement
Property transactions in India involve a multitude of documents (Aadhaar, PAN, Sale Deeds, Tax Receipts, etc.). Manual verification by officials is:
- **Time-Consuming:** Processing a single application can take hours.
- **Prone to Human Error:** Inconsistencies in names or numbers are easily missed.
- **Vulnerable to Fraud:** Forged documents can be difficult to spot without cross-referencing multiple data points.
- **Lacking Audit Trail:** No systematic record of verification decisions for accountability.

### 3. System Architecture

#### A. Frontend (The User Interface)
- **Tech Stack:** Vanilla HTML5, CSS3, and JavaScript.
- **Design Philosophy:** Modern, premium "Glassmorphic" aesthetic with a dark-themed monitoring layout.
- **Key Features:**
    - **Dynamic Upload Zone:** Supports drag-and-drop for multiple files (PDF, PNG, JPG, TIFF, BMP).
    - **Real-time Pipeline Tracking:** A step-by-step progress bar visualizes the (Upload → Process → Verify → Report) stages.
    - **Interactive Dashboard:** Displays extracted data, confidence scores, and validation flags per document.
    - **Processing Time Badge:** Shows exactly how fast the AI pipeline processes documents.
    - **PDF Report Download:** One-click download button generates a branded verification report.
    - **Session History:** Clickable list of past verification sessions with status indicators.
    - **New Session Reset:** Quick-start button to begin a fresh verification without reloading.
    - **Document Checklist:** Interactive checklist tracking which required document types have been uploaded.

#### B. Backend (The Processing Engine)
- **Tech Stack:** Python 3.10+, FastAPI (Asynchronous Framework), Uvicorn.
- **Database:** SQLite (Local, zero-config) for privacy and speed.
- **Structure:** Modular design with separate handlers for OCR, Classification, Extraction, Validation, Reporting, and PDF Generation.

### 4. The AI Document Pipeline
The core of RegistryAI is its 5-stage processing pipeline:

#### Stage 1: Intelligent OCR (Optical Character Recognition)
Located in `backend/modules/ocr_engine.py`, this module:
- Converts PDFs to high-resolution images.
- Applies **Image Preprocessing**: Converts to grayscale, enhances contrast, and sharpens text to improve accuracy.
- Uses **EasyOCR** (Primary) and **Tesseract** (Fallback) to extract raw text content.
- Smart OCR text cleaning that fixes contextual character errors without destroying numeric data.

#### Stage 2: Contextual Classification
Located in `backend/modules/classifier.py`, this stage:
- Analyzes the raw text for specific legal keywords using weighted scoring.
- Identifies **8 document types**: Aadhaar, PAN Card, Sale Deed, Encumbrance Certificate, Property Tax Receipt, Passport, Voter ID, Khata Certificate.
- Uses regex ID pattern matching (e.g., Aadhaar format `XXXX XXXX XXXX`, PAN format `ABCDE1234F`).
- Assigns a confidence score to the classification.

#### Stage 3: Structured Data Extraction
Located in `backend/modules/extractor.py`, this stage deploys **8 specialized extractors**:

| Document Type | Fields Extracted |
| :--- | :--- |
| Aadhaar Card | Name, Aadhaar Number, DOB, Gender, Address |
| PAN Card | Name, PAN Number, DOB, Father's Name |
| Sale Deed | Buyer Name, Seller Name, Property Address, Sale Amount, Date |
| Encumbrance Certificate | Owner Name, Property Description, Period, Status |
| Property Tax Receipt | Owner Name, Property ID, Amount, Period, Payment Date |
| Passport | Name, Passport Number, DOB, Nationality, Address |
| Voter ID | Name, Voter ID Number, DOB, Address, Father's Name |
| Khata Certificate | Owner Name, Property Number, Address, Area |

Each extractor uses targeted regex heuristics and keyword-anchor matching to locate critical data points. Missing required fields are tracked and reported.

#### Stage 4: Cross-Document Validation Engine
Located in `backend/modules/validator.py`, this is the "intelligence" of the system. It performs **6 types of cross-checks**:

1. **Missing Field Detection (Single-Doc):** Flags any required fields that OCR/extraction couldn't find.
2. **Identity Name Matching (Cross-Doc):** Uses fuzzy string matching to ensure name consistency across all documents (e.g., "Rajesh Kumar" on Aadhaar matches "Rajesh K." on Sale Deed).
3. **DOB Consistency (Cross-Doc):** Verifies Date of Birth matches across Aadhaar, PAN, Passport, and Voter ID.
4. **Sale Deed Buyer/Seller Verification:** Confirms the identity document holder is actually the buyer or seller named on the Sale Deed.
5. **Owner Name Cross-Check:** Validates property documents (Encumbrance, Property Tax, Khata) list the same owner as the identity documents.
6. **Encumbrance Status Warning:** Flags encumbrance certificates that indicate existing liens or mortgages as critical issues.

#### Stage 5: Reporting & Decision Output
Located in `backend/modules/reporter.py` and `backend/modules/pdf_generator.py`:
- Calculates a mathematical **Verification Score** (0-100%) by combining OCR confidence with flag severity penalties.
- Determines final status: `APPROVED` (score ≥ 80, no critical flags), `REVIEW_REQUIRED` (medium issues detected), or `REJECTED` (critical fraud flags).
- **Persists reports to the database** for future retrieval and audit trail.
- **Generates branded PDF reports** with document details, flag tables, verdict, and audit information.

### 5. API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/session/create` | Create a new verification session |
| `POST` | `/api/upload-multiple/{session_id}` | Upload multiple documents to a session |
| `POST` | `/api/verify/{session_id}` | Run the full 5-stage verification pipeline |
| `GET` | `/api/sessions` | List all past verification sessions |
| `GET` | `/api/session/{session_id}/report` | Retrieve stored JSON report |
| `GET` | `/api/report/{session_id}/pdf` | Download branded PDF verification report |

### 6. Data Schema & Persistence
The system uses a robust SQLite schema:
- `documents`: Metadata about uploaded files (filename, path, type, size, timestamps).
- `ocr_results`: Raw text output and OCR engine confidence scores.
- `classifications`: Predicted document types with confidence levels.
- `extracted_data`: Structured key-value field pairs (JSON format).
- `validation_flags`: Specific issues found during cross-checks with severity levels.
- `reports`: Final session summaries with JSON report data and overall status.

### 7. Technical Innovations
1. **Privacy-First:** All processing is done locally; no sensitive legal documents are sent to external cloud APIs.
2. **Hybrid OCR:** Combines the deep-learning power of EasyOCR with the speed of Tesseract.
3. **Fuzzy Logic Validation:** Accounts for common transcription errors or variations in Indian name formatting.
4. **Smart OCR Cleaning:** Context-aware character replacement that fixes OCR errors without destroying numeric data like Aadhaar and PAN numbers.
5. **Full Audit Trail:** Every verification session is timestamped, persisted, and exportable as a branded PDF.
6. **Processing Time Tracking:** Pipeline measures and displays exact processing duration for SLA compliance.

### 8. Future Roadmap
- **Deep Learning Biometrics:** Comparing photos on ID cards.
- **Blockchain Integration:** Logging registration hashes for tamper-proof records.
- **Multi-lingual Support:** Extending OCR for regional Indian languages (Hindi, Kannada, Tamil, etc.).
- **Batch Processing:** Support for uploading dozens of applications simultaneously.
- **Role-Based Access:** Admin dashboard for supervisors with aggregate analytics.

---
*Document produced by RegistryAI Analysis Engine.*

