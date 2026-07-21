"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { api, ApiError } from "@/lib/api";
import type { ExamCycle, PreparednessProgress } from "@/lib/contracts";
import { preparednessDisplay, preparednessRefreshDelays } from "@/lib/preparedness";
import { useSession } from "@/lib/session";

function duration(seconds: number) {
  const safe = Math.max(0, Math.floor(seconds));
  const days = Math.floor(safe / 86_400);
  const hours = Math.floor((safe % 86_400) / 3_600);
  const minutes = Math.floor((safe % 3_600) / 60);
  return { days, hours, minutes };
}

export function GlobalStatus() {
  const pathname = usePathname();
  const { learner, status } = useSession();
  const [cycle, setCycle] = useState<ExamCycle | null>(null);
  const [remaining, setRemaining] = useState<number | null>(null);
  const [cycleState, setCycleState] = useState<"loading" | "ready" | "setup" | "error">("loading");
  const [online, setOnline] = useState(true);
  const [preparedness, setPreparedness] = useState<PreparednessProgress | null>(null);
  const [preparednessState, setPreparednessState] = useState<"idle" | "loading" | "ready" | "setup" | "error">("idle");

  useEffect(() => {
    const updateOnline = () => setOnline(navigator.onLine);
    const initialOnlineCheck = window.setTimeout(updateOnline, 0);
    window.addEventListener("online", updateOnline);
    window.addEventListener("offline", updateOnline);
    const controller = new AbortController();
    api
      .currentCycle(controller.signal)
      .then((data) => {
        setCycle(data);
        setRemaining(data.countdown_seconds);
        setCycleState("ready");
      })
      .catch((error) => {
        if (controller.signal.aborted) return;
        setCycleState(error instanceof ApiError && error.isExamCycleNotConfigured ? "setup" : "error");
      });
    return () => {
      controller.abort();
      window.clearTimeout(initialOnlineCheck);
      window.removeEventListener("online", updateOnline);
      window.removeEventListener("offline", updateOnline);
    };
  }, []);

  useEffect(() => {
    if (!cycle) return;
    const timer = window.setInterval(() => setRemaining((value) => Math.max(0, (value ?? 0) - 1)), 1_000);
    return () => window.clearInterval(timer);
  }, [cycle]);

  useEffect(() => {
    if (status !== "authenticated") return;
    const controllers = new Set<AbortController>();
    const timers = preparednessRefreshDelays(pathname).map((delay, index) => window.setTimeout(() => {
      const controller = new AbortController();
      controllers.add(controller);
      if (index === 0) setPreparednessState("loading");
      api.preparedness(controller.signal)
        .then((data) => {
          setPreparedness(data);
          setPreparednessState("ready");
        })
        .catch((error) => {
          if (!controller.signal.aborted && index === 0) {
            setPreparednessState(
              error instanceof ApiError && error.isExamCycleNotConfigured ? "setup" : "error",
            );
          }
        })
        .finally(() => controllers.delete(controller));
    }, delay));
    return () => {
      timers.forEach((timer) => window.clearTimeout(timer));
      controllers.forEach((controller) => controller.abort());
    };
  }, [learner?.id, learner?.target_score, pathname, status]);

  const values = useMemo(() => duration(remaining ?? 0), [remaining]);
  return (
    <>
      {!online && (
        <div className="offline-banner" role="status" aria-live="polite">
          You are offline. Keep this page open; confirm an answer was saved before moving on.
        </div>
      )}
      {cycle?.content_access?.unreviewed_content && (
        <div
          className="content-preview-banner"
          role="status"
          aria-live="polite"
          data-content-mode={cycle.content_access.mode}
        >
          <strong>{cycle.content_access.label || "Local draft preview"}</strong>
          <span>{cycle.content_access.notice}</span>
        </div>
      )}
      <div
        className={`countdown-bar ${cycleState === "setup" ? "is-setup" : ""}`}
        role={cycleState === "ready" ? "timer" : "status"}
        aria-live={cycleState === "setup" ? "polite" : "off"}
      >
        <span className="countdown-label">NEET-PG</span>
        {remaining !== null && cycle ? (
          <span>
            {cycle.countdown_state === "UPCOMING" ? "Exam begins in" : cycle.countdown_state.toLowerCase()} {" "}
            <strong>{values.days}d</strong> {values.hours}h {values.minutes}m
          </span>
        ) : cycleState === "setup" ? (
          <span>Exam cycle setup pending</span>
        ) : cycleState === "error" ? (
          <span>Verified exam countdown unavailable</span>
        ) : (
          <span className="loading-line">Loading verified exam date…</span>
        )}
      </div>
      {status === "authenticated" && (
        <PreparednessBar progress={preparedness} state={preparednessState} />
      )}
    </>
  );
}

function PreparednessBar({
  progress,
  state,
}: {
  progress: PreparednessProgress | null;
  state: "idle" | "loading" | "ready" | "setup" | "error";
}) {
  if (state === "loading" || state === "idle") {
    return (
      <section className="preparedness-strip is-loading" role="status" aria-busy="true">
        <div className="preparedness-heading">
          <span>Your preparedness</span>
          <strong>Checking independent evidence…</strong>
        </div>
        <div className="preparedness-meter-block">
          <div className="preparedness-meter-placeholder" />
          <small>Loading conservative confidence and coverage status</small>
        </div>
      </section>
    );
  }
  if (state === "setup") {
    return (
      <section className="preparedness-strip is-setup" role="status" aria-live="polite">
        <div className="preparedness-heading">
          <span>Your preparedness</span>
          <strong>Study cycle setup pending</strong>
        </div>
        <p>Preparedness starts after the current NEET-PG cycle is published. No score or confidence has been inferred.</p>
      </section>
    );
  }
  if (state === "error" || !progress) {
    return (
      <section className="preparedness-strip is-unavailable" role="status">
        <div className="preparedness-heading">
          <span>Your preparedness</span>
          <strong>Evidence status unavailable</strong>
        </div>
        <p>Refresh to retry. No score or confidence has been inferred.</p>
      </section>
    );
  }

  const { basis, percent, roundedPercent, statusText } = preparednessDisplay(progress);

  return (
    <section
      className="preparedness-strip"
      data-state={progress.state}
      data-metric={progress.metric}
      title={progress.disclosure}
      role="status"
      aria-live="polite"
    >
      <div className="preparedness-heading">
        <span>Your preparedness</span>
        <strong>{progress.label}</strong>
        {progress.target_score === null ? (
          <Link href="/settings">Set target</Link>
        ) : (
          <small>Locked target · {progress.target_score} marks</small>
        )}
      </div>
      <div className="preparedness-meter-block">
        <div className="preparedness-meter-row">
          <div
            className="preparedness-meter"
            role="progressbar"
            aria-label={progress.label}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={roundedPercent}
            aria-valuetext={statusText}
          >
            <span style={{ width: `${percent}%` }} />
          </div>
          <strong>{statusText}</strong>
        </div>
        <small>
          {basis} · {Math.round(progress.evidence.concept_coverage * 100)}% concept coverage · {progress.evidence.eligible_full_mocks} eligible full mocks
        </small>
      </div>
      <p className="preparedness-detail">
        {progress.detail} <span>Not a rank or result probability.</span>
      </p>
    </section>
  );
}
