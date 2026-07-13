import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createServer } from "node:http";
import test from "node:test";

const root = new URL("../", import.meta.url);

async function source(path) {
  return readFile(new URL(path, root), "utf8");
}

test("browser API uses a same-origin, cookie-backed session boundary", async () => {
  const [api, proxy, session, auth] = await Promise.all([
    source("lib/api.ts"),
    source("app/api/backend/[...path]/route.ts"),
    source("lib/session.tsx"),
    source("components/auth-form.tsx"),
  ]);
  assert.match(api, /fetch\(`\/api\/backend\/\$\{path\.replace/);
  assert.match(api, /credentials: "same-origin"/);
  assert.doesNotMatch(`${api}\n${session}`, /localStorage|sessionStorage/);
  assert.doesNotMatch(api, /Authorization|Bearer/);

  assert.match(proxy, /HttpOnly/);
  assert.match(proxy, /SameSite=Lax/);
  assert.match(proxy, /requestUrl\.protocol === "https:"/);
  assert.match(proxy, /origin !== requestUrl\.origin/);
  assert.match(proxy, /"Cache-Control": "no-store"/);
  assert.match(proxy, /Vary: "Cookie"/);
  assert.match(proxy, /redactTokenFields\(payload\)/);
  assert.match(proxy, /validAuthenticationPayload\(payload\)/);
  assert.match(proxy, /headers\.set\("Authorization", `Bearer \$\{token\}`\)/);
  assert.doesNotMatch(proxy, /headers\.set\("Cookie"|headers\.set\("Host"|upstream\.headers\.get\("location"/i);

  assert.match(auth, /!returnTo\.startsWith\("\/\/"\)/);
  assert.match(auth, /!returnTo\.includes\("\\\\"\)/);
});

test("learner-facing API errors reveal only bounded known envelopes", async () => {
  const { safeApiErrorMessage } = await import("../lib/error-safety.ts");
  const fallback = "Request failed (500).";
  assert.equal(safeApiErrorMessage({ detail: "A reviewed message." }, fallback), "A reviewed message.");
  assert.equal(safeApiErrorMessage({ non_field_errors: ["Only 0 fresh operational items are available."] }, fallback), "Only 0 fresh operational items are available.");
  assert.equal(safeApiErrorMessage({ email: ["Enter a valid email address."] }, fallback), "Enter a valid email address.");
  assert.equal(safeApiErrorMessage({ debug: "database password=secret" }, fallback), fallback);
  assert.equal(safeApiErrorMessage({ trace: ["internal stack"] }, fallback), fallback);
  assert.equal(safeApiErrorMessage({ token: ["must-not-escape"] }, fallback), fallback);
  assert.equal(safeApiErrorMessage({ detail: "<html>upstream failure</html>" }, fallback), fallback);
  assert.equal(safeApiErrorMessage({ detail: "x".repeat(501) }, fallback), fallback);
  assert.equal(safeApiErrorMessage("raw JSON scalar", fallback), fallback);
  assert.equal(safeApiErrorMessage(["raw JSON array secret"], fallback), fallback);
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
        cookie: request.headers.cookie,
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
      const responseStatus = ["error-token", "content-error"].includes(shape ?? "") ? 400 : shape === "array-error" ? 500 : 200;
      response.writeHead(responseStatus, {
        "content-type": "application/json",
        "set-cookie": "upstream_cookie=must_not_escape",
        location: "https://evil.example/redirect",
      });
      if (shape === "null") response.end("null");
      else if (shape === "scalar") response.end("7");
      else if (shape === "array") response.end(JSON.stringify([{ value: "safe" }]));
      else if (shape === "error-token") response.end(JSON.stringify({ token: "must-not-rotate", detail: "Invalid credentials." }));
      else if (shape === "content-error") response.end(JSON.stringify({ detail: "Only 0 fresh operational items are available; 8 are required." }));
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
  assert.match(received.host, /^127\.0\.0\.1:/);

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
  assert.equal(rejectedToken.headers.get("set-cookie"), null);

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
  assert.equal(invalidLogin.headers.get("set-cookie"), null);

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
    assert.equal(invalidAuth.headers.get("set-cookie"), null);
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
  assert.match(malformedUnauthorized.headers.get("set-cookie") ?? "", /neetpg_session=;.*Max-Age=0/);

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
});

test("learner contract and route surface stay centralized and honest", async () => {
  const [contracts, css, packageJson, vite, api, routes] = await Promise.all([
    source("lib/contracts.ts"),
    source("app/globals.css"),
    source("package.json"),
    source("vite.config.ts"),
    source("lib/api.ts"),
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
  assert.doesNotMatch(contracts, /gap_summary|learning_objectives|teaching_blocks|retrieval_check|source_links/);
  assert.match(routes.join("\n"), /Full mock|full mock/);
  assert.match(routes.join("\n"), /mistake_retest/);
  assert.match(routes.join("\n"), /AI consent|ai_tutor_consent_at/);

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
  assert.doesNotMatch(routes[1], /return value - 1/);
  assert.match(routes[2], /hidden=\{!open\}/);
  assert.match(routes[2], /hasOpened &&/);
  assert.match(routes[2], /aria-controls=\{detailId\}/);
  assert.match(routes[2], /role="log"/);
  assert.match(routes[2], /TUTOR_POLL_DELAYS_MS/);
  assert.match(routes[0], /fullMockIntent\.current/);
  assert.match(routes[7], /content\.evidence_note/);
  assert.match(routes[7], /content\.must_know/);
  assert.match(routes[7], /content\.retrieval_prompt/);
  assert.doesNotMatch(routes[7], /gap_summary|learning_objectives|teaching_blocks|retrieval_check|source_links/);
  assert.match(api, /this\.status === 400 && this\.message\.toLowerCase\(\)\.includes\("fresh operational items"\)/);
  assert.match(api, /sendQuestion: \(threadId: string, content: string, requestKey: string\)/);
  assert.match(api, /createFullMock: \(examCycleId: string, requestKey: string\)/);
  assert.doesNotMatch(api, /Object\.values\(data\)/);
  assert.match(api, /throw new ApiError\("You appear to be offline\.", 0, null\)/);
  assert.doesNotMatch(css, /linear-gradient|radial-gradient|#[a-f\d]{0,2}7[0-9a-f]?[0-9a-f]?[0-9a-f]?ff/i);
  assert.doesNotMatch(packageJson, /drizzle|tailwind|react-loading-skeleton|binding-darwin/);
  assert.doesNotMatch(vite, /d1_databases|r2_buckets|drizzle/i);
});
