import assert from "node:assert/strict";
import test from "node:test";

import { fullMockCtaAction, fullMockCtaLabel } from "../lib/full-mock-action.js";

test("full-mock CTA resumes an existing full mock instead of replacing it", () => {
  assert.equal(fullMockCtaAction("FULL_MOCK"), "RESUME");
});

test("full-mock CTA confirms an atomic replacement only for active short tests", () => {
  for (const mode of ["PATHFINDER", "TARGETED", "MIXED"]) {
    assert.equal(fullMockCtaAction(mode), "CONFIRM_REPLACEMENT");
  }
  assert.equal(fullMockCtaAction(null), "CREATE");
  assert.equal(fullMockCtaAction(undefined), "CREATE");
});

test("full-mock CTA tells the learner when it will resume instead of create", () => {
  assert.equal(fullMockCtaLabel("FULL_MOCK"), "Resume full mock");
  assert.equal(fullMockCtaLabel("FULL_MOCK", true), "Opening full mock…");
  assert.equal(fullMockCtaLabel("MIXED"), "Take full mock");
  assert.equal(fullMockCtaLabel(null, true), "Checking the item pool…");
});
