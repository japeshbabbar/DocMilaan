import { ExternalLink, RotateCcw } from "lucide-react";
import type { Translations } from "../i18n/en";
import { isSafeOfficialUrl } from "../lib/api";
import type { CheckDocumentResponse } from "../lib/types";
import { StatusBadge } from "./StatusBadge";

interface CheckResultsViewProps {
  result: CheckDocumentResponse;
  t: Translations;
  onStartOver: () => void;
}

export function CheckResultsView({
  result,
  t,
  onStartOver,
}: CheckResultsViewProps) {
  return (
    <section className="space-y-8" aria-labelledby="check-results-heading">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <h2
            id="check-results-heading"
            className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white"
          >
            {t.checkResultsTitle}: {t.docNames[result.document.document_type]}
          </h2>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            {result.checked_note} · {result.authenticity_note}
          </p>
        </div>

        <button
          type="button"
          onClick={onStartOver}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-800 hover:border-accent-500 dark:border-navy-600 dark:bg-navy-900 dark:text-slate-100"
        >
          <RotateCcw className="h-4 w-4" aria-hidden="true" />
          {t.startOver}
        </button>
      </div>

      {/* Validity card */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-navy-700 dark:bg-navy-900">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-1">
            <h3 className="text-base font-semibold text-slate-900 dark:text-white">
              {t.validityHeading}
            </h3>
            <p className="text-sm text-slate-600 dark:text-slate-300">
              {result.validity.reason}
            </p>
          </div>
          <StatusBadge status={result.validity.status} />
        </div>
      </div>

      {/* Rule checks */}
      <div className="rounded-2xl border border-slate-200 bg-white dark:border-navy-700 dark:bg-navy-900">
        <div className="border-b border-slate-200 px-5 py-4 dark:border-navy-800">
          <h3 className="text-base font-semibold text-slate-900 dark:text-white">
            {t.ruleCheckTitle}
          </h3>
        </div>
        <ul className="divide-y divide-slate-100 dark:divide-navy-800">
          {result.rule_checks.map((rule, idx) => (
            <li
              key={`${rule.rule_id}-${idx}`}
              className="flex flex-wrap items-center justify-between gap-3 px-5 py-4"
            >
              <div className="space-y-1">
                <p className="text-sm font-medium text-slate-900 dark:text-slate-100">
                  {rule.description}
                </p>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {rule.reason} · {rule.checked_note}
                </p>
              </div>
              <StatusBadge status={rule.status} />
            </li>
          ))}
        </ul>
      </div>

      {/* Renewal / fix steps if expired or expiring soon */}
      {result.fix_steps.length > 0 && (
        <div className="space-y-4">
          <h3 className="text-lg font-semibold text-slate-900 dark:text-white">
            {t.fixStepsTitle}
          </h3>
          <div className="grid gap-4 md:grid-cols-2">
            {result.fix_steps.map((guide) => {
              const safeUrl = isSafeOfficialUrl(guide.official_source_url)
                ? guide.official_source_url
                : null;
              return (
                <article
                  key={`${guide.document_type}-${guide.field}`}
                  className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-navy-700 dark:bg-navy-900"
                >
                  <h4 className="text-base font-semibold text-slate-900 dark:text-white">
                    {guide.display_name} —{" "}
                    {t.fields[guide.field as keyof Translations["fields"]] ??
                      guide.field}
                  </h4>
                  <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                    {t.departmentLabel}: {guide.department} · {guide.checked_note}
                  </p>
                  <ol className="mt-3 list-decimal space-y-2 pl-5 text-sm text-slate-700 dark:text-slate-200">
                    {guide.steps.map((step, idx) => (
                      <li key={idx}>{step}</li>
                    ))}
                  </ol>
                  {safeUrl && (
                    <div className="mt-4 border-t border-slate-100 pt-3 dark:border-navy-800">
                      <a
                        href={safeUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 text-sm font-semibold text-teal-700 hover:underline dark:text-accent-400"
                      >
                        {t.openOfficialPortal}
                        <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                      </a>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
