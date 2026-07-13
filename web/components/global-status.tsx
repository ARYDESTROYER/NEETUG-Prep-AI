"use client";

import { useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import type { ExamCycle } from "@/lib/contracts";

function duration(seconds: number) {
  const safe = Math.max(0, Math.floor(seconds));
  const days = Math.floor(safe / 86_400);
  const hours = Math.floor((safe % 86_400) / 3_600);
  const minutes = Math.floor((safe % 3_600) / 60);
  return { days, hours, minutes };
}

export function GlobalStatus() {
  const [cycle, setCycle] = useState<ExamCycle | null>(null);
  const [remaining, setRemaining] = useState<number | null>(null);
  const [cycleError, setCycleError] = useState(false);
  const [online, setOnline] = useState(true);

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
      })
      .catch(() => setCycleError(true));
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

  const values = useMemo(() => duration(remaining ?? 0), [remaining]);
  return (
    <>
      {!online && (
        <div className="offline-banner" role="status" aria-live="polite">
          You are offline. Keep this page open; confirm an answer was saved before moving on.
        </div>
      )}
      <div className="countdown-bar" role="timer" aria-live="off">
        <span className="countdown-label">NEET-PG</span>
        {remaining !== null && cycle ? (
          <span>
            {cycle.countdown_state === "UPCOMING" ? "Exam begins in" : cycle.countdown_state.toLowerCase()} {" "}
            <strong>{values.days}d</strong> {values.hours}h {values.minutes}m
          </span>
        ) : cycleError ? (
          <span>Verified exam countdown unavailable</span>
        ) : (
          <span className="loading-line">Loading verified exam date…</span>
        )}
      </div>
    </>
  );
}
