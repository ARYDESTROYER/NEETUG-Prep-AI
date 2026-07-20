"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { QuestionContext } from "@/components/question-context";
import { EmptyState, ErrorState, formatDate, LoadingState } from "@/components/ui";
import { api } from "@/lib/api";
import type { MistakeEntry } from "@/lib/contracts";

export default function MistakesPage() {
  const router = useRouter();
  const [entries, setEntries] = useState<MistakeEntry[] | null>(null);
  const [showResolved, setShowResolved] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);
  const load = useCallback(async () => { setError(null); try { setEntries(await api.mistakes()); } catch (requestError) { setError(requestError); } }, []);
  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    return () => window.clearTimeout(timer);
  }, [load]);
  const visible = useMemo(() => (entries ?? []).filter((entry) => showResolved || entry.status !== "RESOLVED"), [entries, showResolved]);

  async function retest(entry: MistakeEntry) {
    setBusyId(entry.id);
    setError(null);
    try {
      const provision = await api.provisionMistakeRetest(entry.id);
      router.push(`/assessment/${provision.attempt.id}`);
    } catch (requestError) {
      setError(requestError);
      setBusyId(null);
    }
  }

  return (
    <AppShell title="Mistake notebook" intro="Wrong answers become spaced, exact-concept retests—not permanent labels.">
      {error ? <ErrorState error={error} retry={load} /> : entries === null ? <LoadingState label="Opening the mistake notebook…" /> : (
        <>
          <div className="notebook-toolbar"><p>{entries.filter((entry) => entry.status !== "RESOLVED").length} open or due</p><label><input type="checkbox" checked={showResolved} onChange={(event) => setShowResolved(event.target.checked)} /> Show resolved</label></div>
          {visible.length === 0 ? <EmptyState title="No mistakes need attention." body="New wrong answers will appear here with a spaced retest date, while the answer explanation remains in exam review." /> : <section className="mistake-list">{visible.map((entry) => {
            const due = entry.status !== "RESOLVED" && new Date(entry.due_at) <= new Date();
            return <article key={entry.id} className={entry.status === "RESOLVED" ? "resolved" : ""}><header><span className="mistake-state">{entry.status === "RESOLVED" ? "✓ Resolved" : due ? "! Retest due" : "Review scheduled"}</span><span>Seen {entry.occurrence_count} {entry.occurrence_count === 1 ? "time" : "times"}</span></header><h2>{entry.concept_name ?? "Concept awaiting mapping"}</h2><p>{entry.item_stem ?? "The original item is no longer eligible for learner display. Your concept-level evidence remains in the notebook."}</p>{entry.content_available && entry.why_asked && entry.source && <QuestionContext rationale={entry.why_asked} source={entry.source} />}<dl><div><dt>Pattern</dt><dd>{entry.error_pattern.toLowerCase().replaceAll("_", " ")}</dd></div><div><dt>{entry.status === "RESOLVED" ? "Last seen" : "Due"}</dt><dd>{formatDate(entry.status === "RESOLVED" ? entry.last_seen_at : entry.due_at)}</dd></div></dl>{entry.status !== "RESOLVED" && (entry.content_available ? <button className="button button-small" disabled={busyId === entry.id} onClick={() => retest(entry)}>{busyId === entry.id ? "Finding a fresh eligible item…" : "Start exact-concept retest"}</button> : <small>Retest unavailable until a fresh eligible item is available for this concept.</small>)}</article>;
          })}</section>}
        </>
      )}
    </AppShell>
  );
}
