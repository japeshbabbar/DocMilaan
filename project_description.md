# RegistryAI: AI-Powered Document Verification System

**Tagline:** Accelerating truth. Catching fraud. Automating property registration in India.

## 📌 Elevator Pitch
Property registration in India is notoriously bogged down by manual paperwork. Government officials and legal clerks spend countless hours manually cross-checking physical ID cards, tax receipts, and sale deeds—a process that is not only excruciatingly slow but also highly vulnerable to forgery and transcription errors.

**RegistryAI** is an intelligent, zero-touch verification pipeline. It ingests a disorganized batch of property documents, structurally extracts the legal facts using AI, and mathematically cross-checks them to catch inconsistencies or fraud in seconds, replacing hours of manual labor with an instant `APPROVED` or `REVIEW REQUIRED` dashboard.

## 🚀 The Solution
RegistryAI eliminates human error through a robust 5-stage AI pipeline:
1. **Intelligent Edge OCR:** Dynamically scans uploaded documents (PDFs, JPEGs) and accurately extracts raw text even from poorly scanned images.
2. **Contextual Classification:** Automatically identifies the document type (e.g., Aadhaar Card, PAN Card, Sale Deed) using weighted keyword analysis.
3. **Targeted Extraction:** Deploys structured regex heuristics to locate critical data points like Names, DOBs, and ID numbers.
4. **Multi-Document Fraud Validation:** Instead of just reading documents in isolation, RegistryAI connects them. It employs Levenshtein-distance Fuzzy String Matching to build an identity baseline and flags any mismatches in Date of Birth or spelling between an ID and a legal Deed.
5. **Decisive Reporting:** Outputs a clear, actionable Verification Score to a beautiful, glassmorphic UI, allowing clerks to make instantaneous, informed decisions.

## 🛠️ Technology Stack
*   **Backend:** Python 3.10+, FastAPI, Uvicorn
*   **Frontend:** Vanilla JavaScript, HTML5, Modern CSS3
*   **AI/ML Logic:** EasyOCR, PyTesseract, Fuzzy Matching logic
*   **Storage:** SQLite (Zero-config local storage)

## ✨ Why It Matters
By automating the bottleneck of document verification, RegistryAI paves the way for a digitized, secure, and modern property registration ecosystem. It saves taxpayer money, eliminates human oversight, and guarantees the structural integrity of legal transactions.
