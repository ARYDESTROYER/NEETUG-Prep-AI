import type { ContentAccess, QuestionRationale, QuestionSource } from "@/lib/contracts";

export function QuestionContext({
  contentAccess,
  rationale,
  source,
}: {
  contentAccess?: ContentAccess;
  rationale: QuestionRationale;
  source: QuestionSource;
}) {
  const publication = [source.publisher, source.publication_year]
    .filter((value) => value !== null && value !== undefined && value !== "")
    .join(" · ");
  const weightage = rationale.weightage;

  return (
    <aside className="question-context" aria-label="Question selection and source">
      <dl>
        <div>
          <dt>Why this question</dt>
          <dd>
            <strong>{rationale.label}</strong>
            <span>{rationale.detail}</span>
            {weightage ? (
              <small>
                {weightage.basis_label} · {weightage.expected_questions} of {weightage.total_questions} questions
              </small>
            ) : (
              <small>No subject-weightage profile was applied.</small>
            )}
          </dd>
        </div>
        <div>
          <dt>Source &amp; provenance</dt>
          <dd>
            <strong>{source.label}</strong>
            {(source.title || publication) && (
              <span>{source.title}{source.title && publication ? " · " : ""}{publication}</span>
            )}
            {source.citation && <small>{source.citation}</small>}
            <small>{source.official_exam_question ? "Official release status verified" : "No official or PYQ claim"}</small>
            {contentAccess?.mode === "LOCAL_PERSONAL_USE" && (
              <small>Reviewed by independent clinicians · personal-use bank</small>
            )}
            {source.url && <a href={source.url} target="_blank" rel="noreferrer">Open evidence source</a>}
          </dd>
        </div>
      </dl>
    </aside>
  );
}
