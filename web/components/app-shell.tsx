"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Wordmark } from "./brand";
import { ErrorState, LoadingState } from "./ui";
import { useSession } from "@/lib/session";

const nav = [
  ["/dashboard", "Today"],
  ["/plan", "Plan"],
  ["/progress", "Progress"],
  ["/mistakes", "Mistakes"],
  ["/settings", "Settings"],
] as const;

export function SessionGate({ children }: { children: React.ReactNode }) {
  const { error, refresh, status } = useSession();
  const router = useRouter();
  useEffect(() => {
    if (status === "anonymous") router.replace(`/login?returnTo=${encodeURIComponent(location.pathname)}`);
  }, [router, status]);
  if (status === "loading") return <main id="main-content" className="centered-page"><LoadingState label="Restoring your learner session…" /></main>;
  if (status === "error") return <main id="main-content" className="centered-page"><ErrorState error={new Error(error ?? "The session service is unavailable.")} retry={refresh} /></main>;
  if (status !== "authenticated") return null;
  return children;
}

export function AppShell({ children, title, intro }: { children: React.ReactNode; title: string; intro?: string }) {
  const pathname = usePathname();
  const router = useRouter();
  const { learner, logout } = useSession();
  const [menuOpen, setMenuOpen] = useState(false);
  const [narrowViewport, setNarrowViewport] = useState(false);
  const menuButton = useRef<HTMLButtonElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    document.title = `${title} · Clarity`;
  }, [title]);

  useEffect(() => {
    const query = window.matchMedia("(max-width: 920px)");
    const update = () => {
      setNarrowViewport(query.matches);
      if (!query.matches) setMenuOpen(false);
    };
    update();
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);

  useEffect(() => {
    if (!narrowViewport || !menuOpen) return;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    closeButton.current?.focus();
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
        window.requestAnimationFrame(() => menuButton.current?.focus());
      }
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", closeOnEscape);
    };
  }, [menuOpen, narrowViewport]);

  function closeMenu({ restoreFocus = false } = {}) {
    setMenuOpen(false);
    if (restoreFocus) window.requestAnimationFrame(() => menuButton.current?.focus());
  }

  async function signOut() {
    await logout();
    router.replace("/");
  }

  return (
    <SessionGate>
      <div className="app-frame">
        <aside
          id="learner-navigation"
          className={`app-sidebar ${menuOpen ? "is-open" : ""}`}
          aria-hidden={narrowViewport && !menuOpen ? true : undefined}
          inert={narrowViewport && !menuOpen}
        >
          <div className="sidebar-top">
            <Wordmark />
            <button ref={closeButton} className="menu-close" onClick={() => closeMenu({ restoreFocus: true })} aria-label="Close navigation">×</button>
          </div>
          <nav aria-label="Learner navigation">
            {nav.map(([href, label]) => (
              <Link key={href} href={href} className={pathname === href ? "active" : ""} aria-current={pathname === href ? "page" : undefined} onClick={() => closeMenu()}>
                <span className="nav-initial" aria-hidden="true">{label.slice(0, 1)}</span><span>{label}</span>
              </Link>
            ))}
          </nav>
          <div className="sidebar-account">
            <p>{learner?.is_registered ? learner.email : "Guest learner"}</p>
            <small>{learner?.daily_minutes} focused minutes / day</small>
            <button className="text-button" onClick={signOut}>Sign out</button>
          </div>
        </aside>
        {narrowViewport && menuOpen && <button className="navigation-backdrop" aria-label="Close navigation" onClick={() => closeMenu({ restoreFocus: true })} />}
        <div className="app-main" inert={narrowViewport && menuOpen}>
          <header className="app-header">
            <button ref={menuButton} className="menu-open" onClick={() => setMenuOpen(true)} aria-label="Open navigation" aria-expanded={menuOpen} aria-controls="learner-navigation">Menu</button>
            <div>
              <p className="eyebrow">Your learning path</p>
              <h1>{title}</h1>
              {intro && <p>{intro}</p>}
            </div>
            {!learner?.is_registered && <Link href="/settings#claim" className="guest-link">Save guest progress</Link>}
          </header>
          <main id="main-content" className="app-content">{children}</main>
        </div>
      </div>
    </SessionGate>
  );
}
