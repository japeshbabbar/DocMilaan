<div align="center">

# DocMilaan

**An independent, privacy-first identity document mismatch checker for India.**

Upload your documents, review the locally extracted fields, compare them against your **Aadhaar** reference or check printed validity dates, and get fix steps pointing only to official portals.

![Python](https://img.shields.io/badge/Python-3.11%2B-0b1528?style=flat-square&logo=python&logoColor=2dd4bf)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-0b1528?style=flat-square&logo=fastapi&logoColor=2dd4bf)
![React](https://img.shields.io/badge/React%20%2B%20TypeScript-Frontend-0b1528?style=flat-square&logo=react&logoColor=2dd4bf)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-UI-0b1528?style=flat-square&logo=tailwindcss&logoColor=2dd4bf)
![Tests](https://img.shields.io/badge/Tests-28%20passing-0d9488?style=flat-square)

</div>

---

> **Important Disclaimer:** **DocMilaan is an independent tool and is not a government service.** It is not affiliated with UIDAI, the Income Tax Department, the Ministry of External Affairs, or Parivahan. DocMilaan checks consistency, printed validity dates, and published format rules only — **it cannot confirm whether a physical document is authentic or government approved.**

## What DocMilaan Can & Cannot Do

| What we check | What we cannot do |
| :--- | :--- |
| Cross-check **name, date of birth, gender, father's name, and address** against your **Aadhaar** reference. | Cannot prove whether a document is physically real, genuine, or unedited. |
| Check **printed expiry / validity dates** (Passport, Driving Licence) and published format rules. | Cannot query UIDAI, Income Tax, Passport Seva, or Parivahan databases. |
| Provide **official fix steps** linked strictly to approved `.gov.in` portals and official PAN providers. | Does not support debit/credit cards, bank statements, or PUC certificates. Do not upload sensitive financial cards. |

---

## Two Modes

1. **Compare Documents (Mandatory Reference: Aadhaar)**
   - Upload or add your **Aadhaar** card plus 1–5 other supported documents (**PAN**, **Passport**, **Driving Licence**).
   - Every other document is compared directly against Aadhaar.
   - Returns **`Match`**, **`Likely mismatch`**, or **`Check manually`** with a plain-language reason and official fix steps.

2. **Check Document Validity**
   - Upload or add a single **Aadhaar**, **PAN**, **Passport**, or **Driving Licence**.
   - Checks format rules and printed expiry/validity dates (`within_validity`, `expiring_soon` within 90 days, `expired`, or `no_printed_expiry` for Aadhaar/PAN).
   - Attaches official renewal guidance when expired or expiring soon.

### Supported Documents

- **Supported now:** Aadhaar, PAN, Passport, Driving Licence
- **Not supported yet:** Voter ID, PUC certificates, debit/credit cards, and other document types (explicitly labeled `"not supported yet"`).

---

## Matching Rules (Name, DOB, Gender, Address)

DocMilaan uses a **3-tier verdict** — `Match`, `Likely mismatch`, and `Check manually` — with a plain-language reason for every result:

- **Titles:** Strips leading honorifics (`Mr`, `Mrs`, `Ms`, `Miss`, `Dr`, `Shri`, `Smt`, `Sri`) **only at the start** of a name.
- **`"Kumari"` is never stripped:** If `"Kumari"` appears on one document only, DocMilaan flags **`Check manually`** (or **`Likely mismatch`** if the surname differs).
- **Different surname is never a `Match`:** Clearly different surnames return **`Likely mismatch`**; 1-character spelling differences return **`Check manually`**.
- **Initials, word order, and middle names:** Reordered identical tokens return **`Match`**; initials or omitted middle names with a matching surname return **`Check manually`** so you can confirm.
- **DOB:** Normalizes `DD/MM/YYYY`, `DD-MM-YYYY`, and `YYYY-MM-DD`; year-only Aadhaar dates against full dates return **`Check manually`**.
- **Address:** Normalizes common abbreviations (`Rd`/`Road`, `St`/`Street`, etc.) and flags differing PIN codes as **`Likely mismatch`**.

---

## Privacy & Security Design

- **In-memory processing only:** Uploaded bytes are validated and read directly in memory, processed by local OCR, and discarded immediately. No files are written to disk.
- **Zero third-party AI APIs:** No document image or extracted text ever leaves the server.
- **No database & no public session list:** `GET /api/sessions` intentionally returns `404`.
- **ID masking everywhere:**
  - Aadhaar → `XXXX XXXX 1234`
  - PAN → `XXXXXXXX4F`
  - Passport → `XXXXXX01`
  - Driving Licence → `XXXXXXXXXXX1234`
- **Strict upload hardening:** Streaming size cap (`10 MB` default), magic-byte validation (`PNG`, `JPEG`, `PDF`), extension-vs-content match check, and filename sanitization.
- **API protections:** Per-IP sliding-window rate limiting, strict CORS (no wildcard with credentials), security headers (`nosniff`, `DENY`, `no-referrer`, `no-store`, CSP), React auto-escaping, and allowed-domain link checks on both backend and frontend.
- **PII-free logging:** Logs only event types, MIME types, and byte counts — never filenames or extracted values.

---

## Rules & Honesty Policy

All rules live in versioned JSON files under `backend/rules/v1/`:
- `aadhaar.json` — `https://uidai.gov.in`
- `pan.json` — `https://www.incometax.gov.in` (links to official PAN providers only)
- `passport.json` — `https://www.passportindia.gov.in`
- `driving_licence.json` — `https://parivahan.gov.in`

Every rule entry includes `rules_version`, `department`, `official_source_url`, and `last_checked`.
- **Allowed domains only:** `uidai.gov.in`, `incometax.gov.in`, `passportindia.gov.in`, `voters.eci.gov.in`, `parivahan.gov.in`, `onlineservices.nsdl.com`, `proteantech.in`, and `pan.utiitsl.com`.
- **`TODO_VERIFY` policy:** Unverified fees, update limits, and processing timelines are marked `TODO_VERIFY` in the rule files and **stripped automatically** by `rules_engine.py` before reaching the API or UI.
- Results are always phrased as **"checked against published guidelines on `<date>`"**.

---

## Local OCR Accuracy (Honest Benchmark)

Measured locally with **EasyOCR** on synthetic, watermarked **`SPECIMEN`** fixtures via `python backend/tests/accuracy_report.py` (Phase 2 baseline):

| Metric | Accuracy | Notes |
| :--- | :--- | :--- |
| Document type classification | **6/6 (100%)** | Included unsupported Voter ID detection |
| `dob` | **5/5 (100%)** | — |
| `father_name` | **2/2 (100%)** | — |
| `gender` | **3/3 (100%)** | — |
| `address` | **2/3 (67%)** | One `;` vs `,` OCR punctuation difference |
| `name` | **2/5 (40%)** | Heavy `SPECIMEN` watermark overlapped the name line |
| `document_number` | **2/5 (40%)** | `0` vs `O` confusion on synthetic IDs |

> Because local OCR is imperfect, the UI always includes a **Review & Confirm** step before comparing or checking validity.

---

## Architecture

```text
docmilaan/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app, security middleware, API routes
│   │   ├── config.py         # Limits, CORS, allowed official domains
│   │   ├── security.py       # In-memory validation, magic bytes, masking, rate limiter
│   │   ├── ocr_engine.py     # Local EasyOCR (optional Tesseract & pypdfium2)
│   │   ├── classifier.py     # Supported & not_supported_yet detection
│   │   ├── extractor.py      # Field extraction + masked ID numbers
│   │   ├── matcher.py        # 3-tier comparison + Aadhaar reference matching
│   │   ├── rules_engine.py   # Versioned rule checks, expiry checks, TODO_VERIFY filter
│   │   └── schemas.py        # Pydantic request/response models
│   ├── rules/v1/             # aadhaar.json, pan.json, passport.json, driving_licence.json
│   └── tests/                # security, matcher, extraction, rules, SPECIMEN generator
├── frontend/
│   └── src/
│       ├── components/       # StatusBadge, ScanOverlay, DocumentEditorCard, ResultsView, CheckResultsView
│       ├── i18n/             # en.ts (English), hi.ts (Hindi)
│       ├── lib/              # api.ts (safe URL validation), types.ts
│       └── App.tsx           # Two-mode flow, disclaimer, dark/light deep-navy + teal theme
└── sample/                   # Git-ignored local folder (SPECIMEN/redacted images only)
```

---

## API Overview

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Liveness check and supported document list |
| `GET` | `/api/rules` | Versioned rule metadata (`TODO_VERIFY` fields stripped) |
| `POST` | `/api/extract` | In-memory upload → local OCR → classify → masked fields (bytes discarded) |
| `POST` | `/api/compare` | Compare confirmed docs against **mandatory Aadhaar reference** + fix steps |
| `POST` | `/api/check` | Single-document format rules & printed expiry/validity check |
| `POST` | `/api/validate-upload` | Validate upload format and size strictly in memory |

---

## Running Locally

### 1. Backend (FastAPI)

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open **http://127.0.0.1:5173/** in your browser. Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

### 3. Tests & Synthetic Fixtures

```bash
# Run unit & API tests (28 tests)
python -m pytest backend/tests/ -v

# Generate watermarked SPECIMEN PNG samples
python backend/tests/generate_specimens.py

# Run per-field local OCR accuracy report
python backend/tests/accuracy_report.py

# Typecheck & build frontend
npm --prefix frontend run build
```

> **Note:** Never commit real, unredacted government ID images to Git. The local `sample/` folder is git-ignored; use synthetic `SPECIMEN` images only.
