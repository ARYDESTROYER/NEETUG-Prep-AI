"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, ApiError } from "./api";
import type { Learner } from "./contracts";

type Credentials = { email: string; password: string };
type Registration = Credentials & {
  daily_minutes: number;
  target_score?: number | null;
  timezone: string;
};

interface SessionContextValue {
  learner: Learner | null;
  status: "loading" | "authenticated" | "anonymous" | "error";
  error: string | null;
  refresh: () => Promise<Learner | null>;
  createGuest: (input: {
    daily_minutes: number;
    target_score?: number | null;
    timezone: string;
  }) => Promise<Learner>;
  login: (input: Credentials) => Promise<Learner>;
  register: (input: Registration) => Promise<Learner>;
  claim: (input: Credentials) => Promise<Learner>;
  logout: () => Promise<void>;
  update: (input: Partial<Learner>) => Promise<Learner>;
}

const SessionContext = createContext<SessionContextValue | null>(null);

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [learner, setLearner] = useState<Learner | null>(null);
  const [status, setStatus] = useState<SessionContextValue["status"]>("loading");
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setError(null);
    try {
      const current = await api.me();
      setLearner(current);
      setStatus("authenticated");
      return current;
    } catch (requestError) {
      if (requestError instanceof ApiError && requestError.status === 401) {
        setLearner(null);
        setStatus("anonymous");
        return null;
      }
      setStatus("error");
      setError(requestError instanceof Error ? requestError.message : "Session check failed.");
      return null;
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => void refresh(), 0);
    return () => window.clearTimeout(timer);
  }, [refresh]);

  const accept = useCallback((next: Learner) => {
    setLearner(next);
    setStatus("authenticated");
    setError(null);
    return next;
  }, []);

  const value = useMemo<SessionContextValue>(
    () => ({
      learner,
      status,
      error,
      refresh,
      createGuest: async (input) =>
        accept(
          (
            await api.anonymous({
              ...input,
              onboarding_metadata: { entry: "ten-minute-diagnostic" },
            })
          ).learner,
        ),
      login: async (input) => accept((await api.login(input)).learner),
      register: async (input) => accept((await api.register(input)).learner),
      claim: async (input) => accept((await api.claim(input)).learner),
      logout: async () => {
        await api.logout();
        setLearner(null);
        setStatus("anonymous");
      },
      update: async (input) => accept(await api.updateMe(input)),
    }),
    [accept, error, learner, refresh, status],
  );

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession() {
  const value = useContext(SessionContext);
  if (!value) throw new Error("useSession must be used inside SessionProvider");
  return value;
}
