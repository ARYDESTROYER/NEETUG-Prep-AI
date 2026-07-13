import assert from "node:assert/strict";
import test from "node:test";

import {
  createSectionClock,
  fullMockSectionMustWait,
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
