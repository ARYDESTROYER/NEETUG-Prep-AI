"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { EmptyState, ErrorState, formatActivity, LoadingState } from "@/components/ui";
import { api, ApiError, idempotencyKey } from "@/lib/api";
import type { Attempt, InFlightAttempt, NextAction } from "@/lib/contracts";

export default function DashboardPage() {
  const router = useRouter();
  const [data, setData] = useState<NextAction | null>(null);
  const [inFlight, setInFlight] = useState<InFlightAttempt | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const fullMockIntent = useRef<{ examCycleId: string; key: string } | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [next, active] = await Promise.all([api.nextAction(), api.inFlight()]);
      setData(next);
      setInFlight(active);
    } catch (requestError) {
      setError(requestError);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  async function continueNext() {
    if (!data?.next) return;
    setBusy("next");
    setError(null);
    try {
      const result = await api.provisionNext();
      if (result.attempt) {
        router.push(`/assessment/${result.attempt.id}`);
      } else if (result.launch_type === "LESSON") {
        router.push(`/lesson/${result.activity.id}`);
      } else {
        await api.activityEvent(result.activity.id, "COMPLETED");
        await load();
      }
    } catch (requestError) {
      setError(requestError);
    } finally {
      setBusy(null);
    }
  }

  async function fullMock() {
    if (!data) return;
    if (fullMockIntent.current?.examCycleId !== data.countdown.exam_cycle_id) {
      fullMockIntent.current = {
        examCycleId: data.countdown.exam_cycle_id,
        key: idempotencyKey("full-mock"),
      };
    }
    setBusy("mock");
    setError(null);
    try {
      const result = await api.createFullMock(data.countdown.exam_cycle_id, fullMockIntent.current.key);
      fullMockIntent.current = null;
      const attempt = "attempt" in result ? result.attempt : (result as Attempt);
      if (!attempt) throw new ApiError("No full mock could be provisioned.", 409, result);
      router.push(`/assessment/${attempt.id}`);
    } catch (requestError) {
      setError(requestError);
    } finally {
      setBusy(null);
    }
  }

  return (
    <AppShell title="Today" intro="The plan stays broad. This screen stays narrow.">
      {inFlight?.attempt && (
        <div className="resume-banner" role="status">
          <div><strong>Assessment in progress</strong><span>{inFlight.attempt.title}</span></div>
          <Link className="button button-small" href={`/assessment/${inFlight.attempt.id}`}>Resume</Link>
        </div>
      )}
      {error ? <ErrorState error={error} retry={load} /> : !data ? <LoadingState /> : !data.next ? (
        <EmptyState title="Today’s path is complete." body="A full mock remains available, or return when fresh review becomes due." action={<button className="button" onClick={fullMock}>Take full mock</button>} />
      ) : (
        <div className="today-layout">
          <section className="next-sheet">
            <div className="sheet-meta"><span>{formatActivity(data.next.activity_type)}</span><span>{data.next.expected_minutes} min</span></div>
            <p className="eyebrow">Next, and only next</p>
            <h2>{data.next.concept_name ?? data.next.subject_name ?? formatActivity(data.next.activity_type)}</h2>
            <p className="next-rationale">{data.why_this_next}</p>
            {data.next.metadata.mistake_retest === true && <p className="context-note"><strong>Due mistake review.</strong> The retest uses fresh unassisted items; it does not manually change mastery.</p>}
            <button className="button button-primary" onClick={continueNext} disabled={Boolean(busy)}>{busy === "next" ? "Preparing safely…" : data.next.status === "IN_PROGRESS" ? "Continue" : `Start ${formatActivity(data.next.activity_type)}`}</button>
            <Link href="/plan" className="text-link">See why this sits in the wider plan</Link>
          </section>
          <aside className="mock-panel">
            <p className="eyebrow">Always available</p>
            <h2>Full NEET-PG mock</h2>
            <p>{data.full_mock.duration_minutes} uninterrupted minutes. A fresh form is preferred for score comparability.</p>
            <button className="button button-quiet" onClick={fullMock} disabled={Boolean(busy)}>{busy === "mock" ? "Checking the item pool…" : "Take full mock"}</button>
            <small>If another assessment is active, Clarity returns that attempt instead of creating a duplicate.</small>
          </aside>
        </div>
      )}
    </AppShell>
  );
}
