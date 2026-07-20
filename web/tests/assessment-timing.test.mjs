import assert from "node:assert/strict";
import test from "node:test";

import {
  createSectionClock,
  fullMockSectionMustWait,
  reflectSavedAnswer,
  sectionRemainingSeconds,
} from "../lib/assessment-timing.ts";

test("section clock uses server-relative duration, not the learner device clock", () => {
  const clock = createSectionClock(
    "2026-07-13T10:00:00.250Z",
    "2026-07-13T10:00:05.900Z",
    9_000_000_000_000,
  );

  assert.equal(sectionRemainingSeconds(clock, 9_000_000_000_000), 6);
  assert.equal(sectionRemainingSeconds(clock, 9_000_000_004_000), 2);
  assert.equal(sectionRemainingSeconds(clock, 9_000_000_005_650), 0);
});

test("a full-mock section cannot be manually locked before its server deadline", () => {
  assert.equal(fullMockSectionMustWait("FULL_MOCK", 1), true);
  assert.equal(fullMockSectionMustWait("FULL_MOCK", 0), false);
  assert.equal(fullMockSectionMustWait("PATHFINDER", 900), false);
});

test("section clock catches up after a suspended tab and fails closed on bad timestamps", () => {
  const clock = createSectionClock(
    "2026-07-13T10:00:00Z",
    "2026-07-13T10:00:42Z",
    1_000,
  );

  assert.equal(sectionRemainingSeconds(clock, 2_000), 41);
  assert.equal(sectionRemainingSeconds(clock, 50_000), 0);
  assert.equal(sectionRemainingSeconds(createSectionClock("bad", "bad", 7_000), 7_000), 0);
});

test("the terminal saved answer immediately renders the exact section count", () => {
  const item = {
    answered_count: 7,
    section_item_count: 8,
    response: {
      state: "UNANSWERED",
      selected_option_token: null,
      review_flag: false,
      confidence: null,
      answer_change_count: 0,
    },
  };

  const saved = reflectSavedAnswer(item, {
    selectedOptionId: "option-8",
    omitted: false,
    reviewFlag: true,
    confidence: 4,
  });
  const retried = reflectSavedAnswer(saved, {
    selectedOptionId: "option-8",
    omitted: false,
    reviewFlag: true,
    confidence: 4,
  });

  assert.equal(saved.answered_count, 8);
  assert.equal(saved.response.state, "ANSWERED");
  assert.equal(saved.response.selected_option_token, "option-8");
  assert.equal(saved.response.review_flag, true);
  assert.equal(saved.response.confidence, 4);
  assert.equal(retried.answered_count, 8);
  assert.equal(item.answered_count, 7);
});
