import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

import {
  buildPathfinderGuestInput,
  isPathfinderActivity,
  resolveTryEntryState,
} from "../lib/try-pathfinder.ts";

test("Try composes the hydration and Pathfinder-only contracts before mutation", async () => {
  const route = await readFile(new URL("../app/try/page.tsx", import.meta.url), "utf8");
  assert.match(route, /resolveTryEntryState\(session\.status, Boolean\(session\.learner\)\)/);
  assert.match(route, /entryState !== "ANONYMOUS"/);
  assert.match(route, /disabled=\{phase !== "ready" \|\| entryState !== "ANONYMOUS"\}/);
  assert.match(route, /isPathfinderActivity\(next\.next\?\.activity_type\)/);
  assert.doesNotMatch(route, /if \(!session\.learner\)/);
});

test("Try waits for session hydration and routes returning learners away", () => {
  assert.equal(resolveTryEntryState("loading", false), "HYDRATING");
  assert.equal(resolveTryEntryState("loading", true), "HYDRATING");
  assert.equal(resolveTryEntryState("authenticated", true), "RETURNING");
  assert.equal(resolveTryEntryState("anonymous", true), "RETURNING");
  assert.equal(resolveTryEntryState("authenticated", false), "HYDRATING");
  assert.equal(resolveTryEntryState("anonymous", false), "ANONYMOUS");
  assert.equal(resolveTryEntryState("error", false), "ERROR");
});

test("blank optional target is omitted instead of becoming zero", () => {
  assert.deepEqual(buildPathfinderGuestInput(45, "", "Asia/Kolkata"), {
    daily_minutes: 45,
    timezone: "Asia/Kolkata",
  });
  assert.deepEqual(buildPathfinderGuestInput(45, "   ", "Asia/Kolkata"), {
    daily_minutes: 45,
    timezone: "Asia/Kolkata",
  });
  assert.deepEqual(buildPathfinderGuestInput(45, "600", "Asia/Kolkata"), {
    daily_minutes: 45,
    target_score: 600,
    timezone: "Asia/Kolkata",
  });
});

test("Try validates an entered target and provisions only a Pathfinder next action", () => {
  for (const invalid of ["0", "721", "12.5", "not-a-score"]) {
    assert.throws(
      () => buildPathfinderGuestInput(45, invalid, "Asia/Kolkata"),
      /whole number between 1 and 720/i,
    );
  }
  assert.equal(isPathfinderActivity("PATHFINDER"), true);
  assert.equal(isPathfinderActivity("LESSON"), false);
  assert.equal(isPathfinderActivity("DUE_REVIEW"), false);
  assert.equal(isPathfinderActivity(null), false);
});
