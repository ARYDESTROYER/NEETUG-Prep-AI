import type { BaselineCalibration } from "@/lib/contracts";

const PHASE_COPY: Record<BaselineCalibration["phase"], { label: string; title: string }> = {
  PATHFINDER: {
    label: "Pathfinder · stage 1",
    title: "Begin with a short breadth scan.",
  },
  CALIBRATING: {
    label: "Pathfinder · calibrating",
    title: "We are still earning your baseline.",
  },
  BASELINE_ESTABLISHED: {
    label: "Broad baseline established",
    title: "Now confirm exact gaps before narrowing.",
  },
  PERSONALIZED: {
    label: "Personalization active",
    title: "The plan can now narrow with evidence.",
  },
};

const CAPACITY_COPY: Record<
  BaselineCalibration["personalization_capacity"]["status"],
  { label: string; title: string }
> = {
  READY: {
    label: "Catalog ready",
    title: "Exact-topic checks have enough distinct variants.",
  },
  PARTIAL_CAPACITY: {
    label: "Catalog expanding",
    title: "Some topics can be verified exactly; others stay broad.",
  },
  THRESHOLD_UNREACHABLE: {
    label: "Catalog expanding",
    title: "Exact-topic verification needs more independent variants.",
  },
  NO_ELIGIBLE_ITEMS: {
    label: "Content unavailable",
    title: "Exact-topic claims are paused until eligible items return.",
  },
};

function boundedPercent(value: number, total: number) {
  return Math.max(0, Math.min(100, Math.round((value / Math.max(total, 1)) * 100)));
}

export function CalibrationCard({
  calibration,
  showSubjects = false,
}: {
  calibration: BaselineCalibration;
  showSubjects?: boolean;
}) {
  const copy = PHASE_COPY[calibration.phase];
  const answerPercent = boundedPercent(
    calibration.independent_answers,
    calibration.minimum_independent_answers,
  );
  const subjectPercent = boundedPercent(
    calibration.subjects_sampled,
    calibration.minimum_subjects,
  );
  const assessmentPercent = boundedPercent(
    calibration.completed_assessments,
    calibration.minimum_completed_assessments,
  );

  return (
    <section className={`calibration-card ${showSubjects ? "calibration-expanded" : ""}`}>
      <header>
        <div>
          <p className="eyebrow">{copy.label}</p>
          <h2>{copy.title}</h2>
        </div>
        <span className={`calibration-phase phase-${calibration.phase.toLowerCase()}`}>
          {calibration.is_baseline_ready ? "Baseline ready" : "Baseline in progress"}
        </span>
      </header>
      <div className="calibration-metrics">
        <div>
          <span>Independent answers</span>
          <strong>{calibration.independent_answers}<small> / {calibration.minimum_independent_answers}</small></strong>
          <div className="calibration-track" role="progressbar" aria-label="Independent answer baseline progress" aria-valuemin={0} aria-valuemax={calibration.minimum_independent_answers} aria-valuenow={Math.min(calibration.independent_answers, calibration.minimum_independent_answers)}><i style={{ width: `${answerPercent}%` }} /></div>
        </div>
        <div>
          <span>Subjects sampled</span>
          <strong>{calibration.subjects_sampled}<small> / {calibration.minimum_subjects}</small></strong>
          <div className="calibration-track" role="progressbar" aria-label="Subject sampling progress" aria-valuemin={0} aria-valuemax={calibration.minimum_subjects} aria-valuenow={Math.min(calibration.subjects_sampled, calibration.minimum_subjects)}><i style={{ width: `${subjectPercent}%` }} /></div>
        </div>
        <div>
          <span>Completed tests</span>
          <strong>{calibration.completed_assessments}<small> / {calibration.minimum_completed_assessments}</small></strong>
          <div className="calibration-track" role="progressbar" aria-label="Completed assessment baseline progress" aria-valuemin={0} aria-valuemax={calibration.minimum_completed_assessments} aria-valuenow={Math.min(calibration.completed_assessments, calibration.minimum_completed_assessments)}><i style={{ width: `${assessmentPercent}%` }} /></div>
        </div>
      </div>
      <p className="calibration-disclosure">{calibration.disclosure}</p>
      {showSubjects && (
        <>
          <div className="personalization-capacity">
            <div>
              <p className="eyebrow">Exact-topic readiness</p>
              <h3>{CAPACITY_COPY[calibration.personalization_capacity.status].title}</h3>
              <p>
                Until the catalog clears the evidence threshold, Clarity keeps tests broad and
                will not manufacture an exact weak-topic claim.
              </p>
            </div>
            <dl>
              <div>
                <dt>{CAPACITY_COPY[calibration.personalization_capacity.status].label}</dt>
                <dd>{calibration.personalization_capacity.concepts_with_sufficient_catalog_items} / {calibration.personalization_capacity.concepts_total} concepts</dd>
              </div>
              <div>
                <dt>Evidence bar</dt>
                <dd>{calibration.personalization_capacity.minimum_distinct_items_per_concept} variants · {calibration.personalization_capacity.minimum_distinct_assessments_per_concept} tests</dd>
              </div>
              <div>
                <dt>Current range</dt>
                <dd>{calibration.personalization_capacity.minimum_catalog_items_per_concept}–{calibration.personalization_capacity.maximum_catalog_items_per_concept} variants / concept</dd>
              </div>
            </dl>
          </div>
          <div className="subject-weightage-map">
            <div className="subject-weightage-heading">
              <div>
                <p className="eyebrow">Internal 180-question practice prior</p>
                <h3>Subject emphasis, with your sampling beside it.</h3>
              </div>
              <p>{calibration.weightage.confidence ?? "LOW"} confidence · {calibration.weightage.provenance ?? "EDITORIAL"} · not an NBEMS allocation</p>
            </div>
            <div className="subject-weightage-grid">
              {calibration.subjects.map((subject) => (
                <article key={subject.subject_id} className={subject.sampled ? "sampled" : "unsampled"}>
                  <div>
                    <span>{subject.subject}</span>
                    <small>{subject.sampled ? `${subject.independent_answers} independent answer${subject.independent_answers === 1 ? "" : "s"}` : "Not sampled yet"}</small>
                  </div>
                  <strong>{subject.expected_questions === null ? "—" : subject.expected_questions}<small> / 180</small></strong>
                </article>
              ))}
            </div>
            <p className="fine-print">{calibration.weightage.disclaimer}</p>
          </div>
        </>
      )}
    </section>
  );
}
