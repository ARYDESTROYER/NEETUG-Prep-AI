# Clarity learner web

The isolated learner-facing Vinext application for the NEET-PG preparation backend. It provides public onboarding, anonymous and registered learner sessions, the ten-minute Pathfinder, the focused next-action dashboard, lessons, assessments, full mocks, review and follow-up, planning, progress evidence, mistakes, and learner settings.

## Isolation boundary

`web/` is a replaceable client and server-side gateway unit. The Django backend does not import this package, run its migrations, or depend on its build artifacts. Deleting `web/` must leave backend migrations, workers, tests, readiness, and API operation intact. A replacement web client should integrate only through the documented HTTP API.

This package likewise has no direct database access and no D1, R2, Drizzle, or hosting-platform identity dependency. Its only learner-data boundary is the Django API configured by `BACKEND_API_BASE_URL`.

## Session and API boundary

The browser calls only same-origin `/api/backend/*`. That gateway:

- reads the opaque Django bearer token from an `HttpOnly`, `SameSite=Lax` cookie;
- injects `Authorization` server-side and never exposes the token to browser JavaScript;
- rejects cross-origin mutating requests;
- forwards only allowlisted request headers, never the browser cookie or host;
- reads mutating request bodies through a 1 MiB streaming cap before proxying;
- assigns an integrity-protected anonymous client cookie and signs its internal
  throttle identity so unrelated browsers do not share one authentication bucket;
- strips issued tokens and upstream cookies/redirects from responses;
- uses `Cache-Control: no-store` and rotates or clears the session cookie when required.

Do not add bearer tokens to local storage, session storage, public environment variables, logs, or client state.

## Local development

Requires Node.js `>=22.13.0` and a running backend.

```bash
cp .env.example .env.local
npm ci
npm run dev
```

`BACKEND_API_BASE_URL` is server-only and should include the backend API prefix and trailing slash, for example `http://127.0.0.1:8000/api/v1/`. `GATEWAY_CLIENT_IDENTITY_SECRET` must be the same independent, random, at-least-32-byte secret on the web gateway and API. Keep it in the deployment secret manager; it signs only opaque throttle identities and must never be logged or exposed to browser code. Production gateway requests fail closed with HTTP 503 when the value is absent, too short, or a known local placeholder; the API deployment check independently enforces the same minimum. `AI_CONSENT_VERSION` is a non-secret policy version shown to the backend when the learner explicitly grants optional AI adaptation.

The signed client cookie can be deleted by the browser and is not an anti-Sybil credential. The API therefore retains separate coarse authentication and tutor ceilings keyed by its directly connected gateway peer. In a proxied deployment that bucket is intentionally shared across gateway users; tune `AUTH_GATEWAY_SAFETY_RATE` and `TUTOR_GATEWAY_SAFETY_RATE` on the API and add platform-edge enforcement before scaling. Do not forward or trust arbitrary `X-Forwarded-For` values for this purpose.

The root Docker Compose web profile loads non-secret Docker-network values from `compose.env` and injects a local-only shared gateway secret through Compose. The Vite configuration binds these values only to the server Worker while serving; production builds do not bake the API origin or gateway secret into browser output.

The OpenAI API key belongs only in the backend environment. It must never be configured in this web package or shipped to the browser.

## Reverse-proxy deployment

When TLS terminates at nginx, Caddy, Traefik, an ALB, or another trusted edge, the edge must
**overwrite** client-supplied forwarding headers before proxying to the learner web process. Keep
that process on a loopback or private-network listener; do not expose it as a second public ingress.
For nginx, the relevant location should include:

```nginx
proxy_set_header Host $host;
proxy_set_header X-Forwarded-Host $host;
proxy_set_header X-Forwarded-Proto $scheme;
proxy_pass http://127.0.0.1:3000;
```

The gateway trusts `X-Forwarded-Host` and `X-Forwarded-Proto` only as a complete, strictly valid
pair. It uses their canonical origin for same-origin write checks and secure-cookie decisions, then
re-synthesizes only `X-Forwarded-Proto` for Django. It does not forward the browser's `Host`,
`X-Forwarded-Host`, `X-Forwarded-For`, cookies, or arbitrary proxy metadata to the API. Django's
production `SECURE_SSL_REDIRECT` should remain enabled; the synthesized protocol tells Django that
the public request was already HTTPS even when `BACKEND_API_BASE_URL` uses private HTTP.

## Verification

```bash
npm run lint
npm run typecheck
npm test
npm audit --omit=dev --audit-level=moderate
```

`npm test` creates a production Vinext build, server-renders the public and protected route states, checks the centralized learner contract, and exercises the gateway against a local upstream to verify origin enforcement, token stripping, bearer injection, cookie rotation, and response-header isolation.

The hand-maintained types in `lib/contracts.ts` describe the consumed API subset. Keep them synchronized with backend serializers and the OpenAPI contract; they are not generated proof that a response is valid.

## Product honesty

- Governed assessments fail closed when operational content is unavailable. An explicitly configured local draft-preview release remains visibly labelled by a persistent backend-driven banner; the web app never generates replacement exam questions.
- Score forecasts remain locked until the backend reports sufficient independent evidence, and visible estimates retain their uncertainty language.
- Weightage is planning context unless the backend provides an authoritative provenance label.
- AI teaching remains optional and source-constrained; deterministic local fallbacks remain usable without consent. Local draft-preview lessons are separately labelled as provisional and not human-reviewed, and display their frozen evidence links.
- The global countdown displays only the backend's current verified exam cycle and shows an unavailable state instead of inventing a date.

Cloudflare/OpenAI Sites metadata remains in `.openai/hosting.json`; it declares no storage binding. Deployment environment variables must be set server-side.
