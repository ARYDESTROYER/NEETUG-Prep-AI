"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { EmptyState, ErrorState, formatActivity, formatDate, LoadingState } from "@/components/ui";
import { api } from "@/lib/api";
import type { StudyPlan } from "@/lib/contracts";

export default function PlanPage() {
  const [plan, setPlan] = useState<StudyPlan | null>(null);
  const [error, setError] = useState<unknown>(null);
  const load = useCallback(async () => { setError(null); try { setPlan(await api.plan()); } catch (requestError) { setError(requestError); } }, []);
  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    return () => window.clearTimeout(timer);
  }, [load]);
  return (
    <AppShell title="Tailored plan" intro="Completed stages stay completed; future reviews remain visible.">
      {error ? <ErrorState error={error} retry={load} /> : !plan ? <LoadingState label="Rebuilding your visible learning path…" /> : plan.activities.length === 0 ? <EmptyState title="No activities are queued." body="Complete a diagnostic or return when a spaced review becomes due." /> : (
        <>
          <section className="plan-overview"><div><p className="eyebrow">Current horizon</p><h2>{formatDate(plan.starts_on)} — {formatDate(plan.ends_on)}</h2><p>{plan.rationale}</p></div><dl><div><dt>Daily cap</dt><dd>{plan.target_minutes_per_day} min</dd></div><div><dt>Plan version</dt><dd>{plan.policy_version}</dd></div></dl></section>
          <section className="plan-timeline"><header><p className="eyebrow">Sequence</p><h2>What the next lessons and checks are trying to prove.</h2></header>{plan.activities.map((activity) => <article key={activity.id} className={`timeline-row status-${activity.status.toLowerCase()}`}><div className="timeline-date"><span>{new Intl.DateTimeFormat("en-IN", { weekday: "short" }).format(new Date(activity.scheduled_for))}</span><strong>{new Date(activity.scheduled_for).getDate()}</strong></div><div className="timeline-line" aria-hidden="true"><span /></div><div className="timeline-content"><div><span className="activity-type">{formatActivity(activity.activity_type)}</span><span>{activity.expected_minutes} min</span><span>{formatActivity(activity.status)}</span></div><h3>{activity.concept_name ?? activity.subject_name ?? formatActivity(activity.activity_type)}</h3><p>{activity.rationale}</p>{activity.metadata.mistake_retest === true && <small>Fresh exact-concept mistake retest · no manual mastery override</small>}</div></article>)}</section>
          <div className="plan-footer"><Link className="button button-primary" href="/dashboard">Return to today’s action</Link><p>Weightage is planning context, not an official subject allocation unless its source says otherwise.</p></div>
        </>
      )}
    </AppShell>
  );
}
