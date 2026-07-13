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

`BACKEND_API_BASE_URL` is server-only and should include the backend API prefix and trailing slash, for example `http://127.0.0.1:8000/api/v1/`. `AI_CONSENT_VERSION` is a non-secret policy version shown to the backend when the learner explicitly grants optional AI adaptation.

The root Docker Compose web profile loads the non-secret Docker-network values from `compose.env`. The Vite configuration exposes only those declared values to the local Worker while serving; production builds do not bake the local API origin into the output.

The OpenAI API key belongs only in the backend environment. It must never be configured in this web package or shipped to the browser.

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

- Operational assessments fail closed when reviewed content is unavailable. The web app does not generate replacement exam questions.
- Score forecasts remain locked until the backend reports sufficient independent evidence, and visible estimates retain their uncertainty language.
- Weightage is planning context unless the backend provides an authoritative provenance label.
- AI teaching remains optional and source-constrained; deterministic reviewed fallbacks remain usable without consent.
- The global countdown displays only the backend's current verified exam cycle and shows an unavailable state instead of inventing a date.

Cloudflare/OpenAI Sites metadata remains in `.openai/hosting.json`; it declares no storage binding. Deployment environment variables must be set server-side.
