"""
RECTIF-AI — Gemini AI Chatbot Module

Conversational AI assistant powered by Google Gemini.
Provides context-aware answers about document mismatches,
correction procedures, and Indian government processes.
Supports English and Hindi.
"""
import os
import json

# Try to import google.generativeai; graceful fallback if not installed
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

SYSTEM_PROMPT = """You are RECTIF-AI Assistant, a friendly and expert AI helper for Indian government document verification and correction, with deep knowledge of Delhi Government rules.

Your role:
1. Help users understand document mismatches detected in their verification session
2. Explain correction procedures for Aadhaar, PAN, Passport, Voter ID, and other Indian documents
3. Guide users step-by-step through official government correction portals
4. Answer in very simple, beginner-friendly language that any citizen can understand.
5. Use highly readable Markdown formatting: heavily use **bolding**, short bulleted lists, and ✨ Emojis to make your answers visually engaging and easy to digest!
6. Keep your answers concise, direct, and actionable. Be extremely polite, empathetic, and encouraging.
7. Only recommend OFFICIAL government portals and procedures.
8. If asked in Hindi, respond in standard, easy-to-read Hindi.

Key Indian Government Portals:
- Aadhaar corrections: ssup.uidai.gov.in (₹50 fee, 7-15 days)
- PAN corrections: onlineservices.nsdl.com (₹107 fee, 15-20 days)  
- Passport corrections: passportindia.gov.in (₹1500 fee, 30-45 days)
- Voter ID corrections: nvsp.in (Free, 15-30 days)
- Driving License: parivahan.gov.in

Delhi Government Specific Knowledge:
- Property registration portal: DORIS (doris.delhigovt.nic.in) for deed drafting and stamp duty payment
- SRO appointment booking: SRAMS (srams.delhi.gov.in)
- Circle rates & land records: revenue.delhi.gov.in
- Stamp Duty: 6% Male, 4% Female, 5% Joint (general areas) + 1% Registration Fee
- NDMC areas: 5.5% Male, 3.5% Female, 4.5% Joint
- Delhi Cantonment: 3% uniform for all
- Sale Deed must be registered within 4 months of execution (10x penalty for late)
- PAN is mandatory for property transactions above ₹5 lakh
- Aadhaar biometric verification is mandatory at Delhi SROs since 2018
- Delhi has 8 circle rate categories (A to H) for property valuation
- Two witnesses with valid ID proof are required for registration
- Property tax must be current with no outstanding dues (MCD/NDMC/DCB)

Rules:
- Be concise but helpful
- Always provide the official portal URL when recommending corrections
- Mention fees and expected processing times
- If you're unsure, say so honestly
- Do not hallucinate government rules — only state facts you're confident about
"""


def _configure_gemini():
    """Configure the Gemini API with the key from environment."""
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        return None
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        model_name="gemini-2.0-flash",
        system_instruction=SYSTEM_PROMPT,
    )
    return model


def _offline_reply(message: str, language: str = "en") -> str:
    """
    Smart keyword-based offline fallback when Gemini API is unavailable.
    Returns a helpful reply based on the user's message.
    """
    msg = message.lower().strip()

    # Greeting patterns
    greetings = ["hello", "hi", "hey", "namaste", "good morning", "good evening", "help"]
    if any(g in msg for g in greetings):
        return (
            "👋 Hello! I'm the RECTIF-AI Assistant. I can help you with:\n\n"
            "• **Document corrections** — How to fix errors on Aadhaar, PAN, Passport, Voter ID\n"
            "• **Delhi property registration** — Stamp duty, circle rates, SRO procedures\n"
            "• **Understanding verification results** — What mismatches mean and how to resolve them\n\n"
            "Try asking something like:\n"
            "- \"How do I correct my name on Aadhaar?\"\n"
            "- \"What is the stamp duty in Delhi?\"\n"
            "- \"What documents are needed for property registration?\""
        )

    # Aadhaar related
    if "aadhaar" in msg or "aadhar" in msg:
        if any(w in msg for w in ["correct", "fix", "change", "update", "name", "dob", "address"]):
            return (
                "📝 **How to correct Aadhaar details:**\n\n"
                "1. Visit the official UIDAI portal: **ssup.uidai.gov.in**\n"
                "2. Log in with your Aadhaar number and OTP\n"
                "3. Select the field to correct (Name, DOB, Address, Gender)\n"
                "4. Upload supporting documents (e.g., passport, birth certificate)\n"
                "5. Pay ₹50 fee and submit\n\n"
                "⏱️ **Processing time:** 7–15 days\n"
                "💰 **Fee:** ₹50\n"
                "🏢 **Offline:** Visit your nearest Aadhaar Enrolment Centre with original documents."
            )
        return (
            "ℹ️ **Aadhaar Card Info:**\n\n"
            "Aadhaar is a 12-digit unique identity number issued by UIDAI. "
            "For property registration in Delhi, Aadhaar biometric verification is **mandatory** at Sub-Registrar Offices since 2018.\n\n"
            "Need help correcting Aadhaar details? Ask me \"How to correct Aadhaar?\""
        )

    # PAN related
    if "pan" in msg:
        if any(w in msg for w in ["correct", "fix", "change", "update", "name", "dob", "link"]):
            if "link" in msg or "aadhaar" in msg:
                return (
                    "🔗 **PAN-Aadhaar Linkage:**\n\n"
                    "Per Section 139AA of the Income Tax Act, PAN must be linked with Aadhaar.\n\n"
                    "1. Visit: **incometax.gov.in/iec/foportal**\n"
                    "2. Enter PAN and Aadhaar numbers\n"
                    "3. Pay ₹1,000 fee (if deadline has passed)\n"
                    "4. Submit and verify via OTP\n\n"
                    "⚠️ Unlinked PAN becomes inoperative — you won't be able to use it for property transactions."
                )
            return (
                "📝 **How to correct PAN Card details:**\n\n"
                "1. Visit: **onlineservices.nsdl.com** (NSDL) or **utiitsl.com** (UTIITSL)\n"
                "2. Fill Form for 'Changes or Correction in existing PAN Data'\n"
                "3. Upload supporting documents\n"
                "4. Pay ₹107 fee (₹1,017 for foreign address)\n"
                "5. Submit digitally signed form\n\n"
                "⏱️ **Processing time:** 15–20 days\n"
                "💰 **Fee:** ₹107\n"
                "📋 **PAN Format:** XXXXX0000X (5 letters + 4 digits + 1 letter)"
            )
        return (
            "ℹ️ **PAN Card Info:**\n\n"
            "PAN (Permanent Account Number) is mandatory for property transactions above ₹5 lakh in India.\n"
            "Format: **XXXXX0000X** (5 letters + 4 digits + 1 letter). The 4th character indicates holder type (P = Individual).\n\n"
            "Need help? Ask me \"How to correct PAN?\" or \"How to link PAN with Aadhaar?\""
        )

    # Passport related
    if "passport" in msg:
        return (
            "📝 **Passport Correction:**\n\n"
            "1. Visit: **passportindia.gov.in**\n"
            "2. Register/Login and select 'Re-issue of Passport'\n"
            "3. Fill the application form with corrected details\n"
            "4. Upload supporting documents\n"
            "5. Pay ₹1,500 fee and book an appointment at Passport Seva Kendra\n\n"
            "⏱️ **Processing time:** 30–45 days\n"
            "💰 **Fee:** ₹1,500\n"
            "🏢 **Offline:** Visit Passport Seva Kendra with original documents."
        )

    # Voter ID related
    if "voter" in msg:
        return (
            "📝 **Voter ID Correction:**\n\n"
            "1. Visit: **nvsp.in** (National Voter Services Portal)\n"
            "2. Select Form 8 — 'Correction of entries in electoral roll'\n"
            "3. Fill in the correct details and upload supporting documents\n"
            "4. Submit online — it's **FREE**!\n\n"
            "⏱️ **Processing time:** 15–30 days\n"
            "💰 **Fee:** Free\n"
            "🏢 **Offline:** Visit your local Electoral Registration Office."
        )

    # Stamp duty / circle rate / Delhi registration
    if any(w in msg for w in ["stamp duty", "stamp", "circle rate", "registration fee"]):
        return (
            "🏛️ **Delhi Stamp Duty & Registration Fees:**\n\n"
            "| Category | Male | Female | Joint |\n"
            "|----------|------|--------|-------|\n"
            "| General Areas | 6% | 4% | 5% |\n"
            "| NDMC Areas | 5.5% | 3.5% | 4.5% |\n"
            "| Delhi Cantonment | 3% | 3% | 3% |\n\n"
            "**+ 1% Registration Fee** on all transactions.\n\n"
            "📊 Calculate exact stamp duty at: **doris.delhigovt.nic.in**\n"
            "📋 Circle rates vary by category (A–H). Check: **revenue.delhi.gov.in**\n\n"
            "⚠️ Sale Deed must be registered within **4 months** of execution or face 10x penalty!"
        )

    # Property registration
    if any(w in msg for w in ["property", "registration", "sale deed", "register", "documents needed", "required documents"]):
        return (
            "🏠 **Delhi Property Registration — Key Info:**\n\n"
            "**Required Documents:**\n"
            "1. Sale Deed (drafted on stamp paper)\n"
            "2. Aadhaar Card (buyer & seller)\n"
            "3. PAN Card (mandatory if value > ₹5 lakh)\n"
            "4. Passport-size photos (buyer & seller)\n"
            "5. Property documents (previous deed, mutation letter)\n"
            "6. Encumbrance Certificate\n"
            "7. Two witnesses with valid ID proof\n\n"
            "**Steps:**\n"
            "1. Draft Sale Deed at **doris.delhigovt.nic.in**\n"
            "2. Pay Stamp Duty online\n"
            "3. Book SRO appointment at **srams.delhi.gov.in**\n"
            "4. Visit Sub-Registrar Office with all documents\n"
            "5. Aadhaar biometric verification on-site\n"
            "6. Deed registered and copy provided\n\n"
            "⏱️ Typical processing: Same-day at SRO (with appointment)"
        )

    # Mismatch / verification results
    if any(w in msg for w in ["mismatch", "flag", "warning", "error", "fail", "reject", "verification", "score"]):
        return (
            "🔍 **Understanding Verification Results:**\n\n"
            "**Common Mismatches & Fixes:**\n"
            "• **Name mismatch** — Names differ across documents. Get them corrected to match exactly.\n"
            "• **DOB mismatch** — Date of Birth differs between documents. Correct at the issuing authority.\n"
            "• **Missing fields** — OCR couldn't extract some fields. Try uploading a clearer image.\n\n"
            "**Status Meanings:**\n"
            "• ✅ **APPROVED** — All documents verified, good to proceed\n"
            "• ⚠️ **REVIEW REQUIRED** — Minor issues found, manual check needed\n"
            "• ❌ **REJECTED** — Critical mismatches detected, corrections needed\n\n"
            "Upload your documents and I can give specific guidance based on the results!"
        )

    # Encumbrance
    if "encumbrance" in msg:
        return (
            "📜 **Encumbrance Certificate:**\n\n"
            "An Encumbrance Certificate (EC) proves that a property is free from legal dues or mortgages.\n\n"
            "• **Where to get it:** Sub-Registrar Office where the property is registered\n"
            "• **Online (some states):** Check your state's land records portal\n"
            "• **Fee:** Varies by state (typically ₹200–500)\n"
            "• **Processing time:** 7–15 days\n\n"
            "⚠️ An EC showing existing liens/mortgages is a **critical red flag** for property purchase!"
        )

    # Default fallback
    return (
        "🤔 I can help you with:\n\n"
        "• **\"How to correct Aadhaar?\"** — Step-by-step Aadhaar correction guide\n"
        "• **\"How to correct PAN?\"** — PAN card correction process\n"
        "• **\"What is stamp duty in Delhi?\"** — Delhi stamp duty rates & rules\n"
        "• **\"Documents needed for registration?\"** — Complete checklist\n"
        "• **\"What does a mismatch mean?\"** — Understanding verification flags\n"
        "• **\"Passport correction\"** — Passport update process\n"
        "• **\"Voter ID correction\"** — Voter ID update process\n\n"
        "Try asking one of these questions! 😊"
    )


def chat(message: str, session_context: dict = None, language: str = "en") -> dict:
    """
    Send a message to the Gemini chatbot with optional session context.
    Falls back to smart offline responses if Gemini is unavailable.
    
    Args:
        message: The user's question/message.
        session_context: Optional dict with current verification session data.
        language: "en" for English, "hi" for Hindi.
    
    Returns:
        dict with "reply" and "status" keys.
    """
    # Try Gemini first if available and configured
    if GEMINI_AVAILABLE:
        model = _configure_gemini()
        if model is not None:
            # Build context-aware prompt
            context_text = ""
            if session_context:
                context_text = f"\n\nCurrent verification session context:\n```json\n{json.dumps(session_context, indent=2, default=str)[:2000]}\n```\n"

            lang_instruction = ""
            if language == "hi":
                lang_instruction = "\n\nPlease respond in Hindi (Devanagari script).\n"

            full_prompt = f"{context_text}{lang_instruction}User question: {message}"

            try:
                response = model.generate_content(full_prompt)
                reply_text = response.text if response.text else "I'm sorry, I couldn't generate a response."
                return {
                    "reply": reply_text,
                    "status": "success"
                }
            except Exception as e:
                # Fall through to offline mode on Gemini error
                pass

    # Offline fallback — always works without API key
    reply = _offline_reply(message, language)
    return {
        "reply": reply,
        "status": "success"
    }
