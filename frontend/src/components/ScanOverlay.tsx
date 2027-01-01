interface ScanOverlayProps {
  title: string;
  subtitle: string;
}

/**
 * Shown strictly while a real backend OCR or comparison request is in flight.
 */
export function ScanOverlay({ title, subtitle }: ScanOverlayProps) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="relative overflow-hidden rounded-2xl border border-accent-500/40 bg-white/90 p-8 text-center shadow-sm dark:bg-navy-900/90"
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 h-full"
      >
        <div className="animate-scan-line h-1 w-full bg-gradient-to-r from-transparent via-accent-400 to-transparent" />
      </div>
      <div className="relative z-10 mx-auto max-w-md space-y-2">
        <div className="mx-auto h-10 w-10 rounded-full border-2 border-accent-500/30 border-t-accent-500 animate-spin" />
        <p className="text-base font-semibold text-slate-900 dark:text-slate-100">
          {title}
        </p>
        <p className="text-sm text-slate-600 dark:text-slate-400">{subtitle}</p>
      </div>
    </div>
  );
}
