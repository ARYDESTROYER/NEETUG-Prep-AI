import type { CurrentItem } from "./contracts";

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

export function reflectSavedAnswer(
  item: CurrentItem,
  saved: {
    selectedOptionId: string | null;
    omitted: boolean;
    reviewFlag: boolean;
    confidence: number | null;
  },
): CurrentItem {
  const newlyAnswered = item.response.state === "UNANSWERED" ? 1 : 0;
  return {
    ...item,
    answered_count: Math.min(item.section_item_count, item.answered_count + newlyAnswered),
    response: {
      ...item.response,
      state: saved.omitted ? "OMITTED" : "ANSWERED",
      selected_option_token: saved.omitted ? null : saved.selectedOptionId,
      review_flag: saved.reviewFlag,
      confidence: saved.confidence,
    },
  };
}
