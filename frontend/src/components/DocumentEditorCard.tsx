import { Trash2 } from "lucide-react";
import type { Translations } from "../i18n/en";
import type { EditableDocument, SupportedDocType } from "../lib/types";

interface DocumentEditorCardProps {
  doc: EditableDocument;
  t: Translations;
  isReference?: boolean;
  onChangeType: (id: string, docType: SupportedDocType) => void;
  onChangeField: (
    id: string,
    field: keyof EditableDocument["fields"],
    value: string,
  ) => void;
  onRemove: (id: string) => void;
}

const BASE_FIELD_ORDER: (keyof EditableDocument["fields"])[] = [
  "document_number",
  "name",
  "dob",
  "gender",
  "father_name",
  "address",
];

export function DocumentEditorCard({
  doc,
  t,
  isReference = false,
  onChangeType,
  onChangeField,
  onRemove,
}: DocumentEditorCardProps) {
  const showExpiry =
    doc.documentType === "passport" || doc.documentType === "driving_licence";
  const fields = showExpiry
    ? [...BASE_FIELD_ORDER, "expiry_date" as const]
    : BASE_FIELD_ORDER;

  return (
    <article
      className={`rounded-2xl border bg-white p-5 shadow-sm transition-colors dark:bg-navy-900 ${
        isReference
          ? "border-accent-500/60 ring-1 ring-accent-500/20"
          : "border-slate-200 dark:border-navy-700"
      }`}
    >
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4 dark:border-navy-800">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <p className="text-sm font-medium text-slate-700 dark:text-slate-200">
              {doc.displayName}
            </p>
            {isReference && (
              <span className="rounded-full bg-teal-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-teal-700 dark:bg-accent-500/15 dark:text-accent-400">
                {t.referenceBadge}
              </span>
            )}
          </div>
          {doc.ocrConfidence > 0 && (
            <p className="text-xs text-slate-500 dark:text-slate-400">
              {t.ocrConfidenceLabel}: {Math.round(doc.ocrConfidence * 100)}%
            </p>
          )}
        </div>

        <div className="flex items-center gap-2">
          <label className="sr-only" htmlFor={`type-${doc.id}`}>
            {t.docTypeLabel}
          </label>
          <select
            id={`type-${doc.id}`}
            value={doc.documentType}
            onChange={(e) =>
              onChangeType(doc.id, e.target.value as SupportedDocType)
            }
            className="rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-sm font-medium text-slate-900 dark:border-navy-600 dark:bg-navy-800 dark:text-slate-100"
          >
            <option value="aadhaar">{t.docNames.aadhaar}</option>
            <option value="pan">{t.docNames.pan}</option>
            <option value="passport">{t.docNames.passport}</option>
            <option value="driving_licence">{t.docNames.driving_licence}</option>
          </select>

          <button
            type="button"
            onClick={() => onRemove(doc.id)}
            aria-label={`${t.removeDoc} ${doc.displayName}`}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:border-rose-300 hover:text-rose-600 dark:border-navy-700 dark:text-slate-300 dark:hover:border-rose-500/50 dark:hover:text-rose-300"
          >
            <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="hidden sm:inline">{t.removeDoc}</span>
          </button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {fields.map((field) => {
          const inputId = `${doc.id}-${field}`;
          const isAddress = field === "address";
          return (
            <div key={field} className={isAddress ? "sm:col-span-2" : ""}>
              <label
                htmlFor={inputId}
                className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
              >
                {t.fields[field]}
              </label>
              <input
                id={inputId}
                type="text"
                value={doc.fields[field]}
                onChange={(e) => onChangeField(doc.id, field, e.target.value)}
                placeholder={
                  field === "dob" || field === "expiry_date" ? "DD/MM/YYYY" : ""
                }
                autoComplete="off"
                className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-accent-500 dark:border-navy-700 dark:bg-navy-800 dark:text-slate-100 dark:placeholder:text-slate-500"
              />
            </div>
          );
        })}
      </div>
    </article>
  );
}
