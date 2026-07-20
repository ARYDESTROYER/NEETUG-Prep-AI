import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const workerUrl = new URL("../dist/server/index.js", import.meta.url);
workerUrl.searchParams.set("test", `${process.pid}-${Date.now()}`);
const { default: worker } = await import(workerUrl.href);

const env = {
  ASSETS: { fetch: async () => new Response("Not found", { status: 404 }) },
};
const context = { waitUntil() {}, passThroughOnException() {} };

test("production output contains no machine-local font URLs", async () => {
  const serverBundle = await readFile(new URL("../dist/server/index.js", import.meta.url), "utf8");
  assert.doesNotMatch(serverBundle, /_vinext_fonts|\/Users\/|file:\/\//i);
});

async function render(pathname) {
  return worker.fetch(
    new Request(`http://localhost${pathname}`, { headers: { accept: "text/html" } }),
    env,
    context,
  );
}

test("server-renders the evidence-aware landing page", async () => {
  const response = await render("/");
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /^text\/html\b/i);

  const html = await response.text();
  assert.match(html, /<title>Clarity — Personal NEET-PG preparation<\/title>/i);
  assert.match(html, /ten-minute diagnostic/i);
  assert.match(html, /NEET-PG/i);
  assert.match(html, /Start without an account/i);
  assert.match(html, /configured content mode/i);
  assert.doesNotMatch(html, /reviewed question/i);
  assert.doesNotMatch(html, /Your site is taking shape|Codex is working|react-loading-skeleton/i);
  assert.doesNotMatch(html, /10,000\+ students|guaranteed rank|99% success/i);
});

test("public identity routes are independently renderable", async () => {
  const [login, register, diagnostic] = await Promise.all([
    render("/login"),
    render("/register"),
    render("/try"),
  ]);
  assert.deepEqual([login.status, register.status, diagnostic.status], [200, 200, 200]);
  const [loginHtml, registerHtml, diagnosticHtml] = await Promise.all([
    login.text(),
    register.text(),
    diagnostic.text(),
  ]);
  assert.match(loginHtml, /Return to the next useful thing/i);
  assert.match(registerHtml, /Build a plan that remembers the evidence/i);
  const loginPassword = loginHtml.match(/<input[^>]*type="password"[^>]*>/i)?.[0] ?? "";
  const registerPassword = registerHtml.match(/<input[^>]*type="password"[^>]*>/i)?.[0] ?? "";
  assert.doesNotMatch(loginPassword, /\bminlength=/i);
  assert.match(registerPassword, /\bminlength="12"/i);
  assert.match(diagnosticHtml, /Ten-minute Pathfinder/i);
  assert.match(diagnosticHtml, /No account required/i);
  assert.match(diagnosticHtml, /configured content mode cannot supply enough eligible questions/i);
});

test("protected routes render a session-safe restoration state", async () => {
  for (const pathname of ["/dashboard", "/lesson/00000000-0000-0000-0000-000000000001"]) {
    const response = await render(pathname);
    assert.equal(response.status, 200);
    const html = await response.text();
    assert.match(html, /Restoring your learner session/i);
    assert.doesNotMatch(html, /Bearer\s+[A-Za-z0-9._-]+/i);
  }
});
