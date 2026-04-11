# 🏛️ RegistryAI 

> **We're on a mission to stop property fraud and eliminate the endless paperwork of property registration in India.**

Hey there! Welcome to **RegistryAI**, our hackathon project built with ❤️ for **Devcation Hack 'N' Solve 2026**. 

If you've ever bought or registered a property in India (or know someone who has), you know the headache. You're handing over stacks of Aadhaar cards, PAN cards, Khata certificates, and Sale Deeds. A sub-registrar then has to spend hours squinting at these papers, making sure the names match, the dates make sense, and the Stamp Duties are properly calculated according to complex local guidelines. It's slow, it's exhausting, and it leaves a massive loophole for fraudulent documents to slip through.

**So, we automated it.**

RegistryAI is a smart verification pipeline. You toss a batch of documents at it, and within seconds, it reads the text, cross-references the identities, checks the math against Delhi's official Circle Rates, and hands you back a clean, dynamic health score. 

---

## ✨ What makes it cool?

* **⚡ Zero-Touch Verification:** Just drag and drop. Our pipeline handles the entire journey: `OCR` → `Classification` → `Extraction` → `Validation` → `Reporting`.
* **⚖️ Built for Delhi:** We baked the official Delhi Government revenue guidelines straight into the AI. It actively verifies Stamp Duty percentages and A-H Circle Rate mappings.
* **🕵️‍♂️ Multi-Document Fraud Engine:** It doesn't just read documents in isolation; it plays detective. 
  * *Did the fuzzy string matcher flag a typo between the Aadhaar name and the PAN name?* 
  * *Does the Date of Birth match across all provided IDs?* 
  * *Is the guy trying to sell the property actually the documented owner?*
* **🤖 Meet the Gemini Assistant:** Got stuck on a local registration rule? Our integrated Chatbot is deeply knowledgeable about the Delhi DORIS portal and SRAMS queries to guide you out.
* **📸 We Generated Our Own Training Data:** Getting real PII (Personally Identifiable Information) for an ML model is a privacy nightmare. So, we built a script that dynamically generates high-fidelity, heavily augmented fake Indian documents to train our OCR on the fly!
* **🩺 KYC Health Scorer:** A clean UI gauge that grades the quality and completeness of your submitted stack, without aggressively penalizing you for missing optional files.

---

## 🛠️ How we built it

We wanted this to be lightning fast and completely localized, so here is our tech stack:

*   **The Brain (Backend):** Built on `Python` and `FastAPI` for async speed. 
*   **The Eyes (OCR):** A hybrid engine utilizing `EasyOCR` (Deep Learning) with a fallback to `PyTesseract`.
*   **The Logic (Validation):** Custom Levenshtein-distance fuzzy string matching paired with structured dictionary-anchored regex heuristics.
*   **The Look (Frontend):** Sleek, zero-dependency `Vanilla JS` and `HTML5/CSS3` because we love a fast, glassmorphic dark-mode dashboard.
*   **The Storage:** `SQLite` to keep everything local and private. Zero cloud uploads of sensitive data.

---

## 🚀 Want to try it? Let's go!

### Step 1: Prep the environment
You'll need Python 3.10+ and your `GEMINI_API_KEY` exported in your environment variables.

```bash
# Clone the repo and set up your virtual environment
python -m venv venv
venv\Scripts\activate   # On Windows
source venv/bin/activate # On Mac/Linux

# Install the heavy lifters
pip install -r backend/requirements.txt
```

### Step 2: Generate the Fake Data & Train the OCR
Before testing, let's create our synthetic data so the OCR knows what it's looking at. This ensures we aren't violating anyone's privacy!

```bash
cd backend

# Create highly augmented, fake Aadhaar/PAN images for the ML engine
python generate_training_data.py 25

# Let the classifier "learn" the structure of the documents
python train_on_kaggle_data.py --train
```

### Step 3: Run the Engine
Our frontend is served directly through FastAPI, so you just need one command:

```bash
python app.py
```
> Go to **`http://localhost:8000/`** in your browser. Welcome to the dashboard!

### Step 4: Break it!
1. Grab some of the synthetic images you just generated from the `backend/data/dataset/classification/...` or `mismatch_detection` folders.
2. Drag them into the upload zone.
3. Click **Upload & Verify**.
4. Watch the pipeline extract the text and logically validate everything right before your eyes. Try intentionally dropping a fake PAN card with a misspelled name and watch the Fraud Engine catch it!

---

## 🧠 The 6-Stage Pipeline (Under the Hood)

Whenever you click "Verify", the backend triggers `verify_pipeline.py`, which is basically a 6-part relay race:

1.  **OCR (`ocr_engine.py`)**: Runs image preprocessing before ripping the raw text out of the document.
2.  **Classifier (`classifier.py`)**: Uses the `learned_patterns.json` you trained earlier to perfectly identify if a document is an Aadhaar, PAN, or Sale Deed.
3.  **Extractor (`extractor.py`)**: Uses highly targeted regex to gracefully parse out the structured data (`buyer_name`, `dob`, etc.).
4.  **Validator (`validator.py`)**: Gathers all the extracted data, establishes an "Identity Baseline", and aggressively cross-checks every other document against it.
5.  **Compliance Checker (`compliance_checker.py`)**: Ensures the documents comply with the `delhi_govt_guidelines.json` rulebook.
6.  **Reporter (`reporter.py`)**: Crunches the math to give you a definitive `verification_score` and exports a beautiful PDF audit trail.

---

*Built by the RegistryAI Team. Sleep is temporary, but good code is forever.*
