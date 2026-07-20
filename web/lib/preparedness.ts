import type { PreparednessProgress } from "./contracts";

export interface PreparednessDisplay {
  percent: number;
  roundedPercent: number;
  statusText: string;
  basis: string;
}

// Completion evidence is drained by a periodic worker. In the worst normal case the event is
// committed just after a 30-second drain, so the status strip must keep checking beyond one full
// worker interval instead of giving up after a few seconds.
const RESULT_REFRESH_DELAYS_MS = [0, 1_500, 3_500, 7_500, 15_000, 35_000, 50_000] as const;
const DEFAULT_REFRESH_DELAYS_MS = [0] as const;

/**
 * Results are scored synchronously, while their independent-evidence receipt is integrated by a
 * worker. Refresh a few times on that route so the global strip cannot stay behind the result for
 * the rest of the session. Other routes retain the normal single request on navigation.
 */
export function preparednessRefreshDelays(pathname: string): readonly number[] {
  return pathname.startsWith("/results/")
    ? RESULT_REFRESH_DELAYS_MS
    : DEFAULT_REFRESH_DELAYS_MS;
}

export function preparednessDisplay(progress: PreparednessProgress): PreparednessDisplay {
  const percent = Math.max(0, Math.min(100, progress.progress_percent));
  const roundedPercent = Math.round(percent);
  const range = progress.estimate;
  const statusText = progress.metric === "TARGET_REQUIRED"
    ? "Target needed"
    : progress.metric === "EVIDENCE_READINESS"
      ? `Baseline phase · ${roundedPercent}%`
      : `Preparedness · ${roundedPercent}%`;
  const basis = range && range.lower_80 !== null && range.upper_80 !== null
    ? `${range.interval_label} ${Math.round(range.lower_80)}–${Math.round(range.upper_80)}`
    : `${progress.evidence.independent_answers}/${progress.evidence.independent_answers_required} independent answers`;
  return { percent, roundedPercent, statusText, basis };
}
