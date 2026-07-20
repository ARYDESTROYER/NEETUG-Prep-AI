import assert from "node:assert/strict";
import test from "node:test";

import {
  preparednessDisplay,
  preparednessRefreshDelays,
} from "../lib/preparedness.ts";

function preparedness(overrides = {}) {
  return {
    state: "EARLY_BASELINE",
    metric: "EVIDENCE_READINESS",
    progress_percent: 10,
    target_score: 600,
    label: "Building an early baseline",
    detail: "Evidence readiness, not a score estimate.",
    evidence: {
      independent_answers: 30,
      independent_answers_required: 60,
      concept_coverage: 0.3,
      concept_coverage_required: 0.6,
      eligible_full_mocks: 0,
      eligible_full_mocks_required: 3,
      gate_progress: 0.5,
      leading_path: "CONCEPT_EVIDENCE",
    },
    estimate: null,
    calibration_status: "NO_ELIGIBLE_FULL_MOCKS",
    disclosure: "Not a result probability.",
    ...overrides,
  };
}

test("locked preparedness is explicitly a baseline phase, not target attainment", () => {
  const display = preparednessDisplay(preparedness());

  assert.equal(display.percent, 10);
  assert.equal(display.statusText, "Baseline phase · 10%");
  assert.equal(display.basis, "30/60 independent answers");
});

test("ready preparedness displays the conservative interval against target", () => {
  const display = preparednessDisplay(preparedness({
    state: "TARGET_WITHIN_RANGE",
    metric: "EVIDENCE_AND_CONSERVATIVE_SCORE",
    progress_percent: 76,
    estimate: {
      lower_80: 420,
      median_score: 520,
      upper_80: 620,
      interval_label: "80% internal range",
    },
  }));

  assert.equal(display.statusText, "Preparedness · 76%");
  assert.equal(display.basis, "80% internal range 420–620");
});

test("display bounds malformed percentages and preserves the target-required state", () => {
  const high = preparednessDisplay(preparedness({ progress_percent: 120 }));
  const targetRequired = preparednessDisplay(preparedness({
    state: "TARGET_REQUIRED",
    metric: "TARGET_REQUIRED",
    progress_percent: -10,
    target_score: null,
  }));

  assert.equal(high.percent, 100);
  assert.equal(targetRequired.percent, 0);
  assert.equal(targetRequired.statusText, "Target needed");
});

test("completed-result routes briefly refresh asynchronous evidence without polling every route", () => {
  assert.deepEqual(
    preparednessRefreshDelays("/results/attempt-id"),
    [0, 1_500, 3_500, 7_500, 15_000, 35_000, 50_000],
  );
  assert.deepEqual(preparednessRefreshDelays("/dashboard"), [0]);
  assert.deepEqual(preparednessRefreshDelays("/assessment/attempt-id"), [0]);
});
