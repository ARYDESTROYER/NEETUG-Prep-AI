import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

import {
  isContentUnavailableError,
  safeApiErrorCode,
} from "../lib/error-safety.ts";

test("the exam-cycle setup code survives both backend and gateway envelopes", () => {
  const backend = {
    error: {
      status: 503,
      code: "exam_cycle_not_configured",
      detail: { detail: "No exam cycle is configured." },
    },
  };
  const gateway = {
    detail: "No exam cycle is configured.",
    code: "exam_cycle_not_configured",
  };

  assert.equal(safeApiErrorCode(backend), "exam_cycle_not_configured");
  assert.equal(safeApiErrorCode(gateway), "exam_cycle_not_configured");
});

test("unrecognized or malformed API error codes are not exposed to the learner client", () => {
  assert.equal(safeApiErrorCode({ code: "internal_database_failure" }), null);
  assert.equal(safeApiErrorCode({ error: { code: ["exam_cycle_not_configured"] } }), null);
  assert.equal(safeApiErrorCode({ error: { code: "not_found" } }), null);
  assert.equal(safeApiErrorCode(null), null);
});

test("governed item-capacity responses use the content-not-ready recovery state", () => {
  const currentCapacityMessage = "No eligible operational item is available for this assessment.";

  assert.equal(isContentUnavailableError(400, currentCapacityMessage), true);
  assert.equal(
    isContentUnavailableError(400, "Only 0 fresh operational items are available; 8 are required."),
    true,
  );
  assert.equal(
    isContentUnavailableError(
      400,
      "No eligible reviewed item is available for this check: No eligible operational item is available for this assessment.",
    ),
    true,
  );
  assert.equal(
    isContentUnavailableError(
      400,
      "No eligible reviewed items are currently available for this check: Only 0 fresh operational items match the selected target concepts; 1 is required.",
    ),
    true,
  );
  assert.equal(
    isContentUnavailableError(
      400,
      "The operational pool cannot satisfy the requested constraints.",
    ),
    true,
  );
  assert.equal(isContentUnavailableError(409, currentCapacityMessage), false);
  assert.equal(
    isContentUnavailableError(400, "No eligible draft item is available for this assessment."),
    false,
  );
});

test("cycle setup is presented as neutral status UI rather than a destructive alert", () => {
  const uiSource = readFileSync(new URL("../components/ui.tsx", import.meta.url), "utf8");
  const statusSource = readFileSync(
    new URL("../components/global-status.tsx", import.meta.url),
    "utf8",
  );
  const cssSource = readFileSync(new URL("../app/globals.css", import.meta.url), "utf8");
  const apiSource = readFileSync(new URL("../lib/api.ts", import.meta.url), "utf8");
  const setupPanel = uiSource.match(
    /function ExamCycleSetupState[\s\S]+?(?=export function LoadingState)/u,
  )?.[0] ?? "";
  const contentPanel = uiSource.match(
    /function ContentSetupState[\s\S]+?(?=export function LoadingState)/u,
  )?.[0] ?? "";
  const preparednessSetup = statusSource.match(
    /if \(state === "setup"\)[\s\S]+?(?=if \(state === "error")/u,
  )?.[0] ?? "";

  assert.match(setupPanel, /state-panel state-setup/u);
  assert.match(setupPanel, /role="status"/u);
  assert.doesNotMatch(setupPanel, /state-error|role="alert"/u);
  assert.match(contentPanel, /state-panel state-content/u);
  assert.match(contentPanel, /role="status"/u);
  assert.doesNotMatch(contentPanel, /state-error|role="alert"/u);
  assert.match(preparednessSetup, /preparedness-strip is-setup/u);
  assert.match(preparednessSetup, /No score or confidence has been inferred/u);
  assert.doesNotMatch(preparednessSetup, /is-unavailable|role="alert"/u);
  assert.match(statusSource, /Exam cycle setup pending/u);
  assert.match(cssSource, /\.state-setup \{ border-top: 4px solid var\(--teal\); \}/u);
  assert.match(cssSource, /\.state-content \{ border-top: 4px solid var\(--ink\); \}/u);
  assert.match(apiSource, /this\.code = safeApiErrorCode\(payload\)/u);
  assert.match(apiSource, /return this\.code === "exam_cycle_not_configured"/u);
  assert.match(apiSource, /return isContentUnavailableError\(this\.status, this\.message\)/u);
});
