# 🏛️ RECTIF-AI — AI Document Verification Engine

**An intelligent, automated document verification engine built to combat fraud, validate Delhi Government stamp duty compliance, and accelerate Property Registration across India.**

Hey there! Welcome to **RECTIF-AI**, our hackathon project built with ❤️ 

If you've ever bought or registered a property in India (or know someone who has), you know the headache. You're handing over stacks of Aadhaar cards, PAN cards, Khata certificates, and Sale Deeds. A sub-registrar then has to spend hours squinting at these papers, making sure the names match, the dates make sense, and the Stamp Duties are properly calculated according to complex local guidelines. It's slow, it's exhausting, and it leaves a massive loophole for fraudulent documents to slip through.

**So, we automated it.**

RECTIF-AI is a smart verification pipeline. You toss a batch of documents at it, and within seconds, it reads the text, cross-references the identities, checks the math against Delhi's official Circle Rates, and hands you back a clean, dynamic health score. 

---

## 🎯 Features

*   **⚡ Zero-Touch Verification Pipeline**: Upload a batch of documents and let the AI orchestrate the entire flow: `OCR` → `Classification` → `Extraction` → `Validation` → `Reporting`.
*   **⚖️ Delhi Govt Compliance Engine**: Validates uploaded property documents against official Delhi revenue guidelines:
    *   Verifies minimum Stamp Duty percentages.
    *   Checks Circle Rate category mappings (A-H) for Sale Deeds.
    *   Ensures PAN and Aadhaar linkages are present for transactions.
*   **🩺 KYC Health Scorer**: Dynamically analyzes the quality, completeness, and clarity of the submitted document payload without arbitrarily penalizing users for missing optional files.
*   **🤖 Context-Aware AI Chatbot**: Includes a Gemini-powered virtual assistant with deep domain knowledge of the Delhi DORIS portal, SRAMS queries, and sub-registrar procedures.
*   **🛡️ Multi-Document Fraud Engine**: It doesn't just read documents; it cross-checks them:
    *   Finds Name mismatches using Fuzzy Logic.
    *   Verifies Date of Birth consistency across all supplied IDs.
    *   Guarantees the identity matches explicitly with the Buyer/Seller listed on the Sale Deed.
*   **📸 Synthetic Data Generator & Custom OCR Training**: Includes an in-house synthetic document generator to create high-fidelity, privacy-safe Indian documents (Aadhaar, PAN, Sale Deeds) to train the classification engine without touching real PII.
*   **📥 Downloadable PDF Report**: Generate a branded, professional PDF verification report with document details, validation flags, verdict, and audit trail.
*   **✨ Beautiful UI**: A stunning, animated, dark-mode glassmorphic dashboard that maps the API results directly into an interactive checklist and compliance panel.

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
| **Classifier** | `Custom Keywords` | Trained locally using synthetically generated data batches. |
| **Validation Engine** | `Fuzzy String Matching` | Levenshtein-distance logic for identity verification. |
| **AI Assistant** | `Google Gemini API` | Intelligent query routing and user assistance. |
| **Database** | `SQLite` | Lightweight, zero-config local storage for sessions. |

---

## 🚀 Quick Start Guide

### 1. Requirements
*   Python 3.10+
*   Set your `GEMINI_API_KEY` in your environment variables.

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

### 3. Generate Training Data & Train the Classifier
Before testing, generate the synthetic training data and prime the OCR classifier so it knows what real Indian documents look like:
```bash
cd backend

# Generate 25 synthetic images for each document type (Aadhaar, PAN, etc.)
python generate_training_data.py 25

# Train the OCR classifier on the generated data
python train_on_kaggle_data.py --train
```

### 4. Run the System
Because we mounted the frontend directly into the FastAPI server, you only need to run a single command to bring the entire system online:
```bash
python app.py
```

*The system will launch at `http://localhost:8000/`. The backend API and the Frontend Dashboard are served simultaneously!*

### 5. Testing the Engine
You can use the high-quality synthetic images created in `backend/data/training/` to test the system or provide your real files.
1. Open `http://localhost:8000/`.
2. Drag images from the `backend/data/test`, or the `training` folders into the drop-zone.
3. Click **Upload & Verify** and watch the compliance engine and OCR cross-check the documents live!

---

## 🧠 How the Pipeline Works

The master pipeline (`verify_pipeline.py`) processes batches in 6 sequential stages:

1.  **OCR (`ocr_engine.py`)**: Applies robust preprocessing before executing the OCR model to pull raw text.
2.  **Classifier (`classifier.py`)**: Relies on `learned_patterns.json` generated by our training script to detect documents with extreme accuracy matching.
3.  **Extractor (`extractor.py`)**: Knowing the document type, it deploys targeted regex heuristics to extract structured fields (`buyer_name`, `dob`, `aadhaar_number`).
4.  **Validator (`validator.py`)**: Establishes an Identity Baseline and cross-checks every other document against it for logic faults or fraud.
5.  **Compliance Checker (`compliance_checker.py`)**: Verifies the documents strictly against the `delhi_govt_guidelines.json` database.
6.  **Reporter (`reporter.py`)**: Calculates the mathematical `verification_score`, generates visual health statuses, and outputs a downloadable PDF audit trail.

---

## 📡 API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/session/create` | Create a new verification session |
| `POST` | `/api/upload-multiple/{session_id}` | Upload multiple documents |
| `POST` | `/api/verify/{session_id}` | Run the full verification pipeline |
| `GET` | `/api/delhi-guidelines` | Fetch the official Delhi compliance rules |
| `GET` | `/api/sessions` | List all past verification sessions |
| `GET` | `/api/session/{session_id}/report` | Retrieve stored JSON report |
| `GET` | `/api/report/{session_id}/pdf` | Download PDF verification report |
| `POST` | `/chat` | Chat with the Gemini AI Assistant |

---

### Built with ❤️ for the Devcation Hack 'N' Solve 2026
*Built by the RECTIF-AI Team. Sleep is temporary, but good code is forever.*
