import { ExternalLink, RotateCcw } from "lucide-react";
import type { Translations } from "../i18n/en";
import { isSafeOfficialUrl } from "../lib/api";
import type { CompareResponse } from "../lib/types";
import { StatusBadge } from "./StatusBadge";

interface ResultsViewProps {
  result: CompareResponse;
  t: Translations;
  onStartOver: () => void;
}

export function ResultsView({ result, t, onStartOver }: ResultsViewProps) {
  return (
    <section className="space-y-8" aria-labelledby="results-heading">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <h2
            id="results-heading"
            className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white"
          >
            {t.resultsTitle}
          </h2>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            {result.checked_note} · {result.authenticity_note}
          </p>
        </div>

        <button
          type="button"
          onClick={onStartOver}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-800 hover:border-accent-500 dark:border-navy-600 dark:bg-navy-900 dark:text-slate-100 dark:hover:border-accent-400"
        >
          <RotateCcw className="h-4 w-4" aria-hidden="true" />
          {t.startOver}
        </button>
      </div>

      {/* Summary counts (real computed results only) */}
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-navy-700 dark:bg-navy-900">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            {t.summaryMatch}
          </p>
          <p className="mt-1 text-3xl font-bold text-teal-600 dark:text-accent-400">
            {result.summary.match}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-navy-700 dark:bg-navy-900">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            {t.summaryCheck}
          </p>
          <p className="mt-1 text-3xl font-bold text-amber-600 dark:text-amber-300">
            {result.summary.check_manually}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-navy-700 dark:bg-navy-900">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            {t.summaryMismatch}
          </p>
          <p className="mt-1 text-3xl font-bold text-rose-600 dark:text-rose-300">
            {result.summary.likely_mismatch}
          </p>
        </div>
      </div>

      {/* Side-by-side comparison table against Aadhaar */}
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-navy-700 dark:bg-navy-900">
        <div className="border-b border-slate-200 px-5 py-4 dark:border-navy-800">
          <h3 className="text-base font-semibold text-slate-900 dark:text-white">
            {t.sideBySideTitle}
          </h3>
        </div>

        {result.comparisons.length === 0 ? (
          <p className="p-6 text-sm text-slate-600 dark:text-slate-400">
            {t.noSharedFields}
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] border-collapse text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500 dark:bg-navy-800/70 dark:text-slate-400">
                <tr>
                  <th className="px-5 py-3 font-semibold">{t.fieldCol}</th>
                  <th className="px-5 py-3 font-semibold">{t.refCol}</th>
                  <th className="px-5 py-3 font-semibold">{t.otherCol}</th>
                  <th className="px-5 py-3 font-semibold">{t.statusCol}</th>
                  <th className="px-5 py-3 font-semibold">{t.reasonCol}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
                {result.comparisons.map((item, idx) => (
                  <tr key={`${item.field}-${item.doc_a}-${item.doc_b}-${idx}`}>
                    <td className="px-5 py-4 font-semibold text-slate-900 dark:text-slate-100">
                      {t.fields[item.field]}
                    </td>
                    <td className="px-5 py-4">
                      <span className="block text-[11px] font-semibold uppercase text-teal-700 dark:text-accent-400">
                        {t.docNames[item.doc_a]}
                      </span>
                      <span className="text-slate-900 dark:text-slate-100">
                        {item.value_a}
                      </span>
                    </td>
                    <td className="px-5 py-4">
                      <span className="block text-[11px] font-semibold uppercase text-slate-500 dark:text-slate-400">
                        {t.docNames[item.doc_b]}
                      </span>
                      <span className="text-slate-900 dark:text-slate-100">
                        {item.value_b}
                      </span>
                    </td>
                    <td className="px-5 py-4 whitespace-nowrap">
                      <StatusBadge status={item.status} />
                    </td>
                    <td className="px-5 py-4 text-slate-600 dark:text-slate-300">
                      {item.reason}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Fix steps */}
      <div className="space-y-4">
        <h3 className="text-lg font-semibold text-slate-900 dark:text-white">
          {t.fixStepsTitle}
        </h3>

        {result.fix_steps.length === 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-5 text-sm text-slate-600 dark:border-navy-700 dark:bg-navy-900 dark:text-slate-300">
            {t.fixStepsEmpty}
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {result.fix_steps.map((guide) => {
              const safeUrl = isSafeOfficialUrl(guide.official_source_url)
                ? guide.official_source_url
                : null;
              return (
                <article
                  key={`${guide.document_type}-${guide.field}`}
                  className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 dark:border-navy-700 dark:bg-navy-900"
                >
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h4 className="text-base font-semibold text-slate-900 dark:text-white">
                        {guide.display_name} —{" "}
                        {t.fields[guide.field as keyof Translations["fields"]] ??
                          guide.field}
                      </h4>
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600 dark:bg-navy-800 dark:text-slate-300">
                        {guide.rules_version}
                      </span>
                    </div>

                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {t.departmentLabel}: {guide.department} · {guide.checked_note}
                    </p>

                    {guide.provider_note && (
                      <p className="rounded-lg bg-slate-50 p-2.5 text-xs text-slate-700 dark:bg-navy-800 dark:text-slate-200">
                        {guide.provider_note}
                      </p>
                    )}

                    <ol className="list-decimal space-y-2 pl-5 text-sm text-slate-700 dark:text-slate-200">
                      {guide.steps.map((step, idx) => (
                        <li key={idx}>{step}</li>
                      ))}
                    </ol>
                  </div>

                  {safeUrl && (
                    <div className="mt-5 border-t border-slate-100 pt-4 dark:border-navy-800">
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
        )}
      </div>

      {/* Published guideline checks */}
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
                  {t.docNames[rule.document_type]}: {rule.description}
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
    </section>
  );
}
