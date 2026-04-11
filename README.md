# 🏛️ RegistryAI — AI Document Verification System

**An intelligent, automated document verification engine built to combat fraud and accelerate Property Registration across India.**

RegistryAI completely automates the manual verification of legal and identity documents. By leveraging advanced OCR, Fuzzy String Matching, and a multi-layered Rules Engine, RegistryAI can process a batch of documents, cross-check their facts, and catch sophisticated discrepancies (like mismatched names and birth dates) in seconds.

---

## 🎯 Features

*   **⚡ Zero-Touch Verification Pipeline**: Upload a batch of documents and let the AI orchestrate the entire flow: `OCR` → `Classification` → `Extraction` → `Validation` → `Reporting`.
*   **📄 Intelligent Edge OCR**: Built with a dual-engine architecture prioritizing `EasyOCR` with a `Tesseract` fallback for robust, localized text extraction on IDs and Deeds.
*   **🛡️ Multi-Document Fraud Engine**: It doesn't just read documents; it cross-checks them. 
    *   Finds Name mismatches using Fuzzy Logic (accounting for missing middle names).
    *   Verifies Date of Birth consistency across all supplied IDs (Aadhaar, PAN, Passport, Voter ID).
    *   Guarantees the identity matches explicitly with the Buyer/Seller listed on the Sale Deed.
    *   Cross-checks owner names on Encumbrance, Property Tax, and Khata certificates.
    *   Flags encumbrance certificates that show existing liens/mortgages as critical.
*   **🚥 Dynamic Scoring & Flagging**: Outputs a clear Verification Confidence Score and assigns a status (`APPROVED`, `REVIEW REQUIRED`, or `REJECTED`) alongside granular warning flags.
*   **📥 Downloadable PDF Report**: Generate a branded, professional PDF verification report with document details, validation flags, verdict, and audit trail.
*   **🕘 Session Dashboard**: View all past verification sessions, click to reload and review past results.
*   **⏱️ Processing Time Tracking**: See exactly how fast the AI pipeline processes your documents.
*   **✨ Beautiful UI**: A stunning, animated, dark-mode glassmorphic dashboard that maps the API results directly into an interactive checklist.

---

## 📄 Supported Documents (8 Types)

| Document | Fields Extracted |
| :--- | :--- |
| **Aadhaar Card** | Name, Aadhaar Number, DOB, Gender, Address |
| **PAN Card** | Name, PAN Number, DOB, Father's Name |
| **Sale Deed** | Buyer Name, Seller Name, Property Address, Sale Amount, Date |
| **Encumbrance Certificate** | Owner Name, Property Description, Period, Status |
| **Property Tax Receipt** | Owner Name, Property ID, Amount, Period, Payment Date |
| **Passport** | Name, Passport Number, DOB, Nationality, Address |
| **Voter ID** | Name, Voter ID Number, DOB, Address, Father's Name |
| **Khata Certificate** | Owner Name, Property Number, Address, Area |

---

## 🛠️ Architecture & Tech Stack

| Component | Technology | Description |
| :--- | :--- | :--- |
| **Backend API** | `Python`, `FastAPI` | High-performance async REST API. |
| **Frontend UI** | `HTML5`, `Vanilla JS`, `CSS3` | Zero-dependency, responsive, glassmorphic dashboard. |
| **OCR Engine** | `EasyOCR`, `PyTesseract`, `pdf2image` | Deep-learning based text extraction. |
| **Data Extraction** | `Regex`, `Heuristics` | Dictionary-anchored pattern matching. |
| **Validation Engine** | `Fuzzy String Matching` | Levenshtein-distance logic for identity verification. |
| **PDF Reports** | `fpdf2` | Professional branded PDF report generation. |
| **Database** | `SQLite` | Lightweight, zero-config local storage for sessions. |

---

## 🚀 Quick Start Guide

### 1. Requirements
*   Python 3.10+
*   *(Optional but recommended)* Poppler installed and added to PATH for PDF-to-Image support.

### 2. Installation
Clone the repository and install the backend dependencies:
```bash
# Create a virtual environment (recommended)
python -m venv venv
venv\Scripts\activate   # On Windows
source venv/bin/activate # On Mac/Linux

# Install all packages
pip install -r backend/requirements.txt
```

### 3. Run the System
Because we mounted the frontend directly into the FastAPI server, you only need to run a single command to bring the entire system online:
```bash
cd backend
python app.py
```

*The system will launch at `http://localhost:8000/`. The backend API and the Frontend Dashboard are served simultaneously!*

### 4. Testing the Engine
We've included a mock-generation script to create fake documents you can use to test the AI.
1. Run `python backend/generate_samples.py`.
2. This generates an `Aadhaar`, `PAN Card`, and `Sale Deed` inside `data/sample_docs/`.
3. Open `http://localhost:8000/`, drag the three images into the drop-zone, and click **Upload & Verify**. 

Watch the system catch the engineered Date-of-Birth mismatch between the mock Aadhaar and PAN cards!

---

## 🧠 How the Pipeline Works

The master pipeline (`verify_pipeline.py`) processes batches in 5 sequential stages:

1.  **OCR (`ocr_engine.py`)**: Applies robust preprocessing (grayscale, contrast, sharpening) before executing the OCR model to pull raw text.
2.  **Classifier (`classifier.py`)**: Uses weighted keyword scoring and ID-format regex to classify the input (e.g. `AADHAAR`, `PAN_CARD`, `SALE_DEED`).
3.  **Extractor (`extractor.py`)**: Knowing the document type, it deploys targeted regex heuristics to gracefully extract structured fields (`buyer_name`, `dob`, `aadhaar_number`). Supports all 8 document types.
4.  **Validator (`validator.py`)**: Pools the structured data from *all* documents. Establishes an Identity Baseline and cross-checks every other document against it for logic faults or fraud. Includes owner-name cross-checks and encumbrance status warnings.
5.  **Reporter (`reporter.py`)**: Calculates the mathematical `verification_score` by balancing OCR confidence deductibles against high/critical severity validation flags. Persists reports to DB and supports PDF export.

---

## 📡 API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/session/create` | Create a new verification session |
| `POST` | `/api/upload-multiple/{session_id}` | Upload multiple documents |
| `POST` | `/api/verify/{session_id}` | Run the full verification pipeline |
| `GET` | `/api/sessions` | List all past verification sessions |
| `GET` | `/api/session/{session_id}/report` | Retrieve stored JSON report |
| `GET` | `/api/report/{session_id}/pdf` | Download PDF verification report |

---

### Built with ❤️ for the Devcation Hack 'N' Solve 2026
