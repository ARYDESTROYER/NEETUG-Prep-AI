"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { ErrorState, LoadingState } from "@/components/ui";
import { api } from "@/lib/api";
import type { AdaptedLesson } from "@/lib/contracts";

export default function LessonPage() {
  const { activityId } = useParams<{ activityId: string }>();
  const router = useRouter();
  const [lesson, setLesson] = useState<AdaptedLesson | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [finishing, setFinishing] = useState(false);

  useEffect(() => {
    api.adaptLesson(activityId).then(setLesson).catch(setError);
  }, [activityId]);

  async function finish() {
    setFinishing(true);
    try {
      await api.activityEvent(activityId, "COMPLETED", `lesson-complete:${activityId}`);
      router.push("/dashboard");
    } catch (requestError) {
      setError(requestError);
      setFinishing(false);
    }
  }

  const content = lesson?.lesson;
  const draftContent = lesson?.content_access?.unreviewed_content === true;
  return (
    <AppShell title="Focused lesson" intro="Teach the boundary, then verify it independently.">
      {error ? <ErrorState error={error} retry={() => location.reload()} /> : !lesson || !content ? <LoadingState label="Preparing your lesson…" /> : (
        <article className="lesson-page">
          <header>
            <p className="eyebrow">{draftContent ? "Provisional draft lesson" : lesson.status === "FALLBACK" ? "Deterministic lesson" : "Adapted lesson"}</p>
            <h2>{content.title}</h2>
            {content.evidence_note && <p className="lesson-lead">{content.evidence_note}</p>}
          </header>
          {draftContent && (
            <aside className="lesson-preview-notice" role="note" aria-labelledby="lesson-preview-title">
              <div>
                <p className="eyebrow">Not human-reviewed</p>
                <h3 id="lesson-preview-title">Provisional draft lesson</h3>
              </div>
              <p>{lesson.content_access?.notice}</p>
            </aside>
          )}
          {content.must_know.length > 0 && <section><h3>Must know</h3><ul>{content.must_know.map((point) => <li key={point}>{point}</li>)}</ul></section>}
          {content.worked_reasoning && <section className="worked-block"><p className="eyebrow">Worked reasoning</p><p>{content.worked_reasoning}</p></section>}
          {content.common_trap && <section className="trap-block"><h3>Common trap</h3><p>{content.common_trap}</p></section>}
          {content.retrieval_prompt && <section><h3>Before the retest</h3><p>{content.retrieval_prompt}</p></section>}
          {lesson.citations.length > 0 && <section className="sources"><h3>{draftContent ? "Draft evidence sources" : "Evidence sources"}</h3>{lesson.citations.map((citation, index) => <p key={`${citation.source_id ?? index}`}><a href={citation.url} target="_blank" rel="noreferrer">{citation.title ?? "Source"}</a><span>{citation.support}</span></p>)}</section>}
          <footer className="lesson-actions">
            <button className="button button-primary" onClick={finish} disabled={finishing}>{finishing ? "Saving completion…" : "Finish lesson"}</button>
            <Link className="text-link" href="/dashboard">Return without marking complete</Link>
          </footer>
        </article>
      )}
    </AppShell>
  );
}
