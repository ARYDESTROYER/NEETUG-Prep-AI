# Clarity NEET-PG Preparation Platform

An adaptive examination and learning platform for NEET-PG. It gives each learner one clear next action, continually measures weak concepts, builds a visible study path, preserves broad syllabus coverage, and keeps a full mock available at all times.

The governed Django API, workers, migrations, and tests live at the repository root. The learner-facing application is a deliberately replaceable unit under [`web/`](web/): deleting that directory leaves the backend build, migrations, workers, tests, readiness, and HTTP API intact. A future client should integrate only through the documented API rather than importing backend internals.

The implementation is code-complete for development and private staging. The loopback-only personal-study mode can serve the exact bundled 3,234-item composite bank with the owner-provided independent-clinician attestation; a production learner launch still requires the formal release gates below.

An additional 180-item original application bank (`2026-O1`) is available as a separately
pinned, review-pending catalog. It is not included in the 3,234-item attested learner pool and
therefore does not change the personal-study serving claim until it receives a separate release
decision.

## What is implemented

- Anonymous use without registration, normal account registration/login, in-place guest-to-new-account claiming without losing learner history, editable study preferences, and authenticated data deletion.
- A current exam countdown returned by the public exam-cycle, next-action, and progress APIs.
- A ten-minute, eight-question Pathfinder onboarding assessment. It is deliberately an initial signal, not a claim to diagnose all 19 subjects from eight answers.
- Server-curated targeted, mixed, remediation, sentinel, and full-mock forms. Learners cannot manipulate their weak-subject input or question count.
- Immutable published test forms, frozen option order, locked timed sections, server-owned clocks, idempotent answer writes, deterministic `+4/-1/0` scoring, explicit abandonment, and post-completion answer review.
- Concept-level Bayesian mastery state, confidence/pace/error-pattern evidence, a mistake notebook with exact-concept fresh retests, weak-area views, and a visible multi-step study plan that enforces the learner's daily-minute cap.
- Weightage-aware planning using an explicitly labelled editorial profile. NEET-PG does not publish an official current subject-weightage table, so the system never presents this profile as official fact.
- A reversible stagnation policy. A low-weight concept is considered for reduced intensive study only after at least 10 elapsed days, 12 fresh unassisted answers, three distinct tests, no more than five percentage points of improvement, and continuing low mastery. It stays in weekly sentinel coverage and the learner can override the decision.
- Gated score forecasts. A numerical estimate remains locked until the learner has enough fresh, broad, unassisted evidence; estimates are labelled heuristic and out-of-distribution inputs are rejected.
- Source-constrained AI lessons and post-exam question follow-ups. The model can explain reviewed content but cannot score an exam, alter mastery, invent links, or override an approved answer key.
- AI consent versioning, personal-medical-advice redirects, identifier redaction, hashed OpenAI safety identifiers, response-storage controls, retention cleanup, rate limits, and deterministic fallback when AI is unavailable.
- Transactional outboxes for completed/abandoned attempts, tutor work, and editorial reports, processed by Celery with retry.
- A governed content pipeline with rights, source, medical, item-writing, and editorial review gates. AI-raised disputes remain pending until staff adjudication; an upheld dispute then atomically quarantines the item, invalidates contributed evidence, reconciles strategy decisions, locks forecasts, and refreshes safe plans.
- OpenAPI documentation, PostgreSQL/pgvector, Valkey, Docker, CI, linting, security scanning, and automated tests.
- An isolated responsive web client covering the landing page, guest Pathfinder, account flows, one-next-action dashboard, lessons, assessments, full mocks, result review and question follow-ups, plan, progress, mistakes, and settings.
- A same-origin web gateway that keeps opaque learner tokens in an `HttpOnly` cookie, injects authorization server-side, rejects cross-origin writes, and never ships an OpenAI key to the browser.

## Current NEET-PG contract

The seeded 2026 cycle is based on the current NBEMS bulletin:

- Exam: 30 August 2026, 09:00–12:30 IST
- Single shift, English only
- 180 single-best-answer MCQs with four response options
- 720 maximum marks
- `+4` correct, `-1` incorrect, `0` omitted
- Five sequential, time-locked sections
- 36 questions and 42 minutes per section

The five-section layout is the currently published format, not an unconditional promise. Bulletin v2.1 clause 5.6 allows the actual number of timed sections to vary for question-count or operational-feasibility reasons. The API exposes this caveat, the broad official syllabus basis, eligibility guidance, and the 30 September 2026 internship-completion cutoff alongside the versioned blueprint.

Exam rules live in versioned database records rather than hard-coded UI assumptions, so a later bulletin can be added as a new cycle/blueprint without rewriting historical attempts.

## Question-bank status and safety boundary

Running the default seed creates 1,919 records across all 19 subjects:

- 19 original editorial sample drafts
- 1,900 deterministic synthetic development scaffolds, 100 per subject

The 1,900 scaffolds are intentionally non-medical placeholders for scale, distribution, import, selection, and delivery testing. They are marked `development_only`, remain `DRAFT`, and can never be returned by the operational question manager.

This distinction is important: the repository is structurally ready for a very large bank, but it does **not** pretend that generated placeholders are safe medical exam content. A production learner bank must contain original or licensed questions that pass independent rights, source, clinician, and item-writer review. A production full mock requires at least 180 operational reviewed questions; until then, normal serving mode fails closed instead of exposing drafts. The separately gated personal-study preview below never promotes or relabels a draft.

Actual recalled NEET-PG questions, “memory-based PYQs,” and content with unclear rights are prohibited by validation rules. Import only content your organization owns or is licensed to use.

## Local setup

Requirements: Python 3.11+, [`uv`](https://docs.astral.sh/uv/), Node.js 22.13+ for the optional web client, and optionally Docker.

Start the backend:

```bash
cp .env.example .env
uv sync --all-groups
uv run python manage.py migrate
uv run python manage.py seed_neetpg
uv run python manage.py runserver
```

In a second terminal, start the replaceable web client:

```bash
cd web
cp .env.example .env.local
npm ci
npm run dev
```

Useful local URLs:

- API documentation: `http://localhost:8000/api/docs/`
- OpenAPI schema: `http://localhost:8000/api/schema/`
- Health check: `http://localhost:8000/health/`
- Schema/startup check: `http://localhost:8000/health/startup/`
- Learner-traffic readiness: `http://localhost:8000/health/ready/`
- Staff administration: `http://localhost:8000/admin/`
- Learner web app: `http://localhost:3000/`

The default local database is SQLite. Production requires PostgreSQL and shared Valkey/Redis; startup fails closed if production is configured with SQLite, no cache, or no independent gateway signing secret. The liveness endpoint checks only the API process. Startup verifies the database and complete migration plan. Readiness additionally requires the exact public scheduled/postponed NEET-PG configuration, a current published weightage profile, cache access, enough governed operational content for both the configured floor and current blueprint, editorial subject coverage, an approved resource in each weighted subject, and a healthy active outbox backlog. A default synthetic-only seed therefore reports `503 not_ready` by design.

### Smaller development seed

For a quick smoke test:

```bash
uv run python manage.py seed_neetpg --items-per-subject 1
```

To omit the synthetic infrastructure bank entirely:

```bash
uv run python manage.py seed_neetpg --skip-development-bank
```

The seed is idempotent.

### Review-pending composite preview bank

Audit and then atomically import the current curriculum, the 360-item base mock catalog (two
complete 180-question forms), the 150-item adaptive supplement, 2,700 high-weightage retrieval
variants, and 24 original synthetic image questions:

```bash
make audit-preview
make seed-preview-dry-run
make seed-preview
make audit-preview-db
```

`seed-preview` is idempotent and all-or-nothing. It seeds the current curriculum and its
append-only weightage evidence, then imports and reconciles the exact `2026-V2`, `2026-S1`,
`2026-C1`, and `2026-I1` component manifests. It does not create the 1,900 synthetic
infrastructure scaffolds.

The subject allocation is a LOW-confidence editorial planning prior, not an official NBEMS
weightage table. All imported records remain non-current drafts with medical, item-writing,
source, and rights decisions pending, so they cannot enter learner assessments in normal serving
mode until the governed human-review workflow is genuinely completed. Every base target has one
independently worded companion item; every supplement target has three independent variants. This
supports fresh full forms and exact-concept retests without creating formal review decisions. See
`docs/content-operations-and-calibration.md` for the review and promotion procedure.

One additional original application bank can be validated and staged independently:

```bash
uv run python manage.py seed_neetpg_original_drills_v1 --dry-run
uv run python manage.py seed_neetpg_original_drills_v1
uv run python manage.py audit_neetpg_original_drills_v1 --database
```

This adds 180 review-pending O1 rows to the database but deliberately leaves the exact 3,234-item
personal-study composite unchanged. It also leaves preparation-quality guarantees and score
calibration unestablished until representative pilot responses are collected.

### Loopback personal-study preview

For private local use, the application can serve the exact bundled composite release
`2026-V2+2026-S1+2026-C1+2026-I1` while leaving all 3,234 versions as non-current `DRAFT` rows
with zero formal review decisions. The owner-provided no-name attestation applies only to this
exact pinned composite; it does not create formal reviewer records or promote content.
Enable it explicitly after running `make seed-preview`:

```dotenv
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
PUBLIC_BASE_URL=http://localhost:8000
NEETPG_LOCAL_DRAFT_PREVIEW_RELEASE=2026-V2+2026-S1+2026-C1+2026-I1
NEETPG_LOCAL_PERSONAL_USE_ATTESTATION=INDEPENDENT_CLINICIANS
```

The setting is exact-release, default-off, and rejected with non-debug, non-loopback, wildcard,
or unsupported-release configuration. Before every new form, the backend reconciles all four
complete database projections against their immutable component manifests and derives one
deterministic composite digest. Delivery, review, tutor, mistake-notebook, and retest paths revalidate
eligibility; disabling the release setting closes access to draft content immediately. The optional
attestation is accepted only for this exact composite release under the same debug and loopback
boundary. It labels the authored questions and authored explanations as reviewed by independent
clinicians for closed personal study, without storing clinician names or fabricating formal review
decisions. Formal editorial, rights, psychometric, and public-release workflows remain deferred.
Operational readiness remains `503`, and `ItemVersion.objects.operational()` remains empty, because
the personal-use overlay is not publication.

The base Compose file keeps this capability disabled. The explicit `compose.local.yaml` overlay
enables it for every backend process, and the Make preview targets always layer that file. Never
layer the local overlay onto a public deployment. Non-Compose local runs must opt in with both
environment variables above. Empty or whitespace-only values intentionally behave like unset and
leave draft preview disabled. This closed loopback profile also raises both
registered and guest short-assessment allocations to a bounded 40 per rolling 24 hours, which is
enough for an intensive personal study or POC day without removing frozen-form abuse protection.
The generic settings remain 12 for registered learners and 6 for guests, and the stricter full-mock
limits remain unchanged. When a rolling allocation is reached, the API returns its exact reset time
and latest completed attempt so the learner can review saved work instead of entering a retry loop.
Governed lessons still require separately
approved learning resources. A currently eligible weak concept can receive an explicitly
provisional AI-generated lesson: a V2 concept is grounded in exactly two variants, while an S1
concept requires all three variants and their frozen evidence links. The lesson itself remains
clearly not independently reviewed even though its source questions carry the private clinical
attestation. It is revalidated before generation, cache reuse, persistence, and completion; it
never approves or promotes the questions or turns their explanations into a governed lesson corpus.
The base-only `2026-V2` and core `2026-V2+2026-S1` settings remain supported for isolated
regression work, but cannot use the personal-use attestation and are no longer the Compose default.

## Docker stack

For a fresh local PostgreSQL volume, start the backend and seed the exact composite preview in one
idempotent workflow:

```bash
make compose-up-preview
```

This waits for migrations and service health, then runs the atomic 3,234-item composite seed inside
the API container. To reseed or reconcile an already-running stack:

```bash
make compose-seed-preview
make compose-audit-preview
```

The startup target keeps the frontend optional. Include the removable web profile with the same
explicit local overlay:

```bash
docker compose -f compose.yaml -f compose.local.yaml --profile web up --build --detach --wait
```

Compose runs migrations through a one-shot service before starting the API, worker, or scheduler.
Migrations deliberately do not import learner content. The base `docker compose up` therefore has
no draft-content capability; `make compose-up-preview` explicitly applies the loopback overlay,
waits for the services, and imports the pinned preview.

### Closed two-person pilot on a public hostname

Do not expose the loopback draft-preview overlay on a public hostname and do not add an environment
switch that bypasses content review. A public pilot must run with production settings and both
`NEETPG_LOCAL_*` values blank. Restrict the site to the intended participants at the trusted edge
(for example, nginx Basic Auth or an equivalent access-control layer) in addition to the app's
separate learner accounts.

The repository includes a governed, transactional release path for the exact pinned V2+S1 bank of
510 questions. It validates the immutable manifests and exact database projection, records
append-only medical, item-writing, source, and rights decisions, supports a rollback-only dry run,
and reconciles all 510 rows through the operational serving manager. Reviewer values are private
audit identifiers and are never included in learner assessment payloads; they must map to the real
accountable people who performed the reviews.

After migrations, seed and audit the two exact catalogs:

```bash
uv run python manage.py seed_neetpg --skip-development-bank
uv run python manage.py seed_neetpg_mock_v1
uv run python manage.py seed_neetpg_requested_concepts_v1
uv run python manage.py audit_neetpg_mock_v1 --database
uv run python manage.py audit_neetpg_requested_concepts_v1 --database
```

Then validate the complete release transaction without committing it:

```bash
uv run python manage.py release_neetpg_pilot_catalogs \
  --medical-reviewer INTERNAL_CLINICAL_REVIEWER_ID \
  --item-writing-reviewer INTERNAL_ITEM_REVIEWER_ID \
  --owner-reviewer INTERNAL_CONTENT_OWNER_ID \
  --dry-run
```

Inspect the JSON receipt. Only after the named review responsibilities are true, repeat the exact
command without `--dry-run`. The operation is atomic and idempotent; a successful receipt reports
`operational_eligible_items: 510`. The older `release_neetpg_local_catalogs` command remains as a
compatibility alias for the same workflow.

This release is enough to exercise Pathfinder, targeted study, review, and bounded full mocks in a
small POC. It does not release the C1/I1 preview-only catalogs, establish psychometric calibration,
or guarantee preparation quality. Strict `/health/ready/` also remains `503` until every weighted
subject has a governed operational learning resource. Use `/health/` for process liveness and
`/health/startup/` for database/migration startup checks; do not relabel an incomplete readiness
response as ready. The full launch gates remain listed below.

For nginx, overwrite client-supplied forwarding headers on the Next.js location:

```nginx
proxy_set_header Host $host;
proxy_set_header X-Forwarded-Host $host;
proxy_set_header X-Forwarded-Proto $scheme;
proxy_pass http://127.0.0.1:3000;
```

The complete gateway rationale is in `web/README.md`. The production web build needs the project's
development build toolchain during `npm ci`, even though the resulting server runs in production:

```bash
npm ci --include=dev
npm run build
npm run start -- --hostname 127.0.0.1 --port 3000
```

### Local PostgreSQL backup/restore drill

With the Compose PostgreSQL service running, exercise a complete logical backup and restore:

```bash
make backup-restore-drill
```

The drill reads the configured source database with `pg_dump --format=custom`, writes the dump
and its SHA-256 manifest only inside a mode-`0700` temporary directory with mode-`0600` files,
and restores into a randomly named disposable database in the same local PostgreSQL container.
It then runs Django connectivity, migration-plan, and system checks against the restored database
and compares deterministic schema, table-count, all-row-value, migration, and PostgreSQL sequence
fingerprints. Row values stream in primary-key order through an ephemeral keyed HMAC, so values,
per-table fingerprints, and the random key are never emitted or retained. It also calculates
sequence next values without advancing them and rejects an owned sequence that is behind its
stored keys. Database credentials and the HMAC key are passed to child containers through their
environment rather than process arguments. The report contains counts and one-run whole-database
hashes only—never question text, answer material, credentials, or learner row content.

The source database is never migrated, dropped, truncated, or written by the drill. Its only
operations are consistent `SELECT` queries and `pg_dump`. The disposable restore database is
force-dropped in a `finally` cleanup and the temporary dump and manifest are deleted rather than
published or retained. A failed drill is not a durable backup; production still requires an
encrypted, access-controlled, off-site backup schedule and measured recovery objectives.

The stack runs:

- Django API on port 8000
- PostgreSQL 17 with pgvector
- Valkey
- Celery worker
- Celery Beat scheduler
- Optional learner web client on port 3000 when the `web` profile is enabled

The image runs as a non-root `app` user and keeps its virtual environment outside the bind-mounted source tree.

## OpenAI configuration

OpenAI is optional. With `AI_TUTOR_ENABLED=false`, the backend returns deterministic explanations from the eligible item context. In local draft preview, that fallback is explicitly labelled provisional and not human-reviewed.

To enable it, put the key in `.env` or your deployment secret manager—not in source code, a browser bundle, or chat:

```dotenv
OPENAI_API_KEY=your-secret-key
AI_TUTOR_ENABLED=true
OPENAI_MODEL=gpt-5.1-2025-11-13
OPENAI_STORE=false
OPENAI_DAILY_TOKEN_BUDGET=50000
OPENAI_MAX_OUTPUT_TOKENS_PER_REQUEST=1400
OPENAI_MAX_INPUT_BYTES=32768
```

The pinned default model can be changed through configuration after running tutor evaluations. Every learner must also grant the currently configured consent version through `POST /api/v1/auth/me/ai-tutor-consent/`; otherwise the deterministic fallback is used. `store=false` disables API application-state storage for the request, but deployment owners must still review OpenAI data controls and any applicable abuse-monitoring retention for their organization.

When the learner web gateway is deployed, configure the same independent, random,
at-least-32-byte `GATEWAY_CLIENT_IDENTITY_SECRET` on that gateway and the API. It signs
an opaque HttpOnly client identity used only for anonymous authentication throttles;
never expose or log it. Direct API traffic without the signer header falls back to the
socket peer address. A present but invalid signer header fails closed, making API/gateway
secret mismatches visible; `X-Forwarded-For` is never trusted.

The signed cookie is a fairness aid, not an anti-Sybil identity: a client can delete
it. Public authentication and provider-capable tutor routes therefore also have a
coarse ceiling keyed only by the API's directly connected socket peer. Behind the
web gateway, all learners on that gateway intentionally share this last-resort
bucket; direct API callers are bucketed by their network peer. Defaults are
`AUTH_GATEWAY_SAFETY_RATE=600/hour` and `TUTOR_GATEWAY_SAFETY_RATE=240/hour` and
should be tuned to the deployment's capacity and cost budget. At larger scale,
enforce additional limits at the platform edge using only platform-authenticated
client metadata. Never enable arbitrary forwarded headers as a throttle identity.

Provider calls use the Responses API with strict Pydantic structured outputs. Citations and resource URLs are canonicalized from server-approved records after generation, so the model cannot introduce an unapproved source.

Every provider call first reserves a conservative token estimate in the shared cache. The daily
counter defaults to 50,000 tokens, includes headroom for one SDK retry, rejects requests once the
budget would be exceeded, and reconciles successful calls to the usage reported by the API. The
request boundary also caps output and serialized input. Keep `CACHE_URL` shared across API and
workers in deployment; a missing or unavailable shared counter fails closed to the deterministic
fallback instead of making an unmetered provider call.

Learner-authored tutor text is minimized locally before any provider call: explicit names, contact details, postal addresses, student/registration/roll identifiers, and MRN/UHID/hospital identifiers are redacted. If local screening cannot confidently de-identify possible name-like text, the request uses the deterministic reviewed fallback and the raw text is not sent to the provider.

## API journey

All learner routes accept `Authorization: Bearer <token>`. Anonymous and registered sessions use the same opaque-token contract; only a hash is persisted.

### 1. Start without login

```bash
curl -X POST http://localhost:8000/api/v1/auth/anonymous/ \
  -H 'Content-Type: application/json' \
  -d '{"timezone":"Asia/Kolkata","daily_minutes":60}'
```

Save the returned `token`. The public cycle and countdown are available at `GET /api/v1/exam-cycles/current/`.

### 2. Ask for the one next action

```bash
curl http://localhost:8000/api/v1/me/next-action/ \
  -H "Authorization: Bearer $TOKEN"
```

For a new learner this points to the Pathfinder. Provision it with:

```bash
curl -X POST http://localhost:8000/api/v1/me/next-action/provision/ \
  -H "Authorization: Bearer $TOKEN"
```

Repeated provisioning reuses the same in-flight attempt.

### 3. Deliver the assessment

The client uses these routes in order:

1. `POST /api/v1/assessments/{attempt_id}/start/`
2. `GET /api/v1/assessments/{attempt_id}/current-item/`
3. `PUT /api/v1/assessments/{attempt_id}/responses/{question_token}/` with the
   attempt-scoped `question_token` and `selected_option_token` returned by the
   current-item API, plus an `Idempotency-Key`
4. `POST /api/v1/assessments/{attempt_id}/sections/{section_id}/complete/`
5. `POST /api/v1/assessments/{attempt_id}/complete/`

An in-flight attempt can instead be terminated through `POST /api/v1/assessments/{attempt_id}/abandon/`. The operation is idempotent and advances a linked plan activity after the outbox worker runs.

`GET /api/v1/assessments/` returns bounded, newest-first learner history with safe score summaries and resume links. It never includes question or answer material.

### 4. Review and adapt

After completion:

- `GET /api/v1/assessments/{attempt_id}/result/` returns deterministic scoring.
- `GET /api/v1/assessments/{attempt_id}/review/` returns every right, wrong, and omitted question with the reviewed answer material.
- `POST /api/v1/assessments/{attempt_id}/items/{question_token}/thread/` opens a question-scoped follow-up conversation.
- `POST /api/v1/question-threads/{thread_id}/messages/` queues an answer grounded in that immutable item and its approved source.
- `GET /api/v1/tutor/question-threads/`, `GET /api/v1/tutor/question-threads/{thread_id}/`, and `GET /api/v1/tutor/question-threads/{thread_id}/messages/` provide the learner-scoped polling/history lifecycle for queued replies.
- `POST /api/v1/assessments/{attempt_id}/items/{question_token}/report/` flags ambiguity, key disputes, source issues, or other editorial problems.
- `GET /api/v1/me/weaknesses/`, `/mistake-notebook/`, `/plan/`, `/progress/`, and `/forecast/` expose the learner model and upcoming path.
- `POST /api/v1/me/mistake-notebook/{mistake_id}/retest/` provisions one to four fresh, unassisted questions whose primary concept exactly matches the due mistake.

The completion response is immediate. Mastery, mistake, plan, forecast, and tutor updates are eventually consistent through the transactional outbox and normally appear within the configured Beat interval.

### 5. Take a full mock at any time

```bash
curl -X POST http://localhost:8000/api/v1/assessments/full-mock/ \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: full-mock-001' \
  -d '{}'
```

Fresh reviewed questions are preferred. If a learner has exhausted the reviewed pool but at least 180 operational questions exist, the form can reuse reviewed items and explicitly reports reduced item freshness/comparability.

The one-in-flight-attempt safety rule still applies. If the learner already has a full mock, this request returns that resumable attempt. If another assessment mode is in flight, the response identifies it and provides resume/abandon links; after it is completed or abandoned, full-mock creation is immediately available. `GET /api/v1/assessments/in-flight/` lets clients recover this state after a refresh or device change.

### 6. Preserve a guest history

An anonymous learner can create a new account in place with `POST /api/v1/auth/claim/`, or present the valid guest bearer while registering or logging in. The learner UUID, attempts, plan, evidence, and progress remain unchanged while guest tokens are revoked and rotated to an account token.

Logging in to an existing account adopts the guest learner only when that account has no learner-owned history beyond revocable sessions. The empty learner record is retired and the transition is recorded in an append-only, content-free audit row. If both identities own learning history, login returns `409 account_history_conflict`, preserves both histories, and keeps the guest session valid; reconciling two populated evidence graphs remains an explicit future workflow.

Learners can update timezone, daily minutes, target score, and onboarding preferences with `PATCH /api/v1/auth/me/`. Registered deletion requires password confirmation at `POST /api/v1/auth/me/delete/`; expired anonymous identities are removed after the configured grace period.

## Adaptive policy in plain language

The planner prioritizes a concept using:

- current mastery and uncertainty
- fresh unassisted evidence
- error type, confidence, and server-measured pace
- exam weightage estimate and proximity to the exam
- overdue mistake retrieval
- recent topic exposure, to avoid repeatedly serving the same material

The learner sees the rationale and upcoming activities, not an overwhelming catalogue. Lessons use reviewed material, then guided practice, an independent retrieval check, and later transfer testing. Mixed tests and full mocks protect against improving one topic while other subjects decay.

The stagnation rule does not silently “give up” on a subject. It reduces intensive time only when every evidence gate is met, records the rationale, continues sentinel checks, automatically restores a recovered concept, and allows an immediate learner override.

## Content import and editorial operations

Import JSON or streaming JSONL with:

```bash
uv run python manage.py import_question_bank path/to/bank.jsonl --dry-run
uv run python manage.py import_question_bank path/to/bank.jsonl --stop-on-error
```

The importer is idempotent by immutable payload hash, creates a new draft revision when governed content changes, reports row-level errors, and returns created, revised, skipped, failed, and gate-blocked counts. A dry run exercises the same batch/revision logic inside a rolled-back transaction. Import files cannot set reviewer identities, approval timestamps, review outcomes, or serving status.

Human decisions are explicit, append-only and idempotent. Source editorial/rights review and item clinical/item-writing/citation/rights review are recorded separately; clinical and item-writing approval require distinct named reviewers. Only a version that passes every structural, provenance, rights, and audited review gate can be promoted:

```bash
uv run python manage.py review_question_content --source-id SOURCE_UUID --gate SOURCE_EDITORIAL --decision APPROVED --reviewer editor@example.org --notes "Citation and provenance checked" --idempotency-key source-editorial-001
uv run python manage.py review_question_content --item-version-id VERSION_UUID --gate MEDICAL --decision APPROVED --reviewer clinician@example.org --notes "Clinical correctness checked" --idempotency-key item-medical-001
uv run python manage.py promote_question_version VERSION_UUID
```

Run readiness and psychometric operations without exposing questions or silently changing serving state:

```bash
uv run python manage.py classify_external_candidates --dry-run
uv run python manage.py classify_external_candidates
uv run python manage.py seed_neetpg_weightage_evidence
uv run python manage.py report_neetpg_weightage_evidence --format json
uv run python manage.py report_content_readiness --fail-not-ready
uv run python manage.py calibrate_question_bank --min-responses 30 --operator psychometrics@example.org --dry-run
uv run python manage.py calibrate_question_bank --min-responses 30 --operator psychometrics@example.org
```

Calibration creates immutable evidence-fingerprinted snapshots from completed responses. It only considers governed field-test/operational original or rights-cleared content and never promotes a draft, synthetic scaffold, or any other item. See `docs/content-operations-and-calibration.md` for the complete operator workflow and remaining human release gates.

Staff-only diagnostics are available at:

- `GET /api/v1/staff/question-bank/stats/`
- `GET /api/v1/staff/question-bank/validation/?limit=100`

They expose aggregate/gate data, never stems or answer keys.

The stats response includes Pathfinder/full-mock readiness, the configured operational minimum, governed operational counts by subject, approved operational learning resources, editorial-weightage deficits, concept coverage, and calibration coverage.

## Background work

Run worker and scheduler separately outside Docker:

```bash
uv run celery -A config worker --loglevel=INFO
uv run celery -A config beat --loglevel=INFO
```

Beat processes assessment learning updates, tutor replies, editorial reports, expired guest cleanup, and tutor-message retention cleanup. A failing outbox event is retried with bounded exponential backoff and moved to an auditable dead-letter state after `OUTBOX_MAX_PROCESSING_ATTEMPTS` (default 8), so one poison event cannot disable all learner traffic forever. Production should run exactly one scheduler instance, alert on dead letters and active backlog age, investigate `last_error`, and replay only after correcting the cause.

## Verification

Run the complete backend gate, which deliberately does not depend on `web/`:

```bash
make check
```

This includes Ruff lint/format checks, parallel pytest with branch coverage, production-source MyPy, lock and migration-drift checks, OpenAPI validation, production-style Django deployment checks, Bandit, and a locked dependency vulnerability audit. When the frontend is present, run both independent gates with:

```bash
make check-all
```

The web gate performs a production build, ESLint, TypeScript checking, rendered-route and API-gateway tests, and a production-dependency audit. Additional useful commands:

```bash
uv lock --check
uv run python manage.py makemigrations --check --dry-run
uv run python manage.py spectacular --file /tmp/neetpg-schema.yaml --validate
docker compose config
```

CI runs the suite on Python 3.11, 3.12, and 3.13, repeats it against PostgreSQL 17/pgvector, executes the backend quality/security gate, and runs the isolated web gate only when `web/package-lock.json` exists.

## Production launch gates

Code completion is not the same as safe medical launch. Before serving learners:

- Import at least 180 genuinely reviewed operational items, and substantially more for freshness and adaptive coverage.
- Obtain clinician, psychometric/item-writing, source, and rights review with named accountable reviewers.
- Validate the editorial weightage profile against your licensed preparation corpus; never label it official NBEMS weightage.
- Calibrate mastery and score forecasts against held-out assessments and later real outcomes. Until then, keep the existing heuristic labels.
- Complete Indian privacy, medical-content, consumer-protection, and IP counsel review; publish consent and retention text.
- Put secrets in a managed secret store, configure TLS/allowed hosts/CORS at the edge, use production PostgreSQL/Valkey, and monitor worker/outbox health.
- Load-test the exact deployment and run backup/restore, disaster-recovery, dependency, and penetration-test procedures.

## Documentation

The research rationale, source record, architecture, data model, psychometric choices, content-rights constraints, API design, and phased product contract are in [docs/backend-research-and-architecture.md](docs/backend-research-and-architecture.md). The governed editorial/calibration workflow is in [docs/content-operations-and-calibration.md](docs/content-operations-and-calibration.md), the local disaster-recovery verification is in [docs/backup-restore-drill.md](docs/backup-restore-drill.md), and the disposable frontend boundary is specified in [web/README.md](web/README.md).

Development decisions and verification history are appended to [journal.md](journal.md). Repository agents are instructed through [agents.md](agents.md), and [claude.md](claude.md) intentionally contains only `@agents.md`.
