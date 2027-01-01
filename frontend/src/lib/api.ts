import type {
  CheckDocumentResponse,
  CompareResponse,
  EditableDocument,
  ExtractResponse,
} from "./types";

const ALLOWED_LINK_DOMAINS = [
  "uidai.gov.in",
  "incometax.gov.in",
  "passportindia.gov.in",
  "voters.eci.gov.in",
  "parivahan.gov.in",
  "onlineservices.nsdl.com",
  "proteantech.in",
  "pan.utiitsl.com",
];

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export function isSafeOfficialUrl(rawUrl: string): boolean {
  try {
    const parsed = new URL(rawUrl);
    if (parsed.protocol !== "https:") return false;
    const host = parsed.hostname.toLowerCase();
    return ALLOWED_LINK_DOMAINS.some(
      (domain) => host === domain || host.endsWith(`.${domain}`),
    );
  } catch {
    return false;
  }
}

function serializeFields(doc: EditableDocument) {
  return {
    document_number: doc.fields.document_number.trim() || null,
    name: doc.fields.name.trim() || null,
    dob: doc.fields.dob.trim() || null,
    gender: doc.fields.gender.trim() || null,
    father_name: doc.fields.father_name.trim() || null,
    address: doc.fields.address.trim() || null,
    expiry_date: doc.fields.expiry_date.trim() || null,
  };
}

export async function extractDocument(file: File): Promise<ExtractResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE}/api/extract`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    let message = "Could not process this document.";
    try {
      const err = (await response.json()) as { detail?: string };
      if (err.detail) message = err.detail;
    } catch {
      // Keep default message
    }
    throw new Error(message);
  }

  return (await response.json()) as ExtractResponse;
}

export async function compareDocuments(
  docs: EditableDocument[],
): Promise<CompareResponse> {
  const response = await fetch(`${API_BASE}/api/compare`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      documents: docs.map((doc) => ({
        document_type: doc.documentType,
        fields: serializeFields(doc),
      })),
    }),
  });

  if (!response.ok) {
    let message = "Could not compare these documents.";
    try {
      const err = (await response.json()) as { detail?: string };
      if (err.detail) message = err.detail;
    } catch {
      // Keep default message
    }
    throw new Error(message);
  }

  return (await response.json()) as CompareResponse;
}

export async function checkSingleDocument(
  doc: EditableDocument,
): Promise<CheckDocumentResponse> {
  const response = await fetch(`${API_BASE}/api/check`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      document: {
        document_type: doc.documentType,
        fields: serializeFields(doc),
      },
    }),
  });

  if (!response.ok) {
    let message = "Could not check this document.";
    try {
      const err = (await response.json()) as { detail?: string };
      if (err.detail) message = err.detail;
    } catch {
      // Keep default message
    }
    throw new Error(message);
  }

  return (await response.json()) as CheckDocumentResponse;
}
