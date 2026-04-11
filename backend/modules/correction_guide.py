"""
RECTIF-AI — Correction Guidance System

Official Indian government document correction workflows.
For every mismatch, provides:
  - Plain-language explanation
  - Step-by-step correction instructions
  - Required supporting documents
  - Fees and processing time
  - Direct links to official government portals
"""

CORRECTION_DATABASE = {
    "aadhaar": {
        "portal_name": "UIDAI Self-Service Update Portal",
        "portal_url": "https://ssup.uidai.gov.in/ssup/",
        "offline_option": "Visit nearest Aadhaar Enrolment Centre with supporting documents",
        "fields": {
            "name": {
                "steps": [
                    "Visit the UIDAI Self-Service Update Portal (ssup.uidai.gov.in)",
                    "Login with your Aadhaar number and OTP sent to registered mobile",
                    "Select 'Update Aadhaar' → 'Name' from the correction menu",
                    "Enter the correct name exactly as it appears on your supporting document",
                    "Upload a clear scan of your supporting proof (Passport, PAN, or Gazette)",
                    "Pay the correction fee online and submit",
                    "Note down the Update Request Number (URN) for tracking"
                ],
                "required_documents": [
                    "Valid Passport", "PAN Card", "Voter ID", "Gazette Notification",
                    "Marriage Certificate (for name change after marriage)"
                ],
                "fees": "₹50 (online) / ₹50 (at Enrolment Centre)",
                "processing_time": "7-15 working days",
                "tracking_url": "https://ssup.uidai.gov.in/checkSSUPStatus"
            },
            "dob": {
                "steps": [
                    "Visit the UIDAI Self-Service Update Portal (ssup.uidai.gov.in)",
                    "Login with your Aadhaar number and registered mobile OTP",
                    "Select 'Update Aadhaar' → 'Date of Birth'",
                    "Note: DOB can only be updated ONCE on Aadhaar",
                    "Enter the correct date of birth",
                    "Upload supporting proof document",
                    "Pay fee and submit. Save your URN."
                ],
                "required_documents": [
                    "Birth Certificate", "SSLC/10th Class Mark Sheet",
                    "Passport", "PAN Card"
                ],
                "fees": "₹50",
                "processing_time": "7-15 working days",
                "tracking_url": "https://ssup.uidai.gov.in/checkSSUPStatus"
            },
            "address": {
                "steps": [
                    "Visit ssup.uidai.gov.in or download mAadhaar app",
                    "Login and select 'Update Address'",
                    "Enter new address details",
                    "Upload valid address proof",
                    "Alternatively, use 'Address Validation Letter' if you have a verifier",
                    "Submit and track with URN"
                ],
                "required_documents": [
                    "Electricity Bill (< 3 months old)", "Bank Passbook/Statement",
                    "Passport", "Voter ID", "Registered Rent Agreement",
                    "Gas Connection Bill", "Property Tax Receipt"
                ],
                "fees": "₹50",
                "processing_time": "7-15 working days",
                "tracking_url": "https://ssup.uidai.gov.in/checkSSUPStatus"
            },
            "gender": {
                "steps": [
                    "Visit nearest Aadhaar Enrolment Centre (cannot be done online)",
                    "Carry original supporting document showing correct gender",
                    "Fill the Aadhaar Update/Correction Form",
                    "Submit biometrics and documents",
                    "Collect acknowledgment slip with URN"
                ],
                "required_documents": [
                    "Passport", "Court Order / Affidavit for gender change",
                    "Medical Certificate (if applicable)"
                ],
                "fees": "₹50",
                "processing_time": "15-30 working days",
                "tracking_url": "https://ssup.uidai.gov.in/checkSSUPStatus"
            }
        }
    },

    "pan_card": {
        "portal_name": "NSDL e-Gov / UTIITSL Online Portal",
        "portal_url": "https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html",
        "offline_option": "Submit Form 49A correction at any TIN Facilitation Centre or PAN Centre",
        "fields": {
            "name": {
                "steps": [
                    "Visit NSDL PAN portal (onlineservices.nsdl.com)",
                    "Select 'Changes or Correction in existing PAN Data'",
                    "Fill the online form with correct name",
                    "Upload supporting identity proof showing correct name",
                    "Pay the correction fee online (₹107 for Indian address)",
                    "Send the signed acknowledgment + supporting docs to NSDL office in Pune",
                    "Track status using the acknowledgment number"
                ],
                "required_documents": [
                    "Aadhaar Card", "Passport", "Voter ID",
                    "Gazette Notification (for name change)"
                ],
                "fees": "₹107 (Indian communication address) / ₹1,017 (foreign address)",
                "processing_time": "15-20 working days",
                "tracking_url": "https://tin.tin.nsdl.com/pantan/StatusTrack.html"
            },
            "dob": {
                "steps": [
                    "Visit NSDL online portal for PAN correction",
                    "Select 'Correction in PAN Data' and tick 'Date of Birth'",
                    "Enter the correct date of birth",
                    "Upload supporting proof (Birth Certificate or 10th Mark Sheet)",
                    "Pay fee and submit",
                    "Post signed acknowledgment to NSDL Pune office"
                ],
                "required_documents": [
                    "Birth Certificate", "Matriculation Certificate",
                    "Passport", "Aadhaar Card"
                ],
                "fees": "₹107",
                "processing_time": "15-20 working days",
                "tracking_url": "https://tin.tin.nsdl.com/pantan/StatusTrack.html"
            }
        }
    },

    "passport": {
        "portal_name": "Passport Seva Online Portal",
        "portal_url": "https://www.passportindia.gov.in/",
        "offline_option": "Visit nearest Passport Seva Kendra (PSK) with appointment",
        "fields": {
            "name": {
                "steps": [
                    "Visit passportindia.gov.in and login/register",
                    "Apply for 'Re-issue of Passport' (not fresh issue)",
                    "Select reason: 'Change in Existing Personal Particulars'",
                    "Fill the online form with correct name spelling",
                    "Upload required documents",
                    "Book an appointment at nearest PSK/POPSK",
                    "Visit PSK with original documents for verification",
                    "Pay applicable fee"
                ],
                "required_documents": [
                    "Old Passport (original)", "Aadhaar Card",
                    "PAN Card", "Gazette Notification or Court Affidavit (for name change)"
                ],
                "fees": "₹1,500 (normal) / ₹3,500 (tatkal)",
                "processing_time": "30-45 days (normal) / 7-14 days (tatkal)",
                "tracking_url": "https://www.passportindia.gov.in/AppOnlineProject/statusTracker/trackStatusIn498702"
            },
            "dob": {
                "steps": [
                    "Visit passportindia.gov.in",
                    "Apply for Re-issue → Change in Personal Particulars",
                    "Provide correct DOB with supporting proof",
                    "Book PSK appointment and visit with original documents"
                ],
                "required_documents": [
                    "Birth Certificate (Municipal Corporation)",
                    "School Leaving Certificate / Matriculation Certificate",
                    "Old Passport"
                ],
                "fees": "₹1,500 (normal) / ₹3,500 (tatkal)",
                "processing_time": "30-45 days",
                "tracking_url": "https://www.passportindia.gov.in/AppOnlineProject/statusTracker/trackStatusInp498702"
            }
        }
    },

    "voter_id": {
        "portal_name": "National Voters' Service Portal (NVSP)",
        "portal_url": "https://www.nvsp.in/",
        "offline_option": "Visit nearest Electoral Registration Office (ERO) with Form 8",
        "fields": {
            "name": {
                "steps": [
                    "Visit nvsp.in and login/register with mobile number",
                    "Select 'Correction of Entries in EPIC' (Form 8)",
                    "Fill in the correct name details",
                    "Upload supporting identity proof",
                    "Submit the application",
                    "Track status using Reference ID"
                ],
                "required_documents": [
                    "Aadhaar Card", "Passport", "PAN Card",
                    "Driving License"
                ],
                "fees": "Free of charge",
                "processing_time": "15-30 working days",
                "tracking_url": "https://www.nvsp.in/Forms/Forms/trackstatus"
            },
            "dob": {
                "steps": [
                    "Visit nvsp.in and login",
                    "Select Form 8 for correction",
                    "Update the date of birth field",
                    "Upload age/DOB proof document",
                    "Submit and note the Reference ID"
                ],
                "required_documents": [
                    "Birth Certificate", "10th Mark Sheet",
                    "Aadhaar Card", "Passport"
                ],
                "fees": "Free of charge",
                "processing_time": "15-30 working days",
                "tracking_url": "https://www.nvsp.in/Forms/Forms/trackstatus"
            }
        }
    },
}

# Default fallback for document types not in the database
DEFAULT_GUIDANCE = {
    "steps": [
        "Contact the issuing authority of this document",
        "Request a correction/amendment form",
        "Submit with required supporting documents",
        "Pay applicable fees and obtain acknowledgment"
    ],
    "required_documents": ["Original document", "Valid identity proof", "Address proof"],
    "fees": "Varies by issuing authority",
    "processing_time": "15-45 working days",
    "tracking_url": None
}


def get_correction_guidance(doc_type: str, field: str, mismatch_details: dict = None) -> dict:
    """
    Get official correction guidance for a specific document type and field.

    Args:
        doc_type: The document type key (e.g., "aadhaar", "pan_card")
        field: The mismatched field (e.g., "name", "dob")
        mismatch_details: Optional dict with "found_value" and "expected_value"

    Returns:
        dict with explanation, steps, required_documents, fees, processing_time, portal info
    """
    doc_info = CORRECTION_DATABASE.get(doc_type, {})
    field_info = doc_info.get("fields", {}).get(field, DEFAULT_GUIDANCE)

    # Build human-friendly explanation
    explanation = ""
    if mismatch_details:
        found = mismatch_details.get("found_value", "unknown")
        expected = mismatch_details.get("expected_value", "unknown")
        doc_label = DOC_TYPE_LABELS.get(doc_type, doc_type)
        explanation = (
            f"Your {field} on {doc_label} shows '{found}', "
            f"but other documents show '{expected}'. "
            f"This mismatch needs to be corrected before proceeding."
        )

    return {
        "document_type": doc_type,
        "field": field,
        "explanation": explanation,
        "portal_name": doc_info.get("portal_name", "Contact Issuing Authority"),
        "portal_url": doc_info.get("portal_url"),
        "offline_option": doc_info.get("offline_option", "Visit the issuing office with original documents"),
        "steps": field_info.get("steps", DEFAULT_GUIDANCE["steps"]),
        "required_documents": field_info.get("required_documents", DEFAULT_GUIDANCE["required_documents"]),
        "fees": field_info.get("fees", DEFAULT_GUIDANCE["fees"]),
        "processing_time": field_info.get("processing_time", DEFAULT_GUIDANCE["processing_time"]),
        "tracking_url": field_info.get("tracking_url"),
    }


DOC_TYPE_LABELS = {
    "aadhaar": "Aadhaar Card", "pan_card": "PAN Card",
    "sale_deed": "Sale Deed", "passport": "Passport",
    "voter_id": "Voter ID", "khata_certificate": "Khata Certificate",
    "encumbrance_certificate": "Encumbrance Certificate",
    "property_tax_receipt": "Property Tax Receipt",
}
