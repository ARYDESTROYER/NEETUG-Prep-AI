"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { EmptyState, ErrorState, LoadingState, MasteryBar } from "@/components/ui";
import { api } from "@/lib/api";
import type { ConceptState, Progress } from "@/lib/contracts";

export default function ProgressPage() {
  const [progress, setProgress] = useState<Progress | null>(null);
  const [weaknesses, setWeaknesses] = useState<ConceptState[]>([]);
  const [error, setError] = useState<unknown>(null);
  const load = useCallback(async () => { setError(null); try { const [next, weak] = await Promise.all([api.progress(), api.weaknesses()]); setProgress(next); setWeaknesses(weak); } catch (requestError) { setError(requestError); } }, []);
  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    return () => window.clearTimeout(timer);
  }, [load]);
  return (
    <AppShell title="Progress evidence" intro="Independent answers lead; assisted practice is shown separately.">
      {error ? <ErrorState error={error} retry={load} /> : !progress ? <LoadingState label="Calculating evidence coverage…" /> : (
        <>
          <section className={`forecast-panel ${progress.score_forecast.is_ready ? "ready" : "locked"}`}><div><p className="eyebrow">Expected NEET-PG marks</p>{progress.score_forecast.is_ready ? <><p className="forecast-score"><strong>{Math.round(progress.score_forecast.median_score ?? 0)}</strong><span>provisional midpoint</span></p><p>80% internal range {Math.round(progress.score_forecast.lower_80 ?? 0)}–{Math.round(progress.score_forecast.upper_80 ?? 0)}</p></> : <><h2>Forecast locked</h2><p>Clarity needs broader fresh, unassisted evidence before showing a score estimate.</p></>}</div><div><span>Evidence coverage</span><strong>{Math.round(progress.score_forecast.evidence_coverage * 100)}%</strong><p>{progress.score_forecast.confidence_note}</p></div></section>
          <section className="measurement-strip"><div><strong>{progress.evidence.completed_tests}</strong><span>completed tests</span></div><div><strong>{progress.evidence.concept_count_measured}/{progress.evidence.concept_count_total}</strong><span>concepts measured</span></div><div><strong>{progress.evidence.subject_count_measured}/{progress.evidence.subject_count_total}</strong><span>subjects measured</span></div><p>{progress.evidence.measurement_disclosure}</p></section>
          <section className="subject-progress"><header><p className="eyebrow">Subject map</p><h2>Coverage before confidence.</h2><p>{progress.weightage.disclaimer}</p></header>{progress.evidence.subject_progress.map((subject) => <article key={subject.subject_id}><MasteryBar value={subject.mastery} label={subject.subject} /><div><span>{subject.measured_concepts}/{subject.total_concepts} concepts measured</span><span>{subject.expected_questions !== null ? `Editorial estimate: ${subject.expected_questions} questions` : "No weightage estimate"}</span></div></article>)}</section>
          <section className="weakness-table"><header><p className="eyebrow">Current weak boundaries</p><h2>Ordered by independent mastery.</h2></header>{weaknesses.length === 0 ? <EmptyState title="No weakness evidence yet." body="The diagnostic will establish provisional priorities without overclaiming." /> : <div className="table-wrap"><table><thead><tr><th>Concept</th><th>Subject</th><th>Independent mastery</th><th>Evidence</th><th>Status</th></tr></thead><tbody>{weaknesses.map((state) => <tr key={state.id}><td>{state.concept_name}</td><td>{state.subject_name}</td><td>{Math.round(state.mastery_mean * 100)}%</td><td>{state.independent_evidence_count}</td><td>{state.status.toLowerCase().replaceAll("_", " ")}</td></tr>)}</tbody></table></div>}</section>
        </>
      )}
    </AppShell>
  );
}
