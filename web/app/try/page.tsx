"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { PublicHeader } from "@/components/brand";
import { ErrorState } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { useSession } from "@/lib/session";

export default function TryPage() {
  const router = useRouter();
  const session = useSession();
  const [minutes, setMinutes] = useState(45);
  const [target, setTarget] = useState(600);
  const [phase, setPhase] = useState<"ready" | "identity" | "curating">("ready");
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    document.title = "Ten-minute Pathfinder · Clarity";
  }, []);

  async function begin(event: FormEvent) {
    event.preventDefault();
    setError(null);
    try {
      if (!session.learner) {
        setPhase("identity");
        await session.createGuest({
          daily_minutes: minutes,
          target_score: target,
          timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Kolkata",
        });
      }
      setPhase("curating");
      await api.nextAction();
      const provision = await api.provisionNext();
      if (!provision.attempt) throw new ApiError("The diagnostic action is not an assessment yet.", 409, provision);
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
            <li><span aria-hidden="true">1</span><p><strong>Eight reviewed questions</strong> across available NEET-PG subjects.</p></li>
            <li><span aria-hidden="true">2</span><p><strong>Confidence and time</strong> separate misconceptions from rushed answers.</p></li>
            <li><span aria-hidden="true">3</span><p><strong>A tailored next step</strong> appears after the learning event is processed.</p></li>
          </ol>
        </section>
        {error ? (
          <ErrorState error={error} retry={() => setError(null)} />
        ) : (
          <form className="diagnostic-form" onSubmit={begin}>
            <p className="eyebrow">Set the boundary</p>
            <h2>What can a normal study day hold?</h2>
            <label>Focused minutes per day<input type="range" min="15" max="180" step="15" value={minutes} onChange={(event) => setMinutes(Number(event.target.value))} /><output>{minutes} minutes</output></label>
            <label>Target score <span>(optional planning context)</span><input type="number" min="0" max="720" value={target} onChange={(event) => setTarget(Number(event.target.value))} /></label>
            <button className="button button-primary button-wide" disabled={phase !== "ready"}>{phase === "identity" ? "Creating private guest session…" : phase === "curating" ? "Curating reviewed questions…" : "Begin Pathfinder"}</button>
            <p className="fine-print">No account required. If operational reviewed content is unavailable, Clarity stops and tells you.</p>
          </form>
        )}
      </main>
    </div>
  );
}
