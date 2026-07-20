"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { PublicHeader } from "@/components/brand";
import { ErrorState } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { useSession } from "@/lib/session";
import {
  buildPathfinderGuestInput,
  isPathfinderActivity,
  resolveTryEntryState,
} from "@/lib/try-pathfinder";

export default function TryPage() {
  const router = useRouter();
  const session = useSession();
  const [minutes, setMinutes] = useState(45);
  const [target, setTarget] = useState("");
  const [phase, setPhase] = useState<"ready" | "identity" | "curating">("ready");
  const [error, setError] = useState<unknown>(null);
  const entryState = resolveTryEntryState(session.status, Boolean(session.learner));

  useEffect(() => {
    document.title = "Ten-minute Pathfinder · Clarity";
  }, []);

  useEffect(() => {
    if (entryState === "RETURNING" && phase === "ready") router.replace("/dashboard");
  }, [entryState, phase, router]);

  async function begin(event: FormEvent) {
    event.preventDefault();
    if (phase !== "ready" || entryState === "HYDRATING") return;
    if (entryState === "RETURNING") {
      router.replace("/dashboard");
      return;
    }
    if (entryState !== "ANONYMOUS") {
      setError(new Error("Your learner session could not be confirmed. Please try restoring it first."));
      return;
    }
    setError(null);
    try {
      setPhase("identity");
      await session.createGuest(
        buildPathfinderGuestInput(
          minutes,
          target,
          Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Kolkata",
        ),
      );
      setPhase("curating");
      const next = await api.nextAction();
      if (!isPathfinderActivity(next.next?.activity_type)) {
        router.replace("/dashboard");
        return;
      }
      const provision = await api.provisionNext();
      if (!provision.attempt || provision.attempt.mode !== "PATHFINDER") {
        throw new ApiError("The Pathfinder assessment is not ready yet.", 409, provision);
      }
      router.push(`/assessment/${provision.attempt.id}`);
    } catch (requestError) {
      setPhase("ready");
      setError(requestError);
    }
  }

  return (
    <div className="public-page diagnostic-page">
      <PublicHeader />
      <main id="main-content" className="diagnostic-layout">
        <section>
          <p className="eyebrow">Ten-minute Pathfinder</p>
          <h1>A useful plan starts by admitting what it does not know.</h1>
          <p className="hero-lead">The diagnostic samples breadth. It will not claim mastery from a single item, and questions you never reach are treated as pacing—not false knowledge gaps.</p>
          <ol className="diagnostic-steps">
            <li><span aria-hidden="true">1</span><p><strong>Eight eligible questions</strong> across available NEET-PG subjects.</p></li>
            <li><span aria-hidden="true">2</span><p><strong>Confidence and time</strong> separate misconceptions from rushed answers.</p></li>
            <li><span aria-hidden="true">3</span><p><strong>A tailored next step</strong> appears after the learning event is processed.</p></li>
          </ol>
        </section>
        {entryState === "RETURNING" && phase === "ready" ? (
          <div className="state-panel" role="status" aria-live="polite">
            <span className="loading-rule" aria-hidden="true" />
            <p>Opening your current learning plan…</p>
          </div>
        ) : session.status === "error" ? (
          <ErrorState
            error={new Error(session.error ?? "Your learner session could not be restored.")}
            retry={() => void session.refresh()}
          />
        ) : error ? (
          <ErrorState error={error} retry={() => setError(null)} />
        ) : (
          <form className="diagnostic-form" onSubmit={begin}>
            <p className="eyebrow">Set the boundary</p>
            <h2>What can a normal study day hold?</h2>
            <label>Focused minutes per day<input type="range" min="15" max="180" step="15" value={minutes} onChange={(event) => setMinutes(Number(event.target.value))} /><output>{minutes} minutes</output></label>
            <label>Target score <span>(optional planning context)</span><input type="number" min="1" max="720" value={target} onChange={(event) => setTarget(event.target.value)} placeholder="Leave blank for now" /></label>
            <button className="button button-primary button-wide" disabled={phase !== "ready" || entryState !== "ANONYMOUS"}>{entryState === "HYDRATING" ? "Restoring your learner session…" : phase === "identity" ? "Creating private guest session…" : phase === "curating" ? "Curating your questions…" : "Begin Pathfinder"}</button>
            <p className="fine-print">No account required. If the configured content mode cannot supply enough eligible questions, Clarity stops and tells you.</p>
          </form>
        )}
      </main>
    </div>
  );
}
