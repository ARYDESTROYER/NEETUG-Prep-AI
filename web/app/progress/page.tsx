"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { FullMockCalibrationCard } from "@/components/full-mock-calibration";
import { EmptyState, ErrorState, LoadingState, MasteryBar } from "@/components/ui";
import { api } from "@/lib/api";
import type { ConceptState, Progress } from "@/lib/contracts";

type ForecastHistoryEntry = Progress["forecast_history"][number];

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
          <FullMockCalibrationCard calibration={progress.score_forecast.calibration} />
          {progress.forecast_history.length > 0 && <ForecastHistory history={progress.forecast_history} maximumMarks={progress.exam.maximum_marks} />}
          <section className="subject-progress"><header><p className="eyebrow">Subject map</p><h2>Coverage before confidence.</h2><p>{progress.weightage.disclaimer}</p></header>{progress.evidence.subject_progress.map((subject) => <article key={subject.subject_id}><MasteryBar value={subject.mastery} label={subject.subject} /><div><span>{subject.change === null ? "Baseline not established" : `${subject.change >= 0 ? "+" : ""}${Math.round(subject.change * 100)} percentage points from baseline`}</span><span>{subject.measured_concepts}/{subject.total_concepts} concepts measured</span><span>{subject.expected_questions !== null ? `Editorial estimate: ${subject.expected_questions} questions` : "No weightage estimate"}</span></div></article>)}</section>
          <section className="weakness-table"><header><p className="eyebrow">Current weak boundaries</p><h2>Ordered by independent mastery.</h2></header>{weaknesses.length === 0 ? <EmptyState title="No weakness evidence yet." body="The diagnostic will establish provisional priorities without overclaiming." /> : <div className="table-wrap"><table><thead><tr><th>Concept</th><th>Subject</th><th>Independent mastery</th><th>Evidence</th><th>Status</th></tr></thead><tbody>{weaknesses.map((state) => <tr key={state.id}><td>{state.concept_name}</td><td>{state.subject_name}</td><td>{Math.round(state.mastery_mean * 100)}%</td><td>{state.independent_evidence_count}</td><td>{state.status.toLowerCase().replaceAll("_", " ")}</td></tr>)}</tbody></table></div>}</section>
        </>
      )}
    </AppShell>
  );
}

function formatSnapshotDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short" }).format(new Date(value));
}

function ForecastHistory({ history, maximumMarks }: { history: ForecastHistoryEntry[]; maximumMarks: number | null }) {
  const points = history.filter((entry): entry is ForecastHistoryEntry & { median_score: number } => entry.median_score !== null);
  if (points.length === 0) return null;
  const width = 720;
  const height = 190;
  const inset = 20;
  const inferredMaximum = Math.max(...points.flatMap((entry) => [entry.upper_80 ?? 0, entry.median_score]), 1);
  const scaleMaximum = Math.max(maximumMarks ?? inferredMaximum, inferredMaximum);
  const xFor = (index: number) => points.length === 1 ? width / 2 : inset + (index * (width - inset * 2)) / (points.length - 1);
  const yFor = (value: number) => height - inset - (Math.max(0, Math.min(scaleMaximum, value)) / scaleMaximum) * (height - inset * 2);
  const polyline = points.map((entry, index) => `${xFor(index)},${yFor(entry.median_score)}`).join(" ");
  const first = points[0];
  const latest = points[points.length - 1];
  const change = latest.median_score - first.median_score;
  return (
    <section className="forecast-history">
      <header><div><p className="eyebrow">Forecast history</p><h2>How the provisional estimate is moving.</h2></div><div><span>Visible change</span><strong>{change >= 0 ? "+" : ""}{Math.round(change)} marks</strong><small>{formatSnapshotDate(first.as_of)} to {formatSnapshotDate(latest.as_of)}</small></div></header>
      <div className="forecast-chart">
        <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`Provisional median score moved from ${Math.round(first.median_score)} to ${Math.round(latest.median_score)} across ${points.length} snapshots.`}>
          <line x1={inset} y1={inset} x2={width - inset} y2={inset} />
          <line x1={inset} y1={height - inset} x2={width - inset} y2={height - inset} />
          <polyline points={polyline} />
          {points.map((entry, index) => <circle key={`${entry.as_of}-${index}`} cx={xFor(index)} cy={yFor(entry.median_score)} r="5"><title>{formatSnapshotDate(entry.as_of)}: {Math.round(entry.median_score)} marks</title></circle>)}
        </svg>
        <div className="forecast-scale" aria-hidden="true"><span>{Math.round(scaleMaximum)}</span><span>0 marks</span></div>
      </div>
      <ol className="forecast-snapshots">{points.slice(-6).map((entry) => <li key={entry.as_of}><time dateTime={entry.as_of}>{formatSnapshotDate(entry.as_of)}</time><strong>{Math.round(entry.median_score)}</strong><span>{entry.lower_80 !== null && entry.upper_80 !== null ? `80% range ${Math.round(entry.lower_80)}–${Math.round(entry.upper_80)}` : "Range unavailable"}</span></li>)}</ol>
      <p>Forecasts are estimates, not rank guarantees. Compare the direction only after evidence coverage and test mix are comparable.</p>
    </section>
  );
}
