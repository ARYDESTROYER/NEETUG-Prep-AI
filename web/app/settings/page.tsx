"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/app-shell";
import { api } from "@/lib/api";
import { useSession } from "@/lib/session";

export default function SettingsPage() {
  const router = useRouter();
  const session = useSession();
  const learner = session.learner;
  const [minutes, setMinutes] = useState(learner?.daily_minutes ?? 60);
  const [score, setScore] = useState<number | "">(learner?.target_score ?? "");
  const [timezone, setTimezone] = useState(learner?.timezone ?? "Asia/Kolkata");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [deletePassword, setDeletePassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!learner) return;
    const timer = window.setTimeout(() => {
      setMinutes(learner.daily_minutes);
      setScore(learner.target_score ?? "");
      setTimezone(learner.timezone);
    }, 0);
    return () => window.clearTimeout(timer);
  }, [learner]);

  async function savePreferences(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setMessage("");
    try { await session.update({ daily_minutes: minutes, target_score: score === "" ? null : score, timezone }); setMessage("Study boundaries saved."); }
    catch (requestError) { setError(requestError instanceof Error ? requestError.message : "Settings were not saved."); }
    finally { setBusy(false); }
  }

  async function claim(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError("");
    try { await session.claim({ email, password }); setPassword(""); setMessage("Guest progress is now attached to your account."); router.refresh(); }
    catch (requestError) { setError(requestError instanceof Error ? requestError.message : "Account claim failed."); }
    finally { setBusy(false); }
  }

  async function toggleConsent() {
    setBusy(true); setError(""); setMessage("");
    try {
      const granting = !learner?.ai_tutor_consent_at;
      const config = granting ? await api.appConfig() : null;
      await api.setTutorConsent(granting, config?.ai_consent_version);
      await session.refresh();
      setMessage(granting ? "Optional AI adaptation enabled. Source-constrained boundaries still apply." : "AI consent revoked. Deterministic local fallbacks remain available.");
    } catch (requestError) { setError(requestError instanceof Error ? requestError.message : "Consent choice was not saved."); }
    finally { setBusy(false); }
  }

  async function deleteAccount() {
    if (!confirm("Permanently delete this learner record and its progress?")) return;
    setBusy(true); setError("");
    try { await api.deleteMe(deletePassword); window.location.assign("/"); }
    catch (requestError) { setError(requestError instanceof Error ? requestError.message : "Deletion could not be completed."); setBusy(false); }
  }

  return (
    <AppShell title="Settings" intro="Control study boundaries, identity, and optional AI consent separately.">
      <div className="settings-grid">
        <form className="settings-section" onSubmit={savePreferences}><p className="eyebrow">Study boundary</p><h2>Daily plan</h2><label>Focused minutes per day<input type="number" min="5" max="1440" value={minutes} onChange={(event) => setMinutes(Number(event.target.value))} /></label><label>Target marks<input type="number" min="1" max="720" value={score} onChange={(event) => setScore(event.target.value === "" ? "" : Number(event.target.value))} /></label><label>Timezone<input value={timezone} onChange={(event) => setTimezone(event.target.value)} /></label><button className="button button-primary" disabled={busy}>Save boundaries</button></form>
        <section className="settings-section"><p className="eyebrow">AI teaching</p><h2>Explicit consent</h2><p>{learner?.ai_tutor_consent_at ? "AI may adapt available source material using the configured provider. Forecasts and mastery still ignore assisted evidence." : "AI provider calls are off. Deterministic explanations and local fallbacks remain available."}</p><button className="button button-quiet" onClick={toggleConsent} disabled={busy}>{learner?.ai_tutor_consent_at ? "Revoke AI consent" : "Enable optional AI adaptation"}</button><small>Never enter names, contact or address details, student/registration/roll numbers, or MRN/UHID/hospital identifiers. Personal diagnosis or treatment requests are redirected.</small></section>
        {!learner?.is_registered && <form id="claim" className="settings-section claim-section" onSubmit={claim}><p className="eyebrow">Save guest progress</p><h2>Claim this learner record</h2><p>Your learner UUID, plan, attempts and mistakes stay in place; the guest token is rotated.</p><label>Email address<input type="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></label><label>New password<input type="password" minLength={12} required value={password} onChange={(event) => setPassword(event.target.value)} /></label><button className="button button-primary" disabled={busy}>Create account from guest</button></form>}
        <section className="settings-section danger-section"><p className="eyebrow">Data control</p><h2>Delete learner data</h2><p>This permanently removes the learner record and associated learning data. Editorial integrity records may be retained without learner identity where required.</p>{learner?.is_registered && <label>Current password<input type="password" value={deletePassword} onChange={(event) => setDeletePassword(event.target.value)} /></label>}<button className="button button-danger" onClick={deleteAccount} disabled={busy || Boolean(learner?.is_registered && !deletePassword)}>Delete learner record</button></section>
      </div>
      {(message || error) && <div className={error ? "toast error" : "toast"} role={error ? "alert" : "status"}>{error || message}</div>}
    </AppShell>
  );
}
