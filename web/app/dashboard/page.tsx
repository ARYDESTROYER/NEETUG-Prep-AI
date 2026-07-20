"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { CalibrationCard } from "@/components/calibration-card";
import { ManagedDialog } from "@/components/managed-dialog";
import { EmptyState, ErrorState, formatActivity, formatDate, LoadingState } from "@/components/ui";
import { api, ApiError, idempotencyKey } from "@/lib/api";
import type { Attempt, InFlightAttempt, NextAction } from "@/lib/contracts";
import { fullMockCtaAction, fullMockCtaLabel } from "@/lib/full-mock-action";

export default function DashboardPage() {
  const router = useRouter();
  const [data, setData] = useState<NextAction | null>(null);
  const [inFlight, setInFlight] = useState<InFlightAttempt | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [confirmingMockSwitch, setConfirmingMockSwitch] = useState(false);
  const [failedAction, setFailedAction] = useState<"load" | "next" | "mock" | null>(null);
  const fullMockIntent = useRef<{ examCycleId: string; key: string } | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [next, active] = await Promise.all([api.nextAction(), api.inFlight()]);
      setData(next);
      setInFlight(active);
      setFailedAction(null);
    } catch (requestError) {
      setError(requestError);
      setFailedAction("load");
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
        setFailedAction(null);
        router.push(`/assessment/${result.attempt.id}`);
      } else if (result.launch_type === "LESSON") {
        router.push(`/lesson/${result.activity.id}`);
      } else {
        await api.activityEvent(
          result.activity.id,
          "COMPLETED",
          `display-complete:${result.activity.id}`,
        );
        await load();
      }
    } catch (requestError) {
      setError(requestError);
      setFailedAction("next");
    } finally {
      setBusy(null);
    }
  }

  async function provisionFullMock(replaceAttemptId?: string) {
    if (!data) return;
    if (fullMockIntent.current?.examCycleId !== data.countdown.exam_cycle_id) {
      fullMockIntent.current = {
        examCycleId: data.countdown.exam_cycle_id,
        key: idempotencyKey("full-mock"),
      };
    }
    const result = await api.createFullMock(
      data.countdown.exam_cycle_id,
      fullMockIntent.current.key,
      replaceAttemptId,
    );
    fullMockIntent.current = null;
    const attempt = "attempt" in result ? result.attempt : (result as Attempt);
    if (!attempt) throw new ApiError("No full mock could be provisioned.", 409, result);
    setFailedAction(null);
    router.push(`/assessment/${attempt.id}`);
  }

  async function fullMock() {
    const activeAttempt = inFlight?.attempt ?? null;
    const action = fullMockCtaAction(activeAttempt?.mode);
    if (action === "RESUME" && activeAttempt) {
      router.push(`/assessment/${activeAttempt.id}`);
      return;
    }
    if (action === "CONFIRM_REPLACEMENT") {
      setConfirmingMockSwitch(true);
      return;
    }
    setBusy("mock");
    setError(null);
    try {
      await provisionFullMock();
    } catch (requestError) {
      setError(requestError);
      setFailedAction("mock");
    } finally {
      setBusy(null);
    }
  }

  async function switchToFullMock() {
    const activeAttempt = inFlight?.attempt;
    if (!activeAttempt) return;
    if (activeAttempt.mode === "FULL_MOCK") {
      setConfirmingMockSwitch(false);
      router.push(`/assessment/${activeAttempt.id}`);
      return;
    }
    setBusy("switch-mock");
    setError(null);
    try {
      await provisionFullMock(activeAttempt.id);
      setConfirmingMockSwitch(false);
    } catch (requestError) {
      setConfirmingMockSwitch(false);
      setError(requestError);
      setFailedAction("mock");
    } finally {
      setBusy(null);
    }
  }

  const activeAttempt = inFlight?.attempt ?? null;
  const fullMockButtonLabel = fullMockCtaLabel(activeAttempt?.mode, busy === "mock");

  return (
    <>
    <div aria-hidden={confirmingMockSwitch ? true : undefined} inert={confirmingMockSwitch}>
    <AppShell title="Today" intro="The plan stays broad. This screen stays narrow.">
      {inFlight?.attempt && (
        <div className="resume-banner" role="status">
          <div><strong>Assessment in progress</strong><span>{inFlight.attempt.title}</span></div>
          <Link className="button button-small" href={`/assessment/${inFlight.attempt.id}`}>Resume</Link>
        </div>
      )}
      {error ? <ErrorState error={error} retry={failedAction === "next" ? () => void continueNext() : failedAction === "mock" ? () => void fullMock() : load} /> : !data ? <LoadingState /> : !data.next ? (
        <>
          <CalibrationCard calibration={data.calibration} />
          <EmptyState
            title={data.plan_complete ? "The current path is complete." : "Nothing else is due today."}
            body={data.next_scheduled ? `${formatActivity(data.next_scheduled.activity_type)} is scheduled for ${formatDate(data.next_scheduled.scheduled_for)}. A full mock remains available anytime.` : "A full mock remains available, or return when fresh review becomes due."}
            action={<div className="empty-actions"><button className="button" onClick={fullMock} disabled={Boolean(busy)}>{fullMockButtonLabel}</button>{data.next_scheduled && <Link className="text-link" href="/plan">See the upcoming plan</Link>}</div>}
          />
        </>
      ) : (
        <>
          <CalibrationCard calibration={data.calibration} />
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
              <p>{data.full_mock.duration_minutes} uninterrupted minutes in five fixed sections. Early section advance is disabled to match the official format.</p>
              <button className="button button-quiet" onClick={fullMock} disabled={Boolean(busy)}>{fullMockButtonLabel}</button>
              <small>The 19-subject split is a low-confidence editorial practice prior, not an official NBEMS allocation.</small>
              <small>{activeAttempt?.mode === "FULL_MOCK" ? "Your active full mock resumes from its saved section and question." : "If a short assessment is active, choose whether to resume it or replace it only after the full mock is ready."}</small>
            </aside>
          </div>
        </>
      )}
    </AppShell>
    </div>
    {confirmingMockSwitch && activeAttempt && (
      <ManagedDialog
        labelledBy="mock-switch-title"
        describedBy="mock-switch-description"
        onClose={() => { if (!busy) setConfirmingMockSwitch(false); }}
      >
        <p className="eyebrow">Assessment already in progress</p>
        <h2 id="mock-switch-title">Switch to the full mock?</h2>
        <p id="mock-switch-description">
          This replaces {activeAttempt.title} only after the full mock is ready. Its saved responses will not produce a comparable score. You can resume it instead without losing your place.
        </p>
        <div className="button-row">
          <button className="button button-danger" onClick={switchToFullMock} disabled={Boolean(busy)}>
            {busy === "switch-mock" ? "Preparing the full mock…" : "Replace with full mock"}
          </button>
          <button
            data-autofocus
            className="button button-primary"
            onClick={() => router.push(`/assessment/${activeAttempt.id}`)}
            disabled={Boolean(busy)}
          >
            Resume current test
          </button>
          <button className="button button-quiet" onClick={() => setConfirmingMockSwitch(false)} disabled={Boolean(busy)}>Go back</button>
        </div>
      </ManagedDialog>
    )}
    </>
  );
}
