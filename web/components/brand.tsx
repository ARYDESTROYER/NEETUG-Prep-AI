"use client";

import Link from "next/link";
import { useSession } from "@/lib/session";

export function Wordmark() {
  return (
    <Link href="/" className="wordmark" aria-label="Clarity NEET-PG home">
      <span className="wordmark-mark" aria-hidden="true">C</span>
      <span>Clarity <small>NEET-PG</small></span>
    </Link>
  );
}

export function PublicHeader() {
  const { learner, status } = useSession();
  return (
    <header className="public-header">
      <Wordmark />
      <nav aria-label="Primary navigation">
        <Link href="/#method">How it works</Link>
        <Link href="/#evidence">Evidence policy</Link>
        {status === "authenticated" && learner ? (
          <Link className="button button-small" href="/dashboard">Open dashboard</Link>
        ) : (
          <>
            <Link href="/login">Sign in</Link>
            <Link className="button button-small" href="/try">Try 10-minute diagnostic</Link>
          </>
        )}
      </nav>
    </header>
  );
}
