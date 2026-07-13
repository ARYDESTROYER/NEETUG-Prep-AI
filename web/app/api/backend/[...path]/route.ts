import { safeApiErrorMessage } from "@/lib/error-safety";

const SESSION_COOKIE = "neetpg_session";
const MUTATING_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);
const TOKEN_ISSUING_PATHS = new Set([
  "auth/anonymous/",
  "auth/register/",
  "auth/login/",
  "auth/claim/",
]);
const COOKIE_INDEPENDENT_TOKEN_ISSUING_PATHS = new Set([
  "auth/anonymous/",
  "auth/register/",
  "auth/login/",
]);
const TOKEN_CLEARING_PATHS = new Set(["auth/logout/", "auth/me/delete/"]);

type RouteContext = { params: Promise<{ path: string[] }> };

function jsonError(detail: string, status: number) {
  return Response.json(
    { detail },
    { status, headers: { "Cache-Control": "no-store", Vary: "Cookie" } },
  );
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function redactTokenFields(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(redactTokenFields);
  if (!isRecord(value)) return value;
  return Object.fromEntries(
    Object.entries(value)
      .filter(([key]) => !key.toLowerCase().includes("token"))
      .map(([key, item]) => [key, redactTokenFields(item)]),
  );
}

function validAuthenticationPayload(value: unknown): value is Record<string, unknown> & { token: string } {
  return isRecord(value) && typeof value.token === "string" && value.token.trim().length > 0 && value.token.length <= 4_096 && isRecord(value.learner) && typeof value.learner.id === "string" && value.learner.id.length > 0;
}

function readCookie(request: Request, name: string): string | null {
  const cookie = request.headers.get("cookie") ?? "";
  for (const pair of cookie.split(";")) {
    const [key, ...value] = pair.trim().split("=");
    if (key === name) {
      try {
        return decodeURIComponent(value.join("="));
      } catch {
        return null;
      }
    }
  }
  return null;
}

function sessionCookie(token: string, secure: boolean, clear = false) {
  const value = clear ? "" : encodeURIComponent(token);
  const age = clear ? 0 : 60 * 60 * 24 * 30;
  return `${SESSION_COOKIE}=${value}; HttpOnly; SameSite=Lax; Path=/; Max-Age=${age}${secure ? "; Secure" : ""}`;
}

function safePath(parts: string[]) {
  if (
    parts.length === 0 ||
    parts.some((part) => !part || part === "." || part === ".." || part.includes("/"))
  ) {
    return null;
  }
  return `${parts.map(encodeURIComponent).join("/")}/`;
}

async function proxy(request: Request, context: RouteContext) {
  const requestUrl = new URL(request.url);
  const secureCookie = requestUrl.protocol === "https:";
  if (MUTATING_METHODS.has(request.method)) {
    const origin = request.headers.get("origin");
    if (origin !== requestUrl.origin) {
      return jsonError("Cross-origin state changes are not allowed.", 403);
    }
  }

  const { path: parts } = await context.params;
  const path = safePath(parts);
  if (!path) return jsonError("Invalid backend path.", 400);

  const base = process.env.BACKEND_API_BASE_URL;
  if (!base) {
    return jsonError(
      "The learning service is not configured. Set BACKEND_API_BASE_URL on the web server.",
      503,
    );
  }

  let target: URL;
  try {
    target = new URL(path, base.endsWith("/") ? base : `${base}/`);
  } catch {
    return jsonError("The configured learning service URL is invalid.", 503);
  }
  target.search = requestUrl.search;

  const headers = new Headers({ Accept: "application/json" });
  const contentType = request.headers.get("content-type");
  const idempotencyKey = request.headers.get("idempotency-key");
  if (contentType) headers.set("Content-Type", contentType);
  if (idempotencyKey) headers.set("Idempotency-Key", idempotencyKey);
  const token = readCookie(request, SESSION_COOKIE);
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 20_000);
  try {
    const upstream = await fetch(target, {
      method: request.method,
      headers,
      body: ["GET", "HEAD"].includes(request.method) ? undefined : await request.arrayBuffer(),
      redirect: "manual",
      signal: controller.signal,
    });
    const responseHeaders = new Headers({ "Cache-Control": "no-store", Vary: "Cookie" });
    const upstreamType = upstream.headers.get("content-type") ?? "";
    if (upstreamType) responseHeaders.set("Content-Type", upstreamType);
    const retryAfter = upstream.headers.get("retry-after");
    if (retryAfter && /^\d{1,3}$/.test(retryAfter)) {
      responseHeaders.set("Retry-After", retryAfter);
    }

    let body: BodyInit | null = upstream.body;
    if (upstream.status === 204 || request.method === "HEAD") {
      body = null;
    } else if (upstreamType.toLowerCase().includes("json")) {
      let payload: unknown;
      try {
        payload = await upstream.json();
      } catch {
        if (upstream.ok) {
          return jsonError("The learning service returned an invalid response.", 502);
        }
        responseHeaders.set("Content-Type", "application/json");
        body = JSON.stringify({ detail: `Request failed (${upstream.status}).` });
        payload = undefined;
      }
      if (payload !== undefined) {
        if (!upstream.ok) {
          responseHeaders.set("Content-Type", "application/json");
          body = JSON.stringify({
            detail: safeApiErrorMessage(payload, `Request failed (${upstream.status}).`),
          });
        } else if (TOKEN_ISSUING_PATHS.has(path)) {
          if (!validAuthenticationPayload(payload)) {
            return jsonError("The learning service returned an invalid authentication response.", 502);
          }
          body = JSON.stringify(redactTokenFields(payload));
          responseHeaders.append("Set-Cookie", sessionCookie(payload.token, secureCookie));
        } else {
          body = JSON.stringify(payload);
        }
      }
    } else if (!upstream.ok) {
      responseHeaders.set("Content-Type", "application/json");
      body = JSON.stringify({ detail: `Request failed (${upstream.status}).` });
    }

    if (
      (upstream.status === 401 && !COOKIE_INDEPENDENT_TOKEN_ISSUING_PATHS.has(path)) ||
      (TOKEN_CLEARING_PATHS.has(path) && upstream.status >= 200 && upstream.status < 300)
    ) {
      responseHeaders.append("Set-Cookie", sessionCookie("", secureCookie, true));
    }
    return new Response(body, { status: upstream.status, headers: responseHeaders });
  } catch (error) {
    if (error instanceof Error && error.name === "AbortError") {
      return jsonError("The learning service timed out. Your answer was not assumed saved.", 504);
    }
    return jsonError("The learning service is temporarily unreachable.", 502);
  } finally {
    clearTimeout(timeout);
  }
}

export const dynamic = "force-dynamic";
export const GET = proxy;
export const POST = proxy;
export const PUT = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
