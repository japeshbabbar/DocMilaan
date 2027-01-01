export type SupportedDocType = "aadhaar" | "pan" | "passport" | "driving_licence";
export type MatchStatus = "Match" | "Likely mismatch" | "Check manually";
export type Language = "en" | "hi";
export type AppMode = "compare" | "check";

export interface ExtractedFields {
  document_number: string | null;
  name: string | null;
  dob: string | null;
  gender: string | null;
  father_name: string | null;
  address: string | null;
  expiry_date: string | null;
}

export interface ExtractResponse {
  display_name: string;
  detected_mime: string;
  document_type: SupportedDocType | "not_supported_yet" | "unknown";
  detected_hint?: string | null;
  supported: boolean;
  label: string;
  message: string;
  classification_confidence: number;
  ocr_confidence: number;
  ocr_engine: string;
  fields: ExtractedFields;
  stored: boolean;
}

export interface EditableDocument {
  id: string;
  displayName: string;
  documentType: SupportedDocType;
  ocrConfidence: number;
  classificationMessage: string;
  fields: {
    document_number: string;
    name: string;
    dob: string;
    gender: string;
    father_name: string;
    address: string;
    expiry_date: string;
  };
}

export interface ComparisonItem {
  field: keyof ExtractedFields;
  doc_a: SupportedDocType;
  doc_b: SupportedDocType;
  value_a: string;
  value_b: string;
  status: MatchStatus;
  reason: string;
}

export interface RuleCheckItem {
  rule_id: string;
  rules_version: string;
  document_type: SupportedDocType;
  field: string;
  description: string;
  status: MatchStatus;
  reason: string;
  department: string;
  official_source_url: string;
  last_checked: string;
  checked_note: string;
}

export interface FixStepGuide {
  document_type: SupportedDocType;
  display_name: string;
  field: string;
  rules_version: string;
  department: string;
  official_source_url: string;
  last_checked: string;
  checked_note: string;
  provider_note?: string | null;
  steps: string[];
}

export interface CompareResponse {
  reference_document_type: "aadhaar";
  comparisons: ComparisonItem[];
  rule_checks: RuleCheckItem[];
  fix_steps: FixStepGuide[];
  checked_note: string;
  authenticity_note: string;
  summary: {
    match: number;
    likely_mismatch: number;
    check_manually: number;
  };
  documents: { document_type: SupportedDocType; fields: ExtractedFields }[];
  independent_service: boolean;
  stored: boolean;
}

export interface ValidityInfo {
  status: MatchStatus;
  state: string;
  expiry_date: string | null;
  days_remaining?: number;
  reason: string;
}

export interface CheckDocumentResponse {
  document: { document_type: SupportedDocType; fields: ExtractedFields };
  validity: ValidityInfo;
  rule_checks: RuleCheckItem[];
  fix_steps: FixStepGuide[];
  checked_note: string;
  authenticity_note: string;
  independent_service: boolean;
  stored: boolean;
}
