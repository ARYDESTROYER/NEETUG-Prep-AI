"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { SessionGate } from "@/components/app-shell";
import { ManagedDialog } from "@/components/managed-dialog";
import { QuestionContext } from "@/components/question-context";
import { QuestionMedia } from "@/components/question-media";
import { ErrorState, formatMinutes, LoadingState } from "@/components/ui";
import { api, ApiError, idempotencyKey } from "@/lib/api";
import { createSectionClock, fullMockSectionMustWait, reflectSavedAnswer, sectionRemainingSeconds, type SectionClock } from "@/lib/assessment-timing";
import type { Attempt, CurrentItem } from "@/lib/contracts";

type AnswerPayload = {
  selected_option_token: string | null;
  omitted: boolean;
  review_flag: boolean;
  confidence: number | null;
  latency_ms: number;
  client_answered_at: string;
};

type PendingAnswer = {
  fingerprint: string;
  key: string;
  payload: AnswerPayload;
};

function isNoCurrentSection(error: unknown) {
  return error instanceof ApiError
    && error.status === 409
    && error.message.toLowerCase().includes("no section is currently available");
}

export default function AssessmentPage() {
  const { attemptId } = useParams<{ attemptId: string }>();
  const router = useRouter();
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  const [item, setItem] = useState<CurrentItem | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [confidence, setConfidence] = useState<number | null>(null);
  const [reviewFlag, setReviewFlag] = useState(false);
  const [remaining, setRemaining] = useState<number | null>(null);
  const [sectionDone, setSectionDone] = useState(false);
  const [confirming, setConfirming] = useState<"submit" | "abandon" | null>(null);
  const [busy, setBusy] = useState(false);
  const [recovering, setRecovering] = useState(false);
  const [savedMessage, setSavedMessage] = useState("");
  const [error, setError] = useState<unknown>(null);
  const shownAt = useRef<number | null>(null);
  const sectionClock = useRef<SectionClock | null>(null);
  const questionHeading = useRef<HTMLHeadingElement>(null);
  const pendingAnswer = useRef<PendingAnswer | null>(null);
  const expiredSection = useRef<string | null>(null);
  const modalOpen = sectionDone || confirming !== null;
  const questionToken = item?.question_token;
  const expired = remaining !== null && remaining <= 0;
  const fullMockWaiting = fullMockSectionMustWait(attempt?.mode, remaining);
  const progressPosition = item
    ? Math.min(
        item.section_item_count,
        item.answered_count + (item.response.state === "UNANSWERED" ? 1 : 0),
      )
    : 1;

  useEffect(() => {
    document.title = attempt?.title
      ? `${attempt.title} · Clarity`
      : "Assessment · Clarity";
  }, [attempt?.title]);

  const loadCurrent = useCallback(async (targetQuestionToken?: string) => {
    const current = await api.currentItem(attemptId, targetQuestionToken);
    const clock = createSectionClock(current.server_time, current.section.deadline_at);
    sectionClock.current = clock;
    pendingAnswer.current = null;
    setItem(current);
    setRemaining(sectionRemainingSeconds(clock));
    setSelected(current.response.selected_option_token);
    setConfidence(current.response.confidence);
    setReviewFlag(current.response.review_flag);
    shownAt.current = Date.now();
  }, [attemptId]);

  const hasUnsavedChanges = item !== null && (
    selected !== item.response.selected_option_token
    || confidence !== item.response.confidence
    || reviewFlag !== item.response.review_flag
  );

  const openQuestion = useCallback(async (targetQuestionToken: string) => {
    if (!item || busy || expired || targetQuestionToken === item.question_token) return;
    if (hasUnsavedChanges) {
      setSavedMessage("Save or reset this question's changes before moving to another question.");
      return;
    }
    setBusy(true);
    setError(null);
    setSavedMessage("Opening question…");
    try {
      await loadCurrent(targetQuestionToken);
      setSavedMessage("");
    } catch (requestError) {
      setError(requestError);
      setSavedMessage("");
    } finally {
      setBusy(false);
    }
  }, [busy, expired, hasUnsavedChanges, item, loadCurrent]);

  const resetChanges = useCallback(() => {
    if (!item || busy) return;
    setSelected(item.response.selected_option_token);
    setConfidence(item.response.confidence);
    setReviewFlag(item.response.review_flag);
    pendingAnswer.current = null;
    setSavedMessage("Unsaved changes reset.");
  }, [busy, item]);

  const initialise = useCallback(async () => {
    setError(null);
    setRecovering(true);
    setItem(null);
    setRemaining(null);
    sectionClock.current = null;
    setConfirming(null);
    setSavedMessage("");
    try {
      const started = await api.startAttempt(attemptId);
      setAttempt(started);
      if (started.status === "COMPLETED") return router.replace(`/results/${attemptId}`);
      try {
        await loadCurrent();
      } catch (requestError) {
        if (isNoCurrentSection(requestError)) setConfirming("submit");
        else throw requestError;
      }
    } catch (requestError) {
      setError(requestError);
    } finally {
      setRecovering(false);
    }
  }, [attemptId, loadCurrent, router]);

  useEffect(() => {
    const timer = window.setTimeout(() => void initialise(), 0);
    return () => window.clearTimeout(timer);
  }, [initialise]);
  useEffect(() => {
    if (!questionToken) return;
    const update = () => {
      if (sectionClock.current) setRemaining(sectionRemainingSeconds(sectionClock.current));
    };
    const timer = window.setInterval(update, 500);
    window.addEventListener("focus", update);
    document.addEventListener("visibilitychange", update);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("focus", update);
      document.removeEventListener("visibilitychange", update);
    };
  }, [questionToken]);

  useEffect(() => {
    if (!questionToken) return;
    const frame = window.requestAnimationFrame(() => questionHeading.current?.focus());
    return () => window.cancelAnimationFrame(frame);
  }, [questionToken]);

  const saveAnswer = useCallback(async (omit = false) => {
    if (!item || (!selected && !omit) || busy || expired) return;
    setBusy(true);
    setError(null);
    setSavedMessage("Saving answer…");
    try {
      const intendedSelection = omit ? null : selected;
      const fingerprint = JSON.stringify([
        item.question_token,
        intendedSelection,
        omit,
        reviewFlag,
        confidence,
      ]);
      let pending = pendingAnswer.current;
      if (!pending || pending.fingerprint !== fingerprint) {
        pending = {
          fingerprint,
          key: idempotencyKey("answer"),
          payload: {
            selected_option_token: intendedSelection,
            omitted: omit,
            review_flag: reviewFlag,
            confidence,
            latency_ms: shownAt.current === null ? 0 : Math.max(0, Date.now() - shownAt.current),
            client_answered_at: new Date().toISOString(),
          },
        };
        pendingAnswer.current = pending;
      }
      await api.answer(attemptId, item.question_token, pending.payload, pending.key);
      pendingAnswer.current = null;
      const savedItem = reflectSavedAnswer(item, {
        selectedOptionId: intendedSelection,
        omitted: omit,
        reviewFlag,
        confidence,
      });
      setItem(savedItem);
      const completedInSection = savedItem.answered_count;
      setSavedMessage(omit ? "Omission saved." : "Answer saved.");
      if (completedInSection >= item.section_item_count) {
        if (fullMockSectionMustWait(attempt?.mode, remaining)) {
          await loadCurrent();
        }
        setSectionDone(true);
      } else {
        await loadCurrent();
      }
    } catch (requestError) {
      setSavedMessage("");
      setError(requestError);
    } finally {
      setBusy(false);
    }
  }, [attempt, attemptId, busy, confidence, expired, item, loadCurrent, remaining, reviewFlag, selected]);

  useEffect(() => {
    function keydown(event: KeyboardEvent) {
      const target = event.target;
      const isInteractiveTarget = target instanceof HTMLElement && (
        target.isContentEditable ||
        target.matches('button, input, textarea, select, a[href]')
      );
      if (!item || modalOpen || busy || expired || event.repeat || event.defaultPrevented || isInteractiveTarget || event.metaKey || event.ctrlKey || event.altKey) return;
      const index = Number(event.key) - 1;
      if (index >= 0 && index < item.options.length) {
        event.preventDefault();
        setSelected(item.options[index].token);
      } else if (event.key === "Enter" && selected) {
        event.preventDefault();
        void saveAnswer(false);
      }
    }
    window.addEventListener("keydown", keydown);
    return () => window.removeEventListener("keydown", keydown);
  }, [busy, expired, item, modalOpen, saveAnswer, selected]);

  const finishSection = useCallback(async () => {
    if (!item || busy) return;
    if (fullMockSectionMustWait(attempt?.mode, remaining)) {
      setSectionDone(true);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api.completeSection(attemptId, item.section.id);
      expiredSection.current = null;
      setSectionDone(false);
      try {
        await loadCurrent();
      } catch (requestError) {
        if (isNoCurrentSection(requestError)) setConfirming("submit");
        else throw requestError;
      }
    } catch (requestError) {
      expiredSection.current = null;
      setError(requestError);
      setSectionDone(false);
    } finally {
      setBusy(false);
    }
  }, [attempt, attemptId, busy, item, loadCurrent, remaining]);

  useEffect(() => {
    if (!item || remaining !== 0 || confirming !== null || busy || error || expiredSection.current === item.section.id) return;
    expiredSection.current = item.section.id;
    setSavedMessage("Section time ended. Locking saved responses…");
    void finishSection();
  }, [busy, confirming, error, finishSection, item, remaining]);

  async function complete() {
    setBusy(true);
    setError(null);
    try {
      await api.completeAttempt(attemptId);
      router.replace(`/results/${attemptId}`);
    } catch (requestError) {
      setError(requestError);
      setConfirming(null);
      setBusy(false);
    }
  }

  async function abandon() {
    setBusy(true);
    setError(null);
    try {
      await api.abandonAttempt(attemptId);
      router.replace("/dashboard");
    } catch (requestError) {
      setError(requestError);
      setConfirming(null);
      setBusy(false);
    }
  }

  return (
    <SessionGate>
      <div className="exam-shell" aria-hidden={modalOpen ? true : undefined} inert={modalOpen}>
        <header className="exam-header">
          <Link href="/dashboard" className="exam-brand">Clarity</Link>
          <div><strong>{attempt?.mode === "FULL_MOCK" ? "Full mock" : attempt?.title ?? "Assessment"}</strong><span>{item ? `Section ${item.section.position} · Question ${item.section_position}` : "Preparing"}</span></div>
          {remaining === null ? <div className="exam-timer" role="status"><span>Section time</span><strong>Preparing</strong></div> : <output className={`exam-timer ${remaining < 300 ? "urgent" : ""}`} role="timer" aria-label={`${remaining} seconds remaining`}><span>Section time</span><strong>{formatMinutes(remaining)}</strong></output>}
          <button className="text-button" onClick={() => setConfirming("abandon")} disabled={!attempt || recovering || busy}>Exit test</button>
        </header>
        <main id="main-content" className="exam-main">
          {error ? <ErrorState error={error} retry={initialise} /> : recovering || !item ? <LoadingState label="Opening the next question…" /> : (
            <>
              <div
                className="question-progress"
                role="progressbar"
                aria-label="Question progress in this section"
                aria-valuemin={1}
                aria-valuemax={item.section_item_count}
                aria-valuenow={progressPosition}
                aria-valuetext={item.response.state === "UNANSWERED" ? `Question ${progressPosition} of ${item.section_item_count}` : `${item.answered_count} of ${item.section_item_count} answered; reviewing question ${item.section_position}`}
              ><span style={{ width: `${Math.round((progressPosition / item.section_item_count) * 100)}%` }} /></div>
              <nav className="question-navigator" aria-label={`Questions in ${item.section.name}`}>
                <div className="question-navigator-heading">
                  <strong>Section questions</strong>
                  <span>Open any question before the section locks.</span>
                </div>
                <div className="question-navigator-grid">
                  {item.navigation.map((entry) => {
                    const stateLabel = entry.state === "ANSWERED"
                      ? "answered"
                      : entry.state === "OMITTED"
                        ? "omitted"
                        : "unanswered";
                    return (
                      <button
                        type="button"
                        key={entry.question_token}
                        className={`question-jump ${stateLabel} ${entry.review_flag ? "flagged" : ""} ${entry.is_current ? "current" : ""}`}
                        aria-label={`Question ${entry.position}, ${stateLabel}${entry.review_flag ? ", marked for review" : ""}${entry.is_current ? ", current question" : ""}`}
                        aria-current={entry.is_current ? "step" : undefined}
                        disabled={busy || expired}
                        onClick={() => void openQuestion(entry.question_token)}
                      >
                        <span>{entry.position}</span>
                        {entry.review_flag && <span className="flag-mark" aria-hidden="true">•</span>}
                      </button>
                    );
                  })}
                </div>
                <div className="question-navigator-legend" aria-hidden="true">
                  <span><i className="answered" /> Answered</span>
                  <span><i className="omitted" /> Omitted</span>
                  <span><i className="flagged" /> Review</span>
                </div>
              </nav>
              <article className="question-panel" aria-busy={busy || expired}>
                <div className="question-number"><span>Question {item.global_position}</span><span>{item.answered_count} of {item.section_item_count} answered in this section</span></div>
                <QuestionContext
                  contentAccess={item.content_access}
                  rationale={item.why_asked}
                  source={item.source}
                />
                <h1 ref={questionHeading} tabIndex={-1}>{item.stem}</h1>
                <QuestionMedia media={item.media} />
                <fieldset className="answer-list" disabled={busy || expired}>
                  <legend className="sr-only">Select the best answer</legend>
                  {item.options.map((option, index) => (
                    <label key={option.token} className={selected === option.token ? "selected" : ""}>
                      <input type="radio" name="answer" value={option.token} checked={selected === option.token} onChange={() => setSelected(option.token)} />
                      <span className="option-label">{option.display_label}</span>
                      <span>{option.text}</span>
                      <kbd>{index + 1}</kbd>
                    </label>
                  ))}
                </fieldset>
                <div className="confidence-row" role="group" aria-label="Confidence (optional)"><span>Confidence <small>(optional)</small></span>{[1, 2, 3, 4, 5].map((value) => <button type="button" key={value} className={confidence === value ? "active" : ""} onClick={() => setConfidence(value)} aria-label={`Confidence ${value} of 5`} aria-pressed={confidence === value} disabled={busy || expired}>{value}</button>)}</div>
                <div className="exam-actions">
                  <label className="check-label"><input type="checkbox" checked={reviewFlag} onChange={(event) => setReviewFlag(event.target.checked)} disabled={busy || expired} /> Mark for review</label>
                  {hasUnsavedChanges && <button className="text-button" onClick={resetChanges} disabled={busy || expired}>Reset changes</button>}
                  <button className="text-button" onClick={() => void saveAnswer(true)} disabled={busy || expired}>Omit</button>
                  <button className="button button-primary" onClick={() => void saveAnswer(false)} disabled={!selected || busy || expired}>{busy ? "Saving…" : "Save & next"}</button>
                </div>
                <p className="save-status" role="status" aria-live="polite">{savedMessage}</p>
              </article>
            </>
          )}
        </main>
      </div>
      {sectionDone && (
        <ManagedDialog labelledBy="section-title" describedBy="section-description" onClose={() => { if (!busy) setSectionDone(false); }}>
          <p className="eyebrow">{fullMockWaiting ? "Official timed-section rule" : "Section complete"}</p>
          <h2 id="section-title">{fullMockWaiting ? `${item?.section.is_final ? "Submission" : "The next section"} unlocks in ${formatMinutes(remaining ?? 0)}.` : "Your responses are saved."}</h2>
          <p id="section-description">{fullMockWaiting ? `NEET-PG full mocks use fixed 42-minute sections, so early advance is disabled. Your answers remain editable until this section locks automatically; after that, you cannot return to it.` : "Lock this section to continue. You cannot change its answers afterward."}</p>
          {fullMockWaiting ? (
            <div className="button-row">
              <button data-autofocus className="button button-primary" onClick={() => setSectionDone(false)}>Review this section</button>
              <button className="button button-quiet" disabled>{item?.section.is_final ? "Submit" : "Next section"} · {formatMinutes(remaining ?? 0)}</button>
            </div>
          ) : (
            <div className="button-row">
              <button className="button button-primary" onClick={finishSection} disabled={busy}>Lock section & continue</button>
              <button data-autofocus className="button button-quiet" onClick={() => setSectionDone(false)} disabled={busy}>Stay on this question</button>
            </div>
          )}
        </ManagedDialog>
      )}
      {confirming && (
        <ManagedDialog labelledBy="confirm-title" describedBy="confirm-description" dismissible={confirming !== "submit"} onClose={() => { if (!busy && confirming !== "submit") setConfirming(null); }}>
          <p className="eyebrow">Confirm</p>
          <h2 id="confirm-title">{confirming === "submit" ? "Submit this assessment?" : "Leave this assessment?"}</h2>
          <p id="confirm-description">{confirming === "submit" ? "Unanswered items will be scored as omitted. Results unlock after submission." : "Abandoning is final. The attempt will not produce a comparable score."}</p>
          <div className="button-row">
            <button className={`button ${confirming === "submit" ? "button-primary" : "button-danger"}`} onClick={confirming === "submit" ? complete : abandon} disabled={busy}>{busy ? "Working…" : confirming === "submit" ? "Submit assessment" : "Abandon attempt"}</button>
            {confirming !== "submit" && <button data-autofocus className="button button-quiet" onClick={() => setConfirming(null)} disabled={busy}>Go back</button>}
          </div>
        </ManagedDialog>
      )}
    </SessionGate>
  );
}
