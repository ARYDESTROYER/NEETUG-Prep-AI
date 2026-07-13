"use client";

import { GlobalStatus } from "@/components/global-status";
import { SessionProvider } from "@/lib/session";

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <SessionProvider>
      <GlobalStatus />
      {children}
    </SessionProvider>
  );
}
