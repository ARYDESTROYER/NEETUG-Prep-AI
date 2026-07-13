"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { FormEvent, useState } from "react";
import { PublicHeader } from "./brand";
import { ApiError } from "@/lib/api";
import { useSession } from "@/lib/session";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const search = useSearchParams();
  const session = useSession();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [dailyMinutes, setDailyMinutes] = useState(60);
  const [targetScore, setTargetScore] = useState(600);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      if (mode === "login") {
        await session.login({ email, password });
      } else {
        await session.register({
          email,
          password,
          daily_minutes: dailyMinutes,
          target_score: targetScore,
          timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Kolkata",
        });
      }
      const returnTo = search.get("returnTo");
      const safeReturnTo =
        returnTo?.startsWith("/") &&
        !returnTo.startsWith("//") &&
        !returnTo.includes("\\")
          ? returnTo
          : "/dashboard";
      router.replace(safeReturnTo);
    } catch (requestError) {
      setError(requestError instanceof ApiError ? requestError.message : "Sign in could not be completed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="public-page auth-page">
      <PublicHeader />
      <main id="main-content" className="auth-layout">
        <section className="auth-copy">
          <p className="eyebrow">{mode === "login" ? "Welcome back" : "Keep your learning record"}</p>
          <h1>{mode === "login" ? "Return to the next useful thing." : "Build a plan that remembers the evidence."}</h1>
          <p>{mode === "login" ? "Your plan, mistakes and score evidence continue from where you stopped." : "Create a learner account. You can still control AI consent separately in settings."}</p>
          <div className="auth-note"><strong>Privacy boundary</strong><span>Your password and learner identity are handled by the Django service. The browser never reads the bearer token stored by this site.</span></div>
        </section>
        <form className="auth-form" onSubmit={submit}>
          <h2>{mode === "login" ? "Sign in" : "Create your account"}</h2>
          <label>Email address<input required type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} /></label>
          <label>Password<input required minLength={mode === "register" ? 12 : undefined} type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} value={password} onChange={(event) => setPassword(event.target.value)} /></label>
          {mode === "register" && (
            <div className="form-pair">
              <label>Minutes / day<input min={5} max={1440} type="number" value={dailyMinutes} onChange={(event) => setDailyMinutes(Number(event.target.value))} /></label>
              <label>Target marks<input min={0} max={720} type="number" value={targetScore} onChange={(event) => setTargetScore(Number(event.target.value))} /></label>
            </div>
          )}
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="button button-primary button-wide" disabled={submitting}>{submitting ? "Checking securely…" : mode === "login" ? "Sign in" : "Create account"}</button>
          <p className="form-switch">{mode === "login" ? <>New here? <Link href="/register">Create an account</Link> or <Link href="/try">try as a guest</Link>.</> : <>Already registered? <Link href="/login">Sign in</Link>.</>}</p>
        </form>
      </main>
    </div>
  );
}
