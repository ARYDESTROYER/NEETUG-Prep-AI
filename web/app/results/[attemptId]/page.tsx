"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { QuestionContext } from "@/components/question-context";
import { QuestionMedia } from "@/components/question-media";
import { TutorMessageContent } from "@/components/tutor-message-content";
import { ErrorState, LoadingState } from "@/components/ui";
import { api, idempotencyKey } from "@/lib/api";
import type { AssessmentReview, AttemptResult, ContentAccess, MessagePage, ResultBreakdown, ReviewItem } from "@/lib/contracts";

const TUTOR_POLL_DELAYS_MS = [2_000, 4_000, 8_000, 12_000] as const;
const ACTIVE_TUTOR_STATUSES = new Set(["PENDING", "QUEUED"]);

export default function ResultsPage() {
  const { attemptId } = useParams<{ attemptId: string }>();
  const [result, setResult] = useState<AttemptResult | null>(null);
  const [review, setReview] = useState<AssessmentReview | null>(null);
  const [error, setError] = useState<unknown>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [score, items] = await Promise.all([api.result(attemptId), api.review(attemptId)]);
      setResult(score);
      setReview(items);
    } catch (requestError) {
      setError(requestError);
    }
  }, [attemptId]);
  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  return (
    <AppShell title="Results & review" intro="The score is deterministic. The learning interpretation stays evidence-aware.">
      {error ? <ErrorState error={error} retry={load} /> : !result || !review ? <LoadingState label="Scoring and opening answer explanations…" /> : (
        <>
          <section className="result-hero">
            <div><p className="eyebrow">Scored result</p><p className="score-display"><strong>{result.score}</strong><span>/ {result.maximum_score}</span></p><p>Negative marks: {result.negative_marks}</p></div>
            <dl>
              <div><dt>Correct</dt><dd>{result.correct_count}</dd></div>
              <div><dt>Incorrect</dt><dd>{result.incorrect_count}</dd></div>
              <div><dt>Omitted</dt><dd>{result.omitted_count}</dd></div>
            </dl>
            <div className="result-actions"><Link className="button button-primary" href="/dashboard">See the next action</Link><Link className="text-link" href="/progress">Open progress evidence</Link></div>
          </section>
          <PerformanceBreakdown result={result} />
          <section className="review-section">
            <header><p className="eyebrow">Question review</p><h2>Right, wrong, and the reasoning between.</h2><p>Correctness is labelled in text as well as color. Every option includes the reasoning that makes it right or wrong, and follow-up answers remain anchored to the supplied answer key and evidence.</p></header>
            <div className="review-list">{review.items.map((item) => <ReviewQuestion key={item.question_token} attemptId={attemptId} item={item} contentAccess={review.content_access} draftContent={review.content_access?.unreviewed_content === true} defaultOpen={item.question_token === review.items.find((candidate) => candidate.outcome !== "CORRECT")?.question_token} />)}</div>
          </section>
        </>
      )}
    </AppShell>
  );
}

function formatElapsed(milliseconds: number) {
  const totalSeconds = Math.max(0, Math.round(milliseconds / 1_000));
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return minutes > 0 ? `${minutes}m ${seconds}s` : `${seconds}s`;
}

function BreakdownRow({ row }: { row: ResultBreakdown }) {
  return (
    <article className="breakdown-row">
      <div className="breakdown-heading"><strong>{row.name}</strong><span>{row.accuracy_percent.toFixed(0)}% overall accuracy</span></div>
      <div className="breakdown-track" aria-label={`${row.name}: ${row.correct} correct of ${row.total}`}><span style={{ width: `${Math.max(0, Math.min(100, row.accuracy_percent))}%` }} /></div>
      <div className="breakdown-counts"><span>{row.correct} correct</span><span>{row.incorrect} incorrect</span><span>{row.omitted} omitted</span><span>{row.average_time_seconds.toFixed(0)}s average</span></div>
    </article>
  );
}

function PerformanceBreakdown({ result }: { result: AttemptResult }) {
  const subjects = result.summary.subjects ?? [];
  const concepts = [...(result.summary.concepts ?? [])].sort((left, right) => left.accuracy_percent - right.accuracy_percent || right.total - left.total);
  const pacing = result.summary.pacing;
  if (subjects.length === 0 && concepts.length === 0 && !pacing) return null;
  return (
    <section className="performance-breakdown">
      <header><p className="eyebrow">Measured in this attempt</p><h2>Where the score came from.</h2><p>These are descriptive attempt results. A single question never establishes mastery; the learning plan waits for repeated, fresh, unassisted evidence.</p></header>
      {pacing && <div className="pacing-strip">
        <div><span>Total answering time</span><strong>{formatElapsed(pacing.total_time_ms)}</strong></div>
        <div><span>Average per question</span><strong>{pacing.average_time_seconds.toFixed(0)}s</strong></div>
        <div><span>Above item estimate</span><strong>{pacing.slower_than_item_estimate_count}</strong></div>
        <p>Item estimates total {formatElapsed(pacing.expected_total_time_ms)}. Timing is context—not proof of a knowledge gap.</p>
      </div>}
      {subjects.length > 0 && <section className="attempt-subjects"><h3>Subject performance</h3><div>{subjects.map((row) => <BreakdownRow key={row.id} row={row} />)}</div></section>}
      {concepts.length > 0 && <section className="attempt-concepts"><h3>Concept evidence from this attempt</h3><div className="table-wrap"><table><thead><tr><th>Concept</th><th>Correct</th><th>Incorrect</th><th>Omitted</th><th>Accuracy</th><th>Avg. time</th></tr></thead><tbody>{concepts.map((row) => <tr key={row.id}><td>{row.name}</td><td>{row.correct}</td><td>{row.incorrect}</td><td>{row.omitted}</td><td>{row.accuracy_percent.toFixed(0)}%</td><td>{row.average_time_seconds.toFixed(0)}s</td></tr>)}</tbody></table></div></section>}
    </section>
  );
}

function ReviewQuestion({ attemptId, item, contentAccess, draftContent, defaultOpen = false }: { attemptId: string; item: ReviewItem; contentAccess?: ContentAccess; draftContent: boolean; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  const [hasOpened, setHasOpened] = useState(defaultOpen);
  const detailId = `review-${item.question_token}`;
  function toggle() {
    const next = !open;
    if (next) setHasOpened(true);
    setOpen(next);
  }
  return (
    <article className={`review-item outcome-${item.outcome.toLowerCase()}`}>
      <button className="review-summary" onClick={toggle} aria-expanded={open} aria-controls={detailId}>
        <span className="outcome-label">{item.outcome === "CORRECT" ? "✓ Correct" : item.outcome === "INCORRECT" ? "× Incorrect" : "— Omitted"}</span>
        <span>Question {item.global_position}</span>
        <span className="review-summary-question"><strong>{item.stem}</strong><small>{item.why_asked.label} · {item.source.label}</small></span>
        <span aria-hidden="true">{open ? "−" : "+"}</span>
      </button>
      <div id={detailId} className="review-detail" hidden={!open}>
        {hasOpened && <><QuestionContext contentAccess={contentAccess} rationale={item.why_asked} source={item.source} /><QuestionMedia media={item.media} /><ol className="review-options" aria-label={`Answer options for question ${item.global_position}`}>{item.options.map((option) => {
          const selected = option.token === item.selected_option_token;
          return <li key={option.token} className={`review-option ${option.is_correct ? "correct-option" : ""} ${selected ? "selected-option" : ""}`}><span className="review-option-label">{option.display_label}</span><div className="review-option-body"><p className="review-option-answer">{option.text}</p>{(option.is_correct || selected) && <div className="review-option-status">{option.is_correct && <strong>Correct answer</strong>}{selected && <em>Your answer</em>}</div>}<div className="review-option-rationale"><span>Option reasoning</span><p>{option.rationale}</p></div></div></li>;
        })}</ol>
        <section className="explanation"><p className="eyebrow">{draftContent ? "Draft answer explanation" : "Answer explanation"}</p><p>{item.explanation || "An answer explanation is not available for this item."}</p></section>
        <FollowUp attemptId={attemptId} questionToken={item.question_token} />
        </>}
      </div>
    </article>
  );
}

function FollowUp({ attemptId, questionToken }: { attemptId: string; questionToken: string }) {
  const [question, setQuestion] = useState("");
  const [threadId, setThreadId] = useState<string | null>(null);
  const [messages, setMessages] = useState<MessagePage | null>(null);
  const [busy, setBusy] = useState(false);
  const [polling, setPolling] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const refreshTimer = useRef<number | null>(null);
  const pollAttempt = useRef(0);
  const pendingSubmission = useRef<{ content: string; key: string } | null>(null);

  const clearScheduledRefresh = useCallback(() => {
    if (refreshTimer.current !== null) window.clearTimeout(refreshTimer.current);
    refreshTimer.current = null;
  }, []);

  const refresh = useCallback(async (id: string, continuePolling = false) => {
    async function poll() {
      setError(null);
      try {
        const next = await api.threadMessages(id);
        setMessages(next);
        const pending = next.results.some((message) => ACTIVE_TUTOR_STATUSES.has(message.processing_status ?? ""));
        clearScheduledRefresh();
        if (continuePolling && pending && pollAttempt.current < TUTOR_POLL_DELAYS_MS.length) {
          const delay = TUTOR_POLL_DELAYS_MS[pollAttempt.current];
          pollAttempt.current += 1;
          setPolling(true);
          refreshTimer.current = window.setTimeout(() => void poll(), delay);
        } else {
          setPolling(false);
          if (!pending) pollAttempt.current = 0;
        }
      } catch (requestError) {
        setPolling(false);
        setError(requestError instanceof Error ? requestError.message : "Reply status unavailable.");
      }
    }
    await poll();
  }, [clearScheduledRefresh]);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const thread = await api.openThread(attemptId, questionToken);
        if (cancelled) return;
        setThreadId(thread.id);
        await refresh(thread.id, true);
      } catch (requestError) {
        if (!cancelled) {
          setError(requestError instanceof Error ? requestError.message : "Question history unavailable.");
        }
      }
    })();
    return () => {
      cancelled = true;
      clearScheduledRefresh();
    };
  }, [attemptId, clearScheduledRefresh, questionToken, refresh]);

  function manualRefresh() {
    if (!threadId) return;
    clearScheduledRefresh();
    pollAttempt.current = 0;
    void refresh(threadId, true);
  }

  async function ask(event: FormEvent) {
    event.preventDefault();
    const content = question.trim();
    if (!content) return;
    if (pendingSubmission.current?.content !== content) {
      pendingSubmission.current = { content, key: idempotencyKey("follow-up") };
    }
    const submission = pendingSubmission.current;
    if (!submission) return;
    clearScheduledRefresh();
    pollAttempt.current = 0;
    setPolling(false);
    setBusy(true);
    setError(null);
    try {
      const thread = await api.openThread(attemptId, questionToken);
      setThreadId(thread.id);
      await api.sendQuestion(thread.id, content, submission.key);
      pendingSubmission.current = null;
      setQuestion("");
      await refresh(thread.id, true);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "The follow-up could not be queued.");
    } finally { setBusy(false); }
  }

  return <section className="follow-up"><h3>Ask about this question</h3><p>The deterministic fallback uses the supplied answer explanation when AI consent is absent or the provider is unavailable. Do not include names, contact/address details, student IDs, roll/registration numbers, or hospital identifiers.</p><div className="thread-stream" role="log" aria-live="polite" aria-relevant="additions text" aria-busy={busy || polling}>{messages?.results.map((message) => <div key={message.id} className={`thread-message ${message.role.toLowerCase()}`}><strong>{message.role === "LEARNER" ? "You" : "Clarity tutor"}</strong><TutorMessageContent content={message.content} />{ACTIVE_TUTOR_STATUSES.has(message.processing_status ?? "") && <small>Reply queued</small>}{message.processing_status === "FAILED" && <small>Reply unavailable after several attempts. You can ask again.</small>}</div>)}</div><p className="poll-status" role="status">{polling ? "Waiting for the tutor reply…" : ""}</p><form onSubmit={ask}><label className="sr-only" htmlFor={`follow-${questionToken}`}>Follow-up question</label><textarea id={`follow-${questionToken}`} value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="What reasoning should have ruled out my choice?" maxLength={8000} disabled={busy} /><div>{error && <p className="form-error" role="alert">{error}</p>}<button className="button button-small" disabled={busy || !question.trim()}>{busy ? "Queueing…" : "Ask follow-up"}</button>{threadId && <button type="button" className="text-button" onClick={manualRefresh} disabled={busy}>Refresh reply</button>}</div></form></section>;
}
