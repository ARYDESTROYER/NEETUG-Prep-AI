import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { readFile } from "node:fs/promises";
import { createServer } from "node:http";
import test from "node:test";

const root = new URL("../", import.meta.url);

async function source(path) {
  return readFile(new URL(path, root), "utf8");
}

test("browser API uses a same-origin, cookie-backed session boundary", async () => {
  const [api, proxy, gatewayIdentity, session, auth] = await Promise.all([
    source("lib/api.ts"),
    source("app/api/backend/[...path]/route.ts"),
    source("lib/gateway-client-identity.ts"),
    source("lib/session.tsx"),
    source("components/auth-form.tsx"),
  ]);
  assert.match(api, /fetch\(`\/api\/backend\/\$\{path\.replace/);
  assert.match(api, /credentials: "same-origin"/);
  assert.doesNotMatch(`${api}\n${session}`, /localStorage|sessionStorage/);
  assert.doesNotMatch(api, /Authorization|Bearer/);

  assert.match(proxy, /HttpOnly/);
  assert.match(proxy, /SameSite=Lax/);
  assert.match(proxy, /x-forwarded-proto/);
  assert.match(proxy, /x-forwarded-host/);
  assert.match(proxy, /origin !== effectiveAuthority\.origin/);
  assert.match(proxy, /headers\.set\("X-Forwarded-Proto", effectiveAuthority\.protocol\)/);
  assert.match(proxy, /"Cache-Control": "no-store"/);
  assert.match(proxy, /Vary: "Cookie"/);
  assert.match(proxy, /redactTokenFields\(payload\)/);
  assert.match(proxy, /validAuthenticationPayload\(payload\)/);
  assert.match(proxy, /headers\.set\("Authorization", `Bearer \$\{token\}`\)/);
  assert.match(proxy, /headers\.set\(GATEWAY_CLIENT_HEADER, clientIdentity\.headerValue\)/);
  assert.doesNotMatch(proxy, /headers\.set\("Cookie"|headers\.set\("Host"|upstream\.headers\.get\("location"/i);
  assert.match(gatewayIdentity, /createHmac\("sha256", secret\)/);
  assert.match(gatewayIdentity, /GatewayIdentityConfigurationError/);
  assert.match(proxy, /MAX_PROXY_BODY_BYTES/);
  assert.match(proxy, /request\.body\.getReader\(\)/);
  assert.doesNotMatch(proxy, /request\.arrayBuffer\(\)/);
  assert.match(gatewayIdentity, /HttpOnly/);
  assert.doesNotMatch(`${proxy}\n${gatewayIdentity}`, /x-forwarded-for/i);

  assert.match(auth, /!returnTo\.startsWith\("\/\/"\)/);
  assert.match(auth, /!returnTo\.includes\("\\\\"\)/);
});

test("learner-facing API errors reveal only bounded known envelopes", async () => {
  const { safeApiErrorMessage, safeAssessmentLimitRecovery } = await import("../lib/error-safety.ts");
  const fallback = "Request failed (500).";
  assert.equal(safeApiErrorMessage({ detail: "A safe message." }, fallback), "A safe message.");
  assert.equal(safeApiErrorMessage({ non_field_errors: ["Only 0 fresh operational items are available."] }, fallback), "Only 0 fresh operational items are available.");
  assert.equal(safeApiErrorMessage({ email: ["Enter a valid email address."] }, fallback), "Enter a valid email address.");
  assert.equal(safeApiErrorMessage({ debug: "database password=secret" }, fallback), fallback);
  assert.equal(safeApiErrorMessage({ trace: ["internal stack"] }, fallback), fallback);
  assert.equal(safeApiErrorMessage({ token: ["must-not-escape"] }, fallback), fallback);
  assert.equal(safeApiErrorMessage({ detail: "<html>upstream failure</html>" }, fallback), fallback);
  assert.equal(safeApiErrorMessage({ detail: "x".repeat(501) }, fallback), fallback);
  assert.equal(safeApiErrorMessage("raw JSON scalar", fallback), fallback);
  assert.equal(safeApiErrorMessage(["raw JSON array secret"], fallback), fallback);

  const recovery = safeAssessmentLimitRecovery({
    error: {
      code: "assessment_daily_limit",
      detail: {
        assessment_limit: {
          code: "assessment_daily_limit",
          retry_after_seconds: 43_210,
          retry_at: "2026-07-18T21:30:00+05:30",
          limit: 6,
          attempts_used: 6,
          latest_completed_attempt_id: "123e4567-e89b-42d3-a456-426614174000",
          internal_note: "must-not-project",
        },
      },
    },
  });
  assert.deepEqual(recovery, {
    code: "assessment_daily_limit",
    retryAfterSeconds: 43_210,
    retryAt: "2026-07-18T21:30:00+05:30",
    limit: 6,
    attemptsUsed: 6,
    latestCompletedAttemptId: "123e4567-e89b-42d3-a456-426614174000",
  });
  assert.equal(safeAssessmentLimitRecovery({ assessment_limit: { code: "unknown", retry_after_seconds: 10 } }), null);
  assert.equal(safeAssessmentLimitRecovery({ assessment_limit: { code: "assessment_daily_limit", retry_after_seconds: 86_401 } }), null);
});

test("proxy enforces origin, hides issued tokens, and rotates an HttpOnly cookie", async (t) => {
  let received;
  const upstream = createServer((request, response) => {
    const chunks = [];
    request.on("data", (chunk) => chunks.push(chunk));
    request.on("end", () => {
      received = {
        url: request.url,
        method: request.method,
        authorization: request.headers.authorization,
        clientIdentity: request.headers["x-clarity-client-identity"],
        cookie: request.headers.cookie,
        forwardedFor: request.headers["x-forwarded-for"],
        forwardedHost: request.headers["x-forwarded-host"],
        forwardedProto: request.headers["x-forwarded-proto"],
        host: request.headers.host,
        body: Buffer.concat(chunks).toString("utf8"),
      };
      const shape = new URL(request.url, "http://upstream.test").searchParams.get("shape");
      if (shape === "empty") {
        response.writeHead(204, { "content-type": "application/json" });
        response.end();
        return;
      }
      if (shape === "html500") {
        response.writeHead(500, { "content-type": "text/html" });
        response.end("<html>database password=must-not-escape</html>");
        return;
      }
      if (shape === "malformed401") {
        response.writeHead(401, { "content-type": "application/json" });
        response.end("{not-json");
        return;
      }
      if (shape === "invalid-login") {
        response.writeHead(401, { "content-type": "application/json" });
        response.end(JSON.stringify({ detail: "Invalid credentials." }));
        return;
      }
      const responseStatus = ["error-token", "content-error"].includes(shape ?? "") ? 400 : shape === "array-error" ? 500 : shape === "assessment-limit" ? 429 : shape === "exam-cycle-not-configured" ? 503 : 200;
      response.writeHead(responseStatus, {
        "content-type": "application/json",
        "set-cookie": "upstream_cookie=must_not_escape",
        location: "https://evil.example/redirect",
        ...(shape === "assessment-limit" ? { "retry-after": "43210" } : {}),
      });
      if (shape === "null") response.end("null");
      else if (shape === "scalar") response.end("7");
      else if (shape === "array") response.end(JSON.stringify([{ value: "safe" }]));
      else if (shape === "error-token") response.end(JSON.stringify({ token: "must-not-rotate", detail: "Invalid credentials." }));
      else if (shape === "content-error") response.end(JSON.stringify({ detail: "Only 0 fresh operational items are available; 8 are required." }));
      else if (shape === "assessment-limit") response.end(JSON.stringify({ error: { status: 429, code: "assessment_daily_limit", detail: { detail: "The daily assessment creation limit has been reached.", assessment_limit: { code: "assessment_daily_limit", retry_after_seconds: 43210, retry_at: "2026-07-18T21:30:00+05:30", limit: 6, attempts_used: 6, latest_completed_attempt_id: "123e4567-e89b-42d3-a456-426614174000", database_secret: "must-not-escape" } } } }));
      else if (shape === "exam-cycle-not-configured") response.end(JSON.stringify({ error: { status: 503, code: "exam_cycle_not_configured", detail: { detail: "No exam cycle is configured." } } }));
      else if (shape === "array-error") response.end(JSON.stringify(["database password=must-not-escape"]));
      else if (shape === "nested-token") response.end(JSON.stringify({ token: "rotated-secret", learner: { id: "learner-1", session_token: "nested-secret" }, metadata: { refresh_token: "nested-refresh", safe: "yes" } }));
      else if (shape === "long-token") response.end(JSON.stringify({ token: "x".repeat(4_097), learner: { id: "learner-1" } }));
      else if (shape === "malformed") response.end("{not-json");
      else response.end(JSON.stringify({ token: "rotated-secret", learner: { id: "learner-1" } }));
    });
  });
  await new Promise((resolve) => upstream.listen(0, "127.0.0.1", resolve));
  t.after(() => upstream.close());
  const address = upstream.address();
  process.env.BACKEND_API_BASE_URL = `http://127.0.0.1:${address.port}/api/v1/`;
  const gatewayIdentitySecret = "test-only-gateway-identity-secret-at-least-32-bytes";
  process.env.GATEWAY_CLIENT_IDENTITY_SECRET = gatewayIdentitySecret;

  const builtWorker = new URL("../dist/server/index.js", import.meta.url);
  builtWorker.searchParams.set("proxy-test", `${process.pid}-${Date.now()}`);
  const { default: worker } = await import(builtWorker.href);
  const env = { ASSETS: { fetch: async () => new Response("Not found", { status: 404 }) } };
  const context = { waitUntil() {}, passThroughOnException() {} };

  const rejected = await worker.fetch(
    new Request("http://localhost/api/backend/auth/login/", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "https://evil.example" },
      body: "{}",
    }),
    env,
    context,
  );
  assert.equal(rejected.status, 403);

  const accepted = await worker.fetch(
    new Request("http://localhost/api/backend/auth/login/?source=test", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        cookie: "neetpg_session=prior-secret; unrelated=discard",
        host: "attacker-controlled.example",
        origin: "http://localhost",
        "x-clarity-client-identity": `v1.${"f".repeat(32)}.${"A".repeat(43)}`,
        "x-forwarded-for": "203.0.113.41",
      },
      body: JSON.stringify({ email: "learner@example.com", password: "not-a-real-secret" }),
    }),
    env,
    context,
  );
  assert.equal(accepted.status, 200);
  assert.deepEqual(await accepted.json(), { learner: { id: "learner-1" } });
  assert.match(accepted.headers.get("set-cookie") ?? "", /neetpg_session=rotated-secret/);
  assert.match(accepted.headers.get("set-cookie") ?? "", /HttpOnly/);
  assert.match(accepted.headers.get("set-cookie") ?? "", /SameSite=Lax/);
  assert.doesNotMatch(accepted.headers.get("set-cookie") ?? "", /upstream_cookie|Secure/);
  assert.equal(accepted.headers.get("location"), null);
  assert.equal(accepted.headers.get("cache-control"), "no-store");
  assert.match(accepted.headers.get("vary") ?? "", /(?:^|,\s*)Cookie(?:,|$)/);

  assert.equal(received.url, "/api/v1/auth/login/?source=test");
  assert.equal(received.method, "POST");
  assert.equal(received.authorization, "Bearer prior-secret");
  assert.equal(received.cookie, undefined);
  assert.equal(received.forwardedFor, undefined);
  assert.equal(received.forwardedHost, undefined);
  assert.equal(received.forwardedProto, "http");
  assert.match(received.host, /^127\.0\.0\.1:/);
  const identityParts = received.clientIdentity.split(".");
  assert.equal(identityParts.length, 3);
  assert.equal(identityParts[0], "v1");
  assert.match(identityParts[1], /^[0-9a-f]{32}$/);
  assert.equal(
    identityParts[2],
    createHmac("sha256", gatewayIdentitySecret)
      .update(`header:v1:${identityParts[1]}`, "utf8")
      .digest("base64url"),
  );
  assert.notEqual(received.clientIdentity, `v1.${"f".repeat(32)}.${"A".repeat(43)}`);
  const clientCookie = (accepted.headers.get("set-cookie") ?? "").match(
    /neetpg_client=([^;,\s]+)/,
  )?.[1];
  assert.ok(clientCookie);
  const firstClientIdentity = received.clientIdentity;

  const partialForwardedPair = await worker.fetch(
    new Request("http://127.0.0.1/api/backend/auth/login/?source=partial-forwarded-pair", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        origin: "http://127.0.0.1",
        "x-forwarded-proto": "https",
      },
      body: "{}",
    }),
    env,
    context,
  );
  assert.equal(partialForwardedPair.status, 200);
  assert.doesNotMatch(partialForwardedPair.headers.get("set-cookie") ?? "", /; Secure/);
  assert.equal(received.forwardedProto, "http");

  const forwardedHttps = await worker.fetch(
    new Request("http://127.0.0.1/api/backend/auth/login/?source=forwarded-https", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        origin: "https://example.com",
        "x-forwarded-host": "example.com:443",
        "x-forwarded-proto": "https",
      },
      body: "{}",
    }),
    env,
    context,
  );
  assert.equal(forwardedHttps.status, 200);
  assert.match(forwardedHttps.headers.get("set-cookie") ?? "", /; Secure/);
  assert.equal(received.forwardedHost, undefined);
  assert.equal(received.forwardedProto, "https");
  assert.match(received.host, /^127\.0\.0\.1:/);

  for (const forwardedHeaders of [
    {
      origin: "https://evil.example",
      "x-forwarded-host": "example.com",
      "x-forwarded-proto": "https",
    },
    {
      origin: "https://example.com",
      "x-forwarded-proto": "https",
    },
    {
      origin: "https://example.com",
      "x-forwarded-host": "example.com, internal.example",
      "x-forwarded-proto": "https",
    },
  ]) {
    const rejectedForwardedOrigin = await worker.fetch(
      new Request("http://127.0.0.1/api/backend/auth/login/", {
        method: "POST",
        headers: { "content-type": "application/json", ...forwardedHeaders },
        body: "{}",
      }),
      env,
      context,
    );
    assert.equal(rejectedForwardedOrigin.status, 403);
  }

  await worker.fetch(
    new Request("http://localhost/api/backend/auth/login/?source=stable-client", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        cookie: `neetpg_client=${clientCookie}`,
        origin: "http://localhost",
        "x-clarity-client-identity": "attacker-controlled",
      },
      body: "{}",
    }),
    env,
    context,
  );
  assert.equal(received.clientIdentity, firstClientIdentity);

  await worker.fetch(
    new Request("http://localhost/api/backend/auth/login/?source=second-client", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "http://localhost" },
      body: "{}",
    }),
    env,
    context,
  );
  assert.notEqual(received.clientIdentity, firstClientIdentity);

  delete process.env.GATEWAY_CLIENT_IDENTITY_SECRET;
  const missingGatewaySecret = await worker.fetch(
    new Request("http://localhost/api/backend/exam-cycles/current/"),
    env,
    context,
  );
  assert.equal(missingGatewaySecret.status, 503);
  assert.deepEqual(await missingGatewaySecret.json(), {
    detail: "The learning gateway is not fully configured.",
  });
  process.env.GATEWAY_CLIENT_IDENTITY_SECRET = gatewayIdentitySecret;

  const lastAcceptedUrl = received.url;
  const oversized = await worker.fetch(
    new Request("http://localhost/api/backend/auth/login/?source=oversized", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "http://localhost" },
      body: "x".repeat(1024 * 1024 + 1),
    }),
    env,
    context,
  );
  assert.equal(oversized.status, 413);
  assert.deepEqual(await oversized.json(), { detail: "The request body is too large." });
  assert.equal(received.url, lastAcceptedUrl);

  const rejectedToken = await worker.fetch(
    new Request("http://localhost/api/backend/auth/login/?shape=error-token", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "http://localhost" },
      body: "{}",
    }),
    env,
    context,
  );
  assert.equal(rejectedToken.status, 400);
  const rejectedTokenCookies = rejectedToken.headers.get("set-cookie") ?? "";
  assert.match(rejectedTokenCookies, /neetpg_client=/);
  assert.doesNotMatch(rejectedTokenCookies, /neetpg_session=/);

  const invalidLogin = await worker.fetch(
    new Request("http://localhost/api/backend/auth/login/?shape=invalid-login", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        cookie: "neetpg_session=guest-progress-token",
        origin: "http://localhost",
      },
      body: JSON.stringify({ email: "learner@example.com", password: "wrong-password" }),
    }),
    env,
    context,
  );
  assert.equal(invalidLogin.status, 401);
  assert.deepEqual(await invalidLogin.json(), { detail: "Invalid credentials." });
  const invalidLoginCookies = invalidLogin.headers.get("set-cookie") ?? "";
  assert.match(invalidLoginCookies, /neetpg_client=/);
  assert.doesNotMatch(invalidLoginCookies, /neetpg_session=/);

  for (const shape of ["null", "scalar", "array", "long-token"]) {
    const invalidAuth = await worker.fetch(
      new Request(`http://localhost/api/backend/auth/login/?shape=${shape}`, {
        method: "POST",
        headers: { "content-type": "application/json", origin: "http://localhost" },
        body: "{}",
      }),
      env,
      context,
    );
    assert.equal(invalidAuth.status, 502);
    const invalidAuthCookies = invalidAuth.headers.get("set-cookie") ?? "";
    assert.match(invalidAuthCookies, /neetpg_client=/);
    assert.match(invalidAuthCookies, /neetpg_session=;.*Max-Age=0/);
    assert.doesNotMatch(invalidAuthCookies, /neetpg_session=(?!;)/);
    assert.deepEqual(await invalidAuth.json(), { detail: "The learning service returned an invalid authentication response." });
  }

  const nestedToken = await worker.fetch(
    new Request("http://localhost/api/backend/auth/login/?shape=nested-token", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "http://localhost" },
      body: "{}",
    }),
    env,
    context,
  );
  assert.equal(nestedToken.status, 200);
  assert.match(nestedToken.headers.get("set-cookie") ?? "", /neetpg_session=rotated-secret/);
  assert.deepEqual(await nestedToken.json(), { learner: { id: "learner-1" }, metadata: { safe: "yes" } });

  const malformedCookie = await worker.fetch(
    new Request("http://localhost/api/backend/auth/me/?shape=scalar", {
      headers: { cookie: "neetpg_session=%" },
    }),
    env,
    context,
  );
  assert.equal(malformedCookie.status, 200);
  assert.equal(await malformedCookie.json(), 7);
  assert.equal(received.authorization, undefined);

  for (const [shape, expected] of [["null", null], ["scalar", 7], ["array", [{ value: "safe" }]]]) {
    const shaped = await worker.fetch(
      new Request(`http://localhost/api/backend/auth/me/?shape=${shape}`),
      env,
      context,
    );
    assert.equal(shaped.status, 200);
    assert.deepEqual(await shaped.json(), expected);
  }
  const empty = await worker.fetch(
    new Request("http://localhost/api/backend/auth/me/?shape=empty"),
    env,
    context,
  );
  assert.equal(empty.status, 204);
  assert.equal(await empty.text(), "");

  const malformed = await worker.fetch(
    new Request("http://localhost/api/backend/auth/me/?shape=malformed"),
    env,
    context,
  );
  assert.equal(malformed.status, 502);
  assert.deepEqual(await malformed.json(), { detail: "The learning service returned an invalid response." });

  const malformedUnauthorized = await worker.fetch(
    new Request("http://localhost/api/backend/auth/me/?shape=malformed401", {
      headers: { cookie: "neetpg_session=stale" },
    }),
    env,
    context,
  );
  assert.equal(malformedUnauthorized.status, 401);
  assert.deepEqual(await malformedUnauthorized.json(), { detail: "Request failed (401)." });
  const malformedUnauthorizedCookies = malformedUnauthorized.headers.get("set-cookie") ?? "";
  assert.match(malformedUnauthorizedCookies, /neetpg_client=/);
  assert.match(malformedUnauthorizedCookies, /neetpg_session=;.*Max-Age=0/);

  const htmlFailure = await worker.fetch(
    new Request("http://localhost/api/backend/auth/me/?shape=html500"),
    env,
    context,
  );
  assert.equal(htmlFailure.status, 500);
  assert.deepEqual(await htmlFailure.json(), { detail: "Request failed (500)." });

  const arrayFailure = await worker.fetch(
    new Request("http://localhost/api/backend/auth/me/?shape=array-error"),
    env,
    context,
  );
  assert.equal(arrayFailure.status, 500);
  assert.deepEqual(await arrayFailure.json(), { detail: "Request failed (500)." });

  const contentFailure = await worker.fetch(
    new Request("http://localhost/api/backend/auth/me/?shape=content-error"),
    env,
    context,
  );
  assert.equal(contentFailure.status, 400);
  assert.deepEqual(await contentFailure.json(), { detail: "Only 0 fresh operational items are available; 8 are required." });

  const examCycleNotConfigured = await worker.fetch(
    new Request("http://localhost/api/backend/exam-cycles/current/?shape=exam-cycle-not-configured"),
    env,
    context,
  );
  assert.equal(examCycleNotConfigured.status, 503);
  assert.deepEqual(await examCycleNotConfigured.json(), {
    detail: "No exam cycle is configured.",
    code: "exam_cycle_not_configured",
  });

  const assessmentLimit = await worker.fetch(
    new Request("http://localhost/api/backend/me/next-action/provision/?shape=assessment-limit", {
      method: "POST",
      headers: { "content-type": "application/json", origin: "http://localhost" },
      body: "{}",
    }),
    env,
    context,
  );
  assert.equal(assessmentLimit.status, 429);
  assert.equal(assessmentLimit.headers.get("retry-after"), "43210");
  assert.deepEqual(await assessmentLimit.json(), {
    detail: "The daily assessment creation limit has been reached.",
    assessment_limit: {
      code: "assessment_daily_limit",
      retry_after_seconds: 43_210,
      retry_at: "2026-07-18T21:30:00+05:30",
      limit: 6,
      attempts_used: 6,
      latest_completed_attempt_id: "123e4567-e89b-42d3-a456-426614174000",
    },
  });
});

test("learner contract and route surface stay centralized and honest", async () => {
  const [contracts, css, packageJson, vite, sitesPlugin, api, ui, globalStatus, questionContext, questionMedia, tutorMessageContent, calibrationCard, routes] = await Promise.all([
    source("lib/contracts.ts"),
    source("app/globals.css"),
    source("package.json"),
    source("vite.config.ts"),
    source("vite-plugins/sites.ts"),
    source("lib/api.ts"),
    source("components/ui.tsx"),
    source("components/global-status.tsx"),
    source("components/question-context.tsx"),
    source("components/question-media.tsx"),
    source("components/tutor-message-content.tsx"),
    source("components/calibration-card.tsx"),
    Promise.all([
      "app/dashboard/page.tsx",
      "app/assessment/[attemptId]/page.tsx",
      "app/results/[attemptId]/page.tsx",
      "app/plan/page.tsx",
      "app/progress/page.tsx",
      "app/mistakes/page.tsx",
      "app/settings/page.tsx",
      "app/lesson/[activityId]/page.tsx",
    ].map(source)),
  ]);
  assert.match(contracts, /email: string \| null/);
  assert.match(contracts, /lower_80: number \| null/);
  assert.match(contracts, /measurement_disclosure: string/);
  assert.match(contracts, /independent_evidence_count: number/);
  assert.match(contracts, /evidence_note: string/);
  assert.match(contracts, /must_know: string\[\]/);
  assert.match(contracts, /retrieval_prompt: string/);
  assert.match(contracts, /deeper_links: Array/);
  assert.match(contracts, /interface AdaptedLesson[\s\S]*?content_access\?: ContentAccess/);
  assert.match(contracts, /interface ContentAccess/);
  assert.match(contracts, /mode: "GOVERNED" \| "LOCAL_DRAFT_PREVIEW" \| "LOCAL_PERSONAL_USE"/);
  assert.match(contracts, /unreviewed_content: boolean/);
  assert.match(contracts, /content_access\?: ContentAccess/);
  assert.match(contracts, /why_asked: QuestionRationale/);
  assert.match(contracts, /official_exam_question: boolean/);
  assert.match(contracts, /navigation: Array<\{/);
  assert.match(contracts, /state: "UNANSWERED" \| "ANSWERED" \| "OMITTED"/);
  assert.match(contracts, /ROUTINE_STRENGTH_CHECK/);
  assert.match(contracts, /DEPRIORITIZED_CONCEPT_SENTINEL/);
  assert.match(contracts, /interface ResultBreakdown/);
  assert.match(contracts, /interface ReviewItem[\s\S]*?options: Array<\{[\s\S]*?rationale: string;/);
  assert.match(contracts, /item_stem: string \| null/);
  assert.match(contracts, /content_available: boolean/);
  assert.match(contracts, /why_asked: QuestionRationale \| null/);
  assert.match(contracts, /source: QuestionSource \| null/);
  assert.doesNotMatch(contracts, /item_version|source_attempt_id/);
  assert.match(contracts, /next_scheduled: PlanActivity \| null/);
  assert.match(contracts, /plan_complete: boolean/);
  assert.match(contracts, /interface BaselineCalibration/);
  assert.match(contracts, /interface PersonalizationCapacity/);
  assert.match(contracts, /interface PreparednessProgress/);
  assert.match(contracts, /metric: "TARGET_REQUIRED" \| "EVIDENCE_READINESS" \| "EVIDENCE_AND_CONSERVATIVE_SCORE"/);
  assert.match(contracts, /preparedness: PreparednessProgress/);
  assert.match(calibrationCard, /Exact-topic readiness/);
  assert.match(calibrationCard, /will not manufacture an exact weak-topic claim/);
  assert.match(contracts, /minimum_independent_answers: number/);
  assert.doesNotMatch(contracts, /gap_summary|learning_objectives|teaching_blocks|retrieval_check|source_links/);
  assert.match(api, /retryAfterSeconds/);
  assert.match(api, /response\.headers\.get\("retry-after"\)/);
  assert.match(api, /safeAssessmentLimitRecovery\(payload\)/);
  assert.match(ui, /New tests are paused for now\./);
  assert.match(ui, /resuming an active attempt never consumes another allocation/);
  assert.match(ui, /Review latest test/);
  assert.match(ui, /Review mistakes/);
  assert.match(ui, /See study plan/);
  assert.match(routes.join("\n"), /Full mock|full mock/);
  assert.match(routes[0], /failedAction/);
  assert.match(routes[1], /Official timed-section rule/);
  assert.match(routes[1], /Early advance is disabled|early advance is disabled/i);
  assert.match(calibrationCard, /Internal 180-question practice prior/);
  assert.match(calibrationCard, /not an NBEMS allocation/);
  assert.match(routes.join("\n"), /mistake_retest/);
  assert.match(routes.join("\n"), /AI consent|ai_tutor_consent_at/);
  assert.match(questionContext, /Why this question/);
  assert.match(questionContext, /Source &amp; provenance/);
  assert.match(questionContext, /No official or PYQ claim/);
  assert.match(questionContext, /contentAccess\?\.mode === "LOCAL_PERSONAL_USE"/);
  assert.match(questionContext, /Reviewed by independent clinicians · personal-use bank/);
  assert.match(questionMedia, /<small>\{asset\.provenance_label\}<\/small>/);
  assert.doesNotMatch(questionMedia, /review pending/i);
  assert.match(tutorMessageContent, /parseTutorMarkdown\(content\)/);
  assert.match(tutorMessageContent, /<InlineContent tokens=\{item\.content\}/);
  assert.doesNotMatch(tutorMessageContent, /dangerouslySetInnerHTML/);
  assert.match(questionContext, /expected_questions/);
  assert.match(routes[5], /QuestionContext/);
  assert.match(routes[5], /entry\.content_available && entry\.why_asked && entry\.source/);
  assert.match(globalStatus, /cycle\?\.content_access\?\.unreviewed_content/);
  assert.match(globalStatus, /data-content-mode=\{cycle\.content_access\.mode\}/);
  assert.match(globalStatus, /className="content-preview-banner"/);
  assert.doesNotMatch(globalStatus, /dismiss|onClick/);
  assert.match(globalStatus, /api[\s\S]*?\.preparedness\(controller\.signal\)/);
  assert.match(globalStatus, /status === "authenticated"/);
  assert.match(globalStatus, /<PreparednessBar/);
  assert.match(globalStatus, /usePathname\(\)/);
  assert.match(globalStatus, /<span>Your preparedness<\/span>/);
  assert.match(globalStatus, /aria-live="polite"/);
  assert.match(globalStatus, /role="progressbar"/);
  assert.match(globalStatus, /Not a rank or result probability/);

  assert.match(css, /:focus-visible/);
  assert.match(css, /prefers-reduced-motion: reduce/);
  assert.match(css, /--ivory:/);
  assert.match(css, /\.diagnostic-steps li > span/);
  assert.doesNotMatch(css, /\.diagnostic-steps li::before/);
  assert.match(css, /\.method-list li > span/);
  assert.doesNotMatch(css, /\.method-list li::before/);
  assert.match(css, /\.answer-list input \{[^}]*width: 1px;[^}]*height: 1px;/);
  assert.match(css, /grid-template-columns: 34px minmax\(0, 1fr\) auto/);
  assert.match(css, /grid-template-columns: minmax\(200px, 1fr\) auto minmax\(190px, auto\)/);
  assert.match(css, /\.question-context dl/);
  assert.match(css, /\.nav-initial/);
  assert.match(css, /\.mock-panel small \{ display: block/);
  assert.match(css, /\.content-preview-banner/);
  assert.match(css, /\.preparedness-strip/);
  assert.match(css, /\.preparedness-meter/);
  assert.match(css, /\.lesson-preview-notice/);
  assert.match(css, /\.review-option-rationale/);
  assert.match(routes[1], /modalOpen \|\| busy/);
  assert.match(routes[1], /event\.repeat/);
  assert.match(routes[1], /questionHeading\.current\?\.focus\(\)/);
  assert.match(routes[1], /role="progressbar"/);
  assert.match(routes[1], /Math\.min\(/);
  assert.match(routes[1], /item\.response\.state === "UNANSWERED"/);
  assert.match(routes[1], /setSectionDone\(false\)/);
  assert.match(routes[1], /pendingAnswer\.current/);
  assert.match(routes[1], /Section time ended\. Locking saved responses/);
  assert.match(routes[1], /remaining === null/);
  assert.match(routes[1], /isNoCurrentSection\(requestError\)/);
  assert.match(routes[1], /no section is currently available/);
  assert.match(routes[1], /createSectionClock\(current\.server_time, current\.section\.deadline_at\)/);
  assert.match(routes[1], /dismissible=\{confirming !== "submit"\}/);
  assert.match(routes[1], /QuestionContext[\s\S]*?contentAccess=\{item\.content_access\}[\s\S]*?rationale=\{item\.why_asked\}[\s\S]*?source=\{item\.source\}/);
  assert.match(routes[1], /aria-label=\{`Questions in \$\{item\.section\.name\}`\}/);
  assert.match(routes[1], /item\.navigation\.map/);
  assert.match(routes[1], /hasUnsavedChanges/);
  assert.match(routes[1], /Save or reset this question's changes before moving/);
  assert.match(routes[1], /aria-current=\{entry\.is_current \? "step" : undefined\}/);
  assert.doesNotMatch(routes[1], /return value - 1/);
  assert.match(routes[2], /hidden=\{!open\}/);
  assert.match(routes[7], /lesson\?\.content_access\?\.unreviewed_content === true/);
  assert.match(routes[7], /Provisional draft lesson/);
  assert.match(routes[7], /Not human-reviewed/);
  assert.match(routes[7], /Draft evidence sources/);
  assert.match(routes[7], /lesson\.content_access\?\.notice/);
  assert.match(routes[7], /className="lesson-preview-notice"/);
  assert.match(routes[7], /role="note"/);
  assert.match(routes[7], /lesson\.citations\.map/);
  assert.match(routes[2], /hasOpened &&/);
  assert.match(routes[2], /aria-controls=\{detailId\}/);
  assert.match(routes[2], /item\.why_asked\.label.*item\.source\.label/);
  assert.match(routes[2], /role="log"/);
  assert.match(routes[2], /<TutorMessageContent content=\{message\.content\}/);
  assert.match(routes[2], /TUTOR_POLL_DELAYS_MS/);
  assert.match(routes[2], /const thread = await api\.openThread\(attemptId, questionToken\)/);
  assert.match(routes[2], /await refresh\(thread\.id, true\)/);
  assert.match(routes[2], /Reply unavailable after several attempts\. You can ask again\./);
  assert.match(routes[2], /ReviewQuestion[\s\S]*?contentAccess=\{review\.content_access\}/);
  assert.match(routes[2], /QuestionContext contentAccess=\{contentAccess\} rationale=\{item\.why_asked\} source=\{item\.source\}/);
  assert.match(routes[2], /className="review-option-rationale"[\s\S]*?\{option\.rationale\}/);
  assert.match(routes[2], /PerformanceBreakdown result=\{result\}/);
  assert.match(routes[2], /Timing is context—not proof of a knowledge gap/);
  assert.match(routes[3], /plan\.weakness_snapshot/);
  assert.match(routes[3], /Only repeated, fresh, unassisted answers enter this list/);
  assert.match(routes[4], /ForecastHistory history=\{progress\.forecast_history\}/);
  assert.match(routes[4], /percentage points from baseline/);
  assert.match(routes[5], /entry\.content_available/);
  assert.match(routes[0], /fullMockIntent\.current/);
  const mockSwitchResume = routes[0].match(/<button\s+data-autofocus[\s\S]*?<\/button>/)?.[0];
  assert.ok(mockSwitchResume);
  assert.match(mockSwitchResume, /router\.push/);
  assert.match(mockSwitchResume, /disabled=\{Boolean\(busy\)\}/);
  assert.match(routes[0], /Nothing else is due today/);
  assert.match(routes[0], /data\.next_scheduled/);
  assert.match(routes[7], /content\.evidence_note/);
  assert.match(routes[7], /content\.must_know/);
  assert.match(routes[7], /content\.retrieval_prompt/);
  assert.doesNotMatch(routes[7], /gap_summary|learning_objectives|teaching_blocks|retrieval_check|source_links/);
  assert.match(
    api,
    /get isContentUnavailable\(\) \{\s*return isContentUnavailableError\(this\.status, this\.message\);\s*\}/,
  );
  assert.match(api, /sendQuestion: \(threadId: string, content: string, requestKey: string\)/);
  assert.match(
    api,
    /createFullMock: \(examCycleId: string, requestKey: string, replaceAttemptId\?: string\)/,
  );
  assert.match(
    api,
    /\.\.\.\(replaceAttemptId \? \{ replace_attempt_id: replaceAttemptId \} : \{\}\)/,
  );
  assert.match(api, /question_token=\$\{encodeURIComponent\(questionToken\)\}/);
  assert.doesNotMatch(api, /Object\.values\(data\)/);
  assert.match(api, /throw new ApiError\("You appear to be offline\.", 0, null\)/);
  assert.doesNotMatch(css, /linear-gradient|radial-gradient|#[a-f\d]{0,2}7[0-9a-f]?[0-9a-f]?[0-9a-f]?ff/i);
  assert.doesNotMatch(packageJson, /drizzle|tailwind|react-loading-skeleton|binding-darwin/);
  assert.doesNotMatch(vite, /d1_databases|r2_buckets|drizzle/i);
  assert.match(vite, /\.\/vite-plugins\/sites/);
  assert.doesNotMatch(vite, /\.\/build\//);
  assert.match(sitesPlugin, /export function sites\(\): Plugin/);
});
