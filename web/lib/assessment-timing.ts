export type SectionClock = {
  localDeadlineMs: number;
};

export function createSectionClock(
  serverTime: string,
  deadlineAt: string,
  localNowMs = Date.now(),
): SectionClock {
  const serverNowMs = Date.parse(serverTime);
  const serverDeadlineMs = Date.parse(deadlineAt);
  const durationMs = serverDeadlineMs - serverNowMs;
  return {
    localDeadlineMs: Number.isFinite(durationMs)
      ? localNowMs + Math.max(0, durationMs)
      : localNowMs,
  };
}

export function sectionRemainingSeconds(clock: SectionClock, localNowMs = Date.now()) {
  return Math.max(0, Math.ceil((clock.localDeadlineMs - localNowMs) / 1_000));
}

export function fullMockSectionMustWait(mode: string | null | undefined, remaining: number | null) {
  return mode === "FULL_MOCK" && remaining !== null && remaining > 0;
}
