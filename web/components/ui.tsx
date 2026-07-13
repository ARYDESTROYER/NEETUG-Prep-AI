"use client";

import Link from "next/link";
import { ApiError } from "@/lib/api";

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
  const contentUnavailable = apiError?.isContentUnavailable;
  const offline = apiError?.isOffline;
  return (
    <div className={`state-panel state-error ${contentUnavailable ? "state-content" : ""}`} role="alert">
      <p className="eyebrow">{offline ? "Connection interrupted" : contentUnavailable ? "Content not ready" : "Something went wrong"}</p>
      <h2>{title ?? (contentUnavailable ? "No reviewed question set is available yet." : "We couldn’t load this safely.")}</h2>
      <p>
        {error instanceof Error ? error.message : "Please try again. No answer or score was assumed saved."}
      </p>
      {contentUnavailable && (
        <p className="fine-print">Clarity never fills an exam with unreviewed or invented questions. An editor must publish operational content first.</p>
      )}
      <div className="button-row">
        {retry && <button className="button" onClick={retry}>{contentUnavailable ? "Check again" : "Try again"}</button>}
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
