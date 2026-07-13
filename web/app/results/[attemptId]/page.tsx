"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { ErrorState, LoadingState } from "@/components/ui";
import { api, idempotencyKey } from "@/lib/api";
import type { AssessmentReview, AttemptResult, MessagePage, ReviewItem } from "@/lib/contracts";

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
      {error ? <ErrorState error={error} retry={load} /> : !result || !review ? <LoadingState label="Scoring and unlocking reviewed explanations…" /> : (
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
          <section className="review-section">
            <header><p className="eyebrow">Question review</p><h2>Right, wrong, and the reasoning between.</h2><p>Correctness is labelled in text as well as color. Follow-up answers remain anchored to the reviewed key and source.</p></header>
            <div className="review-list">{review.items.map((item) => <ReviewQuestion key={item.item_version_id} attemptId={attemptId} item={item} defaultOpen={item.item_version_id === review.items.find((candidate) => candidate.outcome !== "CORRECT")?.item_version_id} />)}</div>
          </section>
        </>
      )}
    </AppShell>
  );
}

function ReviewQuestion({ attemptId, item, defaultOpen = false }: { attemptId: string; item: ReviewItem; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  const [hasOpened, setHasOpened] = useState(defaultOpen);
  const detailId = `review-${item.item_version_id}`;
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
        <strong>{item.stem}</strong>
        <span aria-hidden="true">{open ? "−" : "+"}</span>
      </button>
      <div id={detailId} className="review-detail" hidden={!open}>
        {hasOpened && <><div className="review-options">{item.options.map((option) => {
          const selected = option.id === item.selected_option_id;
          return <div key={option.id} className={`${option.is_correct ? "correct-option" : ""} ${selected ? "selected-option" : ""}`}><span>{option.display_label}</span><p>{option.text}{option.is_correct && <strong>Correct answer</strong>}{selected && <em>Your answer</em>}</p></div>;
        })}</div>
        <section className="explanation"><p className="eyebrow">Reviewed explanation</p><p>{item.explanation || "A reviewed explanation has not been published for this item."}</p>{item.source_citation && <small>Source: {item.source_citation}</small>}</section>
        <FollowUp attemptId={attemptId} itemVersionId={item.item_version_id} />
        </>}
      </div>
    </article>
  );
}

function FollowUp({ attemptId, itemVersionId }: { attemptId: string; itemVersionId: string }) {
  const [question, setQuestion] = useState("");
  const [threadId, setThreadId] = useState<string | null>(null);
  const [messages, setMessages] = useState<MessagePage | null>(null);
  const [busy, setBusy] = useState(false);
  const [polling, setPolling] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const refreshTimer = useRef<number | null>(null);
  const pollAttempt = useRef(0);
  const pendingSubmission = useRef<{ content: string; key: string } | null>(null);

  useEffect(() => () => {
    if (refreshTimer.current !== null) window.clearTimeout(refreshTimer.current);
  }, []);

  function clearScheduledRefresh() {
    if (refreshTimer.current !== null) window.clearTimeout(refreshTimer.current);
    refreshTimer.current = null;
  }

  async function refresh(id = threadId, continuePolling = false) {
    if (!id) return;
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
        refreshTimer.current = window.setTimeout(() => void refresh(id, true), delay);
      } else {
        setPolling(false);
        if (!pending) pollAttempt.current = 0;
      }
    } catch (requestError) {
      setPolling(false);
      setError(requestError instanceof Error ? requestError.message : "Reply status unavailable.");
    }
  }

  function manualRefresh() {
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
      const thread = await api.openThread(attemptId, itemVersionId);
      setThreadId(thread.id);
      await api.sendQuestion(thread.id, content, submission.key);
      pendingSubmission.current = null;
      setQuestion("");
      await refresh(thread.id, true);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "The follow-up could not be queued.");
    } finally { setBusy(false); }
  }

  return <section className="follow-up"><h3>Ask about this question</h3><p>The deterministic fallback uses the reviewed explanation when AI consent is absent or the provider is unavailable.</p><div className="thread-stream" role="log" aria-live="polite" aria-relevant="additions text" aria-busy={busy || polling}>{messages?.results.map((message) => <div key={message.id} className={`thread-message ${message.role.toLowerCase()}`}><strong>{message.role === "LEARNER" ? "You" : "Clarity tutor"}</strong><p>{message.content}</p>{ACTIVE_TUTOR_STATUSES.has(message.processing_status ?? "") && <small>Reply queued</small>}</div>)}</div><p className="poll-status" role="status">{polling ? "Waiting for the tutor reply…" : ""}</p><form onSubmit={ask}><label className="sr-only" htmlFor={`follow-${itemVersionId}`}>Follow-up question</label><textarea id={`follow-${itemVersionId}`} value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="What reasoning should have ruled out my choice?" maxLength={8000} disabled={busy} /><div>{error && <p className="form-error" role="alert">{error}</p>}<button className="button button-small" disabled={busy || !question.trim()}>{busy ? "Queueing…" : "Ask follow-up"}</button>{threadId && <button type="button" className="text-button" onClick={manualRefresh} disabled={busy}>Refresh reply</button>}</div></form></section>;
}
