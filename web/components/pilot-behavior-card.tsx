import type { PilotBehavior } from "@/lib/contracts";

function percent(value: number | null | undefined) {
  return value === null || value === undefined ? "Not enough data" : `${Math.round(value * 100)}%`;
}

export function PilotBehaviorCard({ behavior }: { behavior: PilotBehavior }) {
  const sample = behavior.sample;
  const rates = behavior.rates;
  const adjustments = behavior.applied_adjustments ?? [];
  const hasSnapshot = Boolean(sample && behavior.signals && behavior.disclosure);

  return (
    <section className={`pilot-behavior ${hasSnapshot ? "observed" : "waiting"}`}>
      <header>
        <div>
          <p className="eyebrow">Pilot behaviour</p>
          <h2>{adjustments.length > 0 ? "The plan adapted to how you actually studied." : "The plan is still learning your routine."}</h2>
        </div>
        <span>{behavior.lookback_days ?? 28}-day window</span>
      </header>
      {!hasSnapshot ? (
        <p>Complete or skip a few plan activities before adherence, pacing, confidence, or lesson-transfer signals can alter the schedule.</p>
      ) : (
        <>
          <dl>
            <div><dt>Plan adherence</dt><dd>{percent(rates?.adherence)}</dd><small>{sample?.completed_activities ?? 0} of {sample?.terminal_activities ?? 0} due activities completed</small></div>
            <div><dt>Recent answers</dt><dd>{sample?.recent_answers ?? 0}</dd><small>{percent(rates?.wrong_or_omitted)} wrong or omitted</small></div>
            <div><dt>Daily load</dt><dd>{behavior.effective_daily_minutes ?? behavior.configured_daily_minutes ?? 0} min</dd><small>{behavior.signals?.workload_reduced ? `Reduced from ${behavior.configured_daily_minutes} min` : "No workload reduction applied"}</small></div>
            <div><dt>Post-lesson checks</dt><dd>{sample?.post_lesson_retest_answers ?? 0}</dd><small>{behavior.signals?.lesson_transfer_observed ? "Fresh transfer evidence is affecting order" : "Waiting for enough fresh retest evidence"}</small></div>
          </dl>
          {adjustments.length > 0 ? <ul>{adjustments.map((adjustment) => <li key={adjustment}>{adjustment}</li>)}</ul> : <p>No behavioural threshold has changed the current workload or ordering.</p>}
          <small className="pilot-disclosure">{behavior.disclosure}</small>
        </>
      )}
    </section>
  );
}
