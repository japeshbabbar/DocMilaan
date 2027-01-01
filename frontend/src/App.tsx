import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  FileCheck2,
  FileText,
  Globe,
  Layers,
  Moon,
  Plus,
  Shield,
  Sun,
  Upload,
} from "lucide-react";
import { CheckResultsView } from "./components/CheckResultsView";
import { DocumentEditorCard } from "./components/DocumentEditorCard";
import { ResultsView } from "./components/ResultsView";
import { ScanOverlay } from "./components/ScanOverlay";
import { en } from "./i18n/en";
import { hi } from "./i18n/hi";
import {
  checkSingleDocument,
  compareDocuments,
  extractDocument,
} from "./lib/api";
import type {
  AppMode,
  CheckDocumentResponse,
  CompareResponse,
  EditableDocument,
  Language,
  SupportedDocType,
} from "./lib/types";

function createBlankDoc(docType: SupportedDocType, label: string): EditableDocument {
  return {
    id: crypto.randomUUID(),
    displayName: label,
    documentType: docType,
    ocrConfidence: 0,
    classificationMessage: "",
    fields: {
      document_number: "",
      name: "",
      dob: "",
      gender: "",
      father_name: "",
      address: "",
      expiry_date: "",
    },
  };
}

export default function App() {
  const [lang, setLang] = useState<Language>("en");
  const [dark, setDark] = useState(true);
  const [mode, setMode] = useState<AppMode>("compare");
  const [docs, setDocs] = useState<EditableDocument[]>([]);
  const [unsupportedNotice, setUnsupportedNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isExtracting, setIsExtracting] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [compareResult, setCompareResult] = useState<CompareResponse | null>(null);
  const [checkResult, setCheckResult] = useState<CheckDocumentResponse | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const t = lang === "en" ? en : hi;
  const hasAadhaar = docs.some((d) => d.documentType === "aadhaar");

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);

  function switchMode(nextMode: AppMode) {
    setMode(nextMode);
    setError(null);
    setUnsupportedNotice(null);
    setCompareResult(null);
    setCheckResult(null);
    setDocs([]);
  }

  async function handleFiles(fileList: FileList | null) {
    if (!fileList || fileList.length === 0) return;
    setError(null);
    setUnsupportedNotice(null);
    setCompareResult(null);
    setCheckResult(null);
    setIsExtracting(true);

    try {
      const limit = mode === "check" ? 1 : 6;
      const files = Array.from(fileList).slice(0, limit);
      for (const file of files) {
        const res = await extractDocument(file);
        if (
          !res.supported ||
          res.document_type === "not_supported_yet" ||
          res.document_type === "unknown"
        ) {
          setUnsupportedNotice(`${res.display_name}: ${res.message}`);
          continue;
        }
        const entry: EditableDocument = {
          id: crypto.randomUUID(),
          displayName: res.display_name,
          documentType: res.document_type,
          ocrConfidence: res.ocr_confidence,
          classificationMessage: res.message,
          fields: {
            document_number: res.fields.document_number ?? "",
            name: res.fields.name ?? "",
            dob: res.fields.dob ?? "",
            gender: res.fields.gender ?? "",
            father_name: res.fields.father_name ?? "",
            address: res.fields.address ?? "",
            expiry_date: res.fields.expiry_date ?? "",
          },
        };
        if (mode === "check") {
          setDocs([entry]);
        } else {
          setDocs((prev) => [...prev, entry].slice(0, 6));
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : t.errorGeneric);
    } finally {
      setIsExtracting(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  async function handleCompare() {
    if (!hasAadhaar) {
      setError(t.aadhaarRequiredAlert);
      return;
    }
    if (docs.length < 2) {
      setError(t.needTwoDocs);
      return;
    }
    setError(null);
    setIsProcessing(true);
    try {
      const cmp = await compareDocuments(docs);
      setCompareResult(cmp);
    } catch (err) {
      setError(err instanceof Error ? err.message : t.errorGeneric);
    } finally {
      setIsProcessing(false);
    }
  }

  async function handleCheckSingle() {
    if (docs.length === 0) {
      setError(t.needOneDoc);
      return;
    }
    setError(null);
    setIsProcessing(true);
    try {
      const res = await checkSingleDocument(docs[0]);
      setCheckResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : t.errorGeneric);
    } finally {
      setIsProcessing(false);
    }
  }

  function handleChangeType(id: string, docType: SupportedDocType) {
    setCompareResult(null);
    setCheckResult(null);
    setDocs((prev) =>
      prev.map((d) => (d.id === id ? { ...d, documentType: docType } : d)),
    );
  }

  function handleChangeField(
    id: string,
    field: keyof EditableDocument["fields"],
    value: string,
  ) {
    setCompareResult(null);
    setCheckResult(null);
    setDocs((prev) =>
      prev.map((d) =>
        d.id === id ? { ...d, fields: { ...d.fields, [field]: value } } : d,
      ),
    );
  }

  function handleRemove(id: string) {
    setCompareResult(null);
    setCheckResult(null);
    setDocs((prev) => prev.filter((d) => d.id !== id));
  }

  function handleAddManual() {
    setCompareResult(null);
    setCheckResult(null);
    if (mode === "check") {
      setDocs([createBlankDoc("driving_licence", `${t.docNames.driving_licence} (manual)`)]);
      return;
    }
    const nextType: SupportedDocType =
      !hasAadhaar ? "aadhaar" : docs.length === 1 ? "pan" : "passport";
    setDocs((prev) => [
      ...prev,
      createBlankDoc(nextType, `${t.docNames[nextType]} (manual)`),
    ]);
  }

  function handleStartOver() {
    setDocs([]);
    setCompareResult(null);
    setCheckResult(null);
    setError(null);
    setUnsupportedNotice(null);
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-navy-950 dark:text-slate-100">
      {/* Header */}
      <header className="sticky top-0 z-20 border-b border-slate-200/80 bg-white/90 backdrop-blur dark:border-navy-800 dark:bg-navy-950/90">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-navy-900 text-accent-400 dark:bg-navy-800">
              <FileText className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-slate-900 dark:text-white">
                {t.brand}
              </h1>
              <p className="hidden text-xs text-slate-500 dark:text-slate-400 sm:block">
                {t.tagline}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setLang((prev) => (prev === "en" ? "hi" : "en"))}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:border-accent-500 dark:border-navy-700 dark:bg-navy-900 dark:text-slate-200"
            >
              <Globe className="h-3.5 w-3.5" aria-hidden="true" />
              {t.langLabel}
            </button>
            <button
              type="button"
              onClick={() => setDark((prev) => !prev)}
              aria-label={dark ? t.themeLight : t.themeDark}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:border-accent-500 dark:border-navy-700 dark:bg-navy-900 dark:text-slate-200"
            >
              {dark ? (
                <Sun className="h-3.5 w-3.5" aria-hidden="true" />
              ) : (
                <Moon className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              <span className="hidden sm:inline">
                {dark ? t.themeLight : t.themeDark}
              </span>
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-5xl space-y-10 px-4 py-8 sm:px-6 sm:py-12">
        {/* Honest independent-service banner */}
        <div className="flex items-start gap-3 rounded-2xl border border-slate-200 bg-white p-4 text-sm text-slate-700 dark:border-navy-800 dark:bg-navy-900/70 dark:text-slate-300">
          <Shield
            className="mt-0.5 h-4 w-4 shrink-0 text-teal-600 dark:text-accent-400"
            aria-hidden="true"
          />
          <div className="space-y-1">
            <p className="font-medium text-slate-900 dark:text-slate-100">
              {t.independentBanner}
            </p>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              {t.scopeNote}
            </p>
          </div>
        </div>

        {/* Landing Disclaimer: What DocMilaan Can & Cannot Do */}
        <section
          aria-labelledby="disclaimer-heading"
          className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-navy-800 dark:bg-navy-900"
        >
          <h2
            id="disclaimer-heading"
            className="text-lg font-bold tracking-tight text-slate-900 dark:text-white"
          >
            {t.disclaimerTitle}
          </h2>
          <div className="mt-4 grid gap-6 md:grid-cols-2">
            <div className="space-y-2.5">
              <p className="inline-flex items-center gap-1.5 text-sm font-semibold text-teal-700 dark:text-accent-400">
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                {t.disclaimerCanTitle}
              </p>
              <ul className="space-y-1.5 text-sm text-slate-600 dark:text-slate-300">
                {t.disclaimerCanItems.map((item, idx) => (
                  <li key={idx}>• {item}</li>
                ))}
              </ul>
            </div>

            <div className="space-y-2.5">
              <p className="inline-flex items-center gap-1.5 text-sm font-semibold text-amber-700 dark:text-amber-300">
                <AlertTriangle className="h-4 w-4" aria-hidden="true" />
                {t.disclaimerCannotTitle}
              </p>
              <ul className="space-y-1.5 text-sm text-slate-600 dark:text-slate-300">
                {t.disclaimerCannotItems.map((item, idx) => (
                  <li key={idx}>• {item}</li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        {/* Two Mode Selector */}
        <section className="grid gap-4 sm:grid-cols-2" aria-label="Mode selector">
          <button
            type="button"
            onClick={() => switchMode("compare")}
            className={`flex items-start gap-3 rounded-2xl border p-5 text-left transition ${
              mode === "compare"
                ? "border-accent-500 bg-white ring-1 ring-accent-500/30 dark:bg-navy-900"
                : "border-slate-200 bg-white/60 hover:border-slate-300 dark:border-navy-800 dark:bg-navy-900/40"
            }`}
          >
            <Layers
              className={`mt-0.5 h-5 w-5 shrink-0 ${
                mode === "compare"
                  ? "text-teal-600 dark:text-accent-400"
                  : "text-slate-400"
              }`}
              aria-hidden="true"
            />
            <div>
              <p className="text-base font-semibold text-slate-900 dark:text-white">
                {t.modeCompareTitle}
              </p>
              <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
                {t.modeCompareDesc}
              </p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => switchMode("check")}
            className={`flex items-start gap-3 rounded-2xl border p-5 text-left transition ${
              mode === "check"
                ? "border-accent-500 bg-white ring-1 ring-accent-500/30 dark:bg-navy-900"
                : "border-slate-200 bg-white/60 hover:border-slate-300 dark:border-navy-800 dark:bg-navy-900/40"
            }`}
          >
            <FileCheck2
              className={`mt-0.5 h-5 w-5 shrink-0 ${
                mode === "check"
                  ? "text-teal-600 dark:text-accent-400"
                  : "text-slate-400"
              }`}
              aria-hidden="true"
            />
            <div>
              <p className="text-base font-semibold text-slate-900 dark:text-white">
                {t.modeCheckTitle}
              </p>
              <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
                {t.modeCheckDesc}
              </p>
            </div>
          </button>
        </section>

        {/* Upload Section */}
        <section className="space-y-4" aria-labelledby="upload-heading">
          <div className="space-y-1">
            <h2
              id="upload-heading"
              className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white"
            >
              {t.uploadTitle}
            </h2>
            <p className="text-sm text-slate-600 dark:text-slate-400">
              {mode === "compare" ? t.uploadSubtitleCompare : t.uploadSubtitleCheck}
            </p>
          </div>

          <div
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              void handleFiles(e.dataTransfer.files);
            }}
            onClick={() => fileInputRef.current?.click()}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                fileInputRef.current?.click();
              }
            }}
            role="button"
            tabIndex={0}
            className="cursor-pointer rounded-2xl border-2 border-dashed border-slate-300 bg-white px-6 py-10 text-center transition-colors hover:border-accent-500 dark:border-navy-700 dark:bg-navy-900/60 dark:hover:border-accent-400"
          >
            <Upload
              className="mx-auto h-8 w-8 text-teal-600 dark:text-accent-400"
              aria-hidden="true"
            />
            <p className="mt-3 text-base font-semibold text-slate-900 dark:text-white">
              {t.uploadDrop}
            </p>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              {t.uploadHint}
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept=".png,.jpg,.jpeg,.pdf"
              multiple={mode === "compare"}
              onChange={(e) => void handleFiles(e.target.files)}
              className="hidden"
            />
          </div>

          {isExtracting && (
            <ScanOverlay
              title={t.scanningTitle}
              subtitle={t.scanningSubtitle}
            />
          )}

          {unsupportedNotice && (
            <div
              role="alert"
              className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-200"
            >
              <strong className="font-semibold">{t.unsupportedTitle}: </strong>
              {unsupportedNotice}
            </div>
          )}

          {error && (
            <div
              role="alert"
              className="rounded-xl border border-rose-300 bg-rose-50 p-4 text-sm text-rose-900 dark:border-rose-500/40 dark:bg-rose-500/10 dark:text-rose-200"
            >
              {error}
            </div>
          )}
        </section>

        {/* Review & Edit Extracted Fields */}
        <section className="space-y-4" aria-labelledby="review-heading">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div className="space-y-1">
              <h2
                id="review-heading"
                className="text-xl font-bold tracking-tight text-slate-900 dark:text-white"
              >
                {t.reviewTitle}
              </h2>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                {t.reviewSubtitle}
              </p>
            </div>

            <button
              type="button"
              onClick={handleAddManual}
              disabled={mode === "compare" && docs.length >= 6}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 hover:border-accent-500 disabled:opacity-50 dark:border-navy-600 dark:bg-navy-900 dark:text-slate-100"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              {t.addManualDoc}
            </button>
          </div>

          {mode === "compare" && docs.length > 0 && !hasAadhaar && (
            <div
              role="alert"
              className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-200"
            >
              {t.aadhaarRequiredAlert}
            </div>
          )}

          {docs.length > 0 && (
            <div className="space-y-4">
              {docs.map((doc) => (
                <DocumentEditorCard
                  key={doc.id}
                  doc={doc}
                  t={t}
                  isReference={mode === "compare" && doc.documentType === "aadhaar"}
                  onChangeType={handleChangeType}
                  onChangeField={handleChangeField}
                  onRemove={handleRemove}
                />
              ))}

              <div className="pt-2">
                {mode === "compare" ? (
                  <button
                    type="button"
                    onClick={() => void handleCompare()}
                    disabled={isProcessing || !hasAadhaar || docs.length < 2}
                    className="inline-flex w-full items-center justify-center rounded-xl bg-accent-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-accent-500 disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto"
                  >
                    {t.compareButton}
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={() => void handleCheckSingle()}
                    disabled={isProcessing || docs.length === 0}
                    className="inline-flex w-full items-center justify-center rounded-xl bg-accent-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-accent-500 disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto"
                  >
                    {t.checkButton}
                  </button>
                )}
              </div>
            </div>
          )}

          {isProcessing && (
            <ScanOverlay
              title={mode === "compare" ? t.comparingTitle : t.checkingTitle}
              subtitle={t.scanningSubtitle}
            />
          )}
        </section>

        {/* Results */}
        {compareResult && mode === "compare" && (
          <ResultsView
            result={compareResult}
            t={t}
            onStartOver={handleStartOver}
          />
        )}
        {checkResult && mode === "check" && (
          <CheckResultsView
            result={checkResult}
            t={t}
            onStartOver={handleStartOver}
          />
        )}
      </main>

      <footer className="mt-16 border-t border-slate-200 bg-white py-6 dark:border-navy-800 dark:bg-navy-950">
        <div className="mx-auto max-w-5xl px-4 text-center text-xs text-slate-500 dark:text-slate-400 sm:px-6">
          {t.privacyFooter}
        </div>
      </footer>
    </div>
  );
}
