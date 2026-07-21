"use client";

import Link from "next/link";
import { ApiError } from "@/lib/api";
import type { AssessmentLimitRecovery } from "@/lib/error-safety";

function assessmentResetLabel(recovery: AssessmentLimitRecovery) {
  if (recovery.retryAt) {
    const reset = new Date(recovery.retryAt);
    if (Number.isFinite(reset.getTime())) {
      return new Intl.DateTimeFormat("en-IN", {
        day: "numeric",
        month: "short",
        hour: "numeric",
        minute: "2-digit",
      }).format(reset);
    }
  }
  const hours = Math.floor(recovery.retryAfterSeconds / 3_600);
  const minutes = Math.max(1, Math.ceil((recovery.retryAfterSeconds % 3_600) / 60));
  if (hours > 0) return `in about ${hours} hr${hours === 1 ? "" : "s"} ${minutes < 60 ? `${minutes} min` : ""}`.trim();
  return `in about ${minutes} minute${minutes === 1 ? "" : "s"}`;
}

function AssessmentLimitState({ error }: { error: ApiError }) {
  const recovery = error.assessmentLimit;
  if (!recovery) return null;
  const fullMockOnly = error.isDailyFullMockLimit;
  const allocationSummary = recovery.limit !== null && recovery.attemptsUsed !== null
    ? `${recovery.attemptsUsed} of ${recovery.limit} rolling allocation${recovery.limit === 1 ? "" : "s"} have been used.`
    : "The rolling allocation has been used.";
  return (
    <div className="state-panel state-error state-allocation-limit" role="alert">
      <p className="eyebrow">Saved work is safe</p>
      <h2>{fullMockOnly ? "Today’s full-mock allocation is paused." : "New tests are paused for now."}</h2>
      <p>{allocationSummary} New and abandoned attempts count; resuming an active attempt never consumes another allocation.</p>
      <p className="fine-print">
        {fullMockOnly ? "Another full mock" : "Another assessment"} becomes available in this rolling 24-hour window at <time dateTime={recovery.retryAt ?? undefined}>{assessmentResetLabel(recovery)}</time>.
      </p>
      <p>You can keep studying without creating another test: review the latest completed paper, revisit mistakes, or inspect the wider plan.</p>
      <div className="button-row">
        {recovery.latestCompletedAttemptId && (
          <Link className="button" href={`/results/${recovery.latestCompletedAttemptId}`}>Review latest test</Link>
        )}
        <Link className="text-link" href="/mistakes">Review mistakes</Link>
        <Link className="text-link" href="/plan">See study plan</Link>
        {fullMockOnly && <Link className="text-link" href="/dashboard">Continue focused work</Link>}
      </div>
    </div>
  );
}

function ExamCycleSetupState({ retry }: { retry?: () => void }) {
  return (
    <div className="state-panel state-setup" role="status" aria-live="polite">
      <p className="eyebrow">Setup pending</p>
      <h2>The NEET-PG study cycle is being set up.</h2>
      <p>An administrator still needs to publish the current exam cycle before Clarity can build your study plan.</p>
      <p className="fine-print">No study plan, preparedness level, or score has been inferred.</p>
      <div className="button-row">
        {retry && <button className="button" onClick={retry}>Check again</button>}
        <Link className="text-link" href="/">Return home</Link>
      </div>
    </div>
  );
}

function ContentSetupState({ error, retry }: { error: ApiError; retry?: () => void }) {
  return (
    <div className="state-panel state-content" role="status" aria-live="polite">
      <p className="eyebrow">Content not ready</p>
      <h2>The reviewed question set is still being prepared.</h2>
      <p>{error.message}</p>
      <p className="fine-print">Clarity never invents replacement questions. An operator must release enough eligible items before this assessment can begin.</p>
      <div className="button-row">
        {retry && <button className="button" onClick={retry}>Check again</button>}
        <Link className="text-link" href="/dashboard">Return to dashboard</Link>
      </div>
    </div>
  );
}

export function LoadingState({ label = "Loading your next step…" }: { label?: string }) {
  return (
    <div className="state-panel" role="status" aria-live="polite">
      <span className="loading-rule" aria-hidden="true" />
      <p>{label}</p>
    </div>
  );
}

export function ErrorState({
  error,
  retry,
  title,
}: {
  error: unknown;
  retry?: () => void;
  title?: string;
}) {
  const apiError = error instanceof ApiError ? error : null;
  const dailyAllocationLimit = Boolean(apiError?.isDailyAssessmentLimit || apiError?.isDailyFullMockLimit);
  const contentUnavailable = apiError?.isContentUnavailable;
  const offline = apiError?.isOffline;
  if (apiError && dailyAllocationLimit) return <AssessmentLimitState error={apiError} />;
  if (apiError?.isExamCycleNotConfigured) return <ExamCycleSetupState retry={retry} />;
  if (apiError && contentUnavailable) return <ContentSetupState error={apiError} retry={retry} />;
  return (
    <div className="state-panel state-error" role="alert">
      <p className="eyebrow">{offline ? "Connection interrupted" : "Something went wrong"}</p>
      <h2>{title ?? "We couldn’t load this safely."}</h2>
      <p>
        {error instanceof Error ? error.message : "Please try again. No answer or score was assumed saved."}
      </p>
      {apiError?.retryAfterSeconds && (
        <p className="fine-print">Try again in about {apiError.retryAfterSeconds} second{apiError.retryAfterSeconds === 1 ? "" : "s"}. Your completed work is already saved.</p>
      )}
      <div className="button-row">
        {retry && <button className="button" onClick={retry}>Try again</button>}
        <Link className="text-link" href="/dashboard">Return to dashboard</Link>
      </div>
    </div>
  );
}

export function EmptyState({ title, body, action }: { title: string; body: string; action?: React.ReactNode }) {
  return (
    <div className="state-panel state-empty">
      <p className="eyebrow">Nothing due</p>
      <h2>{title}</h2>
      <p>{body}</p>
      {action}
    </div>
  );
}

export function MasteryBar({ value, label }: { value: number | null; label: string }) {
  const percent = value === null ? 0 : Math.max(0, Math.min(100, Math.round(value * 100)));
  return (
    <div className="mastery-bar-wrap">
      <div className="mastery-label"><span>{label}</span><strong>{value === null ? "Not measured" : `${percent}%`}</strong></div>
      <div className="mastery-track" aria-label={`${label}: ${value === null ? "not measured" : `${percent} percent`}`}>
        <span style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}

export function formatActivity(type: string) {
  return type.toLowerCase().replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric" }).format(new Date(value));
}

export function formatMinutes(seconds: number) {
  const minutes = Math.floor(seconds / 60);
  const remaining = seconds % 60;
  return `${minutes}:${String(remaining).padStart(2, "0")}`;
}
