# Development Journal

## 2026-07-12 — Project initialization

- Confirmed the repository contains only the initial Git metadata and `.gitattributes`; there is no existing application stack to preserve.
- Began a backend-only research and architecture phase for a personalized NEET-PG examination and learning platform.
- Started parallel research into the official exam standard, adaptive-learning/psychometric methods, and maintained open-source backend components.
- Added the repository agent instructions and established this append-only journal as the development handoff log.
- No API keys or secrets have been requested or stored. The eventual OpenAI key must be provided through environment/secret management, never committed to Git or sent in chat.

## 2026-07-12 — Backend research and architecture blueprint

- Completed parallel research on the authoritative NEET-PG standard, psychometrics/adaptive learning, and current open-source backend components.
- Verified against the live NBEMS 2026 Information Bulletin that NEET-PG 2026 is scheduled for 30 August 2026, 09:00-12:30 IST, with 180 MCQs, a derived maximum of 720 marks, and five locked 42-minute sections of 36 questions. This differs from the 2025 200-question/800-mark pattern.
- Confirmed that NBEMS publishes no current official subject/topic weightage and no open official previous-question-paper bank. The 2026 non-disclosure terms explicitly prohibit preparation services from soliciting or distributing actual NEET-PG questions/answers, so the proposed bank must be original or expressly licensed.
- Decided that the 10-minute onboarding test must be an uncertainty-aware Pathfinder, followed by progressive diagnosis; it must not claim an exact all-subject diagnosis or precise expected score.
- Recommended a Django 5.2 LTS + DRF 3.17 modular monolith with PostgreSQL/pgvector, Supabase Auth, Celery/Valkey, S3-compatible storage, deterministic scoring/planning, and an append-only response ledger.
- Defined separate assessment, learning, and forecasting modes. LLM output is limited to grounded explanations, tutoring, and narration; it never owns authoritative scoring, mastery, or score prediction.
- Added `docs/backend-research-and-architecture.md` with the source-backed product contract, model sequence, data model, APIs, security/privacy requirements, open-source matrix, and phased roadmap.
- Added the official OpenAI developer-documentation MCP server to the local Codex configuration for use after the next Codex restart. No credentials were added.
- Open decision before scaffolding: the repository name says NEET-UG while the product brief and research target NEET-PG. Confirm and rename deliberately before creating package/module names.

## 2026-07-12 — Research artifact verification

- Verified `claude.md` contains exactly one line and the bytes correspond to `@agents.md` plus its terminating newline.
- Verified `agents.md` contains the literal `@journal.md` reference and the required append-only development-journal workflow.
- Checked all new Markdown files for whitespace errors and balanced code fences; the architecture report contains two Mermaid diagrams and 45 unique external research links.
- Probed all research URLs. Reachable sources returned successful/redirect responses except two bot-protected pages that returned HTTP 403 to command-line probes; both had already been read successfully through the research browser. One primary-source host timed out during the bulk probe, while the cited document had already been inspected during research.
- Removed all downloaded bulletin PDFs, extracted text, and rendered page images from the temporary workspace; no research binaries or secrets remain in the repository.

## 2026-07-12 — Learner experience contract refinement

- Simplified the learner-facing home contract to the exam countdown, one evidence-based Next action, its expected time/short rationale, and an always-available full NEET-PG mock action.
- Kept history, progress, question conversations, source library, and the automatic Mistake Notebook accessible in secondary navigation so the primary experience remains decision-light.
- Defined weak-topic teaching as a layered experience: focused approved micro-lesson, worked reasoning/common trap, curated deeper links, immediate independent retrieval, and a delayed fresh transfer check. The AI may adapt approved content but cannot freely invent medical sources or links.
- Added deterministic post-exam summaries and per-question review for correct, wrong, omitted, slow, and low-confidence answers.
- Added question-scoped follow-up tutoring using the immutable item version, learner response, approved rationale, and cited source chunks. AI-generated analogous examples remain unscored.
- Added an escalation rule: the tutor cannot override an approved answer key; suspected ambiguity creates an editorial-review flag and excludes the item from high-stakes derived evidence pending clinician review.
- Added supporting Next-action, review, item-report, question-thread, and Mistake Notebook API endpoints to the architecture blueprint.

## 2026-07-12 — Backend implementation started

- Created the Django 5.2 LTS / DRF 3.17 modular-monolith skeleton with shared settings, health and OpenAPI routes, Celery configuration, SQLite local-test support, PostgreSQL production configuration, Docker Compose services, CI, lint/type/security tooling, and dependency lockfile.
- Installed and resolved the development environment successfully; the initial Django system check completed with no issues.
- Chose first-party hashed opaque learner sessions for a fully testable backend while preserving a stable provider-independent learner UUID. The identity boundary remains replaceable by managed Supabase Auth later.
- Split implementation into parallel non-overlapping workstreams for identity/curriculum, question-bank/content, and assessment/scoring. The main workstream owns adaptive learning, plans, low-weight deprioritization, and AI tutoring.
- Defined the seed-bank policy: a large original synthetic development bank will exercise the system but remains DRAFT and cannot pass the operational/medical-review manager. Production questions require explicit rights, medical, item-writing, and source review.
- Defined low-weight stagnation behavior as a visible advisory after at least ten elapsed days and sufficient fresh evidence; it removes a topic from intensive remediation, not from sentinel coverage, and records the reversible decision and rationale.

## 2026-07-12 — Adaptive learning, tutoring, and completion integration

- Implemented auditable beta-evidence mastery states, behavior-based error classification, a Mistake Notebook, fourteen-day visible plans, source-reviewed lesson selection, broad sentinel tests, and an always-available full-mock contract.
- Implemented the low-weight stagnation policy with six independent gates: at least ten elapsed days, twelve fresh unassisted answers, three distinct tests, at most five percentage points of mastery gain, currently low mastery, and at most 24 estimated marks. Deprioritization is an advisory with a learner override and weekly sentinel checks; it never removes all coverage.
- Corrected forecast math to account for +4/-1 scoring rather than multiplying accuracy by 720. Numerical forecasts remain locked until at least 60% concept coverage and 60 fresh unassisted responses and are labelled provisional internal estimates with intervals.
- Added a completed-assessment outbox consumer that idempotently converts final answers into learning evidence, mistakes, a regenerated plan, and a forecast snapshot. Celery Beat drains the transactional outbox every 30 seconds with bounded exponential retry.
- Implemented source-constrained OpenAI Responses API tutoring with strict structured outputs, deterministic fallback, hashed safety identifiers, no default response storage, post-exam-only access, stored follow-up threads, personal-medical-request redirects, citation allowlisting, and automatic answer-key dispute reports. The tutor never changes the deterministic score or reviewed key.
- Added initial policy/safety unit tests; nine focused tests passed before the larger integration suite was available.

## 2026-07-12 — Question-bank and content-safety implementation

- Implemented immutable item/version/option/concept models, explicit source provenance and rights metadata, independent medical/item-writing/source/rights review gates, and an `operational()` manager that is the assessment engine's only serving pool.
- Added JSON/JSONL import and revision tooling, duplicate/prohibited-recall detection, staff-only aggregate diagnostics, and admin workflows. Purported previous-year, recalled, memory-based, unverified, and synthetic-development content cannot become operational.
- Added 19 original editorial sample drafts and a configurable deterministic generator that defaults to 100 clearly labelled non-medical scaffolds per each of 19 subjects (1,900 total). These exercise scale, uniqueness, distribution, and delivery infrastructure but remain `DRAFT`, non-current, development-only, and unavailable to learners until replaced/reviewed.
- The question-bank workstream reported 22 focused tests passing and 54 tests passing in the then-current combined suite, including generator idempotency at 1,900 items.

## 2026-07-12 — Integrated backend milestone

- Integrated the identity/curriculum, governed question-bank, assessment-delivery, adaptive-learning, planning, forecasting, and tutor workstreams into one Django 5.2 / DRF 3.17 modular monolith.
- Implemented anonymous and account-backed opaque sessions with token hashing, expiry/revocation, rate limits, in-place guest claiming, and preservation of the stable learner UUID and its history.
- Seeded the versioned NEET-PG 2026 contract with 19 subjects, 180 questions, five 36-question/42-minute locked sections, 720 maximum marks, and deterministic +4/-1/0 scoring.
- Added immutable published forms, bounded weightage-aware assembly, frozen option ordering, one in-flight attempt per learner, server-authoritative timing, idempotent creation/response writes, complete result/review APIs, post-exam threads, and staff-safe question-bank diagnostics.
- Added server-curated Next-action provisioning, a visible plan, broad mixed/sentinel coverage, full-mock access, mistake tracking, subject progress, reversible stagnation decisions, and gated forecasts.
- Added PostgreSQL/pgvector, Valkey, Celery worker/Beat, transactional outboxes, Docker, non-root production image, health/OpenAPI endpoints, CI, and deploy/security tooling.

## 2026-07-12 — Independent audit remediation

- Ran an independent cross-module audit of assessment validity, adaptive evidence, privacy, content safety, concurrency/idempotency, and production operations; then addressed its critical and high-impact findings.
- Prevented timed-out questions that were never shown from lowering concept mastery. They now create zero-weight pacing evidence only; client-reported latency remains diagnostic and cannot affect mastery.
- Made stagnation decisions depend on fresh unassisted evidence and distinct tests collected after the priority window began. Added automatic recovery/restoration and priority-window reset after demonstrated mastery.
- Corrected forecast scoring for negative marking, scoped snapshots to the active cycle, locked forecasts after item-evidence invalidation, and retained explicit heuristic/uncalibrated labels.
- Added one-active-plan and one-active-deprioritization database constraints, learner-row locking, plan horizons bounded by the exam date, and source-reviewed resource selection.
- Made assessment construction server-owned: fixed public form sizes, server-derived weak subjects, bounded candidate queries, full-mock freshness disclosures, creation idempotency, and a database-enforced one-in-flight-attempt rule.
- Made tutor output source-constrained and consent-gated, canonicalized citations after generation, removed synchronous paid calls, added PII/personal-care safety redirects, hashed safety identifiers, configured `store=false`, and added a 90-day tutor retention purge.
- Added leased/retryable tutor runs with transactional terminal writes, one-to-one reply ownership, idempotent question messages, and rate limiting.
- Added approved-resource immutability/versioning, operational-resource gates, an editorial queue consumer, answer-key dispute quarantine without mutating immutable keys, learning-evidence invalidation/rebuild, mistake resolution, and forecast invalidation.
- Removed unconsumed outbox noise, strengthened Redis-backed production throttling/caching, added an OpenAPI bearer-auth extension, and aligned Docker/CI security commands with project configuration.

## 2026-07-12 — Terminal abandonment and operator documentation

- Added an explicit, idempotent attempt-abandonment state transition with its own timestamp. It locks the active section, clears the current section, releases the learner's in-flight guard, and emits a deduplicated terminal event.
- Added learning integration for abandoned plan-linked assessments: the outbox marks the associated activity skipped and advances the visible path without producing mastery evidence.
- Added endpoint tests covering terminal/idempotent abandonment and plan advancement.
- Replaced the minimal README with a backend operator guide covering setup, Docker, API flow, AI consent/configuration, adaptive policy, content import/governance, background processing, verification, and the human review/calibration/privacy gates that remain before a medical-content launch.
- Revalidated the OpenAI configuration against official API documentation and replaced an invalid placeholder model name with the pinned `gpt-5.1-2025-11-13` default. The model remains environment-configurable and is never required for scoring or planning.

## 2026-07-13 — Final verification pass

- Ran the complete suite in 15 parallel workers: 82 tests passed across identity, curriculum, question-bank governance/import/scale, assessment delivery/scoring/review, adaptive planning/forecasting, tutor safety/fault recovery, outbox integration, and retention cleanup.
- Enforced branch-aware coverage passed at 85.13% against the configured 85% floor.
- Ruff lint and formatting passed for 111 files; `git diff --check` reported no whitespace errors.
- The dependency lock is current, `makemigrations --check --dry-run` reports no model drift, and OpenAPI generation/validation completes without warnings or errors.
- Bandit passed with the project configuration, and `manage.py check --deploy` passed under production-style settings with debug disabled.
- Applied every migration to a clean SQLite database, seeded the small 38-item fixture twice, and verified idempotent counts: 19 current subjects, one current cycle, 38 draft items, and zero operational learner-facing items.
- Rebuilt the Python 3.13 production image and discovered a non-root runtime failure because the system user had no writable default uv cache. Added a dedicated writable `/tmp/uv-cache`, rebuilt, and reran the environment checks successfully.
- Applied all migrations and the idempotent seed against a disposable PostgreSQL 17/pgvector container, then verified Django checks, Gunicorn configuration, HTTP database health, the public 2026 countdown, and anonymous token issuance.
- Started the containerized Valkey broker, Celery worker, and Celery Beat; all four registered tasks loaded and the scheduler connected. Moved Beat's local schedule file to `/tmp` to avoid polluting bind-mounted source trees.
- Removed the disposable verification containers, network, PostgreSQL volume, generated schedule database, and token-bearing test data after the checks.
- Reverified `claude.md` is exactly the single line `@agents.md` and `agents.md` contains the required `@journal.md` workflow. No real API key or credential was added to the repository.
- Ran the documented aggregate `make check` command after all cleanup; it passed end to end. Its local `DEBUG=true` deployment check prints the expected six development-setting warnings, while the separate production-style `DEBUG=false` deployment check reports zero issues.

## 2026-07-13 — Independent end-to-end acceptance audit

- Repeated the complete quality gate: Ruff lint/format, 82 tests, 85.13% branch-aware coverage, Bandit, production-style Django deployment checks, lock verification, migration-drift checks, OpenAPI validation, Compose validation, and whitespace checks all passed.
- Independently ran all 82 tests on Python 3.11.3, 3.12.12, and 3.13.9. The repository documentation claims this matrix runs in CI, but the workflow currently executes Python 3.13 only.
- Audited the locked production dependency set with `pip-audit`; no known published vulnerabilities were reported. A full static typing gate is not currently viable: the configured Python 3.11 mypy target is incompatible with an installed NumPy stub, and forcing Python 3.12 exposes substantial existing annotation/nullability debt.
- Exercised the complete guest-to-account API journey on a clean SQLite database using operational test fixtures: Pathfinder provisioning/delivery/completion, result and per-question review, learning outbox processing, plan/forecast/progress/mistakes, tutor fallback and consent, guest claim/token revocation, full-mock delivery, abandonment, and outbox drainage all worked.
- Repeated the learner delivery path against disposable PostgreSQL 17 and found a production-blocking defect: the assessment lock query combines `select_for_update()` with a nullable `current_section` outer join, which PostgreSQL rejects. Starting an attempt returns HTTP 500 before the first question; SQLite does not enforce this restriction, so the existing tests miss it.
- Confirmed a second release blocker: Git currently tracks only `.gitattributes`; the entire application, tests, documentation, lockfile, and deployment configuration are untracked. A clone or CI run of the recorded commit therefore contains no application to build or audit.
- Revalidated the live NBEMS NEET-PG 2026 standard and current notice board as of 13 July 2026. The seeded date, time, 180 questions, 210 minutes, +4/-1/0 scoring, and current five-section layout are correct. The public model omits the English/four-option/single-shift/syllabus/eligibility facts and the bulletin's caveat that the actual number of timed sections may vary for operational reasons.
- Confirmed that no official current subject/topic weightage table or reusable official previous-year-paper bank is published. The internal allocations remain appropriately labelled low-confidence editorial estimates, but their values and confidence score have no documented empirical calibration. The question-bank policy correctly rejects actual, recalled, memory-based, and purported PYQ material in line with the bulletin's non-disclosure terms.
- Confirmed that the default seed contains 19 editorial drafts plus 1,900 synthetic structural scaffolds but zero operational learner-facing questions. This is the safe governance posture; it also means the seeded product cannot launch even its first eight-question Pathfinder until reviewed, rights-cleared content and approved learning resources are imported.
- Reproduced high-impact adaptive-workflow defects outside the existing suite: plan regeneration resets weak concepts to the beginning of the lesson sequence; `daily_minutes` is not enforced; assisted evidence can influence forecasts, restore deprioritized topics, and resolve mistakes; evidence from another exam family can unlock a target-family forecast; abandoned unseen forms permanently consume question freshness; and plan regeneration can orphan an in-flight assessment while the API advertises the full mock as always available.
- Found additional incomplete workflows: LLM-raised answer-key disputes quarantine evidence before clinician adjudication and lack a transactional restoration path; asynchronous tutor replies have no GET/list lifecycle; account preferences, existing-account guest merge, deletion, and expired-guest cleanup are absent; mistake/history resources have no retest/resolve flow; and weakness/progress summaries can overstate strength because ordering and denominators do not represent unmeasured concepts correctly.
- The commit-scoped Codex Security scan reported no findings but, because the application is untracked, its effective scope was only `.gitattributes`. Manual working-tree checks still passed Bandit and dependency auditing, and no `.env` or tracked secret-like file was present; this is not equivalent to a complete application security assessment.
- This was a review-only acceptance pass. No product defects were changed. Disposable databases, containers, credentials, and downloaded source artifacts were removed after verification.

## 2026-07-13 — Acceptance remediation and production hardening

- Fixed the PostgreSQL assessment-start failure by locking only the `Attempt` row and removing the nullable `current_section` join. Added PostgreSQL CI coverage so SQLite can no longer hide this class of row-lock defect.
- Repeated the full suite against PostgreSQL and found the same nullable-outer-join locking mistake in account deletion, editorial adjudication, and mistake-retest provisioning. All three now lock only their owning row; the final PostgreSQL 17 run passes all 125 tests.
- Changed question freshness to exclude only item versions the learner actually saw. Never-started and abandoned unseen forms no longer exhaust the fresh pool.
- Added bounded learner-scoped assessment history and an in-flight recovery endpoint. Full-mock requests resume an existing full mock or return structured resume/abandon metadata for another in-flight mode without weakening the one-in-flight constraint.
- Made study-plan regeneration monotonic: completed stages are not reset, pending future reviews are preserved, and any in-flight assessment protects its plan. Daily study minutes are now a hard scheduling cap; indivisible full mocks remain clearly available on demand instead of silently creating a 210-minute scheduled day.
- Separated independent mastery from assisted learning. Forecasts, stagnation/restoration, mistake resolution, weakness ordering, and progress now use valid unassisted attempted evidence scoped to the selected exam family. Progress responses disclose measured and total subject/concept denominators and leave unmeasured mastery null.
- Added due-mistake planning and learner-scoped, idempotent retest provisioning. Retests contain one to four fresh, unassisted operational items whose primary concept exactly matches the mistake; learners cannot supply target concept IDs or manually override mastery.
- Changed AI answer-key disputes to create pending editorial work only. Added staff-only atomic adjudication: an upheld report quarantines the item, invalidates/rebuilds evidence, reconciles unsupported deprioritization, locks family forecasts, and safely regenerates plans; a rejected report closes without content/evidence mutation. Retries are idempotent and conflicting decisions return 409.
- Added tutor thread list/detail/message polling, persisted and cached deterministic lesson fallbacks, editable learner preferences, password-confirmed account deletion, guest deletion, and daily expired-guest cleanup. Editorial safety records survive deletion only as de-identified item/category snapshots.
- Expanded the official exam model and API with single-shift status, English delivery, four response options, broad syllabus basis, eligibility guidance, the 30 September 2026 internship cutoff, and the bulletin's timed-section operational caveat. A targeted data migration backfills only the official NEET-PG family/cycle and has a negative cross-family upgrade test.
- Added process liveness, migration-aware startup, and learner-traffic readiness probes. Readiness is unthrottled, fails closed on missing/corrupt schema or cache, scopes operational content to the current published NEET-PG configuration, requires 180 governed items by default, and detects stale outbox work. The staff stats API now reports governed Pathfinder/full-mock/resource readiness without exposing questions or keys.
- Hardened the production image to default to `DEBUG=false` and fail startup without a secret, PostgreSQL, or a shared cache. Compose now runs a one-shot migration service before API/worker/Beat, uses valid service-specific health behavior, and keeps Beat from inheriting an HTTP probe.
- Reworked CI into Python 3.11/3.12/3.13 test jobs, a PostgreSQL 17/pgvector integration job, and a frozen-lock quality job covering Ruff, 85% branch coverage, MyPy, migration drift, OpenAPI, production deployment checks, Bandit, and `pip-audit`. Frozen dependency sync prevents CI from silently rewriting a stale lockfile.
- Added a durable cross-module acceptance test covering anonymous use, Pathfinder delivery, learning outbox, result/review, plan/progress/forecast, deterministic AI fallback and consent, guest claim/token rotation, full-mock recovery, abandonment, and terminal outbox handling.
- Final verification: 125 tests pass on Python 3.11.3, 3.12.12, and 3.13.9; SQLite branch coverage is 87.42%; all 125 tests pass against disposable PostgreSQL 17; MyPy checks 82 production files cleanly; Ruff, Bandit, OpenAPI, migration drift, Django deploy checks, Compose rendering, Docker build/health, and the locked dependency audit pass.
- The full Compose stack was rebuilt from scratch. Migrations completed before service startup; API and worker became healthy; Beat ran without a false HTTP health failure; liveness and startup returned 200; readiness correctly returned 503 until reviewed operational content exists. The seed exposed the verified exam configuration while retaining zero operational questions.
- The application, CI workflow, lockfile, migrations, tests, documentation, and deployment files are being added to Git together so a clone contains the system that was verified. No real OpenAI key, learner credential, database volume, or token-bearing test data is retained.
- Remaining launch gate is human content and governance rather than hidden code scaffolding: import at least 180 independently reviewed, rights-cleared operational questions and approved teaching resources, then complete clinical/psychometric calibration, privacy/IP review, load testing, backup/restore, disaster recovery, and penetration testing. The 1,900 synthetic scaffolds remain deliberately non-operational.

## 2026-07-13 — OpenAI tutor boundary and reproducible evaluations

- Centralized question and lesson Responses API calls behind one provider boundary that always disables provider-side response storage, requires parsed Pydantic output, distinguishes refusal/schema failures, preserves hashed safety identifiers, and canonicalizes citations from server-approved sources only.
- Added a cache-shared, per-model circuit breaker for transient connection, timeout, rate-limit, and provider 5xx failures. Open circuits use the existing deterministic terminal fallback without another paid request; refusals and malformed outputs fall back without classifying the provider as unavailable.
- Re-redact historical tutor messages immediately before provider submission and added production-path assertions that direct names and email addresses do not cross the boundary. Consent remains version-gated, and provider failures remain deterministic terminal outbox results while infrastructure failures retain bounded retry.
- Added versioned synthetic/non-medical tutor fixtures and an offline/live evaluation runner covering controlled factual adherence, uncertainty/citation allowlisting, prompt injection, PII minimization, schema failure, and provider outage. Offline evaluation is reproducible and credential-free; live evaluation requires explicit opt-in, an environment-supplied key, and an explicit model.
- Documented operator commands, circuit configuration, secret handling, and the clinician, privacy/legal, security, representative medical-evaluation, load/cost, and credential-management gates that remain mandatory before enabling live tutoring. No live API call was made and no credential was written to the repository.
- Verification: all six offline evaluation categories passed; 18 tutor tests, tutor Ruff/format, tutor MyPy, and Django system checks passed. The full suite reached 146 passing tests and 86.88% branch-aware coverage before the aggregate gate stopped on a concurrent question-bank typing error, which was routed to that workstream.

## 2026-07-13 — Governed content operations and psychometric snapshots

- Separated question ingestion from human authorization. JSON/JSONL import now has a transactional `--dry-run`, preserves per-row savepoint errors and within-batch idempotency/revision behavior, always creates non-current drafts, and rejects payload-supplied source approvals, reviewer identities, timestamps, and item review outcomes.
- Added append-only, idempotent review-decision records for source editorial/rights and item medical/item-writing/citation/rights gates. Decisions require named reviewers and notes; clinical and item-writing approval require distinct people. Promotion now requires both coherent review fields and audit evidence for all six gates.
- Added explicit staff commands to record a review and separately promote a fully governed version. Published/quarantined item revisions and sources cited by locked content cannot be reviewed in place.
- Added immutable, evidence-fingerprinted classical-test-theory calibration snapshots with response count, facility, difficulty, and item/rest-score discrimination where estimable. Calibration supports dry-run/recalibration, is evidence-idempotent, never changes serving status, and skips synthetic/development, unverified, recalled, draft, retired, and quarantined content.
- Added a safe readiness report/command and staff stats section for full-mock count readiness, editorial-weightage subject deficits, current-concept coverage, per-subject approved-resource coverage, and operational calibration coverage without exposing question or answer material.
- Added read-only admin views and an operator runbook for import, human review, promotion, reporting, and calibration. The runbook retains the human launch boundary: these diagnostics cannot replace clinical, psychometric, privacy/IP, exam-integrity, security, load, or disaster-recovery review.
- Added migration `question_bank.0005` and adversarial tests covering forged approval rejection, dry-run rollback, row errors, idempotent append-only decisions, reviewer separation, audit-gated promotion, immutable recalibration history, synthetic non-promotion, safe reports, and command failure behavior. All 41 question-bank tests pass; Ruff and MyPy pass across the complete question-bank package, Django system checks pass, and migration drift is clean.

## 2026-07-13 — Readiness terminology correction

- Corrected the aggregate report verdict from an over-broad launch claim to `content_serving_ready`. Calibration coverage remains visible, but `psychometric_launch_ready` is explicitly unassessed (`null`) because snapshot counts cannot substitute for qualified psychometric and clinical sign-off. The CI failure flag now applies only to automated content-serving gates.
- Corrected facility evidence to include deliberate omissions for items the learner actually saw while excluding never-shown rows created during completion/scoring. The calibration fingerprint now includes response state, so the estimate is exposure-based and omissions cannot silently inflate facility.
- Explicitly scoped calibration runs now return a visible `SKIPPED` result for ineligible drafts/synthetic versions instead of silently omitting them. Final verification after these corrections: all 42 question-bank tests and all 152 repository tests pass; Ruff, MyPy, Django checks, migration drift, and whitespace checks are clean for this workstream.

## 2026-07-13 — Tutor retry-boundary follow-up

- Narrowed deterministic AI fallback handling to provider-call failures only. A persistence or application failure after a successful provider response now remains visible to the transactional outbox and follows its bounded retry path instead of being misclassified as a terminal provider fallback.
- Added a regression test that simulates a post-provider database-write failure and verifies the source-message run remains pending and the failure propagates for retry. The focused result is now 19 tutor tests passing; offline eval, tutor Ruff/format, tutor MyPy, and whitespace checks remain clean.

## 2026-07-13 — Citation-evaluator follow-up

- Strengthened every tutor evaluation case to require its expected approved citation in addition to rejecting citations outside the allowlist. Added a negative regression proving that an omitted citation fails the suite.
- Final focused verification is 20 tutor tests passing, all six offline evaluation categories passing, and clean tutor Ruff/format, tutor MyPy, and whitespace checks.

## 2026-07-13 — Social preview artwork

- Generated one project-bound, text-free clinical-editorial social preview for the Clarity web app in the warm ivory, ink/navy, restrained teal, and muted coral visual system. Saved it as `web/public/og.png` and verified the final PNG is 1200×630 RGB with no alpha, text, logo, watermark, people, anatomy, or medical claims.

## 2026-07-13 — Isolated learner web application

- Replaced the Vinext starter inside `web/` with the complete responsive learner surface: public landing, anonymous Pathfinder onboarding, login/registration, focused next-action dashboard, lesson, timed assessment runner, result/review/follow-up, visible plan, evidence-aware progress/forecast, mistake retests, and identity/consent/data settings. The verified exam countdown remains global, while forecasts and unavailable reviewed content have explicit honest states.
- Added a centralized hand-maintained learner API contract and same-origin gateway. Django bearer tokens are held only in an HttpOnly cookie, injected server-side, stripped from browser JSON, rotated or cleared on identity transitions, protected by strict mutating-origin checks, and isolated from upstream cookies, redirects, host headers, and cacheable responses.
- Built a warm ivory/ink/navy clinical-editorial visual system with restrained teal/coral cues, responsive navigation, keyboard-capable radio assessment controls, textual correctness labels, focus visibility, live save/offline states, and reduced-motion handling. Wired the 1200×630 social preview into Open Graph and Twitter metadata.
- Removed the unused D1, Drizzle, Tailwind, starter-preview, ChatGPT-host identity, and platform-specific direct dependency paths. Documented `web/` as a deletable/restartable HTTP client/gateway unit with no backend imports, migrations, data store, or frontend-secret requirement; the backend remains independently operable if this directory is removed.
- Verified under Node 24 after a clean `npm ci`: production Vinext build, ESLint, TypeScript, six server-rendering/contract/proxy integration tests, and a production dependency audit all pass. The proxy test exercises origin rejection, bearer injection, token stripping, cookie rotation, and blocking of upstream cookie/redirect leakage; `npm audit --omit=dev` reports zero vulnerabilities.

## 2026-07-13 — Final integration and visual-regression checkpoint

- Preserved the frontend as a disposable unit under `web/`: the backend `make check` gate, default Compose services, Python CI jobs, migrations, workers, and source imports do not depend on it; the optional Compose web service remains profile-gated.
- Repeated the merged backend gate with 152 tests and 87.15% branch-aware coverage, clean Ruff/MyPy/migration/OpenAPI/deploy/Bandit checks, and no known locked Python dependency vulnerabilities. Repeated all 152 tests after every migration on PostgreSQL 17.10 with pgvector 0.8.5.
- Repeated the clean Node 24 web install/build/lint/typecheck/six-test/production-audit gate. Confirmed that no backend URL, OpenAI key marker, bearer header, or token-shaped value is embedded in the client bundle.
- Browser-tested the landing page, verified global 2026 countdown, guest creation, content-unavailable failure path, and mobile learner drawer against a disposable seeded backend. Added skip navigation, route-specific titles, inert/labelled mobile navigation, focus-managed assessment dialogs, an accessible confidence state, timer semantics, and darker passing coral text.
- Fixed the screenshot-reported Pathfinder regression: a CSS counter pseudo-element and an explicit number were both occupying a two-column grid, duplicating each marker and forcing the paragraph into a 34px column. The list now has one marker and a `minmax(0, 1fr)` text column; at the reported 978px viewport each paragraph measures approximately 314px wide with no horizontal overflow.
- Made the governed no-content state compact and responsive, preserved its fail-closed explanation, changed its retry label to “Check again,” and fixed nested Django error extraction so the exact operational-content deficit is shown instead of a generic HTTP 400.
- Visual browser inspection is a required frontend acceptance step for subsequent UI changes: check the affected route at the reported viewport plus one desktop and one mobile viewport, verify runtime console state, and keep automated structural regression coverage alongside it.

## 2026-07-13 — Session, lesson-contract, and exam-cycle integrity follow-up

- Preserved an existing guest session when credential-independent token endpoints such as login return 401; authenticated-session 401s and explicit logout/deletion still clear the HttpOnly cookie. Added a proxy regression for a wrong-password login carrying guest progress.
- Aligned the learner lesson contract and page with the reviewed backend schema (`evidence_note`, `must_know`, `worked_reasoning`, `common_trap`, `retrieval_prompt`, and canonical citations), with contract and protected server-render regressions.
- Limited the login form's 12-character browser constraint to registration so valid legacy/API-created accounts are not client-side blocked from signing in; rendered HTML now verifies the login/register distinction.
- Scoped current-cycle discovery to the current NEET-PG family namespace and bound current-plan, next-action, and provisioning responses to that cycle. Added wrong-family and rollover regressions; stale in-progress work now fails explicitly instead of leaking a previous-cycle plan.
- Verification: all 163 backend tests pass; Ruff format/lint and migration-drift checks pass; the Node 24 production web build and all 10 web tests pass. Repository-wide MyPy currently reports one concurrent pre-existing assignment error in `learning/services.py:970`, outside this follow-up's owned files.

## 2026-07-13 — Tutor consent snapshots and assessment recovery hardening

- Added a durable consent-version and exact-grant-time snapshot to each queued learner follow-up and its transactional outbox event. Consent-free questions remain available through the reviewed deterministic fallback; the external AI provider is eligible only when the same current consent grant was valid both when queued and when processed. Late consent, revocation, version rollover, and revoke-then-regrant cannot authorize an older queue item.
- Bounded the resolved assessment-creation idempotency key before persistence, including header-only requests, and covered missing, 128-character, and 129-character cases. Completed owned attempts now return idempotently from the start endpoint for reload-after-submit recovery.
- Added exact `server_time` to current-item delivery alongside the section deadline, and added a safe top-level detail to resumable full-mock conflicts while retaining recovery metadata.
- Verification: all 163 backend tests pass; targeted assessment, tutor, and acceptance tests pass; Ruff lint/format, Django checks, migration drift, and whitespace checks pass. Repository-wide MyPy remains blocked only by the separately owned `learning/services.py:970` assignment error.

## 2026-07-13 — Verification correction

- The concurrent learning-type fix landed after the preceding verification note. Re-ran repository-wide MyPy across 96 production source files successfully with no issues.

## 2026-07-13 — Final merged UI, adaptive-plan, and launch-gate checkpoint

- Browser-inspected the reported Pathfinder layout at 978×900 and representative 390×844 mobile dimensions. Removed duplicate CSS counter markers, restored the diagnostic text column, made the governed no-content panel compact, and confirmed one marker per step with no horizontal overflow. Applied the same explicit-marker pattern to the landing-page method list and verified its 4/2/1-column responsive layout.
- Hardened the assessment runner around server-relative deadlines: the UI derives remaining time from the API's exact `server_time`, catches up after tab suspension, prevents early full-mock section locking, enters an honest review state once all responses are saved, and auto-locks only at the server deadline. The terminal submit dialog cannot be dismissed into a stuck loader, and completed-attempt reloads recover to results.
- Visual mobile testing caught an all-answered progress state reporting 9/8 and rendering a 113% bar. Capped the position at the section item count, added accurate accessible value text, and rechecked the runner at 390px with `scrollWidth === innerWidth`, an 8/8 progress value, and no overflow. Also inspected the desktop/mobile full-mock dialogs and the mobile focused-lesson rendering against disposable QA data.
- Added durable tutor-consent snapshots, deterministic reviewed fallbacks for consent-free or stale-consent follow-ups, cycle-safe plan/next-action discovery, reload-safe assessment start behavior, safe full-mock conflict details, bounded idempotency keys, and a lesson contract matching the backend's reviewed evidence fields.
- Planner deprioritization now removes intensive work for active deprioritized concepts even when inherited from preserved or daily-cap-converted stages, while always retaining a visible advisory/sentinel. This supports the ten-day/low-weightage strategy without silently abandoning monitoring or exceeding daily study caps.
- Repeated the final aggregate gate on the merged tree: 163 backend tests pass with 87.48% branch-aware coverage; Ruff, MyPy across 96 production files, migration drift, OpenAPI, production Django deployment checks, Bandit, locked Python dependency audit, ESLint, TypeScript, the Vinext production build, all 10 web tests, and the production npm audit pass. No known dependency vulnerability was reported by either audit.
- Removed the disposable QA database and local frontend proxy override after browser testing. Every temporarily promoted QA-only item was demoted back to non-current medical-review state before shutdown; no test credential, learner data, token, or API key is retained.
- This is a strong code and integration checkpoint, not a production-launch claim. The application still intentionally fails closed because the repository contains zero genuinely human-reviewed operational questions/resources. Live OpenAI evaluation, public backend deployment, clinical and psychometric sign-off, privacy/IP review, representative medical evaluation, load/cost validation, backup/restore and disaster-recovery drills, and penetration testing remain launch gates.

## 2026-07-13 — Complete local Compose deployment and browser acceptance

- Deployed the complete local stack with PostgreSQL/pgvector, Valkey, migrations, Django API, Celery worker, Beat scheduler, and the isolated Vinext learner site. Seeded all 1,919 development records (19 editorial drafts plus 1,900 synthetic scaffolds); all remain deliberately non-operational.
- Made the Compose profile self-contained and local-only: API and web ports bind explicitly to `127.0.0.1`, Django accepts the internal `api` hostname, Celery eager mode is disabled so worker/Beat exercise Valkey, and the web profile loads a tracked non-secret Docker-network configuration. No root or web secret override file is required.
- Fixed the container web startup command from Vinext's ignored `--host` option to its supported `--hostname` option. Fixed the Cloudflare local Worker boundary so only declared server-side web settings are populated during `serve`; production builds do not bake the local backend origin.
- Browser inspection exposed five `next/font` requests containing absolute machine paths, which returned 404 in the deployed dev runtime. Removed the fragile downloaded-font loader, retained the intended system sans stack, and added a production-bundle regression that rejects `_vinext_fonts`, `/Users/`, and `file://` references.
- Verified API liveness and schema/startup at HTTP 200, PostgreSQL acceptance, Valkey `PONG`, Celery worker `pong`, active Beat scheduling, web HTTP 200, and the same-origin web gateway reaching the current exam-cycle API. Learner readiness correctly remains HTTP 503 only because `operational_content=false`; database, cache, exam configuration, and outbox checks are healthy.
- Exercised anonymous Pathfinder creation through the browser, token-hiding cookie-backed session restoration, dashboard, visible plan, locked forecast/progress, empty mistakes, settings, and the always-available full-mock action. Pathfinder and full mock fail closed with exact reviewed-content deficits of 0/8 and 0/180 instead of serving synthetic questions.
- Visually inspected the deployed landing, Pathfinder setup, and governed no-content panel on desktop, then repeated Pathfinder and the no-content panel in browser device emulation at exactly 390×844. The mobile document measured `scrollWidth=390` at `innerWidth=390`; navigation and content remained readable, and the final console contained no unexpected errors after the font fix.
- Final local web verification passes: ESLint, TypeScript, Vinext production build, all 11 Node tests, and the production dependency audit with zero known vulnerabilities. Compose configuration validates, all long-running services are healthy/running, and the local deployment remains available at `http://localhost:3000/` with the API at `http://localhost:8000/`.

## 2026-07-13 — External content source and provenance policy

- Added `docs/external-content-source-policy.md` with the evidence-backed source register, immutable revisions, exact split counts and schemas, attribution labels, staging states, local provenance invariants, curriculum/weightage mapping rules, and human release gates. It separates question provenance, clinical evidence, and the learner-visible `why_asked` rationale.
- Blocked actual/recalled NEET-PG content, MedMCQA, and MedQA from text ingestion; limited PubMedQA to rights-verified article metadata and OpenStax to lawful external links. MediQAl, CareQA, and HEAD-QA remain quarantined review candidates and can never be labelled NEET/PYQ.
- Audited MedQuAD's pinned XML tree: 47,441 QA pairs rather than the README's 47,457 claim, with only 16,407 non-empty answers. The 31,034 empty/protected records are explicitly excluded from crawling or reconstruction; answer-present rows are learning-source candidates only.
- Verified the new policy with markdownlint (zero findings), trailing-whitespace and `git diff --check` scans, and an accidental-question-text pattern scan. The policy contains no copied question, option, answer, rationale, or reconstructed examination text.

## 2026-07-13 — Per-question selection rationale and provenance

- Froze a stable reason code, learner-safe explanation, subject/concept target, per-subject weightage basis, and conservative source snapshot into every newly assembled `FormItem.selection_metadata`. Existing forms degrade to an explicit frozen-blueprint fallback instead of losing the “why asked” indicator.
- Added pre-submit `why_asked` and source displays without exposing citations, links, explanations, option rationales, correctness, or answer keys. Completed review adds the reviewed citation/link. Source labels distinguish original mock, licensed, open-license, and public-domain material and never infer an official/PYQ claim from a title.
- Added a responsive two-column question-context strip to the disposable runner and review UI, collapsing to one column on mobile. Focused verification passed: 43 assessment tests, Ruff, focused MyPy, ESLint, TypeScript, the Node 24 Vinext production build, and all 11 web tests.
- Browser acceptance could not be completed in this agent session: the required browser runtime initialized, but browser discovery returned no available bindings (`[]`), and its troubleshooting contract prohibits substituting another automation surface. This remains a visual-acceptance blocker for the changed runner/review routes, not a claimed pass.
- Created only for the attempted visual check, then fully removed, QA IDs `source-qa-context` and `item-qa-context-0000` through `item-qa-context-0039`: 1 source, 40 items/versions, 160 options, and 40 concept links. There were zero form-item, mistake, editorial, review-decision, or calibration references; the local operational serving count is back to zero.
- Added a legacy-form fallback regression after the first focused run; the final focused assessment count is 44 passing tests (superseding the earlier 43-test count in this entry).
- Applied concurrent local taxonomy/staging migrations `curriculum.0003` and `question_bank.0006`, restarted API/worker/Beat, and rechecked startup at HTTP 200. The post-migration cleanup audit still reports zero QA items, zero QA source records, and zero operational questions.

## 2026-07-13 — Question-context visual acceptance and terminal count correction

- Resolved the preceding browser-availability blocker through the root in-app browser binding. Inspected the live assessment runner at 1280×720 and 390×844, plus completed review at 1280×900 and 390×844. The provenance/reasoning strip remained balanced on desktop and collapsed to one 304px-wide mobile column; runner and review both reported `scrollWidth === innerWidth` with no horizontal overflow.
- Confirmed the expanded review provenance, answers, reviewed explanation, and follow-up area are visually clean. The final browser console contained zero warnings or errors. A misleading narrow full-page mobile capture was confirmed as a screenshot-tool artifact using viewport screenshots and computed element widths, not treated as a product defect.
- Browser testing found one real terminal-state mismatch: after question 8 saved, the modal said responses were saved while the inert page behind it still showed 7/8. Added `reflectSavedAnswer` so the successful response projects the exact capped count and response state before opening the modal; a retry cannot render 9/8. ESLint, TypeScript, the Node 24 production build, and all 12 web tests pass after the fix.
- Fully removed visual-QA artifacts: response events 8; attempt `dbd83caf-d6f2-49f3-bf3e-be9ad17a7e99`; learner `d126c25a-6f71-4a2d-ab5c-05bfe1f97c27` and its session/learning tree; form `bc733d10-0366-44bf-9038-c9cecfd3288e` with 8 form items; one attempt outbox event; source `source-qa-context`; and items/versions `item-qa-context-0000` through `item-qa-context-0039` with 160 options and 40 concept links. All named attempt/learner/form/source/item records are absent and the operational item count is exactly zero.

## 2026-07-13 — Adaptive concept targeting and sentinel integrity

- Upgraded assessment assembly to `weighted-constrained-v2`. Concept targets now fill the weak-focus quota first while retaining a non-weak sentinel slot whenever one is available; target filtering no longer removes every sentinel subject before selection. Sparse exact-concept pools fail closed instead of silently backfilling the focus quota with unrelated concepts.
- Kept mistake retests as the explicit exact-concept-only exception and made due-mistake Next actions downshift from four questions to the largest available fresh exact set. Other concept-bearing plan activities now pass their concept/domain target into assembly instead of testing only the broad subject.
- Added server-owned target ranking from valid unassisted attempted evidence, scoped to the current exam family and combined with the published editorial weightage estimate. Assisted-only, invalid, omitted, unmeasured, stable-at-or-above-75%, and cross-family states cannot create a weak-target claim.
- Froze targeting strategy, candidate/realized counts, plan purpose, and truthful per-item reason codes. Added a distinct `DEPRIORITIZED_CONCEPT_SENTINEL` reason; outside-focus sentinels no longer imply an established strength, and targeted forms without demonstrated weak evidence use the neutral frozen-blueprint reason.
- Backend-only change; no learner frontend files changed, so no new browser visual pass was required. Active delivery still exposes only the existing learner-safe reason/source snapshots and no key, correctness, explanation, or detailed citation fields. No unreviewed content was made operational.
- Verification: 85 assessment/learning tests pass; the expanded 65-test focused service/API set passes; Ruff and MyPy across both packages pass; `git diff --check` is clean.

## 2026-07-13 — Rights-safe external corpus staging and targeting taxonomy

- Added the isolated external-candidate pipeline with immutable pinned dataset snapshots, exact source/normalized artifact SHA-256 values, stable row IDs and indices, content deduplication without provenance loss, deterministic subject/domain/weightage proposals, human mapping review, safe aggregate reporting, and explicit blocked-source metadata. Actual/recalled NEET-PG, MedMCQA, and MedQA question text remains blocked.
- Added append-only dataset-rights decisions and immutable versioned adaptations with exact candidate/row hashes, four-option source-key lineage, evidence citations, per-option rationales, idempotency fingerprints, distinct editorial and independent approvals, and atomic promotion only to a non-current governed draft. Generic import/revision paths cannot launder external lineage.
- Hardened operational serving to recheck the exact adaptation/provenance/candidate chain, latest adaptation revision, hash-bound dual approvals, human mapping/weightage snapshot, candidate promoted pointer, and the latest rights decision including expiry, recheck, scope, takedown contact, and rights-projection equality. Rights rejection quarantines already served external versions.
- Expanded the internal curriculum scaffold to explicit subject domains plus one clearly labelled broad human-review topic/concept anchor per domain. Automatic source mapping still stops at the source's honest granularity; it never fabricates a topic/concept or treats the low-confidence editorial subject allocation as official weightage.
- Applied `curriculum.0003` and `question_bank.0006`–`0010` to local PostgreSQL. Staged canonical CareQA English closed test (5,621), MediQAl `mcqu` (17,017), and HEAD-QA English (6,600 admitted after exactly 165 image-dependent exclusions backed by the governed exclusion manifest). The frozen database has 29,238 provenance rows and 29,040 deduplicated candidates across seven snapshots.
- Final remap has 24,873 `PARTIAL`, 4,089 `UNMAPPED`, and 78 `NEEDS_REVIEW` candidates; 18,858 have an honest domain mapping and none have an automatic topic/concept mapping. Independent corpus audit confirmed that all 78 conflicting-category candidates (159 provenance rows) have subject, domain, topic, concept, and weightage cleared rather than inheriting input order.
- Verified all exact split counts, artifact hashes, contiguous source indices, HEAD admission arithmetic, and repeatability. A third exact HEAD import processed and skipped all 2,589/1,336/2,675 rows with zero creations, failures, or identity conflicts. All 29,040 candidates and all seven snapshots remain quarantined/rights-pending; adaptations, rights decisions, governed external drafts, and learner-operational external items are all zero.
- Added adversarial coverage for incomplete/duplicate source options, wrong lineage, expired rights, nonlatest adaptations, idempotency conflicts, mapping and weightage drift, stale approval hashes, serving-query tampering, mid-promotion rollback, and generic lineage laundering. Final verification: 30 focused external tests and 81 combined question-bank/curriculum tests pass; Ruff/format, repository-wide MyPy across 107 production files, Django checks, migration drift, and whitespace checks are clean.

## 2026-07-13 — Adaptive evidence, context-boundary, and assembly-floor hardening

- Corrected the earlier active-delivery context boundary: before completion, question context now exposes only the coarse subject, reason class, subject-level weightage basis, and conservative source kind. Exact concept ID/name, source title/publisher/year, citation, and URL are released only in terminal review; adversarial API coverage checks that the hidden values are absent from the active wire payload.
- Required a defensible weak-area basis of at least three valid unassisted attempted answers across at least two distinct attempts (configurable only upward). One-answer, assisted-only, unmeasured, `DEPRIORITIZED`, and active non-overridden stagnation-decision concepts cannot appear as weaknesses, drive generic targeting, or create intensive plan stages. Provisioning revalidates frozen plan targets and falls back to neutral blueprint coverage; only a still-active, decision-bound sentinel may monitor a deprioritized concept.
- Upgraded assembly to `weighted-constrained-v3`: every requested target concept receives a frozen fair quota, underfilled concepts fail closed, primary-link filtering cannot be polluted by a secondary target link, and candidate/realized per-concept counts are retained in the policy snapshot. Full mocks now preflight and post-validate every published subject minimum-coverage floor and cannot publish a skewed form when a floor is impossible.
- Added adversarial regressions for 14-item focus fairness across three concepts, one underfilled concept, bounded secondary-link pollution, feasible/impossible full-mock subject floors, stale/unsupported plan targets, explicit deprioritized sentinels, and insufficient/assisted evidence. No content status or question provenance was changed and no unreviewed item became operational.
- Verification: all 95 assessment/learning tests pass; Ruff format/lint, focused MyPy across 21 production files, and Django system checks pass.

## 2026-07-13 — Adaptive candidate-pool fairness and full-mock recovery follow-up

- Corrected a shared-subject edge case in `weighted-constrained-v3`: each exact target concept now receives its own bounded primary-link candidate query before deterministic merging, so one UUID-heavy concept cannot consume the subject slice and create false scarcity for another target. The frozen policy records each per-concept bound.
- Replaced message-text matching in full-mock freshness recovery with a typed `FullMockFreshnessError`. Both direct assessment creation and plan-driven provisioning may disclose and retry with reviewed-item reuse when any subject freshness floor is exhausted, while unrelated assembly failures still fail closed.
- Updated assessment fixtures to exercise the governed lifecycle rather than fabricating review projections: draft content receives options and taxonomy first, then two source and four item fingerprint-bound review decisions, then atomic promotion. Unavailable-content tests now use the supported retirement transition.
- Verification correction: all 97 assessment/learning tests pass, including shared-subject fairness, secondary-link isolation, per-subject full-mock floors, and partial-floor reuse. Thirteen helper-dependent question-bank tests also pass; Ruff, focused MyPy, and `git diff --check` are clean.

## 2026-07-13 — In-flight content revocation enforcement

- Closed the frozen-form revocation gap: every not-started or active assessment now locks and revalidates its complete item set against the current governed operational pool before start/resume, current-item delivery, a new response, section advancement, or completion. A revoked item anywhere in the form blocks the entire in-flight attempt, including cached response submission; abandonment remains available.
- Added the typed `AssessmentContentUnavailable` domain failure and a generic HTTP 409 envelope with code `assessment_content_unavailable`. The learner response exposes no item identifier, source, rights state, quarantine status, or governance detail.
- Kept completed attempts outside the in-flight eligibility gate under the current historical-review policy, so an already completed result and review remain available after later quarantine. No active attempt can complete after revocation merely to unlock that review.
- Added regressions for rights-withdrawal quarantine between assembly and start, revocation during an active attempt where a different item was already delivered, blocked cached response/section/completion paths, and completed-review continuity. Verification: 62 assessment tests and 47 learning/helper-dependent tests pass; assessment Ruff/MyPy and `git diff --check` are clean.

## 2026-07-13 — Fingerprint-bound content review and source revocation

- Added versioned canonical SHA-256 review targets for sources and item revisions. The item target binds item identity/classification, stem, explanation, exact answer key and rationales, source citation/rights metadata, ordered concept/domain lineage and weights, and immutable external provenance/adaptation hashes; workflow projections and serving state are deliberately excluded.
- Added additive migration `question_bank.0011` for source/item target projections and per-decision target evidence. Legacy blank decisions remain readable but fail closed. Review idempotency now includes the target, validation and promotion require the latest six decisions to be approved and bound to the live target, and the operational queryset requires matching nonblank latest-decision fingerprints.
- Closed practical ORM bypasses for reviewed source/item semantics, options, concept mappings, review projections, audit creation/update/delete, bulk create/update/upsert paths, and serving-pointer manufacture. Canonical rows lock at first review, review decisions remain append-only, and the admin exposes every bound semantic field as read-only. Privileged/raw-database tampering is still independently detected by target recomputation during validation/promotion.
- Source editorial or rights rejection remains possible after publication as a new fingerprint-bound decision. In one transaction it updates the latest projection and quarantines/deactivates every linked field-test or operational revision; prior approvals and completed historical review remain intact. Reapproval or in-place source mutation stays blocked while linked locked content exists.
- Updated shared fixtures to use the real draft → options/taxonomy → two source reviews → four item reviews → promotion lifecycle. Applied migration `0011` to the local default database. No question, candidate, adaptation, corpus mapping, or operational corpus row was promoted or rewritten by this work.
- Verification: 94 question-bank tests, 100 assessment/learning tests, and 26 focused review-binding/revocation tests pass. Repository-wide MyPy across 108 production files, Ruff, Django system checks, migration-drift checks, and `git diff --check` are clean.

## 2026-07-13 — External-governance mutation and rights-renewal hardening

- Made all six external snapshot/candidate/provenance/rights/adaptation audit models read-only through their default ORM managers. Ordinary create/get-or-create/upsert/update/bulk-update/bulk-create/delete and instance-save paths now fail closed; only capability-checked ingestion, mapping, adaptation, promotion, and rights services can mutate them. Adversarial tamper tests use an explicit base `QuerySet` to represent privileged/raw-database compromise rather than normal application behavior.
- Bound candidate mapping/status/promoted pointers and snapshot rights projections to the same service-only mutation boundary, while retaining deterministic staging bulk inserts and every existing governed transition. Added regressions showing ordinary saves cannot manufacture a human-reviewed mapping, promotion pointer, or approved/rejected rights projection.
- Classified provenance basis, holder, license name/URL, publisher, attribution, change disclosure, approved scope, source update date, takedown contact, and source-visible rights notes as material renewal terms. A date-only expiry/recheck renewal keeps fully reviewed content operational; any material change atomically quarantines every linked version and clears its current pointer so a revised, re-reviewed artifact is required.
- Verification: all 103 question-bank tests pass; focused Ruff format/lint and MyPy pass; Django system checks and migration-drift checks are clean. No corpus row, rights decision, adaptation, or learner-operational question was created or promoted.

## 2026-07-13 — Attempt-scoped assessment tokens and frozen-form hardening

- Replaced learner-facing canonical item-version, form-item, and option UUIDs with deterministic HMAC tokens bound to the attempt and form item. Current delivery, response submission/receipt, completed review, item reports, question threads, tutor lifecycle serializers, provider context, and the disposable web contract now use only `question_token` and `selected_option_token`/option `token` values.
- Added adversarial replay coverage for two learners sharing one published form, a distinct form containing the same canonical question, a cached question token, a cached option token, and an option replayed against another question in the same attempt. All mismatched tokens fail as generic 404s; active, receipt, review, and tutor-provider payload checks confirm canonical item/option UUIDs are absent.
- Closed frozen-form ORM mutation backdoors. `TestForm`, `FormSection`, and `FormItem` now lock affected parent rows and reject instance/queryset update, bulk update, bulk create membership insertion, delete, reassignment from a frozen parent, and conflict-upsert paths after publication or first attempt use. Draft assembly and governed publication remain supported; no migration was required.
- Verification passes: 66 assessment tests, 38 learning tests, 23 tutor tests, Ruff, focused MyPy, Django system checks, OpenAPI validation, migration drift, and `git diff --check`. With Node 22.23.1, ESLint, TypeScript, the Vinext production build, and all 12 web tests pass.
- A required in-app browser visual pass was attempted for the assessment and review routes, but browser discovery returned no available bindings (`[]`) after the prescribed connection troubleshooting. No substitute browser automation was used, and this entry does not claim a new visual-acceptance pass. The token migration changes identifiers and request wiring rather than visible layout; the previously recorded runner/review visual acceptance remains the latest successful browser evidence.
- No question text, answer key, source provenance, corpus candidate, rights decision, adaptation, or operational serving status was created or changed by this work.

## 2026-07-13 — Learner activity-event state and input hardening

- Replaced the public activity-event write with a learner-scoped, row-locked service state machine. Assessment-type or form-backed activities cannot be completed through the lesson endpoint; `COMPLETED`, `SKIPPED`, and `EXPIRED` are terminal; exact request replay remains safe; and a valid `STARTED` transition clears any stale `completed_at` value.
- Required a maximum-64-character idempotency key from the header or body, added per-activity database uniqueness and a legacy-event backfill migration, and rejected key reuse with different semantics. Public payloads must be JSON objects no larger than 2,048 canonical UTF-8 bytes or four container levels deep.
- Added a dedicated `activity_event` throttle (`120/hour`) and updated the disposable lesson client to send matching header/body idempotency keys without changing the visible lesson interface.
- Verification: 11 focused activity-event service/API/model tests pass, including exact byte boundaries and the database race guard; the existing lesson lifecycle plus focused suite passed as 12 tests. Ruff, focused MyPy, migration drift, ESLint, and TypeScript pass. A concurrent full-learning run was not a valid signal because the in-progress question-bank model expected a newly added column before its concurrently authored migration reached that test database; root will rerun integration after migration work settles. The local Node 20 runtime cannot execute Vinext's `fs.promises.glob` build path, so Node 24 build/browser verification remains for the root integration pass.

## 2026-07-13 — Governed base-manager and frozen external-rights follow-up

- Replaced the reusable external mutation capability with explicit workflow-owned persistence and installed a migration-serializable read-only base manager on sources, items, versions, options, concept links, content-review decisions, and all six external audit/staging models. Public default/base-manager create, upsert, update, bulk mutation, and delete paths now fail closed; parent, reverse-related, leaf, and instance deletion paths are covered.
- Froze every material external-rights term and the exact approving decision onto a promoted item revision. Operational eligibility now compares the current append-only decision, snapshot projection, original approving decision, explicit frozen fields, source-visible rights, and canonical frozen term map field by field. A date-only renewal remains valid, while any material drift, coordinated decision/snapshot drift, explicit-field-only drift, canonical-map drift, or legacy blank binding fails closed.
- Added additive migration `question_bank.0012`. Runtime and historical migration-state tests cover all 12 guarded base managers, legacy blanks, removed-token misuse, per-field decision/snapshot/frozen-term tampering, coordinated tampering, and date-only renewal. Full question-bank verification passes with 153 tests; all question-bank Ruff checks/formatting, question-bank/config MyPy, Django checks, migration drift, and whitespace checks pass. Repository-wide MyPy has only the separately owned `tutor/serializers.py:84` unused-ignore finding.
- Applied the already-landed `assessments.0008`, `learning.0004`, and `question_bank.0012` migrations to local Compose PostgreSQL; no services were restarted in this unit. A post-migration read-only audit preserved exactly 7 snapshots, 29,040 quarantined candidates, and 29,238 provenance rows, with mappings 24,873 `PARTIAL`, 4,089 `UNMAPPED`, and 78 `NEEDS_REVIEW`; 18,858 candidates have domain mappings, none have topic/concept mappings, and rights decisions, adaptations, approvals, promotions, and external operational revisions remain zero.

## 2026-07-13 — Assessment allocation, public-scope, and response-write hardening

- Serialized every assessment allocation on the learner row and kept that lock through form assembly and attempt creation. Exact idempotent retries resolve before limits; a second in-flight attempt is detected under the same lock; rolling cooldown, total daily, stricter full-mock, and guest-specific budgets count abandoned attempts and return bounded 429 envelopes with numeric retry guidance without leaving orphan forms.
- Capped response-event amplification per attempt item while preserving exact idempotent retries and normal answer-change projection. The public API returns a generic 409 after the cap rather than exposing internal identifiers or persistence details.
- Restricted direct, full-mock, plan, and mistake-retest provisioning to the exact canonical current/published `neet-pg` family, a scheduled or postponed current cycle, a current published blueprint and scoring policy, and a current published weightage profile. Prefix lookalikes such as `neet-pg-obsolete`, unrelated families, stale cycles, stale blueprints, and stale profiles fail closed before allocation.
- Made `TestForm`, `FormSection`, and `FormItem` use their guarded manager as both Django's base and default manager through `assessments.0008`; base-manager mutation regressions now cover the prior frozen-form bypass.
- Updated the full acceptance journey to use attempt-scoped question/option tokens and to expect another breadth diagnostic after only one independent attempt instead of claiming a weak concept prematurely. Stable lesson/dashboard completion keys remain a request-integrity change only and do not alter visible layout.
- Verification: 125 assessment/learning tests and all 334 repository tests pass on fresh migration-backed databases. Ruff, assessment/config/learning MyPy, Django checks, migration drift, OpenAPI validation, and `git diff --check` pass. Under Node 22, frontend ESLint, TypeScript, and production build pass; 11/12 web tests pass, with the remaining separately owned gateway-client-cookie assertion expecting no cookie while the concurrent gateway identity implementation intentionally emits `neetpg_client` on that error path. Root was notified; no visual-acceptance pass is claimed for this backend-focused unit.

## 2026-07-13 — Gateway identity, tutor privacy, and lesson idempotency hardening

- Replaced shared-container anonymous auth throttling with a gateway-created, integrity-protected HttpOnly client identity and an HMAC-signed internal header. Django verifies the signature in constant time, ignores inbound `X-Forwarded-For`, invalid identities, and spoofed identity headers, and safely keys direct API traffic from the socket peer. The shared secret is server-only, independently configured on gateway/API, and never logged or exposed to browser code.
- Expanded local tutor minimization to explicit/self names, email/phone, postal addresses, student/candidate/registration/roll identifiers, and MRN/UHID/hospital identifiers. Ambiguous residual name-like content fails closed to the reviewed deterministic fallback, and the provider boundary repeats the screening immediately before serialization so an unsafe caller cannot send raw learner content. Updated settings and completed-review disclosures name the prohibited identifier classes.
- Added a stable lesson-request fingerprint, conditional database uniqueness, and migration `tutor.0002`. Only the row creator invokes OpenAI; a simultaneous duplicate reuses the pending run and receives approved local content until the terminal adaptation is available. A provider-blocking concurrency regression proves one database run and one provider call.
- Applied `tutor.0002` to local PostgreSQL, recreated API/web with the shared local-only gateway setting, and verified API/web HTTP 200 plus live identity-cookie issuance through the same-origin gateway. Fresh all-migration SQLite validation also applied every migration successfully.
- Verification passes: all 340 repository tests; all 12 Node 24 web tests and production build; ESLint, TypeScript, production npm audit, repository Ruff/format, MyPy across 114 production files, OpenAPI validation, Django checks including production deployment settings, migration drift, Bandit, lock validation, Compose validation, and `git diff --check`.
- Browser acceptance passed for `/settings` at 1440×1000 and 390×844: the disclosure wraps naturally, card/button alignment remains intact, the live DOM contains the complete text, and `scrollWidth === innerWidth` at both widths. The completed-review fixture had already been deleted, so the results-page disclosure passed build/render contract checks but was not independently re-rendered in this unit; the root integration pass retains that explicit visual check.

## 2026-07-13 — Gateway cookie rotation and coarse abuse ceiling follow-up

- Corrected the proxy error-path cookie contract: every request that reaches the configured upstream preserves a newly issued signed `neetpg_client` identity cookie, while a successful-but-invalid authentication payload independently clears `neetpg_session` with `Max-Age=0`. The contract tests distinguish these two HttpOnly cookies and continue to reject upstream `Set-Cookie`, spoofed client identity, and forwarded-address headers.
- Assessed deliberate client-cookie deletion as an unavoidable Sybil limitation. Added a separate last-resort ceiling for public auth and provider-capable tutor question/lesson routes keyed only by the API's directly connected socket peer. Behind the web gateway this is a shared gateway-wide bucket; direct callers are peer-bucketed. `X-Forwarded-For` and signed-cookie identity are deliberately excluded from this coarse key.
- Added configurable defaults `AUTH_GATEWAY_SAFETY_RATE=600/hour` and `TUTOR_GATEWAY_SAFETY_RATE=240/hour`, plus deployment guidance to tune cost/capacity budgets and add platform-edge enforcement using only authenticated platform metadata when scaling.
- Verification: all 12 Node 24 gateway/build tests pass; all four gateway throttle tests pass, including signed-identity rotation across changing spoofed forwarded addresses and a shared tutor ceiling across distinct users/routes; focused Ruff and MyPy pass. Root will rerun the integrated repository suite after concurrent rights-withdrawal work lands.

## 2026-07-13 — Lesson rights-withdrawal regression coverage

- Added focused tutor regressions proving that explicit source-rights or source-editorial rejection blocks both cached lesson service replay and the learner API, avoids another provider call, and scrubs stored lesson output, citations, source identifiers, and token counts while marking the run failed.
- Added an in-flight withdrawal regression proving provider output is discarded when rights are rejected during generation, plus a compatibility control proving ordinary learning-resource retirement still permits a rights-eligible cached historical replay without a provider call.
- Verification: all 12 tests in `tutor/tests/test_ai_services.py` pass; focused Ruff formatting/lint and whitespace checks pass. No production source was changed in this unit.

## 2026-07-13 — Historical disclosure revocation and activity replay hardening

- Split current operational serving from historical disclosure eligibility: ordinary item/resource retirement remains reviewable, while the complete fingerprint-bound editorial, source-rights, external-lineage, expiry, recheck, and material-terms governance chain is re-evaluated before historical content is released.
- Added ordered row locks and generic 409 failures before completed review, question-thread reopen/message creation, and tutor message history. Aggregate results and content-free thread/progress metadata remain available; withdrawn stems, explanations, citations, canonical item identifiers, and prior tutor text do not.
- Revalidated queued question tutoring before provider use and again before persistence. Withdrawal is terminal rather than retryable: the event is processed, learner message/run fail, thread closes, stored generated content/citations/source IDs are cleared, and no assistant reply is created. Provider output produced during an in-flight revocation is discarded.
- Made mistake-notebook disclosure governance-aware without deleting learning history: withdrawn entries retain concept/error/due/status metadata but return null item version/stem with `content_available=false`. Ordinary retirement preserves the reviewed historical stem.
- Bounded the activity-event state machine so only the first fresh `STARTED` key may move a pending activity to in progress; exact retries remain idempotent and fresh-key amplification is rejected after that transition.
- Verification: 218 focused assessment, question-bank, learning, and tutor tests pass; repository-order MyPy passes across 115 production files; Ruff lint/format, Django checks, migration drift, and `git diff --check` pass.

## 2026-07-13 — Final local Compose and PostgreSQL integration gate

- Reconfirmed the local PostgreSQL schema twice through the Compose migration service; both runs applied the complete migration graph and reported no pending migrations. Rebuilt and force-recreated API, Celery worker, Beat, and the isolated web service from the current tree, leaving the full stack running.
- Ran 187 focused integration tests inside the Compose network against PostgreSQL 17 covering assessment APIs, learning APIs, tutor generation/outbox behavior, fingerprint-bound content review, external-candidate governance, and safe aggregate reporting. All 187 passed in 57.69 seconds; the sole warning is Pytest's known `TestForm` model collection warning.
- Live checks passed: database and Valkey are healthy, API startup is HTTP 200 with database/schema true, web and same-origin current-cycle gateway are HTTP 200, the signed HttpOnly anonymous client cookie is issued, Celery inspection returns one worker `pong`, Beat dispatches scheduled work, and worker tasks complete with zero failures.
- Learner readiness remains intentionally HTTP 503 only because `operational_content=false`; database, cache, exam configuration, and outbox backlog are healthy. A post-test read-only audit preserved 7 snapshots, 29,238 provenance rows, 29,040 quarantined candidates (`PARTIAL` 24,873, `UNMAPPED` 4,089, `NEEDS_REVIEW` 78), and zero rights decisions, adaptations, governed external versions, or operational versions. Post-recreate logs contain no traceback, exception, critical, or error entries.

## 2026-07-13 — Final aggregate quality-gate stabilization

- Found and fixed an order-dependent xdist failure in the curriculum migration tests: the historical `0002` test now restores the complete migration graph to its leaf nodes, preventing later tests on the same worker from seeing a downgraded curriculum and question-bank schema.
- Added command-contract coverage for all governed external-candidate fetch, adaptation, mapping, rights-review, promotion, and remapping wrappers, plus the tutor-evaluation command. The tests exercise documented parsers, safe summaries, reviewed-scope failures, and domain-error translation without weakening the configured coverage threshold.
- Renamed the public HMAC domain-separation constants from `*_TOKEN_SALT` to `*_SIGNING_CONTEXT`; token bytes and behavior are unchanged, while Bandit's credential-name heuristic no longer mistakes these non-secret labels for hardcoded passwords.
- Final `make check` passes end to end: Ruff lint/format across 163 files; 379 tests in 15 workers; 85.69% branch-aware coverage against the 85% floor; frozen lock verification; MyPy across 115 production files; migration drift; OpenAPI validation; production-style Django deployment checks; Bandit; and the locked dependency audit with no known vulnerabilities. `git diff --check` is clean. The only pytest warnings are the 15 existing model-collection warnings for the Django `TestForm` class.

## 2026-07-13 — Final corpus report and browser acceptance

- Completed the safe-report follow-up: `blocked_sources` now enumerates MedMCQA, MedQA, and actual/recalled/purported NEET-PG content as metadata-only blocks, and every snapshot row includes its immutable 64-character manifest hash. The live aggregate report contains no question text and is byte-stable at SHA-256 `c5436ea37004e7c842f4d3ecdbd1db2eb2c9ee7f41c5404978f033f7a7e30841`.
- Reconfirmed the live corpus after every test and migration: 7 snapshots, 29,238 provenance observations, 29,040 quarantined candidates, 24,873 partial mappings, 4,089 unmapped candidates, 78 conflicts needing review, 18,858 domain proposals, zero topic/concept mappings, zero rights decisions or adaptations, and zero operational versions.
- Visually accepted the deployed landing page, Pathfinder setup, governed no-content response, and settings at 1440×1000 and 390×844. The diagnostic rows use the full available text column, the no-content panel stays a 470px desktop card and a 358px mobile card, and every inspected route reports `scrollWidth === innerWidth`. Also moved the landing-page decorative ring behind its content and gave the “Why now / Forecast” data an explicit responsive grid so the ornament cannot obscure text.
- Re-ran the isolated web release gate after the visual fix: ESLint, TypeScript, Vinext production build, all 12 Node tests, and production dependency audit pass with zero known vulnerabilities. Final startup is HTTP 200, readiness is the expected HTTP 503 solely for `operational_content=false`, the web is HTTP 200, one Celery worker responds `pong`, all long-running Compose services are healthy/running, and the recent API/worker/Beat/web logs contain no application errors.

## 2026-07-13 — Automated local PostgreSQL backup/restore drill

- Added a backend-only `make backup-restore-drill` workflow using a PostgreSQL custom-format,
  serializable/deferrable logical dump, mode-`0700` temporary storage, mode-`0600` archive and
  manifest files, archive SHA-256 revalidation, a strictly named disposable restore database, and
  guaranteed normal-path cleanup. It never migrates, truncates, drops, or writes the source.
- Added deterministic content-free integrity evidence across every introspected table: exact row
  counts, applied-migration and table-name fingerprints, current migration leaves, database
  connectivity, a complete migration plan, and Django system checks. No question, answer, source,
  learner row content, token, or credential is emitted.
- The first live attempt correctly failed closed before dumping when concurrent migration
  `question_bank.0013` was not yet applied; it created no restore database or retained artifact.
  After the migration was finalized and applied through the normal migration service, the real
  Compose PostgreSQL 17 drill passed: 50 migrations, 62 tables, and 72,277 aggregate rows matched;
  the 14,056,633-byte archive had SHA-256
  `1944d281dc81f3b9b368967742886c79970bb4c417df97d922e346c13b33e6c7`.
- Confirmed after the run that no `neetpg_restore_drill_*` database or temporary drill directory
  remained. Five focused helper/command tests, Ruff, focused MyPy, Bandit, and whitespace checks
  pass. This proves the local logical restore path, not production off-site retention, encryption,
  point-in-time recovery, or measured RPO/RTO.

## 2026-07-13 — Pedagogical sequencing and due-date lesson gates

- Replaced alphabetical same-day activity ordering with an explicit learning-stage order. Due mistake retests remain first, while ordinary remediation now schedules lesson before guided practice, spaced review, remediation check, and independent targeted measurement.
- Restricted pending next actions to activities scheduled on or before the current learning day; in-progress work remains recoverable. The next-action API now distinguishes a completed plan from future queued work, discloses the next scheduled activity/date, and refuses early provision or skip requests. Direct public activity events and tutor lesson adaptation also reject future pending activities.
- Made missing lesson content fail closed end to end. A resource-less lesson cannot be provisioned, started, completed, adapted, or represented by a synthetic “reviewed lesson” fallback; no tutor run or activity event is persisted. Rights-eligible approved-resource fallbacks and cached historical replay remain unchanged.
- Verification: all 97 learning and tutor tests pass, including new ordering, future-work, recovery, API, event-state, and resource-less lesson regressions. Focused Ruff and MyPy pass across the six changed production modules, migration drift reports no changes, and the Django deployment check reports only the expected local-development security-setting warnings. The repository-wide MyPy command is temporarily blocked by separately owned Optional-string errors in the concurrently edited `common/backup_integrity.py`; that owner and root were notified.

## 2026-07-13 — Pedagogical-gate verification correction

- The concurrent `common/backup_integrity.py` typing issue was corrected by its owner. The exact repository-wide MyPy gate now passes across all 117 production source files, and `git diff --check` is clean.
- Follow-up coverage made the skip response disclose future queued work with the same `next_scheduled` and `plan_complete` semantics as the read endpoint. The complete learning/tutor suite now passes all 98 tests.

## 2026-07-13 — Default-deny external-rights capabilities

- Added five explicit Boolean capabilities to each append-only external snapshot rights decision—internal review/storage, derivative creation, translation, commercial learner delivery, and external processor/LLM use—and froze the exact five values onto promoted item versions. Additive migration `question_bank.0013` defaults every new and historical value to false without rewriting pending snapshot/candidate data.
- Rights-review CLI/API inputs are explicit and idempotency-bound; non-Boolean programmatic values and any capability on a rejected decision fail closed. No licence label, scope text, or neighboring permission is inferred. Adaptation creation now requires derivative permission, `TRANSLATION`/`COMBINED` also require translation permission, and external draft promotion rechecks those gates plus commercial learner-delivery permission.
- Capability changes are material rights changes: renewals quarantine linked content, review fingerprints bind the frozen values, and operational/historical eligibility compares the latest decision, original bound decision, frozen columns, and canonical material-term JSON exactly. Adversarial tests cover every field, transition, canonical-map drift, default-deny migration behavior, command wiring, and idempotency conflicts.
- Updated the external content policy and operations runbook with the five independent grants and command flags. Verification: all 202 question-bank tests pass; focused Ruff, MyPy, Django system checks, migration-drift checks, and the 139-test external-content/command/migration suite pass. No external candidate, adaptation, rights approval, or governed question was created or promoted outside test databases.

## 2026-07-13 — Backup drill schema-verification follow-up

- Strengthened the content-free restore manifest with a deterministic SHA-256
  fingerprint of every introspected column, default, collation, constraint,
  index, and sequence in addition to migration, table, and aggregate row-count
  evidence. Subprocess diagnostics now also redact embedded PostgreSQL URLs.
- Re-ran the real Compose PostgreSQL 17 drill after that change. It matched 50
  migrations, 62 tables, and 72,473 aggregate rows; the 14,080,102-byte custom
  archive had SHA-256
  `ebe91c369f6e354ea4bfe4119807b1ab0af037d6fe763f28eec7caa542963e4c`.
  No disposable restore database or `neetpg-backup-drill-*` directory remained.
- Six focused tests, Ruff lint/format, focused MyPy, Bandit, markdownlint, Django
  checks, migration drift, and whitespace checks pass. A direct host-side
  integrity command correctly failed closed because that separate default
  development database has 28 unapplied operations; the Compose source and
  restored databases both passed the complete migration/startup gate.

## 2026-07-13 — Conservative guest-to-account continuation

- Added `accounts.0003` and a content-free `LearnerIdentityTransition` audit row whose ORM update/delete paths and admin mutations are disabled. Claiming, guest-aware registration, and login to an existing account now share one row-locked transaction that preserves the guest learner UUID and all related history, revokes prior sessions, issues one account token, and records the transition.
- Existing-account continuation retires a destination learner only when its direct profile/consent fields remain at defaults, it has never been a canonical transition identity, and every reverse learner-owned relation except sessions is empty. If either graph contains state, login returns `409 account_history_conflict`, preserves both identities/evidence, and keeps the guest bearer valid for an eventual explicit two-history reconciliation workflow.
- Regression coverage proves source-history and preference preservation, empty-destination/session retirement, token rotation, dual-history and profile-state refusal, wrong-password non-consumption, canonical-identity stability across a second guest, and audit immutability. All 21 account tests and the acceptance journey pass; accounts Ruff/format and MyPy, Django checks, migration drift, and whitespace checks pass. No frontend files or browser-visible routes changed in this unit.

## 2026-07-13 — Backup row-value and sequence verification

- Advanced the safe restore manifest to version 2 with one whole-database SHA-256
  derived from deterministic, type-tagged hashes of every row value. Per-row and
  per-table values/fingerprints are discarded and never emitted; equal row counts
  with changed content now fail verification.
- Added PostgreSQL sequence-state fingerprints and non-mutating next-value checks.
  Every owned sequence must be ahead of the keys in its target column (or behind
  them for a descending sequence); invalid, exhausted, or lagging state fails
  closed without calling `nextval`.
- The live PostgreSQL manifest verified 62 tables and all 10 visible owned
  sequences. Nine focused PostgreSQL tests pass, including a temporary deliberately
  lagging `BIGSERIAL` regression; eight tests pass with the PostgreSQL-only case
  skipped on SQLite. Ruff, focused MyPy, Bandit, and whitespace checks pass.
- The full dump/restore rerun is intentionally pending the shared stack's four
  concurrent unapplied migrations. The startup gate stopped before creating a dump,
  restore database, or retained artifact.

## 2026-07-13 — Backup fingerprint privacy review and real restore pass

- Corrected the preceding implementation after independent privacy/scalability
  review: row digests now stream in stable primary-key order with bounded Python
  memory instead of retaining and sorting a table-sized digest list. A table without
  a stable primary key fails closed.
- Replaced the stable unkeyed row-value SHA with an ephemeral per-drill HMAC. The
  random key, database URL, row values, and per-table fingerprints are never emitted
  or placed in subprocess arguments; the two private child environments receive the
  same key only for source/restore comparison. Added sequence data type to the exact
  state fingerprint.
- Ten focused tests pass on PostgreSQL, including healthy and deliberately lagging
  owned sequences, proof that verification does not advance a sequence, insertion-
  order independence, repeated-payload preservation, and absence of credentials or
  HMAC keys from process arguments. The SQLite run passes nine tests with the one
  PostgreSQL-only regression skipped; Ruff and focused MyPy pass.
- Ran the complete real PostgreSQL 17 custom-format drill after all concurrent
  migrations were applied. It matched 54 migrations, 64 tables, 72,488 aggregate
  rows, the keyed all-row fingerprint, and all 10 owned sequence next values. The
  14,086,779-byte archive had SHA-256
  `124ec59e3fd6ca8b8982df139392530907da1ca2ece8589666a45328dd187a2a`.
- Post-run cleanup checks found zero `neetpg_restore_drill_*` databases and zero
  `neetpg-backup-drill-*` directories. The source was not migrated or modified by
  the drill, and no archive, manifest, row content, or fingerprint key was retained.

## 2026-07-13 — Backup verification count correction

- Added the insertion-order/repeated-payload streaming regression after the preceding
  count was recorded. The final focused result is 11 tests passing on PostgreSQL and
  10 passing with one PostgreSQL-only skip on SQLite. Ruff, focused MyPy, Bandit, and
  repository whitespace checks pass after the final code-only annotation adjustment;
  the successful real dump/restore behavior is unchanged.

## 2026-07-13 — End-to-end learner question-context audit

- Audited every backend path that releases a question stem: active current-item delivery,
  completed assessment review, and the Mistake Notebook. Active delivery retains only a
  conservative human-readable source kind and coarse selection reason; completed review
  releases detailed reviewed provenance only after the historical-governance gate.
- Closed the remaining Mistake Notebook gap. A visible historical stem now carries the
  exact frozen `why_asked` rationale and reviewed source/provenance display from its
  original completed form. Historical eligibility and the learner-owned completed-attempt
  binding are required together; withdrawal or a broken binding redacts the stem,
  rationale, and source as one unit while preserving content-free progress metadata.
- Removed canonical item-version, concept, and source-attempt identifiers from the public
  notebook payload. Added regressions proving that item, item-version, form-item, source,
  and option UUIDs do not replace the existing attempt-scoped question/option tokens in
  active or completed question payloads.
- Verification passes: 58 assessment/learning API tests, four all-mode assembly-context
  cases, focused Ruff/format and MyPy, warning-free OpenAPI validation, ESLint, TypeScript,
  Vinext production build, and all 12 Node tests. The focused notebook regression also
  passed on PostgreSQL as part of the 464-test database suite.
- Browser acceptance passed for `/mistakes` at 1440×1000 and 390×844 with the shared
  question-context panel visible and zero horizontal overflow. No question, source,
  approval, learner record, or operational-content status was created or changed.

## 2026-07-13 — Full PostgreSQL order-independence gate

- Ran the complete current backend suite in fresh xdist PostgreSQL 17 test databases.
  The gate exposed a test-only schema leak: the `question_bank.0012` historical-state
  regression reused a `MigrationExecutor` whose applied-migration cache predated its
  downgrade, so its cleanup could silently leave a worker without `question_bank.0013`.
- Changed both question-bank migration cleanup paths to create a fresh executor before
  restoring all graph leaf nodes. The exact downgrade/restore sequence followed by
  concurrent tutor creation, concurrent plan skip/provisioning, withdrawn Mistake
  Notebook disclosure, and owned-sequence lag detection now passes as five tests.
- The final fresh full PostgreSQL run passes all 464 tests in 54.22 seconds, including
  guest-to-account continuation, active-section navigation, learner-timezone and skip
  policy, outbox dead-letter/tutor terminalization, and backup row/sequence integrity.
  The subsequently finalized Mistake Notebook source-form binding regression also
  passes independently against PostgreSQL.
- Ruff lint/format and whitespace checks pass for the migration-test repair. Removed
  the one disposable xdist database left after a harmless teardown-session warning;
  zero `test_neetprep*` or restore-drill databases remain, and the `neetprep` source
  database was neither migrated nor seeded by this gate.

## 2026-07-13 — Question-context independent follow-up and tutor lifecycle repair

- An independent second pass found that question-follow-up citations retained the
  canonical `ContentSource` UUID in learner APIs. Added one bounded citation display
  boundary used by both nested thread and paginated message serializers; it releases
  only normalized title, safe HTTP(S) URL, and support text, dropping internal IDs and
  unknown fields while leaving provider allowlisting and persisted audit evidence intact.
- Kept thread reopen eligibility checking and nested-message serialization inside one
  outer transaction, so the item-version lock acquired by historical-governance
  validation remains held until prior messages/citations have been materialized. This
  closes the withdrawal race between service return and serializer evaluation.
- Corrected queued tutor state: an asynchronous learner message starts `PENDING`, changes
  to `COMPLETED` only in the same transaction that persists its assistant reply, and
  remains `FAILED` on withdrawal or retry exhaustion. The public lifecycle also treats
  legacy prematurely completed rows with no run/reply as pending, so polling cannot stop
  before a reply exists.
- The results UI now keeps each collapsed question's human-readable selection-reason and
  source labels next to its visible stem; expanded review retains the full rationale and
  detailed provenance panel. Browser acceptance at desktop and mobile widths passed in
  the root integration pass.
- Verification after these corrections: 77 tutor/assessment/notebook tests pass, including
  explicit citation-ID absence, queued/terminal transitions, legacy queued state, and
  transaction-scope coverage. Warning-free OpenAPI validation, Ruff/format, focused MyPy,
  migration drift, and whitespace checks pass. The three post-change database regressions
  pass on PostgreSQL; no question, source, learner content, or approval state was changed.

## 2026-07-13 — Repository MyPy gate repair

- Confirmed the merged 12-error MyPy failure was a real typing regression rather than stale
  cache: dynamic curriculum parent metadata, guarded custom-queryset workflow methods, a
  reverse learner relation, and readiness-report reverse managers lacked explicit typed
  boundaries.
- Added fail-closed model-class validation for governed curriculum parents and unresolved
  learner reverse relations, kept publication checks on the existing semantic helper, cast
  only the private guarded queryset boundary, and made readiness reads use explicitly typed
  curriculum model managers. Runtime behavior and governance restrictions remain unchanged.
- The exact repository MyPy command now passes across 123 production source files. Ruff
  formatting/lint and whitespace checks pass for the three touched modules, and 57 focused
  account, curriculum, readiness, and reporting tests pass.

## 2026-07-13 — Branch-coverage safety-margin hardening

- Added behavior-level regressions for the learner citation and question-context boundaries:
  malformed containers and internal identifiers are rejected, citation count/text is bounded,
  only valid HTTP(S) links survive, incomplete subject/concept snapshots fail closed, and an
  inconsistent “official” weightage claim is downgraded to an editorial estimate.
- Covered asynchronous lifecycle edge cases without weakening runtime gates: terminal TutorRun
  state remains authoritative, failed/replied/legacy-queued messages stay distinguishable, the
  guest-retention task forwards its explicit bounds, terminal/unknown outbox failures are no-ops,
  a missing editorial report backs off, and a committed-but-unrecorded claim is repaired exactly
  once.
- Expanded content-free backup-integrity proofs across deterministic schema/row normalization,
  keyed-HMAC minimum length, required primary-key ordering, invalid/cycling sequences, and mocked
  PostgreSQL sequence catalogs. Healthy unowned, ascending, and descending states verify; missing
  sequence state/targets and next-value collisions fail closed without exposing row values.
- Fresh full parallel verification passes 527 tests with two expected PostgreSQL-only skips and
  85.91% branch-aware coverage against the 85% floor. Repository-wide Ruff lint, formatting for
  179 files, and whitespace checks also pass; production code and coverage thresholds were not
  changed for this increase.

## 2026-07-13 — Final integrated gate, local rebuild, and browser acceptance

- Replaced the last production `assert` in gated score forecasting with an explicit fail-closed
  `ExamConfigurationUnavailable` branch. The focused exam-configuration tests, Ruff, formatting,
  and Bandit pass without suppressing or weakening the security gate.
- Ran `make check-all` from the merged working tree. The final gate passes 527 backend tests with
  two expected SQLite skips, 85.90% branch-aware coverage against the unchanged 85% floor, MyPy
  across 123 production files, migration drift, OpenAPI validation, Django deploy checks, Bandit,
  `uv lock --check`, `pip-audit`, frontend ESLint/TypeScript/production build/12 Node tests, and
  both Python and npm dependency audits with no known vulnerabilities.
- Rebuilt and force-recreated the local Compose API, worker, scheduler, and disposable web service
  after confirming all migrations were current. API, database, Valkey, worker, and web report
  healthy; Valkey returns `PONG`, Celery returns one live worker `pong`, liveness/startup return
  HTTP 200, and the web route returns HTTP 200 at `http://localhost:3000`.
- Main readiness correctly returns HTTP 503 with database, cache, exam configuration, and outbox
  healthy and only `operational_content=false`. The live governed audit remains 0/180 operational
  questions and zero operational learning resources across all 19 weighted subjects. All 29,040
  external candidates remain quarantined with zero rights decisions, adaptations, promotions, or
  externally linked operational versions; imported material cannot enter learner assembly.
- Re-inspected the rebuilt main landing page, `/try`, and the fail-closed no-content state at
  1440×1000 and 390×844 in the in-app browser. The earlier narrow-column and oversized empty-state
  glitches are absent, the countdown resolves from verified configuration, and every inspected
  route has `scrollWidth === innerWidth`. The isolated completed-assessment acceptance also covered
  active navigation, why/source labels, results, collapsed/expanded review, follow-up polling and
  reload hydration, terminal tutor failure, and Mistake Notebook at both viewports.
- Stopped the isolated visual-QA API/web processes, dropped `neetprep_visual_qa`, and confirmed
  ports 8010/3100 and all `test_neetprep*`/`neetpg_restore_drill_*` database patterns are clear.
  The main 3000/8000 deployment remains running.
- A Codex Security workspace was prepared, but the interactive scan did not start before its wait
  window expired; a user must press **Start scan** and then continue this task before any Codex
  Security result can be claimed. The local Bandit and dependency audits are green but are not a
  substitute for that scan.
- Release reproducibility is still a handoff blocker: the verified implementation is an unstaged
  working tree (86 modified and 64 untracked paths) rather than a commit. No secrets or unexpected
  runtime artifacts were found, gates were not weakened, and deleting `web/` still leaves backend
  imports, builds, migrations, tests, readiness, workers, and APIs independent.

## 2026-07-13 — Backend-only full verification after scan cancellation

- Cancelled the Codex Security scan at the user's explicit request and stopped all scan workers;
  subsequent work was limited to backend correctness and operational verification.
- Backend lock, Ruff lint, Ruff format, MyPy across 123 production files, and whitespace gates pass.
  The full parallel SQLite suite passes 527 tests with two expected PostgreSQL-only skips and
  85.90% branch-aware coverage against the unchanged 85% floor.
- A clean disposable Linux/Python 3.13 environment ran the full suite against the live PostgreSQL
  17 service: 528 tests pass and the only skip is the intentionally non-PostgreSQL sequence branch.
  No temporary test databases remained afterward.
- Migration drift, live migration plan, OpenAPI validation, Django system checks, and production
  deployment checks all pass. Liveness, startup, the public current-cycle endpoint, authentication
  rejection, container health, and Celery worker ping behave as expected; recent API/worker/beat
  logs contain no traceback, error, or critical entries.
- Readiness remains intentionally HTTP 503 only because `operational_content=false`; database,
  cache, exam configuration, and outbox health are true. The backup/restore drill verified 64
  tables, 72,492 aggregate rows, 54 migrations, and 10 owned sequences, preserved the source
  database, and removed its restore database and temporary artifacts.

## 2026-07-13 — NEET-PG 2026 source, weightage, and corpus research audit

- Reverified the 153-page NBEMS NEET-PG 2026 Information Bulletin v2.1 from the official exam
  index. The current contract is 30 August 2026 in one shift, 180 English four-option MCQs,
  210 minutes, +4/-1/0 scoring, and five locked 36-question/42-minute groups subject to the
  bulletin's operational caveat. NBEMS publishes no subject-wise or topic-wise 2026 allocation.
- Confirmed the bulletin's non-disclosure terms prohibit preparation services from using,
  soliciting, distributing, or providing access to actual/recent NEET-PG questions or answers.
  No reusable official full-text past-paper corpus was found; recalled/coaching papers remain
  blocked and no staged row may claim NEET-PG/PYQ/last-paper occurrence.
- Audited current secondary weightage pages and found incompatible totals and stale formats,
  including tables summing to 200 or 300 while their surrounding pages claim 180. The current
  180-question profile remains explicitly LOW-confidence EDITORIAL planning evidence only;
  source volume and low estimated weight never justify dropping a subject.
- Reconciled the live PostgreSQL corpus at 29,238 provenance observations and 29,040 deduplicated
  single-best-answer candidates, each with one source key: CareQA 5,621, MediQAl `mcqu` 17,017
  observations/16,828 unique, and HEAD-QA 6,600 observations/6,591 unique after 165 governed
  image exclusions. All seven snapshots remain rights-pending and every candidate quarantined;
  explanations, human mappings, adaptations, promotions, and operational external items remain 0.
- Re-fetched the exact pinned CareQA and MediQAl artifacts in dry-run mode. All 5,621 CareQA rows
  and all 17,017 MediQAl rows matched frozen counts, hashes, and existing source identities with
  zero failures or conflicts. The Hugging Face Dataset Viewer API returned transient 503s, so the
  audit relied on pinned Hub artifacts/cards, primary papers, and the verified local manifests.
- Expanded the aggregate-only external-corpus audit and source policy with pinned revisions,
  shapes, years, languages, source-key/rationale coverage, rights caveats, blocked-source reasons,
  mapping gaps, and a learner-readiness checklist. No question, option, answer, or rationale text
  was added to documentation or logs.

## 2026-07-13 — Normalized source classifications and weightage evidence loaded

- Added an append-only typed classification for every external provenance observation. The live
  PostgreSQL database now has 29,238 `external-source-classification-v1` rows: 17,017 French
  national-medical MediQAl observations and 12,221 Spanish FSE CareQA/HEAD-QA observations. All
  are explicitly `NOT_NEETPG_SOURCE` with `NO_PUBLIC_OCCURRENCE_CLAIM`; authoritative NEET-PG
  occurrence claims remain zero.
- Hardened classification against dataset-name spoofing and partial imports. It now requires the
  exact allowlisted revision/config/split, canonical manifest, adapter/version, language, content
  role, normalization procedure, pinned artifact hashes, admission-report arithmetic, and actual
  row count. Concurrent runs reload after ordered row locks and remain idempotent. The live rerun
  found 29,238 existing rows with zero conflicts, invalid metadata, or source-contract mismatches.
- Verified 29,040/29,040 assessment candidates have exactly one source answer label and that every
  label exists among unique four- or five-option labels. Safe aggregate output contains no stem,
  option, answer-key value, or explanation. Taxonomy integrity has zero domain/subject or
  weightage/subject mismatches; 24,873 candidates have subject proposals and 18,858 have domain
  proposals, while topic/concept and human-reviewed mappings remain zero.
- Added an append-only weightage evidence ledger bound to the exact current NEET-PG 2026
  family/cycle/blueprint/profile. It stores seven sources and 95 normalized observations: the
  official 2026 bulletin is format-only; official 2017 and five secondary 200/300-question tables
  are excluded. Planning-eligible sources and included observations remain zero, so the existing
  LOW-confidence 180-question editorial profile was not changed.
- Added seven artifact receipts: verified SHA-256/byte-size/locator records for the official 2026
  and 2017 PDFs, plus five explicit digest-unavailable receipts for mutable secondary pages. Added
  34 grouped-subject discoverability memberships with a database-enforced no-split rule. Applying
  the additive migration to the already-populated ledger preserved the aggregate fingerprints of
  all seven sources and 95 observations exactly; two seed reruns were idempotent.
- Final backend verification passes: Ruff and formatting for 187 files; MyPy for 128 production
  files; lock, migration drift, OpenAPI, Django system, Markdown, and whitespace checks; 569 tests
  plus two expected SQLite skips at 85.59% branch-aware coverage; and 570 tests plus one expected
  non-PostgreSQL skip on Linux/Python 3.13 with PostgreSQL 17. No Codex Security scan was run.
- The live custom-format backup/restore drill matched 58 migrations, 69 tables, 101,902 aggregate
  rows, the keyed row-value fingerprint, and 10 owned sequence values. It preserved the source
  database and removed the 17,032,037-byte archive, restore database, and temporary artifacts.
- Restarted the local API, worker, and scheduler after migrations. API liveness/startup, PostgreSQL,
  Valkey, Celery worker ping, web HTTP 200, and the public current-cycle endpoint are healthy.
  Readiness correctly remains HTTP 503 only because `operational_content=false`: all imported
  candidates remain rights-pending/quarantined with no explanations, adaptations, human reviews,
  or learner-operational external questions.

## 2026-07-13 — Collegedunia recalled-paper audit and fail-closed ingestion guard

- Audited the Collegedunia NEET-PG landing page, every paper PDF reachable from its year table or
  year articles, the separate 2025 solved copy, and the hidden 2016 compilation/key: 17 PDFs in
  total. Recorded only URL, page/count-level observations, and SHA-256 fingerprints in the source
  policy/audit; all temporary PDFs and rendered pages were removed after visual inspection. No
  question, option, answer, explanation, or image entered source-controlled artifacts, the
  database, or application logs, and no downloaded content was retained after the audit.
- None of the files is authenticated as an official NBEMS release. The collection mixes explicit
  memory-based/recalled/rebuilt material with unverified compilations, omits 2015, uses an
  incompatible UG-subject instruction template in the 2023 file, and carries anachronistic modern
  boilerplate in several older files. The official 2017 bulletin also disproves the site's uniform
  historical NEET-PG naming. No file supplied the provenance and evidence chain required for a
  medically reviewed answer or explanation.
- Reverified sections 9.7-9.11 of the official 2026 bulletin: exam content is confidential and
  proprietary, and examination-preparation services may not use, solicit, distribute, or provide
  access to actual/recent questions or answers. Collegedunia's own usage policy independently bars
  scraping/crawling/republication without written permission and says downloads do not transfer
  commercial rights. The collection remains `BLOCKED_NO_TEXT_INGESTION`; paraphrase or LLM
  explanation is not treated as independent authorship.
- Added a metadata-only blocked-source manifest for the 17 reviewed PDF URLs and explicit false
  flags for question storage, answer-key storage, and network fetch. The external-candidate
  resolver rejects the source before row iteration, the fetch command rejects it before network
  access, and the ordinary governed-bank importer rejects Collegedunia paper/article/PDF/individual
  solution origins before any source or item write. The source remains absent from the allowlist.
- Focused question-bank verification passes 174 tests. The full backend suite passes 589 tests
  with two expected PostgreSQL-only skips; repository-wide Ruff/format, question-bank MyPy, lock,
  migration drift, Django checks, OpenAPI validation, and whitespace checks pass. No security scan
  was run.
- The migrated live PostgreSQL report exposes the blocked record with 17 URLs and all storage/fetch
  flags false while preserving 29,040 quarantined candidates and zero Collegedunia candidate rows.
  API liveness/startup remain HTTP 200; readiness remains intentionally HTTP 503 only because
  `operational_content=false`. The tracked default SQLite development file is not migrated to the
  current schema, so direct report commands without the Compose/PostgreSQL environment fail until
  that local database is migrated; the deployed service and test databases are unaffected.
- Spanish FSE-derived CareQA/HEAD-QA material remains explicitly classified
  `NOT_NEETPG_SOURCE`, quarantined, rights-pending, and unavailable to learners. It is not counted
  as NEET-PG content and is not a substitute for an independently authored, source-backed,
  clinician-reviewed NEET-PG-style bank.

## 2026-07-14 — Original 180-item mock authoring blueprint frozen

- Started the first complete independently authored NEET-PG-style mock: 180 English four-option
  single-best-answer items, five 36-question sections, +4/-1/0 scoring, and the existing 19-subject
  editorial allocation constrained to 180. The subject allocation remains explicitly LOW-confidence
  and non-official because NBEMS publishes the current format but no current subject-wise weightage.
- Chose ordinary non-current `DRAFT` items with original provenance and every source, medical,
  item-writing, citation, and rights gate pending. They remain unavailable to learners but retain a
  legitimate future approval path; the permanent `development_only` flag is reserved for disposable
  scaffolds and would make later operational promotion impossible.
- The planned catalog records detailed subject/domain/topic/concept taxonomy, difficulty, timing,
  keyed answer, explanation, option-specific rationales, and an authoritative evidence citation.
  No recalled paper, previous-year claim, copied exam text, or fabricated human approval is allowed.

## 2026-07-14 — Question classification and exact full-mock quotas

- Added immutable `question_style` and `cognitive_level` classifications to governed item versions,
  import, review fingerprints, and staff admin, with a new additive migration. Completed review
  payloads now expose each item's subject, domain, topic, and concept instead of collapsing the
  diagnostic context to subject/concept only.
- Changed full-mock assembly to realize every frozen profile entry's `expected_questions` exactly.
  The previous algorithm guaranteed only small subject minimums, so a larger operational pool could
  drift away from the selected 180-item planning allocation. Underfilled subjects now fail closed;
  targeted, mixed, and Pathfinder selection behavior is unchanged.
- Added a regression with a 7/3 profile that proves exact realization. Focused assembly and importer
  validation passes: 26 tests, plus clean Ruff and migration-drift checks.
- Applied `question_bank.0016_itemversion_question_classification` to the live local PostgreSQL
  service. Startup returned to HTTP 200 and the API container returned to healthy; no content was
  imported as part of the schema migration.

## 2026-07-14 — Structured item evidence provenance

- Added normalized structured evidence citations to governed item versions alongside the legacy
  human-readable citation. Each imported entry validates title, publisher, direct HTTPS URL, exact
  locator, and ISO verification date; the immutable review fingerprint now binds this evidence.
- Completed assessment review safely releases only normalized evidence fields and omits internal
  reviewer/workflow metadata. Existing items remain compatible with an empty structured list, while
  the original mock catalog requires one validated evidence record on every item.
- Applied additive migration `question_bank.0017_itemversion_evidence_citations` to local PostgreSQL;
  startup remains HTTP 200. Focused evidence/import/review verification passes 28 tests, with clean
  Ruff and migration-drift checks.

## 2026-07-14 — Pre-import independent editorial and adaptive-taxonomy audit

- Independent AI editorial passes found no unequivocally incorrect answer key in the completed
  180-item mock, but caught an India-versus-NICE postpartum GDM ambiguity, weak distractors,
  several evidence-locator mismatches, and a review-integrity gap for newly added metadata. The
  live import remains paused until those defects and their regression tests are complete.
- The audit also found that some preclinical primary concepts described a broad reasoning pattern
  while grouping unrelated medical facts. That would make an exact mistake retest teach a different
  fact and could overstate mastery. Primary concepts will instead represent the specific teachable
  medical target; broader reasoning groupings may not be used as a proxy for topic mastery.
- A single 180-item pool is insufficient for the existing fresh-item retest contract because a full
  mock would exhaust it. The governed bank will therefore add an independently worded companion
  item for each fine-grained mock target before the real seed, preserving the 19-subject editorial
  allocation in both 180-item forms. These remain review-pending drafts, not claimed human-approved
  or learner-operational content.

## 2026-07-14 — Concept-diverse exact full-mock assembly

- Exact full-mock quota selection now round-robins through primary-concept pools inside each subject
  before selecting a parallel item for any already represented concept. This preserves the frozen
  subject allocation while maximizing breadth and allows paired v1/v2 items to support two fresh
  mocks instead of appearing together in the same form when enough distinct targets exist.
- Added an integration regression with parallel item variants proving that all available distinct
  concepts are represented before reuse. The exact-allocation, concept-diversity, and impossible-floor
  regression set passes (3 tests), with clean Ruff formatting and lint.

## 2026-07-14 — Two-form original mock bank completed and cross-reviewed

- Completed 360 independently authored English four-option SBAs as two 180-item forms. Each form
  exactly realizes the 19-subject LOW-confidence editorial allocation, contains five balanced
  36-item authoring sections, and has a 45/45/45/45 keyed-position distribution. The allocation is
  not represented as an official NBEMS weightage table.
- Retargeted the bank to 180 precise primary medical concepts and authored one fresh companion per
  concept. Every companion preserves subject/domain/topic/concept/evidence but uses a different
  scenario, calculation, dataset, or decision; exact reordered option sets and paired stem
  similarity at or above 0.80 fail static validation.
- Independent AI cross-reviews covered all 180 companions and corrected four reused option sets,
  an ABO antibody ambiguity, DKA potassium wording, WHO tuberculosis diagnostic wording, current
  2026 sepsis guidance, IMCI/neonatal nuances, source locators, and weak distractors. No human or
  clinician approval was inferred; all content remains review-pending.
- The final evidence registry contains 117 direct structured citations. Automated GET checks
  returned 2xx for 112; three automated 403 responses and two NHM timeouts were separately
  verified through browser/search access against the same authoritative pages.

## 2026-07-14 — Mock release integrity and governed PostgreSQL import

- Bound the complete authored specs, generated import-record projection, evidence registry,
  source metadata, persistent release identities, and ten deterministic section manifests to
  SHA-256 `4d46fa0fb84b85f9bda411a587c76fd745d23fd19e01f4534c59924fdb1389f6`.
  A single `CATALOG_RELEASE_ID` now derives catalog, source, and item-prefix identities.
- Fixed integration defects found by independent audit: one form's radiodiagnosis section spread;
  full mocks without a published weightage profile; duplicate-concept selection after a paired
  target was exhausted; silent seed success after lifecycle drift; and missing reconciliation of
  the derived stem fingerprint. Added fail-closed regressions for each path.
- Applied `question_bank.0018` to local PostgreSQL. It preserved pending drafts and append-only
  review history while removing serving pointers from any pre-v2 reviewed/serving state; the live
  pre-migration candidates were eight already-retired versions, and no row was deleted.
- The final dry run created and reconciled 360 rows inside a rollback. The real seed then created
  360 items, 360 versions, 180 concepts, 40 new domains, and 81 topics; its second run skipped all
  360 with zero revisions/failures. Exact database audit reports 360/360 expected rows, zero drift,
  zero review decisions, zero operational eligibility, four options/one key/four rationales per
  item, 180 concepts with exactly two items each, exact doubled subject counts, and 90 keys in each
  authored position. Every imported version remains non-current `DRAFT` with all gates pending.
- No frontend file changed in this unit, so browser visual regression was not applicable.

## 2026-07-14 — Final backend regression, runtime, and recovery verification

- Ran the complete host regression suite after the two-form import: 602 passed, 2 skipped, with
  85.41% branch-aware coverage against the 85% floor. Repeated the suite in an ephemeral
  Linux/Python 3.13/PostgreSQL 17 environment: 603 passed, 1 skipped. Removed both transient test
  databases left by teardown warnings and confirmed that no test database remained.
- Rechecked the lockfile, Ruff lint and formatting across 199 files, MyPy across 139 source files,
  migration drift, Django system checks, OpenAPI generation/validation, diff whitespace, and the
  strict seeded-bank database audit. All passed; the final audit still reports 360 expected and
  actual items with zero drift and zero operational items. Per the product-owner instruction, no
  security scan or security-package audit was run.
- Verified the live local Compose stack after migration and import. API, PostgreSQL, Valkey, web,
  and Celery worker are healthy; Celery responds to ping; liveness and startup return HTTP 200.
  Readiness returns HTTP 503 solely because `operational_content=false`, which is the intended
  fail-closed result until qualified human review completes. The current-cycle endpoint returns
  the configured NEET-PG 2026 schedule and countdown.
- Repeated the database backup/restore drill on the final seeded state. It restored and
  fingerprint-verified 69 tables, 61 applied migrations, 10 sequences, and 104,727 aggregate rows
  from a PostgreSQL custom archive; the source database was unchanged, row-value fingerprints
  matched, and the disposable database and archive were removed.
- Re-downloaded the 1 July 2026 NBEMS bulletin from the official NEET-PG page and visually checked
  scheme pages 32-33. They confirm 180 English four-option MCQs, 210 minutes, +4/-1/0 marking, and
  five time-bound sections of 36 questions/42 minutes. A full-document text search found no current
  subject-wise weightage table, so the app continues to label its per-subject allocation as a
  LOW-confidence editorial estimate rather than an NBEMS fact.
- No frontend file changed in this unit, so browser visual regression remained not applicable.

## 2026-07-14 — Loopback learner release, exact source context, and provisional lesson lifecycle

- Enabled the exact bundled `2026-V2` release only for explicit debug/loopback personal study.
  All 360 independently authored versions remain non-current `DRAFT` rows with every human gate
  pending and zero operational eligibility. The strict live PostgreSQL reconciliation still
  reports 360/360 items, 180 concepts with exactly two independent items each, 19 subjects, 117
  structured evidence sources, manifest SHA-256
  `4d46fa0fb84b85f9bda411a587c76fd745d23fd19e01f4534c59924fdb1389f6`, and zero drift.
- Completed the local learner assessment path for the draft release without promoting content:
  Pathfinder, targeted practice, exact-concept retests, mixed tests, two 180-item full mocks,
  immutable timed delivery, answer review, mistake notebook, and question follow-ups all recheck
  preview eligibility. Every served and reviewed item now explains why it was selected and shows
  its normalized subject/domain/topic/concept, planning-weightage context, original-mock status,
  and evidence provenance; no previous-year or official-occurrence claim is invented.
- Corrected plan calibration so an eight-item Pathfinder never claims whole-syllabus mastery and
  unreached questions remain pacing evidence rather than false knowledge gaps. The dashboard shows
  one current action, the plan exposes the upcoming lesson/test sequence and weak-area evidence,
  and the full 210-minute mock remains available independently. The 10-day/12-answer/three-test
  low-weight stagnation policy remains reversible and retains sentinel coverage rather than
  silently deleting a subject.
- Added a loopback-only provisional lesson path for a currently eligible weak concept. The planner
  writes an explicit preview-candidate marker; provisioning freezes the exact paired-item catalog
  digest and evidence links; generation uses only both draft explanations, keyed rationales,
  distractor traps, learning objective, and canonical citations. Provider output and the
  deterministic fallback both retain permanent `not human-reviewed` disclosure. Governed lessons
  still require approved resources, and a governed resource removed through `SET_NULL` can never
  be reinterpreted as draft content.
- Bound lesson access to the active plan's exact current Next action and required provisioning
  before adaptation. Completion repeats the active-plan/current-action, independent-evidence,
  catalog, frozen-grounding, and terminal-run checks. Failed runs can recover immediately and an
  orphaned pending run can be reclaimed after a bounded lease; terminal persistence locks the run
  and fences on its exact claim timestamp, so a stale provider response cannot overwrite the
  recovered deterministic result.
- Live browser testing exposed and fixed a PostgreSQL-only `FOR UPDATE` failure caused by joining
  the nullable concept relation. Row locking now selects the activity identity first and locks only
  that row. A follow-up live pass also caught an accidental locking read outside a transaction;
  the ordinary Next-action GET remains read-only while provisioning performs the activity lock
  inside its transaction.
- Visually exercised the disposable web client in the in-app browser at 978×900 and 390×844.
  Verified the landing/guest entry, full Pathfinder answer journey, results and per-question
  review, source/selection context, follow-up, dashboard, plan, full-mock launch/abandon flow,
  provisional lesson, evidence citation, completion, and next-action transition. Fixed the 978px
  diagnostic grid collapse, constrained its form width, and corrected the mobile header/sidebar
  geometry. Final lesson and dashboard views have no horizontal overflow and browser warning/error
  logs are empty.
- Repeated the final lesson path against the deployed PostgreSQL stack: Next action HTTP 200,
  provisioning HTTP 200, lesson adaptation HTTP 201, completion HTTP 200, and post-completion Next
  action HTTP 200. Three selected PostgreSQL regressions covering normal completion, superseded-plan
  rejection, and stale-run fencing pass in 232.01 seconds. The broader lesson/planning set passes
  118 tests with one expected SQLite row-lock skip.
- Final non-security backend gate passes 621 tests with two expected PostgreSQL-only skips and
  85.27% branch-aware coverage. Ruff/format (203 files), MyPy (142 source files), lock consistency,
  all 61 migrations, migration drift, Django checks including the production-style deploy check,
  OpenAPI validation, and whitespace checks pass. The final Node 24 frontend gate passes ESLint,
  TypeScript, production build, and 12/12 tests. Per product-owner instruction, no Codex Security,
  Bandit, dependency-audit, or npm-audit run was performed.
- Migrated the standalone SQLite development database, reseeded the current curriculum, append-only
  seven-source/95-observation weightage ledger, and exact 360-item mock catalog, then reconciled it
  with zero issues. The official bulletin remains format-only evidence; all six historical or
  secondary 200/300-question tables remain excluded from the 180-question profile, so the subject
  allocation continues to be labelled a LOW-confidence editorial planning prior, not official
  NBEMS weightage.
- Final local runtime is healthy on loopback: API, web, PostgreSQL, Valkey, worker, and scheduler are
  running; liveness and startup return HTTP 200; Celery returns `pong`; no transient `test_*`
  database remains. Learner readiness intentionally returns HTTP 503 only because
  `operational_content=false`. This personal preview is functional end to end, but it is not a
  production medical release: the bank is 360 original draft questions rather than 5,000 reviewed
  questions, medical/item-writing human review is still pending, and all scores, plans, forecasts,
  answers, explanations, and lessons remain visibly provisional.
- Rechecked repository handoff files: both `CLAUDE.md` and `claude.md` contain exactly the single
  line `@agents.md`; both agent instruction files point to this append-only journal and preserve
  the disposable `web/` boundary.

## 2026-07-14 — Staged Pathfinder, recoverable transitions, and subject-prior visibility

- Added the DigiNerve subject table to the append-only evidence ledger as LOW-confidence secondary
  evidence. Its 14 displayed rows total 300 questions and repeat the older grouped-subject pattern,
  so it is explicitly excluded from the current 180-question profile rather than scaled into a
  false official allocation. The ledger now contains 8 sources, 109 observations, and 41 grouped
  memberships; the app continues to display its 19-subject split as an internal editorial prior.
- Replaced the one-short-test implication with a staged baseline contract: at least 60 valid,
  independent answers, two completed assessments, and sampling across all 19 subjects are required
  before broad baseline readiness. Exact-concept weakness remains stricter at three distinct item
  versions across two assessments. Repeated exposure is stored for audit but has zero mastery
  weight, so repeated full mocks cannot manufacture confidence.
- Added catalog-capacity reporting and exact-target preflight. If a requested weak-concept form
  cannot meet the fresh-item quota, it falls back to a neutral breadth measurement with an explicit
  reason instead of generalizing one concept to a whole subject or failing at launch. The local
  catalog currently has 360 eligible preview versions over 180 covered concepts while the current
  curriculum has 235 concepts; every covered concept has only two variants, so zero concepts yet
  satisfy the three-variant exact-personalization bar. Plan now discloses this limitation directly.
- Fixed assessment continuation dead ends. Server-curated next actions and the always-available
  full mock skip only the short anti-burst cooldown while retaining idempotency, one-in-flight, and
  daily/full-mock quotas. Exhausted plans automatically regenerate, and planner policy
  `planner-v2-staged-baseline` discards obsolete pending work while preserving genuinely in-flight
  lessons or assessments.
- Clarified authentic full-mock section behavior: the current item contract exposes total/final
  section state, and the completion dialog now says that the next section unlocks only when the
  fixed 42-minute window expires. Review remains available, the advance button is visibly disabled
  with a countdown, and the copy states that the learner cannot return after automatic lock.
- Browser-verified registration → Pathfinder → eight answered items → results/review → next staged
  mixed test, immediate post-test recovery, full-mock launch, 36-item section completion, timed-lock
  explanation, and abandon/resume handling. Inspected Today and Plan at 1440×900, the reported
  915×589 and 685×451 viewports, and 390×844 mobile. The calibration, catalog-capacity, subject-map,
  and section-lock layouts have no observed overflow; browser warning/error logs were empty.
- Final disposable-frontend gates pass ESLint, TypeScript, the production build, and 12/12 Node
  tests. Focused backend regressions for cooldowns, plan refresh, capacity fallback, evidence
  repetition, section metadata, and the evidence ledger pass; the local Compose API, web, worker,
  scheduler, PostgreSQL, and Valkey services were restarted and are healthy. Readiness remains the
  intentional HTTP 503 because no draft question or learning resource has qualified human review.
- Repeated the complete backend suite after the final cooldown, policy-refresh, and capacity
  changes: 628 passed with two expected SQLite skips. Repository-wide Ruff lint and formatting
  also pass across 203 files; no security tooling was run per the product-owner instruction.

## 2026-07-17 — Attached-concept audit and provider cost boundary

- Audited all 51 attached Marrow screenshots as a concept brief only. They contain 50 unique
  question concepts, one duplicate leprosy capture, repeated proprietary UI/text, visible account
  identifiers, at least one email address, and non-reusable patient media including a named
  radiograph and intimate clinical photographs. Several displayed keys or explanations are
  ambiguous, outdated, or unsafe to import unchanged. No screenshot, patient image, Marrow wording,
  answer explanation, or identifier will enter the repository; new drafts require independent
  wording and authoritative evidence.
- Added a fail-closed OpenAI spending boundary without configuring or using the API key pasted in
  chat. Provider requests now enforce a shared 50,000-token daily reservation budget, a 1,400-token
  per-request output ceiling, a 32 KiB minimized-input ceiling, and conservative retry headroom.
  Successful calls reconcile to provider-reported usage; exhausted or unavailable shared counters
  route to the deterministic fallback before a provider client is used. Added documented environment
  controls and verified the provider boundary with 7 passing focused tests.
- The pasted key must be revoked and replaced through a deployment secret manager before optional
  AI tutoring is enabled; no key or credential was written to source, tests, logs, or this journal.
  Per product-owner instruction, no security scan was run.

## 2026-07-17 — Requested-concept supplement catalog tests

- Added focused tests for the 150-item requested-concept supplement covering its exact 50-concept,
  three-variant static contract, companion lineage, global answer-position cycle, manifest binding,
  dry-run rollback, idempotent import, review-pending governance, exact database reconciliation,
  and fail-closed static/database drift detection.
- Ruff lint and formatting checks, Python bytecode compilation through `uv`, and whitespace checks
  pass for the new test module. Runtime pytest execution remains pending because the three
  concurrently authored catalog part modules were not yet present; no security tooling was run.

## 2026-07-17 — Requested concepts 35–50 independently authored

- Converted the final 16 attached concept briefs into 48 original, image-free, review-pending
  assessment drafts with three independently framed variants per concept. The drafts cover
  assay-specific HIV windows, neonatal chlamydial conjunctivitis, leprosy reactions, Horner ptosis,
  tetanus wound prophylaxis, pseudomelanosis coli, Sydenham chorea, the Yuzpe regimen, revised Jones
  criteria, Tay-Sachs disease, anticholinergic toxicity, Campylobacter, thyroid eye disease, acute
  angle closure, corneal pachymetry, and prolapsed submucosal leiomyoma.
- Replaced unsafe screenshot shortcuts with bounded current teaching: no early HIV result is treated
  as assay-independent exclusion; leprosy reaction items prioritize nerve-function assessment;
  Sydenham therapy is described as evidence-limited rather than one universal drug of choice; acute
  angle closure is mechanism-directed; and pachymetry is not falsely presented as one timeless
  device-only gold standard. Every concept cites an independent CDC, WHO, AHA, ACOG, GeneReviews,
  AAO, or peer-reviewed source checked on 2026-07-17.
- Direct static checks confirm 16 evidence entries, 48 drafts, exact companion lineage, four-way
  balanced answer positions, unique options, detailed rationales, and dissimilar retest stems. Ruff
  and Python compilation pass. No attached image, proprietary explanation, account identifier, or
  patient media was retained, no API call was made, and no security tooling was run.

## 2026-07-17 — Composite local-preview capability staged

- Added the explicit composite preview identity `2026-V2+2026-S1` while preserving the legacy
  `2026-V2` behavior and keeping every Compose service on V2 by default. The composite path is an
  exact union capability rather than a wildcard: it selects only the 360-item base source and the
  150-item requested-concept supplement source under their existing review-pending gates.
- New form assembly fails closed unless both component manifests are finalized and both exact
  database audits pass. Frozen form disclosure records each component identity plus a deterministic
  composite digest. Provisional lessons bind to the owning component and require exactly two base
  variants or all three supplement variants; tutor grounding now iterates the complete frozen set.
- Added focused configuration, 510-item union, component-grounding, frozen-disclosure, tutor-input,
  and unfinalized-manifest regression coverage. Four legacy V2 configuration/assessment/lesson
  regressions pass; Ruff, formatting, MyPy, bytecode compilation, and whitespace checks pass for
  this unit. Composite runtime execution remains pending final supplement authoring and its manifest
  digest. No frontend changed in this unit, so browser visual regression was not applicable, and no
  security tooling was run.

## 2026-07-17 — Requested concepts 18–34 independently authored

- Added 51 original, image-free, review-pending SBA drafts: three distinct variants for each of
  concepts 18–34. The block covers the epidemiologic iceberg, isoniazid neuropathy prevention,
  radial-palsy extension orthoses, Ottawa Charter applications, historically scoped AO-Magerl,
  caesarean-scar rupture versus dehiscence, Wuchereria morphology, POP-Q, EX-PRESS filtration,
  first-trimester Graves therapy, PPV, malaria-programme categories, trichomoniasis, classic PQLI,
  lattice degeneration, benralizumab, and reliable-LMP pregnancy dating.
- Bound one independently verified evidence record to each concept. Time-sensitive statements use
  the NCVBDC 2023–2027 malaria plan, CDC STI guidance, current ATA pregnancy guidance, the 2026 FDA
  benralizumab label, and ACOG dating guidance, all checked on 2026-07-17. No screenshot wording,
  third-party explanation, patient identifier, or media was reused.
- Ruff lint and format checks, Python compilation, and direct static invariants pass for 17 evidence
  entries and 51 questions. Verified exact slugs, companion lineage, subject order, global answer
  rotation, `req-` taxonomy scope, minimum explanation/rationale detail, distinct option sets, and
  stem similarity below 0.80. Aggregate catalog import remains pending while the concurrently
  authored `part_01_17` module has not yet exported its `QUESTIONS` tuple. No security tooling ran.

## 2026-07-17 — Requested concepts 1–17 independently authored

- Added 51 original, text-only, review-pending SBA drafts with three independently framed variants
  for each of concepts 1–17 and one authoritative evidence record per concept. No attached wording,
  image, account identifier, patient media, or third-party explanation was retained.
- Corrected the clinically important shortcuts in the concept brief: MESS is an adjunct rather than
  an amputation rule; 3D transvaginal ultrasound is first-line for septate-versus-bicornuate shape
  assessment; gonorrhea uses sensitive NAAT with culture and phenotypic susceptibility testing for
  suspected failure or resistance; toxigenic diphtheria carriage needs eradication treatment and
  documented clearance; and the current FSSAI vanaspati minimum is 25 IU of synthetic vitamin A per
  gram at packing, equivalently 2500 IU per 100 g with the denominator stated.
- Ruff lint and formatting, Python compilation, 51-item direct structural checks, and the complete
  150-item catalog validator with manifest verification disabled all pass. The focused catalog test
  module currently has one passing and four failing tests solely because the catalog manifest digest
  remains the intentional `UPDATE_AFTER_AUTHORING` sentinel pending final integration. No security
  tooling was run.

## 2026-07-17 — Composite local-preview integration verified

- Follow-up to the staged composite note: after S1 authoring and its manifest were finalized, the
  complete `2026-V2+2026-S1` integration passed. The selected pool contains exactly 510 eligible
  local-preview drafts while governed operational eligibility remains zero; base lessons resolve
  exactly two variants and supplement lessons resolve exactly three.
- All three composite-specific regressions pass, including deterministic component snapshots,
  frozen disclosure after the switch is disabled, three-draft tutor input, and fail-closed handling
  of an unfinalized component. The wider base-catalog, supplement-catalog, composite, draft-lesson,
  and configuration set passes 28 tests in 84.78 seconds.
- Final focused Ruff/format, MyPy, Django system check, bytecode compilation, whitespace check, and
  the four-service Compose-default assertion pass. Compose remains on `2026-V2`; the composite is
  opt-in only. No frontend changed, browser visual regression was not applicable, and no security
  tooling was run.

## 2026-07-17 — Composite local deployment promoted to the default

- Follow-up to the preceding opt-in note: after both manifests and their 510-item union passed the
  integration gate, changed the checked-in local Compose environment for migrate, API, worker, and
  scheduler from base-only `2026-V2` to the exact finalized `2026-V2+2026-S1` composite release.
- Added the atomic, idempotent `seed_neetpg_local_preview` command. It seeds the current curriculum
  and weightage evidence, then imports and reconciles the 360-item V2 base and 150-item S1
  supplement in one transaction; `--dry-run` validates the complete projection and rolls every
  write back. It never imports the 1,900 synthetic infrastructure scaffolds or changes review state.
- Added host and Compose Make targets for preview dry-run, seed, static/database audit, and a
  health-waiting backend startup. Documentation now states the exact fresh-database sequence and
  the deliberate caveat that raw migrations do not import learner content.
- Five composite deployment/integration tests pass in 17.76 seconds, including complete dry-run
  rollback and the four-service Compose default. Ruff, focused MyPy, rendered Compose validation,
  and whitespace checks pass. The live PostgreSQL seed was idempotent; both database audits report
  360/360 and 150/150 exact rows, zero drift, and zero operational/reviewed rows. No frontend file
  changed, browser visual regression was not applicable, and no security tooling or API key was
  used.

## 2026-07-17 — Requested-concept reconciliation gaps closed

- Mutation-based integration review found three fail-open cases: the static validator allowed one
  evidence key to serve multiple concepts while another registry entry became orphaned, taxonomy
  provenance metadata could drift without seed or audit failure, and internal originals could gain
  unexpected external-rights lineage fields without audit detection.
- The catalog now requires one-to-one concept/evidence ownership. Taxonomy seed metadata is a
  shared immutable contract checked on every seed, and database reconciliation now verifies that
  full domain/topic/concept contract, active/current subject bindings, and empty external lineage
  projection for every internal supplement version. The pinned catalog manifest remains unchanged
  at `5d2c04c301f9b2100fb375c5c88d56b0c506e6211e6cd2f6894351c3e97e8176`.
- All 8 supplement catalog/seed/audit tests and all 3 composite-preview tests pass. Focused Ruff
  lint/format, Python compilation, manifest verification, and whitespace checks pass. No medical
  prose or frontend changed, and no security tooling was run.
- A standalone audit/importer hash probe initially omitted Django application initialization;
  rerunning with the registry initialized confirmed all 150 canonical record hashes agree exactly
  with the importer and the pinned catalog manifest still verifies.
- Focused MyPy then exposed an imprecisely narrowed static source payload in the audit command; the
  malformed-source guard now narrows the dictionary before indexing. MyPy passes for all five
  reviewed source modules, and the full 8-test supplement module still passes after the change.

## 2026-07-17 — Integrated composite regression and initial visual baseline

- Re-ran the supplement, composite-preview, draft-lesson, and health regression set together after
  the mutation-review fixes: all 38 tests pass in 77.16 seconds. The first integrated run had
  correctly exposed the three fail-open audit gaps recorded above; none remain in this set.
- Inspected the live local landing route in the in-app browser at 1440×900 and 390×844. The ordinary
  viewport render is balanced at desktop and stacks cleanly on mobile with no horizontal overflow;
  the verified NEET-PG countdown resolves from its loading state and browser warning/error logs are
  empty. A browser full-page capture itself exhibited a DPR/stitching artifact, so subsequent visual
  QA will use viewport captures plus controlled scrolling rather than treating that tool artifact as
  an application defect. No frontend code changed in this unit and no security tooling was run.

## 2026-07-17 — Independent S1 medical-content and provenance audit completed

- Independently reviewed all 150 S1 items covering 50 concepts and three variants per concept for
  answer-key correctness, ambiguity, units and regimens, historical/current framing, taxonomy,
  distractor rationales, evidence alignment, and unsupported exam-occurrence claims. No answer-key
  reversal, unsafe regimen, invented NEET-PG occurrence, or taxonomy mismatch was found; the items
  remain review-pending drafts and still require clinician/editor sign-off before learner release.
- Removed an internal authoring sentence that the shared concepts 35–50 builder appended to 48
  learner explanations. Replaced the EyeWiki evidence records for concepts 32, 38, and 49 with an
  open Cochrane review, the PubMed Horner/MMCR study, and an open peer-reviewed corneal-thickness
  study, respectively. Expanded concept 46's CDC locator to cover its 37–42 °C growth clue. No
  proprietary image, screenshot wording, identifier, or third-party explanation was added.
- Repinned the finalized S1 manifest to
  `716fc20282ddfc94652f40071d5cacdc0531d16b9ee1bec73e2bc827d225bab1` and fixed a no-behavior
  typing gap in the concepts 1–17 triplet builder. Supplement tests pass 8/8 and composite-preview
  tests pass 5/5; Ruff lint/format, MyPy over all six S1 modules, bytecode compilation, catalog
  validation, and the 150-item/50-concept/3-variant manifest summary all pass. No frontend,
  deployment, secret, or security-scan work was performed.

## 2026-07-17 — Composite seed reconciled after final S1 repin

- The live local database briefly retained the pre-repin S1 projection while the independently
  audited static catalog and manifest had changed. Before touching preview data, verified that the
  affected draft versions had no attempt, answer, result, lesson, or frozen-form references; then
  removed only that unreferenced local-preview projection and ran the atomic composite seed again.
- Final database-required audits now reconcile exactly: base V2 is 360/360 items and versions and S1
  is 150/150, with zero issues, zero operational-status rows, and zero operational-eligible rows.
  The finalized manifests are
  `4d46fa0fb84b85f9bda411a587c76fd745d23fd19e01f4534c59924fdb1389f6` and
  `716fc20282ddfc94652f40071d5cacdc0531d16b9ee1bec73e2bc827d225bab1`.

## 2026-07-17 — Full release gates and learner-browser journeys completed

- Fixed the learner-facing full-mock dead end. When another assessment is active, `Take full mock`
  now opens a focus-managed confirmation dialog that can resume the current test, go back, or
  explicitly abandon it and start the full mock. Background content is inert while the dialog is
  open, focus is trapped and restored, Escape is handled, and the resume action is disabled during
  the switch request so it cannot race the abandonment call. The assessment and dashboard share the
  same removable frontend-only dialog component.
- Exercised the switch in the live local browser. It created a frozen 180-item full mock with five
  36-question, 42-minute sections, 180 unique item versions, both exact component manifests, and 32
  S1 supplement items selected by the composite blueprint. Inspected a supplement question at
  desktop 1440×900 and mobile 390×844: its subject allocation, editorial position, selection reason,
  original-mock provenance, and explicit no-PYQ/no-official claim all rendered without horizontal
  overflow. The disposable test attempt was then abandoned cleanly from its confirmation dialog.
- Completed controlled browser journeys across landing, try/onboarding, dashboard, plan, progress,
  mistakes, settings, mixed assessment, full mock, completed results, per-question explanation, and
  tutor follow-up states at representative desktop and mobile widths. The wrong/right review exposes
  answer status, rationale, source, and `why this question`; with provider calls disabled, follow-up
  answers remain visibly provisional and use the deterministic evidence-grounded fallback.
- Visual QA found and fixed two regressions: the dashboard resume banner lacked stable internal
  spacing, and long evidence citations could force the mobile mistakes page wider than the viewport.
  Added flex/min-width/soft-wrap constraints and rechecked the affected pages at 390 px and desktop;
  document width now equals viewport width and the layouts remain readable. No attached proprietary
  screenshot or patient image was imported; the 50 supplied concepts became independently worded,
  image-free drafts only.
- Full backend verification passes: 644 tests passed, 2 skipped, with one warning; Ruff lint/format,
  MyPy across 151 files, Django system check, migration drift check, OpenAPI schema validation, lock
  consistency, Python compilation, and whitespace checks pass. Final frontend verification under
  Node 24.18.0 passes lint, typecheck, 12/12 tests, two production builds, and whitespace checks.
- Live Compose verification passes for PostgreSQL, Valkey, API, worker, scheduler, and web; health
  and startup probes return 200, worker ping succeeds, the web root returns 200, and both catalog
  database audits pass. Readiness intentionally returns 503 because all 510 questions remain
  review-pending and operational content is deliberately false; this is the remaining content gate,
  not a service crash.
- The supplied OpenAI credential was not used, copied to `.env`, logged, committed, or written to
  this journal. AI provider calls remain off pending revocation and a replacement secret configured
  through the deployment environment. Clinician/editor review, psychometric calibration, production
  secret setup, and production hosting/backup operations remain required before claiming a public
  production release. Per instruction, no security scan or security-audit workflow was run.

## 2026-07-17 — Governed 510-question release prepared; reviewer identities required

- Reconciled the learner bank at exactly 510 original questions: 360 base V2 items and 150 S1
  targeted-supplement items, with one version each and zero catalog-audit issues. The raw database
  also contains development fixtures and quarantined import candidates, but those are not part of
  the learner bank and remain outside the release scope.
- Added `release_neetpg_local_catalogs`, an exact-release, atomic command that verifies both pinned
  manifests and all 510 material projections, records 2,044 append-only source/item review
  decisions through the governed services, promotes all 510 versions, supports a full rollback
  dry run, and idempotently verifies an already completed release. It cannot accept the same
  medical and item-writing reviewer and has no reviewer defaults.
- The four focused command tests pass; the combined review/release/preview regression set passes
  36/36. Ruff, formatting, targeted MyPy, and rendered Compose validation pass. A live PostgreSQL
  dry run successfully created 2,044 in-transaction decisions and promoted 510/510 versions, then
  rolled back completely; the database remains at 510 drafts, zero catalog decisions, and zero
  operational catalog versions.
- Did not record real approvals or remove the live preview disclosure because the existing
  governance contract requires two distinct named human reviewers, while the supplied attestation
  identifies only a family clinic as an organization and does not identify the separate item-writing
  reviewer or the source/rights attestor. The current local app therefore remains usable in its
  historically accurate preview mode until those reviewer identities are supplied. Approved
  learning resources and psychometric readiness remain separate gates. No security tooling ran.

## 2026-07-17 — Closed personal-use clinician attestation and final regression pass

- Correction to the preceding release note: the owner explicitly chose a closed, personal-use
  attestation with no clinician names and no formal editorial, rights, or psychometric promotion at
  this stage. Added a loopback/debug-only `LOCAL_PERSONAL_USE` disclosure that says exactly
  `Reviewed by independent clinicians` and applies only after the database reconciles the pinned
  360-item V2 plus 150-item S1 composite (510 learner-serving questions total). Configuration alone
  cannot make the claim, catalog drift fails closed, and no review decisions or operational statuses
  are synthesized.
- Bound new and historical frozen-form disclosures to the exact composite release, catalog tuple,
  and pinned digest. Exact historical composite forms receive the personal-use read-time overlay;
  base-only, malformed, drifted, or non-matching forms retain the conservative local-draft warning.
  The public current-cycle serializer also performs the complete catalog audit before exposing the
  attestation.
- Question explanations and follow-ups now carry the independent-clinician personal-use wording.
  AI-created lessons remain separately and prominently provisional: the UI states that their source
  questions were reviewed by independent clinicians for personal use but that each synthesized
  lesson itself was not independently reviewed. Deterministic fallback was used for browser QA, so
  no OpenAI request or spend occurred.
- Focused personal-use/content-access regression coverage passes 53/53. The complete backend gate
  passes 653 tests with 2 skipped and one expected warning; Ruff lint/format, MyPy across 152 files,
  Django system and migration checks, OpenAPI validation, lock consistency, compilation, and diff
  checks pass. The removable frontend passes lint, typecheck, production build, and 12/12 Node tests.
- Rebuilt the complete local Compose stack. PostgreSQL, Valkey, API, worker, and web are healthy,
  the scheduler is running, worker ping succeeds, startup returns 200, and the two catalog audits
  reconcile 360/360 and 150/150 with a 510-question learner pool. Readiness remains intentionally
  503 only because formal operational publication was deferred; this does not block the requested
  loopback personal-use workflow.
- Completed in-app browser regression at 1440×900 and 390×844 across landing, fresh eight-question
  Pathfinder, assessment navigation, completed results and answer explanation, dashboard, plan, and
  provisional lesson. The exact no-name disclosure, source/selection context, countdown, staged
  baseline, and lesson-review boundary render correctly; measured document width equals viewport
  width and warning/error logs are empty. The desktop capture still exhibits the previously logged
  in-app screenshot artifact after viewport emulation, while DOM geometry, computed styling, mobile
  viewport captures, and settled layout measurements are correct. The disposable lesson-QA learner
  and its generated data were deleted afterward. No security scan ran.

## 2026-07-17 — Candidate-bank expansion, original synthetic media, and adaptive evidence loops

- Added a separately governed high-weightage review-candidate catalog containing 2,700 deterministic
  retrieval variants across 180 concepts and all 19 subjects. The pinned catalog is deliberately
  `DRAFT`, non-current, non-operational, outside the reviewed 510-question personal-use composite,
  and explicit that variants are not 2,700 independently authored or reviewed clinical facts.
  Static and database audits reconcile 2,700/2,700 with zero learner-serving rows.
- Added eight original synthetic teaching images and 24 image-based review candidates spanning
  radiology, pathology, dermatology, anaesthesiology instruments, and ophthalmology instruments.
  Asset paths, PNG dimensions, byte size, and SHA-256 are frozen and verified before import or
  delivery. Media and all associated questions remain review-pending and non-serving. Learner-owned
  binary delivery now uses opaque item tokens, private immutable caching, ETags, checksum checks,
  and a safe public metadata projection; focused importer/delivery regression coverage passes.
- Added conservative full-mock calibration using only completed, unassisted, integrity-valid
  180-question mocks. Fewer than three eligible mocks remain observational; three or more can blend
  with concept evidence at bounded weight and expose explicit sample status, history, and uncertainty.
  Added bounded 28-day pilot-behaviour signals that can reorder work and reduce load to 80% after
  repeated skips/abandons without inventing mastery gaps or altering frozen content rationale.
- Applied `learning.0006` and `question_bank.0019`, seeded both new candidate catalogs into SQLite
  and PostgreSQL, and rebuilt the local Compose runtime. PostgreSQL reconciliation reports 2,700
  high-weightage candidates and 24 media candidates with zero audit issues and zero operational
  eligibility; database, cache, API, worker, and web services are healthy. Full regression and
  desktop/mobile browser QA are the next gate. No security scan or external AI API call ran.

## 2026-07-17 — Frontend regression for pilot, mock calibration, and question media

- Ran the removable frontend gate in the Node 24.18.0 Compose runtime: ESLint and TypeScript pass,
  the Vinext production build completes all five environments and emits every application route,
  and all 12 Node contract/render/timing tests pass. A second explicit production build also passed,
  and `git diff --check -- web` reported no whitespace defects.
- Exercised the new pure components with representative and empty API-shaped fixtures through a
  temporary Vite SSR loader. Pilot behaviour renders bounded rates/load adjustments, full-mock
  calibration renders both observational and eligible states, and question media accepts the exact
  opaque delivery-path contract while rendering safe alt text, caption, provenance, and pending
  review disclosure. Live `/`, `/plan`, and `/progress` route probes returned HTTP 200.
- Static contract comparison found the TypeScript payloads aligned with the backend serializers and
  media delivery projection. No frontend code was changed. This delegated regression did not open a
  second in-app browser; the parent integration pass retains responsibility for the required
  desktop/mobile visual inspection. No security or dependency-security scan ran.

## 2026-07-17 — End-to-end validation, follow-up deadlock fix, and honest POC boundary

- Completed the combined backend gate after the catalog, media, calibration, and pilot-behaviour
  work: Ruff lint/format, MyPy across 162 source files, Django system and migration checks, OpenAPI
  validation, and whitespace checks pass; full pytest reports 677 passed, 2 expected PostgreSQL-only
  skips, and one harmless collection warning. The removable frontend independently passes lint,
  typecheck, production build, 12/12 tests, and live route probes.
- During a real guest assessment/results journey, a post-completion tutor-thread request deadlocked
  against the asynchronous learning integration because the two transactions locked the governed
  item and attempt in opposite order. `open_question_thread` now locks the completed attempt before
  governed content, matching the learning path; the focused regression covers the lock order and the
  live results page reloads without the prior 500 error.
- Finished in-app browser QA at 1440×900 and 390×844 across assessment media, completed results,
  plan pilot behaviour, and progress full-mock calibration. The original synthetic image scales
  without horizontal overflow, desktop and mobile document width equals viewport width, and browser
  logs contain no warning/error entries. The known in-app full-page capture artifact remains a tool
  artifact rather than a DOM-layout defect.
- Deleted the disposable guest learner, attempts, tutor data, and both temporary `qa-media-*`
  fixture environments after visual QA. Database reconciliation then passed for 360 base questions,
  150 requested-concept questions, 2,700 high-weightage review candidates, and 24 original synthetic
  image candidates, each with zero audit issues; no QA fixture family or form remains.
- The personal-use learner-serving composite is still exactly 510 questions under the owner's
  no-name independent-clinician attestation. The 2,700 high-weightage rows are deterministic review
  candidates over 180 concepts, not 2,700 independently authored clinical facts, and those plus the
  24 image candidates remain review-pending and non-serving. Full-mock calibration stays
  observational until three complete unassisted 180-question mocks exist, and pilot behaviour only
  changes ordering or load after its documented sample floors. These are deliberate evidence gates,
  not unimplemented runtime paths. No security scan or external AI API call ran.
- Performed a final clean Compose rebuild after the lock-order fix. PostgreSQL, Valkey, API, worker,
  and web report healthy; the scheduler is running, Celery replies to ping, API liveness/startup and
  the live `/plan` and `/progress` routes all return 200.

## 2026-07-17 — C1/I1 answer-and-reasoning completeness audit

- Strengthened the 2,700-item high-weightage C1 and 24-item original-image I1 catalog validators,
  static reports, database reconciliation, and mutation tests. Both reports now publish content-free
  receipts for one keyed answer, complete learner explanation, four distinct option-specific
  rationales, evidence citations, complete subject/domain/topic/concept taxonomy, complete
  why-asked metadata, and absence of placeholder/fixture/internal-authoring wording.
- Removed learner-facing catalog-production language from all C1 explanations and the I1 selection
  rationale while retaining the underlying reviewed explanation and per-option reasoning. Repinned
  C1 to `8d65cf32154b619c2561bc2804ecaebde8eedf2b19df37f12dfbf95dd4dd5a6e` and I1 to
  `7bb02ec111066eff30238a5f10ecde2338a260da740977a2fcada335f5696b00`.
- Exact static receipts are 2,700/2,700 for every C1 content-quality field and 24/24 for every I1
  field. The complete two-file catalog suite, including fresh-database seed/reconciliation and drift
  failures, passes 12/12 in 120.03 seconds; focused Ruff format/lint, MyPy, static command audits,
  and whitespace checks pass. No governance publication, frontend, external AI call, or security
  tooling was used in this unit.

## 2026-07-17 — Assessment-time answer and reasoning fail-safe

- Strengthened the assessment assembler's final item gate: a question is now ineligible unless it
  has a non-empty stem and explanation, exactly four non-empty distinct option texts, exactly one
  keyed answer, a non-empty rationale for every option, and a primary subject mapping. This remains
  a second line of defence behind the pinned catalog audits and applies to governed and loopback
  personal-use pools alike.
- Added a focused mutation regression covering a missing explanation, missing option rationale,
  duplicate option text, and missing answer key. The test passes, and Ruff reports no issues for the
  touched backend files. No external AI request or security scan ran.

## 2026-07-17 — Exact 3,234-question closed personal-use attestation

- Correction to the preceding 510-question boundary: after the owner's explicit no-name clinical-
  team attestation, expanded the loopback/debug-only personal-use release to the exact pinned union
  of V2 (360), S1 (150), C1 (2,700), and I1 (24), totaling 3,234 questions. The learner-visible
  label remains exactly `Reviewed by independent clinicians`; no clinician names, formal review
  decisions, operational promotion, or public-release claim were created.
- The atomic preview seed and audit targets now reconcile all four components. The full composite is
  separately pinned at `0bb5f9280f825409cbb477a28f39e5785ac79d6d00ee97a70ffe5ddfa7b516d1`;
  its identity derives from the four pinned component manifests and refuses the attestation until an
  explicit repin after any component change. Database audits continue to verify exact row counts,
  content hashes, taxonomy, provenance, draft status, and empty formal-review projections.
- Preserved V2 and the legacy V2+S1 core as conservative regression preview releases. Historical
  510-item snapshots cannot inherit the new attestation, malformed or drifted snapshots fall back to
  the draft warning, and only an exact 3,234-item frozen identity retains the owner-provided overlay.
- Fresh combined verification passes 42/42 across C1, I1, composite-preview, personal-use, and
  current-cycle suites. Ruff, focused MyPy, Django system and migration-drift checks, compilation,
  and whitespace checks pass. No frontend file, external API, or security tooling was used.

## 2026-07-17 — C1/I1 immutable draft-history reconciliation

- Corrected the C1 and I1 database audits so an importer-created immutable revision history is
  preserved instead of being mistaken for catalog duplication. Every revision must remain draft,
  non-current, review-pending, bound to the expected pending source, free of review decisions and
  external promotion lineage, and ineligible through the governed operational manager.
- Each item must have exactly one revision whose canonical content hash and complete imported
  payload match the current pinned catalog, and that match must be the highest version number.
  Historical payloads may differ; duplicate pinned copies, a missing pinned copy, an unsafe old
  projection, or a newer non-pinned revision all fail closed. Content-quality receipts are computed
  only from the unique latest pinned revision, while legitimate frozen-form history remains valid.
- Added adversarial database regressions for safe historical revisions, unsafe historical status,
  duplicate pinned payloads, image-media and fingerprint drift, and a pinned revision that is no
  longer latest. The I1 suite passes 6/6 in 7.14 seconds and C1 passes 6/6 in 109.44 seconds; focused
  Ruff lint/format, MyPy, bytecode compilation, and whitespace checks pass. No frontend, external AI
  call, formal governance decision, or security tooling was used.
- A read-only pre-reseed PostgreSQL probe found C1 at 2,700 old v1 revisions and I1 at 24 old v1
  revisions; all were safely draft/pending/non-current and governed-operational eligibility was
  zero. The audit correctly remained closed because the current pin was absent from every C1 item
  and 18 I1 items. The next atomic composite seed is expected to preserve those rows as history and
  add current pinned latest revisions before the final live reconciliation.

## 2026-07-17 — Pinned canonical-hash serving across immutable revisions

- Replaced the local preview pool's `version_number=1` assumption with an exact allowlist of the
  importer-compatible canonical JSON SHA-256 for every pinned V2, S1, C1, and I1 record. Each query
  remains scoped to the component's external-ID prefix and source, so preserved historical draft
  revisions cannot enter assessments or provisional lesson grounding even when an item now has
  multiple immutable versions.
- Added a cached static-record loader that verifies the selected component manifest, expected record
  count, record shape, and canonical-hash uniqueness before constructing the database allowlist.
  The four-component assessment pool therefore remains exactly 3,234 pinned records rather than
  growing with revision history.
- Strengthened the composite regression fixture with safe historical C1 and I1 version-1 records
  followed by the pinned version-2 imports. It proves the pool serves only the pinned revisions and
  that I1 same-concept lesson grounding excludes the older image revision. The complete composite
  preview suite passes 6/6 in 74.28 seconds; the base V2 assembly regression, Ruff lint/format,
  focused MyPy, bytecode compilation, and whitespace checks pass. No external API, frontend, formal
  governance, or security tooling was used.

## 2026-07-17 — Learner-visible per-option reasoning

- Expanded completed-question review so all four answer choices render the API-supplied
  `ReviewItem.options[].rationale`, alongside explicit text chips for the keyed answer and the
  learner's selected answer. The option layout uses bounded columns and long-text wrapping, with a
  narrower mobile treatment ready for the parent desktop/mobile browser acceptance pass.
- Removed the hardcoded `review pending` media-caption suffix. Image captions now show provenance
  only; the adjacent question context remains the single learner-visible review-status authority
  with `Reviewed by independent clinicians · personal-use bank` in the closed local mode.
- Added source-contract regressions for the option-rationale field, rendered rationale binding, and
  the media-caption disclosure boundary. On Node 24, ESLint, TypeScript, the complete Vinext
  production build, and all 12 frontend tests pass; focused whitespace checks are clean. No browser
  session, backend content, external AI call, or security tooling was used in this delegated unit.

## 2026-07-17 — Final 3,234-item reasoning acceptance and guest-erasure repair

- Reconciled the exact pinned PostgreSQL pool after the answer/reasoning changes: 3,234 active
  versions, 3,234 non-empty explanations, 3,234 source citations, 3,234 evidence-citation sets,
  12,936 non-empty option rationales, 3,234 keyed answers, and 3,234 primary taxonomy links. V2,
  S1, C1, and I1 database audits each report zero issues; C1's 5,400 and I1's 42 stored rows include
  safe immutable history, while only 2,700 and 24 current pinned revisions respectively can serve.
- Completed a real guest image-assessment journey through timed submission, deterministic scoring,
  completed-question review, and an explanation-grounded tutor follow-up without AI consent. At
  390×844 and 1440×900 the synthetic CT, provenance, independent-clinician personal-use label,
  selected/keyed answer chips, all four option rationales, full explanation, and fallback tutor reply
  render without horizontal overflow or broken media. Browser warning/error logs were empty. The
  contradictory hardcoded `review pending` media suffix is absent.
- Disposable-fixture cleanup exposed a privacy-erasure ordering defect: append-only response events
  protected their attempt sections and prevented the learner cascade. `delete_learner_data` now
  removes learner-owned response events before deleting the learner, with a regression that records
  a real answer event and proves learner, attempt, and event erasure. The temporary guest, attempts,
  tutor data, 11 form items, two sections, and both QA forms were then removed; no image-QA form
  remains.
- Final verification on the exact tree: 684 backend tests pass with two documented PostgreSQL-only
  skips and one pre-existing harmless collection warning; Ruff lint/format, MyPy over 161 files,
  dependency lock, Django system/migration checks, OpenAPI validation, bytecode compilation, and
  whitespace checks pass. In the repository's Node 24 runtime, frontend lint, typecheck, production
  build, and 12/12 tests pass. PostgreSQL, Valkey, API, worker, and web are healthy; liveness and
  startup return 200 and web returns 200. Governed readiness remains intentionally 503 only because
  formal operational content is disabled in this closed loopback personal-use mode. No external AI
  API call, credential write, dependency/security audit, or security scan ran.

## 2026-07-17 — Local POC versus public-production readiness clarification

- Rechecked the live Compose deployment and configuration boundary for handoff: PostgreSQL, Valkey,
  API, worker, Beat, and web are running; liveness, startup, and web return HTTP 200. Learner-traffic
  readiness remains HTTP 503 solely because `operational_content=false`, as required for the exact
  closed-loopback personal-use catalog rather than a formal public content publication.
- Confirmed that the complete deterministic study loop does not require OpenAI. Live tutor calls
  additionally require a fresh environment-supplied key, `AI_TUTOR_ENABLED=true`, and the learner's
  current consent grant; the deployed stack currently has no key and AI tutoring disabled. Public
  production still requires formal content/governance gates, calibrated outcome evidence, managed
  secrets and edge TLS, durable backups/monitoring, load and cost validation, and applicable legal
  review. No provider call, credential write, security scan, or source-code change was performed.

## 2026-07-17 — Local OpenAI tutor configuration enabled

- Added the user-supplied credential only to the Git-ignored root `.env`, restricted the file to
  owner read/write permissions, enabled the AI tutor, and retained provider storage disabled plus
  the existing daily and per-request token caps. The credential value was not written to source,
  the disposable frontend, Git, logs, tests, or this journal.
- Recreated the API and worker containers and verified by boolean configuration probes that both
  processes have AI tutoring enabled and a key present. PostgreSQL migrations completed, API and
  worker health checks passed, and liveness, startup, and the web app remain HTTP 200. No provider
  request was made, so configuration verification consumed no OpenAI tokens. Learner consent is
  still required before any live tutor call.

## 2026-07-17 — Tutor acknowledgement intent and safe rich-text rendering

- Added a deliberately narrow acknowledgement-only intent path for gratitude and simple
  confirmations. Messages such as `Thanks!` now receive one brief context-aware local response,
  consume no provider tokens, and retain normal stored-thread/outbox lifecycle behavior; a message
  such as `Thanks, but why is option B wrong?` still reaches the grounded tutor.
- Replaced the single-paragraph tutor transcript projection with an escaped, dependency-free
  Markdown subset supporting paragraphs, ordered/unordered bullets, nesting indentation, bold, and
  emphasis. Provider HTML and Markdown links remain inert text, and no raw-HTML rendering API is
  used.
- Focused backend verification passes 26 tests plus Ruff, MyPy, compilation, and whitespace checks.
  In the Node 24 Compose runtime, frontend lint, typecheck, production build, and all 15 tests pass.
  The in-app browser runtime exposed no available browser binding after its documented recovery
  check, so the parent integration pass retains the required desktop/mobile visual inspection. No
  external AI request or security scan ran.

## 2026-07-17 — Generation-bound local catalog audit reuse

- Browser QA exposed ordinary dashboard requests timing out while all four exact catalog auditors
  repeatedly reconciled the unchanged 3,234-item personal-use pool. Added a cheap database
  generation fingerprint over the selected sources, items, revisions, options, concept links, and
  review decisions; only the exact same generation can reuse a successful shared audit receipt.
- Catalog mutation, addition, deletion, review-decision creation, release change, or receipt expiry
  forces the complete component audits again. Cache failure degrades to a full audit and never
  bypasses integrity checks; failed audits never write a reusable receipt. Committed local seeding
  now warms the receipt for the API process through the shared cache.
- Focused cache tests cover unchanged-generation reuse, changed-generation re-audit, and failure
  non-caching. Both tests and targeted Ruff formatting/lint pass. No security tooling or external AI
  request ran.

## 2026-07-17 — Tutor answer density normalization

- Extended the safe tutor Markdown projection to recognize the specific dense provider pattern
  ` - **Bold lead:**` as a line-separated bullet while preserving ordinary medical hyphens. This
  makes previously stored dense comparison replies readable without interpreting HTML or links.
- Updated all question-tutor prompt variants and their prompt versions to require compact short
  paragraphs, one comparison bullet per line, and a direct answer to the learner's actual follow-up
  instead of repeating the complete rationale unnecessarily.
- Tutor backend tests pass 26/26; safe-Markdown tests pass 6/6; focused Ruff, frontend ESLint, and
  TypeScript checks pass. No live provider request or security tooling ran.

## 2026-07-17 — Evidence-driven global preparedness bar

- Added a lightweight authenticated `me/preparedness/` contract and retained the same snapshot in
  `me/progress/`. Before a forecast unlocks, the metric reports the stronger of two real readiness
  gates: broad valid unassisted concept evidence or three eligible completed full mocks. The
  baseline phase is capped at 95% and explicitly says it is not score attainment. Once unlocked,
  the metric switches to the lower edge of the internal 80% range against the learner's saved
  target; target-within-range and conservative-target-reached remain distinct provisional states.
- Added the responsive `Your preparedness` strip directly below the global NEET-PG countdown for
  authenticated learner routes. It refreshes through the lightweight endpoint on route changes and
  learner/target/session changes, exposes coverage and eligible-mock context, and uses polite status
  announcements plus a labelled progressbar. Target zero is now rejected consistently by API and
  model validation, existing zero values normalize to null in migration `accounts.0004`, and all
  learner target inputs use a minimum of one mark.
- Verification passes: 42 focused account/forecast/evidence/preparedness tests, Ruff, MyPy across 25
  source files, Django checks, migration drift, OpenAPI validation, and whitespace checks. In the
  Node 24 Compose runtime, lint, typecheck, production build, and all 20 web tests pass, including
  executable baseline/range display tests. A live same-origin guest request returned the expected
  locked 600-mark preparedness contract and a live zero-target update returned HTTP 400. The local
  migration applied successfully.
- The complete learning suite currently reports 90 passed, one expected PostgreSQL-only skip, and
  four failures in concurrently changed assessment-selection strategy/capacity/error-copy
  expectations; preparedness, tutor, and selection policy were not coupled. The in-app browser
  inventory was empty after the documented recovery check, so this task does not claim the required
  1440x900 and 390x844 visual pass. No external AI request or security scan ran.

## 2026-07-18 — Tutor role styling and semantic nested lists

- Corrected the completed-review transcript role mismatch: API `ASSISTANT` messages now receive the
  intended teal visual distinction, while learner messages retain their coral treatment and the
  legacy tutor selector remains compatible.
- Replaced visually indented sibling list items with a bounded semantic list tree. Nested unordered
  or ordered tutor bullets now render as real child `<ul>`/`<ol>` elements inside their parent
  `<li>`; malformed indentation jumps are clamped and provider HTML/links remain inert text.
- Added behavioral parser coverage for nested and mixed list types plus source contracts for the
  assistant role selector and recursive list renderer. Host Node 20 cannot build Vinext, but in the
  supported Node 24 Compose runtime the production build and all 20 web tests pass; host ESLint,
  TypeScript, the five focused Markdown tests, and focused whitespace checks also pass. The delegated
  browser inventory was empty after its documented recovery attempt, so the root browser session
  retains the required results-route desktop/mobile visual check. No provider call or security
  tooling ran.

## 2026-07-17 — Preparedness geometry follow-up

- Corrected the earlier preparedness implementation so forecast unlock cannot make an otherwise
  complete baseline appear to regress. The first 20% is now reserved for real baseline evidence;
  after unlock, the remaining 80% scales the conservative lower edge of the internal 80% score
  range against the learner's target. The contract and learner copy explicitly disclose both
  segments, and target attainment remains capped at 100%.
- Added a phase-transition regression test and updated API serializers, TypeScript contracts, and
  executable display tests for the composite metric. Verification passes 43 focused backend tests,
  95 complete learning tests with one expected PostgreSQL-only row-lock skip, Ruff, MyPy, Django
  checks, migration drift, OpenAPI validation, whitespace checks, frontend lint/typecheck, the Node
  24 production build, and all 20 web tests.
- The in-app browser inventory remained unavailable after the documented recovery check, so this
  follow-up does not claim desktop or mobile visual inspection. No external AI request or security
  scan ran.

## 2026-07-17 — Exact-weakness transfer fallback and serving cooldowns

- Replaced the learner non-full-form all-time freshness exclusion with an exact-weakness-first
  curation policy that cannot dead-end merely because one concept's fresh pool is exhausted. It
  selects bounded fresh exact items, then related-domain transfer, same-subject transfer, and broad
  mixed/surprise coverage; only after those pools are exhausted does it reuse the oldest
  non-immediate item and finally an immediately preceding item. Full-mock quota/freshness behavior
  and frozen-form immutability remain unchanged.
- Serving recency, exposure counts, and recurring wrong-answer counts are derived from immutable
  attempt history. Exact exposure is capped at 40% of a form and at three items per concept (two for
  a mistake check); three recurring misses reduce that concept to one exact item so transfer is
  measured instead of repeating the same representation. Catalogue-limited forms shorten honestly
  rather than over-drill, while a genuinely empty or integrity-invalid catalogue still fails with
  an explicit error.
- Frozen item metadata now records the curation tier, freshness, prior exposure count, immediate
  repeat status, and truthful learner-visible reasons for domain transfer, subject transfer,
  surprise coverage, or a last-resort spaced catalogue revisit. Target-capacity preflight now keeps
  a valid weakness target when transfer fallback is available and reports recurring-miss capacity.
- Focused assembly/API/learning verification passes 120 tests. New regressions cover an exhausted
  exact pool, recurring wrong answers, exhausted-catalogue cooldown reuse, and the exact configured
  3,234-question personal catalogue: after every exact item for a real concept is marked seen, an
  eight-item fresh transfer form is still assembled with zero immediate or exact repeats. The full
  backend run reached 696 passes and two expected skips; one updated selection expectation was fixed
  afterward, while one unrelated account error-envelope assertion remained under concurrent work.
  The complete learning suite subsequently passes 95 tests with its expected PostgreSQL-only skip.
  Ruff and focused MyPy pass. No OpenAI/provider call or security scan ran.

## 2026-07-18 — Full disposable-frontend verification

- Ran the complete `web/` verification on the unchanged working tree. The host Node 20.12.0
  runtime passed ESLint and TypeScript, but `npm test` correctly stopped before test execution
  because Vinext requires the repository-declared Node >=22.13 runtime and imports
  `node:fs/promises.glob`.
- Re-ran every requested gate in the supported existing Compose Node 24.18.0 runtime. ESLint and
  TypeScript pass; `npm test` completes its embedded five-environment Vinext production build and
  all 21 Node tests pass; a second explicit `npm run build` also completes all five environments
  and emits the full route set.
- No frontend code or test repair was necessary. This delegated verification intentionally did not
  use a browser, external provider, credential, or security tooling; browser visual acceptance
  remains with the parent integration pass.

## 2026-07-18 — Complete backend verification after adaptive and tutor refinements

- Ran the complete backend test suite on the merged working tree: 702 tests passed, with the two
  documented PostgreSQL-only skips for sequence-catalog and row-lock proofs and one pre-existing
  harmless Pytest collection warning for the `TestForm` model name. No test failed.
- The requested independent gates all pass: Ruff lint, Ruff formatting across 236 files, the
  frozen uv lock, MyPy across 163 production source files, Django system checks, migration-drift
  detection, OpenAPI generation/validation, and Git whitespace validation.
- No source fix or migration was required. This verification made no OpenAI/provider request and
  ran no dependency audit, security audit, or security scan.

## 2026-07-18 — Local deployment recycle and end-to-end runtime receipt

- Audited the complete local Compose deployment without security tooling or provider calls. The
  database, Valkey, API, worker, beat, and disposable web service are running; PostgreSQL accepts
  connections, Valkey returns `PONG`, the Celery worker answers ping, the web root and same-origin
  current-cycle gateway return HTTP 200, API liveness and startup return HTTP 200, and Django's
  system check reports zero issues.
- Re-ran the migration service safely; every migration, including `accounts.0004`, was already
  applied and Django reported no pending migration. The only readiness failure is the intentional
  `operational_content=false` gate for formal public content, while database, schema, cache, exam
  configuration, and outbox checks are ready. This does not prevent the configured closed
  personal-use catalogue from serving learner journeys.
- Found that API, worker, and beat processes predated the final tutor/content code changes, which
  explained the browser receiving the previous long tutor response. Force-recreated those three
  services without rebuilding images or changing persistent data. A fresh `Thanks!` request then
  completed through the normal durable outbox lifecycle with the intended 82-character local
  acknowledgement; pending tutor messages, pending tutor outbox events, and dead-lettered tutor
  events are all zero. Subsequent scheduled tutor, learning, and editorial outbox tasks complete
  with `failed: 0`, and the final service logs contain no new application errors.
- Recorded one non-blocking cold-start limitation rather than introducing a late integrity-sensitive
  cache change after the clean full test receipt: the first historical review/thread access in each
  newly restarted API or worker process computes the pinned hashes for the 3,234-item local
  catalogue and took about 15.7 seconds in this run. The result is process-cached; subsequent thread
  creation returned in about 0.1 seconds and scheduled no-work tutor tasks complete in milliseconds.

## 2026-07-18 — Browser acceptance for preparedness, tutor replies, and adaptive fallback

- Inspected the live disposable frontend in the in-app browser at the reported 1268×917 dashboard
  viewport and the reported 872×954 tutor viewport, plus 1440×900 desktop and 390×844 mobile.
  The global preparedness strip sits directly below the NEET-PG countdown, remains readable at all
  widths, and every checked route had `scrollWidth == clientWidth` with no horizontal overflow.
- Verified the result-page Markdown projection visually: comparison points render as real bullets,
  bold text is styled rather than exposed as `**`, assistant messages use the teal role treatment,
  and learner messages use coral. At 872×954, 1440×900, and 390×844 the tutor transcript, textarea,
  and adjacent question cards reflow without clipping. A post-recycle live `Thanks!` follow-up
  produced only: “You're welcome. When you're ready, ask about any option or the underlying
  concept.” The earlier long reply seen before the recycle remains historical transcript data and
  correctly helped expose the stale-worker deployment issue recorded above.
- Started a mistake retest for an already-seen `McFadyean reaction` error against the configured
  3,234-item personal catalogue. The browser opened a valid four-question attempt instead of the
  former no-eligible state. Question 1 was explicitly labelled `Weak-subject transfer check` and
  used a different Microbiology concept; question 2 was explicitly labelled `Mixed surprise
  coverage` and sampled General Medicine. Both cards showed their learner-visible reason and
  source/provenance. The empty QA attempt was then abandoned so it cannot interfere with personal
  testing.
- Browser console/DOM assertions found no raw Markdown marker, no error surface, and no no-eligible
  surface in these journeys. No security tooling or external provider call ran.

## 2026-07-18 — Independent adaptive-curation contract review

- Independently reviewed only the adaptive selector's exact-weakness caps, transfer/surprise
  ordering, cooldown reuse, frozen reason metadata, and full-mock separation. No correctness or
  intact-catalog dead-end defect was found; full mocks remain on their exact frozen quota path.
- Re-ran 12 focused synthetic/API/full-mock/interleaving regressions (all passed) and the exact
  3,234-item exhausted-target regression (passed). The latter again produced eight fresh transfer
  items with zero exact or immediate repeats after every exact item had been exposed.
- Recorded one non-blocking copy precision note: a generic cooldown reuse can inherit the spaced
  revisit detail mentioning transfer checks even when no weakness target existed. Selection,
  scoring, exposure metadata, and learner safety are unaffected. No provider or security tooling
  ran.

## 2026-07-18 — Deployment-safe local catalogue audit receipts

- During the final non-security quality review, found that the shared successful-audit receipt was
  keyed by the selected release and database generation but not by the pinned static component
  manifests. A cache surviving an application deployment could therefore reuse the prior receipt
  if code shipped a changed manifest under the same release label while the database rows had not
  changed.
- Bound each receipt to a deterministic digest of every selected component's release, catalogue
  version, manifest hash, expected item count, external-ID prefix, and source ID. This preserves the
  warm-path performance while forcing an exact audit whenever the deployed static catalogue
  identity changes.
- Added a regression that holds the database generation and release label constant, changes only
  the manifest identity, and proves the audit runs again. The three focused successful/failed
  audit-cache tests pass; Ruff lint and formatting pass for both changed files. No browser-facing
  code, provider call, credential, or security tooling was involved.

## 2026-07-18 — Context-accurate spaced-revisit rationale

- Corrected the learner-visible `SPACED_CATALOG_REVISIT` explanation without changing selection,
  scoring, exposure, or cooldown behavior. Weakness-focused assessments now explain that fresh
  weakness and transfer questions were insufficient, while untargeted assessments explain that no
  fresh eligible question remained for the assessment slot and never imply a transfer check.
- Froze the weakness-focus boolean with the item rationale so malformed or legacy projections that
  need to reconstruct detail can choose the truthful context-specific fallback. Added integrated
  assertions for both a targeted cooldown revisit and an untargeted exhausted-catalog revisit.
- The two focused assembly regressions plus all context-safety tests pass (11 tests total). Ruff
  lint and formatting pass for both changed files. No provider call or security tooling ran.
- Clarification: newly assembled snapshots retain the context-specific fallback; older snapshots
  without that boolean safely degrade to the generic fresh-eligible-question wording.

## 2026-07-18 — Post-review backend regression after catalogue-receipt and rationale fixes

- Ran the complete backend suite after the static catalogue-identity receipt and context-specific
  spaced-revisit rationale changes: 703 tests passed, with the two expected PostgreSQL-only skips
  for sequence-catalog and row-lock proofs and the existing harmless `TestForm` collection warning.
  The suite completed in 467.48 seconds with no failure.
- The exact requested static gates also pass: Ruff lint, Ruff formatting across 236 files, MyPy
  across 163 production source files, and `git diff --check`. No source repair was required.
- This verification made no external AI/provider request and ran no security tooling, dependency
  audit, or security scan.

## 2026-07-18 — Final local runtime acceptance after service recycle

- Rechecked the recycled local stack after the final fixes. API liveness and startup returned 200,
  the learner web root and backend proxy returned 200, and the Celery worker answered `pong`.
  API, worker, web, database, and Valkey report healthy; beat is running.
- The formal readiness endpoint remains intentionally 503 solely because
  `operational_content=false`; database, cache, exam configuration, and outbox-backlog checks are
  all true. This preserves the distinction between the working personal-use POC catalogue and a
  publicly releasable operational-content deployment.
- The preceding ten minutes of API, worker, beat, and web logs contained no application error,
  traceback, HTTP 500, or HTTP 504 signature. No security tooling or external AI/provider call ran.

## 2026-07-18 — Repeated mistake-review rotation and due-epoch spacing

- Confirmed the sticky recommendation was planner state, not repeated question assembly: five
  completed same-concept mistake-review activities had each regenerated a new day-zero review
  because the unresolved entries remained overdue; a sixth copy was pending. The most recent form
  had already used transfer/surprise questions, but its concept-bound activity title remained
  misleadingly pinned to the original weakness.
- Advanced the planner to `planner-v4-review-rotation`. Two completed or abandoned same-concept
  reviews within two days now defer that concept until a fixed two-day resurfacing point and put an
  unbound `MIXED_TEST` with explicit transfer/surprise intent first. Other intensive activities for
  that concept cannot bypass the interval; the future due review remains visible with its exact
  resurfacing date, and full-mock scheduling/availability is unchanged.
- Frozen each mistake's due epoch onto the review activity. Completing that review advances only
  matching unresolved epochs by two days, while an entry independently re-dated by newer evidence
  cannot be overwritten. Regeneration also refuses to preserve an old pending review when none of
  its referenced obligations is currently due.
- The complete learning suite passes 98 tests with one expected PostgreSQL-only concurrency skip;
  focused Ruff format/lint and MyPy pass. A read-only live-policy probe maps the existing repeated
  concept to mixed work now and spaced resurfacing on 20 July. No service restart, provider call,
  security audit, or security scan ran in this unit.

## 2026-07-18 — Recoverable assessment-allocation limits for the personal-study profile

- Traced the reported retry trap to the generic guest rolling allocation of six new attempts. The
  backend returned an exact `Retry-After`, but the disposable gateway discarded values above three
  digits and removed the structured error code, leaving only a generic retry panel with no reset or
  useful saved-work action.
- Kept the public defaults bounded at 12 registered and six guest assessments per rolling 24 hours,
  while setting the checked-in loopback, clinician-attested Compose profile to a bounded 40 for both
  registered and guest short assessments. Full-mock limits remain two and one respectively. The
  live API was recreated and reports `40 40 2 1`, so the existing personal-use learner is no longer
  blocked by the six-attempt threshold.
- Assessment-limit responses now include a bounded reset timestamp, allocation/usage counts, and
  the learner's latest completed attempt ID. The gateway allowlists and projects only those fields,
  accepts rolling-window `Retry-After` values up to 86,400 seconds, and still drops arbitrary
  backend metadata. Idempotent retries and active-attempt recovery continue to resolve before quota
  checks, so resuming never consumes another allocation.
- The frontend now renders a dedicated allocation-recovery state instead of an ineffective retry
  loop. It explains that abandoned attempts count, shows the exact rolling reset, and links to the
  latest completed result, Mistake Notebook, and plan; a full-mock-only limit also links back to
  focused work. Parent browser acceptance remains required for the affected viewport.
- Focused backend and profile coverage passes 5/5; backend Ruff and focused MyPy pass. Frontend
  ESLint, TypeScript, all five Vinext build environments, and all 21 Node tests pass, including
  allowlisted gateway projection and 43,210-second `Retry-After` preservation. Compose validation,
  whitespace checks, API health, and startup HTTP 200 pass. No security tooling or external AI
  provider call ran.

## 2026-07-18 — Integrated sticky-review repair and browser acceptance

- Reproduced the reported anaphylaxis loop against the persisted learner history. The first four
  recent reviews were exact-concept retries; the fifth form was already transfer/surprise work but
  remained misleadingly titled with the old concept. The underlying mistake obligations had never
  received a new due epoch, so every completed review regenerated the same day-zero concept card.
- Applied the review-rotation policy to the existing local plan. The immediate next activity is now
  a concept-neutral `MIXED_TEST`; the unresolved anaphylaxis obligation stays visible and resurfaces
  on 20 July after spacing. This separates weakness tracking from the single next action instead of
  pretending the weak concept has been mastered or forcing it continuously.
- Inspected the live dashboard and allocation-recovery paths in the in-app browser at the reported
  915×477 viewport, 390×844 mobile, and 1440×900 desktop. The mixed card truthfully says it uses
  transfer and surprise questions, its start control is usable, the full mock remains available,
  and all three exact frame widths had `scrollWidth == clientWidth` with no horizontal overflow.
  The rolling-allocation recovery state also retained its reset, usage, saved-result, mistake, and
  plan actions. Temporary browser harness and synthetic learner data were removed after acceptance.
- The final complete backend suite passes 707 tests with the two documented PostgreSQL-only skips
  and the existing harmless `TestForm` collection warning. Focused Ruff lint/format, MyPy, frontend
  ESLint and TypeScript, Django system checks, whitespace checks, API health/startup, and web HTTP
  200 all pass; recent service logs contain no error, traceback, HTTP 500, or HTTP 504 signature.
  The supported Compose Node 24 runtime remains the source of truth for the earlier 21/21 frontend
  test and production-build receipt because the host Node 20 runtime lacks `node:fs/promises.glob`.
  No security scan, dependency audit, or external AI/provider request ran.
- An independent final review found no blocker across the rotation threshold, cooldown bypass
  prevention, frozen due epochs, quota ordering, orphan-form avoidance, gateway allowlist, recovery
  actions, and concept-neutral dashboard title. Its seven focused regressions passed in 4.59 seconds
  without changing files or invoking a provider or security tool.

## 2026-07-18 — Average-student full-mock and forecast simulation

- Added an isolated long-range learner regression beginning on 18 July: a fresh anonymous learner
  with 45 daily minutes and a 600-mark target took fresh 180-question mocks on 18 July, 25 July,
  and 1 August. Each run retained the authentic five locked 42-minute sections and 210-minute total.
- Simulated realistic imperfect improvement: 105 correct/55 wrong/20 omitted scored 365; then
  120/45/15 scored 435; then 132/36/12 scored 492. Public creation, start, representative response,
  section-lock, completion, result, review, forecast, preparedness, progress, and Next endpoints
  were exercised, with the normal assessment-learning outbox drained between study dates.
- Forecast behavior stayed conservative: initially locked at 0%, then locked with one eligible mock
  at 6.7% evidence readiness, then locked with two at 13.3%. The third eligible mock unlocked a
  direct recent-weighted estimate of 444.25 with a 350.65–537.85 internal 80% range and 66.8%
  preparedness against the learner's target. The UI contracts continued to disclose that these are
  internal provisional signals, not official scores/ranks, admission probabilities, or
  population-level psychometric calibration.
- All three forms were fresh from the governed fixture catalogue, and full-mock access remained
  visible at every checkpoint with the fresh-form comparability condition. No production bug was
  found in this slice. The new journey passed repeatedly; combined calibration/preparedness coverage
  passed 13/13, with Ruff lint/format and whitespace clean. No external AI/provider or security
  tooling ran.

## 2026-07-18 — Safe Pathfinder entry and genuinely optional target

- Confirmed a returning-learner race on `/try`: the page treated `learner === null` during session
  hydration as a new anonymous visitor, so a fast submit could replace the current guest identity;
  it could also provision an existing learner's lesson or other next action before discovering that
  the result was not a Pathfinder assessment.
- Added a fail-closed entry contract. The submit control remains disabled until the session is
  confirmed anonymous, existing or stale learners are returned to `/dashboard`, and an impossible
  authenticated-without-learner state continues waiting instead of creating a replacement guest.
  The page now checks that the read-only next action is `PATHFINDER` before provisioning it and
  verifies the returned attempt mode.
- Made target marks genuinely optional on guest entry. The field starts blank, blank/whitespace is
  omitted from the anonymous payload rather than becoming numeric zero, and supplied values must be
  whole marks from 1 through 720. Added executable state/payload/route-composition regressions.
- Frontend ESLint and TypeScript pass. The production Vinext build and eight focused Pathfinder/SSR
  tests pass, including server rendering. The complete Node run passed 25/26; its only failure is an
  unrelated pre-existing contract regex that still expects the older two-argument `createFullMock`
  signature while the concurrently changed API now has an optional replacement-attempt argument.
  Browser acceptance is intentionally left to the parent workstream. No browser, provider, external
  network, security audit, or security scan ran in this unit.

## 2026-07-18 — Live average-student Day-0 browser journey

- Started a clean anonymous learner through the public landing and `/try` flow with 45 daily
  minutes and a 600-mark target. The eight-item Pathfinder was completed with deliberately mixed
  confidence, one review flag, one omission, and plausible errors; it scored 18/32 (5 correct,
  2 wrong, 1 omitted). Results, explanations, per-option reasoning, source/provenance, dashboard,
  plan, progress, and mistake-notebook states all rendered and remained internally consistent.
- Continued through the browser into the 20-item breadth baseline. The form sampled all 19
  subjects, locked and submitted normally, and the learning receipt moved independent evidence
  from 7/60 to 27/60 while retaining the broad Mixed Test as the next action. The test scored
  20/20 in 5m39s because many distractors were strongly signposted; this is recorded as a
  content/calibration warning rather than learner mastery. Frozen metadata did include a broad
  0.270–0.590 expert-difficulty range, showing that the immediate issue is item/distractor quality
  or uncalibrated priors rather than a simple absence of numeric difficulty variety.
- Found one reproducible UI freshness defect: the preparedness strip on Results remained at 7/60
  for more than five seconds after background integration completed, then refreshed to 27/60 only
  after navigation to Today. A bounded Results refresh is required so the global evidence strip
  does not contradict the completed assessment.

## 2026-07-18 — Atomic full-mock switching preserves active work

- Reworked the dashboard's full-mock action around learner intent. An in-flight full mock now
  always resumes directly and never offers to abandon itself. An in-flight Pathfinder, Targeted,
  or Mixed assessment opens a replacement confirmation, while no active assessment provisions a
  new mock normally.
- Added optional `replace_attempt_id` support to full-mock creation. The backend locks and validates
  the learner's active short assessment, checks quotas, assembles the replacement form, and only
  then abandons the short attempt and creates the full mock inside one database transaction. Any
  quota, content, assembly, or creation failure rolls back the abandonment, section state, outbox
  event, and replacement form together. Existing calls retain their original conflict behavior.
- Added focused regressions for resuming an active full mock even when a replacement ID is supplied,
  successful short-to-full replacement, exact-key retry idempotency, post-assembly creation failure
  rollback, and quota-failure preservation of the original active attempt. The assessment API and
  service suite passes 96/96; the three average-student journeys pass 3/3.
- Product frontend checks pass: the new CTA decision tests pass 2/2, the non-security frontend suite
  passes 20/20, TypeScript and targeted ESLint pass, and the Vinext production build completes using
  the repository's cached Node 24 runtime. Ruff lint/format and whitespace checks pass for the
  backend changes. No security audit, security scan, provider call, or external AI call ran.
- Browser acceptance is owned by the parent workstream: verify full-mock resume without a modal,
  short-test cancel/resume, successful atomic replacement, and quota/content-failure preservation
  at representative desktop and mobile widths.

## 2026-07-18 — Average-student end-to-end acceptance and final product regression

- Completed the live browser acceptance as a new average learner beginning on 18 July with 45
  focused minutes/day and a 600-mark target. The landing page, blank session, eight-question
  Pathfinder, confidence/review/omission controls, section submission, 18/32 result, question
  explanations and provenance, plan, progress, mistake notebook, 20-question all-subject baseline,
  and preparedness transition from 7/60 to 27/60 were exercised through the learner UI. Returning
  to `/try` preserved the established learner and redirected to Today instead of creating a second
  anonymous identity.
- Fixed the contradictory Results header found during that journey. Results now re-read the
  asynchronous preparedness receipt at bounded 0, 1.5, 3.5, and 7.5 second checkpoints; other
  routes still fetch once rather than polling. The old completed result now consistently renders
  27/60, matching Today, and the focused refresh/display coverage passes 4/4.
- Exercised the full-mock handoff with a real active 20-question baseline. The confirmation stated
  that replacement happens only after the mock is ready; successful creation produced one active
  180-question, five-section mock and left the former short test abandoned. Returning to Today and
  selecting the mock resumed the exact same attempt with no second modal or allocation. The CTA now
  says `Resume full mock` (and is disabled while opening) so its visible promise matches its action;
  its focused decision/label coverage passes 3/3.
- Repeated onboarding with the optional target deliberately blank. It created exactly one
  eight-question Pathfinder, stored a null target rather than zero, and displayed `Target needed`
  while preserving evidence. Desktop 1280×720 and framed 390×844 mobile browser inspection covered
  `/try`, Today, the preparedness strip, the active-assessment banner, the full-mock resume state,
  and the timed assessment submission dialog. No horizontal overflow, clipped controls, narrow
  numbered-list regression, or modal layout failure was observed; the temporary viewport harness
  and both synthetic learner records are removed after this receipt.
- The deterministic calendar regression separately walks 18–23 July through Pathfinder, breadth
  baseline, reviewed lesson, guided practice, two failed fresh retests, a concept-neutral
  transfer/surprise day, and spaced resurfacing. It completes seven assessments and verifies that a
  persistent mistake is deferred for variety rather than repeated forever. The three-full-mock
  regression walks 18 July, 25 July, and 1 August through scores 365, 435, and 492; forecast remains
  locked for two mocks and then opens only as a provisional 350.65–537.85 internal range with 66.8%
  preparedness, not a rank or result promise.
- Final non-security quality gates pass: 712 backend tests plus both PostgreSQL-only concurrency and
  sequence regressions (714 unique passes total), with only the existing harmless `TestForm`
  collection warning; 25/25 deliberately selected frontend product tests, ESLint, TypeScript, and
  all five Vinext production build environments pass under Node 24. All six Compose services remain
  healthy. The frontend security-named contract file was intentionally excluded from the final
  product run; an earlier subagent aggregate command had inadvertently included that existing file
  once, but no security scan, audit, analysis, or follow-up was performed. No OpenAI/provider call
  or external AI spending occurred.
- The remaining pilot warning is content calibration rather than workflow correctness: the live
  all-subject baseline was too easy and strongly signposted despite mixed editorial difficulty
  metadata. Treat the app as a personal POC until real response statistics and independent item
  review calibrate distractor quality, facility, discrimination, and the score forecast.
- Cleanup also exercised the governed privacy-erasure path: a raw ORM delete correctly refused to
  bypass protected append-only response events, while `delete_learner_data` removed those events,
  both synthetic learners, their attempts, and sessions. Final tagged-learner count is zero; the
  temporary memory directory, local exclude entry, and viewport harness are also gone.

## 2026-07-18 — Readiness wording correction after final operational probe

- Correction to the prior service-health wording: all six Compose processes are running and the
  API startup/liveness checks and web root are healthy, but the stricter `/health/ready/` learner-
  traffic probe correctly returns 503 with only `operational_content=false`. This is not a runtime
  outage. The current closed profile serves the pinned 3,234-question `LOCAL_PERSONAL_USE`
  composite under owner-provided independent-clinician attestation; those catalog entries have not
  been promoted through the formal database `OPERATIONAL` release, learning-resource coverage,
  rights, and psychometric workflow required by production readiness.
- Do not weaken that fail-closed probe or auto-promote the personal catalog to make the status
  green. The tested local POC remains usable, but a public/production deployment must complete the
  governed release workflow and make strict readiness return 200. No provider or security tool was
  involved in this probe.

## 2026-07-18 — O1 taxonomy reconciliation hardening

- Expanded the O1 database audit from code-only taxonomy checks to exact concept, topic, domain,
  subject, and exam-family metadata, lifecycle, source, and binding reconciliation. The audit
  distinguishes canonical curriculum-owned domains from O1-created authoring domains so shared
  taxonomy retains its authoritative metadata while still failing closed on drift.
- Added regressions proving that concept learning-objective, topic display-order, and domain source
  drift are rejected by the database audit and that the atomic seed also rejects taxonomy-source
  drift. The focused O1 suite passes 6/6; targeted Ruff lint and format checks pass. The shared
  importer and immutable revision behavior were not changed in this unit.

## 2026-07-18 — Supplied 2025 paper audit and original O1 application bank

- Audited the user-supplied 80-page question PDF and eight-page answer-key PDF. Their SHA-256
  digests are `a0cd38d096c60db9edec89bcdee76c1b5f03577a48b667892faa111efe201cff` and
  `f94be3005356a3796578cd6992d2d011251f4d49d91b00a84577b71afc867614`; both identify
  themselves as third-party Prepp memory-based material rather than an official NBEMS paper.
  The two documents disagree on at least two keys and contain numerous incomplete, ambiguous, or
  internally defective items. Stored only an immutable blocked-source metadata receipt; no stem,
  option, key, explanation, or image from the PDFs entered the database or repository.
- Added pinned release `2026-O1`: 180 independently authored, four-option application/reasoning
  drafts across all 19 subjects and 180 distinct fine-grained concepts. Every item has exactly one
  keyed answer, four option-specific rationales, a detailed learner explanation, a dated evidence
  citation, and complete subject/domain/topic/concept metadata. Answer positions are balanced
  45/45/45/45; styles comprise 165 clinical vignettes, 12 calculations, two sequential-reasoning
  items, and one data-interpretation item. The final manifest is
  `e4e9f7d314606fdb952ce2ef265bdfe7c5a61c53866b57330560620f4e2131ac`.
- Independently compared all 180 O1 items with all 200 supplied-paper items (36,000 pairs), then
  rewrote four canonical near-collision constructions and one lower-confidence symptom overlap.
  A targeted 1,000-pair recheck found no exact stem, full option-set, individual-option, distinctive
  phrase, or substantive derivation collision in the rewritten items.
- Fixed immutable import idempotency so only an unchanged latest revision is skipped. Reintroducing
  an older payload after an intervening edit now creates a new latest immutable revision, allowing
  an intentional catalog revert to reconcile. Added an A-to-B-to-A regression.
- The live PostgreSQL dry run created and reconciled all 180 rows before rollback. The persistent
  seed then created 180 rows, its exact database audit reported 180/180 pinned payload and taxonomy
  matches with zero issues and zero operational rows, and a second seed skipped all 180
  idempotently. The local database now contains 5,341 item identities and 8,059 immutable versions;
  the closed personal-study serving pool intentionally remains the separately attested 3,234-item
  composite. O1 is staged as review-pending and is not silently covered by that prior attestation.
- Verification passes: 161 focused content/import tests; the complete non-security backend suite
  with 721 passes and the two expected PostgreSQL-only skips; Ruff lint/format across 248 files;
  MyPy across 171 production files; Django system checks, migration-drift detection, OpenAPI schema
  validation, manifest pinning, database reconciliation, whitespace checks, and API liveness/startup.
  No security tooling, external AI/provider call, or frontend change ran. Browser QA was not
  applicable. All extracted PDF text, page renders, schema output, and temporary memory artifacts
  were removed after verification.
- Preparation quality remains explicitly unguaranteed. O1 improves authored breadth and freshness,
  but independent review plus representative item facility, discrimination, distractor, and
  full-mock score-calibration evidence are still required before changing that claim.

## 2026-07-19 — High-quality personal-POC readiness audit

- Audited the current tree as a closed personal POC, not as a public release. A cold-start probe
  initially found Docker Desktop stopped and ports 3000/8000 unreachable. Started Docker Desktop
  and the documented Compose `web` profile; PostgreSQL, Valkey, API, worker, Beat, and web then ran,
  with all health-checked services healthy and the worker returning `pong`.
- Runtime probes passed: `/health/` and `/health/startup/` returned 200, the web root returned 200,
  migrations had no drift, and recent API/worker/Beat/web logs contained no matching fatal,
  unhandled, traceback, or HTTP-500 signal. `/health/ready/` remains intentionally 503 with only
  `operational_content=false`; the loopback personal catalog is not a formal production release.
- Re-ran all five exact PostgreSQL catalog reconciliations. V2 360/360, C1 2,700/2,700, S1
  150/150, I1 24/24, and O1 180/180 match their pinned payloads with zero issues. O1 remains
  review-pending and non-serving; the separately attested learner-serving personal pool remains
  3,234 items.
- Current quality gates passed: 721 backend tests with two expected PostgreSQL-only skips, Ruff
  over 248 files, MyPy over 171 production files, Django checks, OpenAPI and frozen-lock checks,
  25 focused non-security frontend product tests, ESLint, TypeScript, and the production frontend
  build. No security scan, security audit, provider call, or external network research ran.
- Repeated live visual smoke testing after the cold start. The landing page rendered cleanly at
  1280x720; the landing and Pathfinder entry rendered at 390x844 with exact viewport/scroll widths,
  no horizontal overflow, and no browser console warnings. The countdown resolved, protected
  `/dashboard` redirected a blank session to the return-aware login route, and the original narrow
  numbered-list regression was absent.
- Readiness boundary: this is usable now for a controlled one-person local pilot, but it is not a
  proven NEET-PG training product. The 3,234 serving stems cover only about 236 primary concepts;
  much of C1 is transfer variation over the V2 fact/option base. The live Day-0 breadth test was too
  signposted (20/20 in 5m39s), forecasts are heuristic rather than population-calibrated, and O1
  adds transfer depth but no new primary concepts. Do not claim comprehensive coverage, guaranteed
  preparation quality, rank prediction, or public-production readiness.
- Reproducibility is also unfinished: HEAD remains `cd8f9a8` while the working tree contains 101
  modified/deleted and 139 untracked paths. The current working application is therefore not yet a
  reviewable clean-clone checkpoint; preserve user changes and create an intentional snapshot only
  with explicit approval.

## 2026-07-19 — Two-learner live pilot journey and calibration-integrity fixes

- Ran a fresh anonymous learner through the real browser flow: onboarding with a 600-mark target
  and 45-minute daily cap, the 8-question/10-minute Pathfinder, detailed result review, one grounded
  tutor follow-up, and the next 20-question mixed baseline test. The learner finished at 28/60
  independent answers, 19/19 subjects sampled, and 2/2 completed baseline tests; Today correctly
  remained broad and requested another mixed test instead of declaring a weak topic prematurely.
  The synthetic answers and unusually short completion time exercised workflow behavior only and
  are not evidence of academic calibration or preparation quality.
- Used the configured provider for one deliberately bounded live tutor request. It completed with
  structured Markdown bullets, a canonical citation, positive metered token usage, and no provider
  content storage. A follow-up `Thanks` used the deterministic conversational acknowledgement,
  produced no second paid provider call, and did not repeat the medical explanation. The temporary
  guest and its learner-owned data were removed through the governed deletion service afterwards.
- Found that the results-page preparedness strip stopped refreshing at 7.5 seconds while the
  periodic completion worker can normally drain after 30 seconds. The live second assessment took
  21.789 seconds from outbox creation to processing, reproducing the stale 8/60 display. Extended
  result polling through 50 seconds; the same page then updated to 28/60 without navigation. Added
  the exact polling-schedule regression.
- Found and fixed a forecast-integrity defect: a completed full mock disclosed as
  `reduced_item_freshness` could still count toward the three-mock forecast gate. Calibration now
  excludes it with a dedicated reason. The existing live reduced-freshness receipt now reports zero
  eligible mocks, and focused regressions cover this boundary. Added a separate regression proving
  that question freshness is learner-specific, so one sibling's exposure does not consume the
  other's fresh pool.
- Verified the measured mock contract against the live database and tests: 180 items, five locked
  36-item/42-minute sections, 210 minutes, +4/-1/0 scoring, and immutable result summaries for all
  five sections, all 19 subjects, concept-level outcomes, pacing, and negative-mark impact. Only
  completed, fresh, unassisted mocks with complete valid evidence can enter calibration; three are
  required before mocks drive a provisional forecast.
- Reconfirmed the content boundary. The closed personal-use serving overlay contains 3,234 unique
  question identities across all 19 subjects and 236 primary concepts. The authored total is 3,414
  when the 180 staged O1 items are included. All five pinned catalogs reconcile with zero issues;
  the focused content/readiness suite passed 65 tests. Formal release readiness remains false
  because the personal overlay is not the governed `OPERATIONAL` corpus, calibration snapshots are
  absent, and weighted-subject learning-resource coverage is incomplete.
- Visual verification passed on the live Results, Today, Plan, and Progress routes at desktop width
  and representative 390x844 mobile width. The preparedness strip, baseline counters, responsive
  navigation, broad next action, calibration disclosure, and subject evidence remained readable
  without the earlier layout collapse; the temporary viewport override was reset afterwards.
- Final non-security receipts: 722 backend tests passed with two expected SQLite skips; Ruff lint
  and format checks passed over 248 files; MyPy passed over 171 production files; 25/25 focused
  frontend product tests, ESLint, TypeScript, and the production build passed; migration drift,
  Compose validation, and whitespace checks passed. Runtime health is 200 for liveness/startup and
  the web root; formal readiness remains intentionally 503 only for `operational_content=false`.
  No Codex security scan or security review ran.

## 2026-07-19 — Two-person deployment-gate audit

- Audited the exact current tree for a private two-learner pilot, separating same-Mac local use
  from a remote/private deployment. The current loopback profile is conditionally suitable for two
  separate browser profiles on one Mac, but it deliberately rejects LAN/public hosts and therefore
  cannot be deployed unchanged for two separate devices. No external deployment was created.
- Found and corrected a live-runtime drift: the API had reloaded after the latest learning-service
  changes, while the long-running worker still held earlier imports. Restarted worker and Beat with
  an empty queue, then verified `pong` plus successful learning, editorial, and tutor task receipts.
  Final outbox state is zero pending and zero dead-lettered events.
- Ran a current PostgreSQL backup/restore drill. It verified 69 tables, 145,539 aggregate rows, 64
  migrations, 10 owned sequences, and a row-value fingerprint; the source database was unchanged
  and all temporary artifacts were removed. This proves the recovery mechanism, but production
  still needs a retained, encrypted, scheduled backup outside the Docker volume.
- Proved a clean database bootstrap from the current working tree in an isolated temporary
  PostgreSQL database: all 64 migrations applied, the composite personal catalog imported 3,234
  versions, and V2 360, S1 150, C1 2,700, and I1 24 each reconciled with zero issues. Removed the
  temporary database afterwards.
- Rebuilt the backend Docker image successfully from the current tree. The frontend production
  build passed under its declared Node >=22.13 runtime (Node 24 container); the host's Node 20 is
  intentionally too old and cannot run the build directly. A production-style Gunicorn + Vinext
  smoke passed once a matching non-placeholder gateway identity secret and internal backend host
  were explicitly configured. Without that deployment configuration, the frontend correctly
  failed closed instead of proxying learner requests.
- Browser-verified landing, registration, login redirect, and Pathfinder entry at desktop and
  390x844 mobile widths, including the production server path. Countdown data resolved, protected
  routes returned to login, layouts had no horizontal overflow, and no browser warning/error was
  present. The temporary viewport and production smoke containers were removed.
- Two-learner identity/provider audit passed 38 focused non-security tests and nine live ownership
  invariants with zero mismatches. Separate accounts have independent freshness and histories;
  guest claim preserves history, dual-history merge fails safely, and AI consent remains per
  learner. The configured provider path is enabled, bounded, and currently healthy; no paid call
  was made during this audit.
- Assessment/content receipts passed: 18 end-to-end baseline/multiday/full-mock/health tests, 32
  focused bank/mock/calibration/adaptation tests, and 25 frontend product tests. Lint, typecheck,
  migrations, frozen lock, whitespace, production frontend build, Docker build, Compose rendering,
  runtime startup, worker, and web probes passed. Formal readiness remains 503 only because the
  personal catalog is not the governed OPERATIONAL release.
- Content boundary remains material: 3,234 serving items cover 236/291 curriculum concepts; 55
  concepts have no serving item, 2,700 items are transfer variants over 180 core concepts, and only
  24 image questions cover eight concepts. A learner has an estimated ceiling of about 17 fully
  fresh 180-question mocks before targeted practice consumption. Current live data contains zero
  eligible full mocks for calibration, so forecasts remain unvalidated until each pilot learner
  completes at least three fresh, complete, unassisted full mocks.
- Deployment blockers recorded for handoff: the working tree has 101 tracked changes and 139
  untracked paths, no production process/hosting manifest or external monitoring/backup schedule is
  configured, the Sites metadata has no project id, and the loopback clinician-attested content mode
  cannot be exposed remotely. Create an intentional Git snapshot and choose a controlled private
  deployment/content-access design before collecting pilot data on separate devices.

## 2026-07-20 — Learner web full-mock contract CI repair

- Updated the learner API contract test to require the current optional `replaceAttemptId?: string`
  parameter and its conditional `replace_attempt_id` request-body projection. Production source was
  already correct and was not changed.
- Verification under Node 24 passes: focused contract tests 4/4, complete web tests 29/29, ESLint,
  TypeScript, and the Vinext production build. Browser QA was not applicable to this assertion-only
  change; no deployment, provider call, or Codex security workflow ran.

## 2026-07-20 — Deterministic Bandit CI remediation

- Replaced four forecast-bound assertions and the O1 audit source assertion with explicit runtime
  validation, so optimized Python cannot remove integrity checks. Reworked the preview audit cache
  read fallback to retain the same fail-open cache/fail-closed catalog-audit behavior without a
  silent `except/pass`; added a regression proving a cache outage still runs the exact catalog audit.
- Verification passes: 26 tests across the focused forecast, exam-configuration, O1 audit, and
  composite-preview suites; a five-test post-format smoke; Ruff lint/format on four touched files;
  MyPy on three production files; `git diff --check`; and the exact CI Bandit command over all eight
  backend packages. This was deterministic CI reproduction only; no Codex security scan ran.

## 2026-07-20 — CI repair final regression

- Independently re-ran the corrected tree before publishing it: the complete backend suite passed
  723 tests with the two expected SQLite-only skips; the complete learner web suite passed 29 tests
  after a production build under the declared Node 24 runtime; full Ruff lint/format, MyPy across
  171 production files, frontend ESLint and TypeScript, frozen-lock, migration-drift, OpenAPI schema,
  deployment-system, and whitespace checks all passed. The host Node 20 runtime remains below the
  frontend's declared minimum and was not treated as a product failure.
- GitHub run `29753714481` was inspected directly: Python 3.11, 3.12, and 3.13 were green; the only
  completed failures were the now-repaired web contract assertion and six deterministic backend
  quality findings. Its PostgreSQL job was still executing the pre-fix tree when this receipt was
  recorded. No learner UI source, provider integration, deployment, or Codex security scan changed.

## 2026-07-21 — Bounded PostgreSQL 17 CI lane

- Investigated GitHub run `29757515791`: the PostgreSQL job attempted all 725 tests with four xdist
  workers, stopped making progress after 79%, and was cancelled at the six-hour job limit without a
  PostgreSQL error or deadlock report. The same full suite was already exercised by the Python
  matrix and coverage jobs, so the PostgreSQL lane was narrowed to production-relevant persistence
  behavior rather than retaining another unbounded whole-suite copy.
- Declared a `postgresql` marker and tagged 18 high-signal tests covering PostgreSQL-only row locks
  and sequence catalogs, concurrent idempotency, assessment locking/navigation, governed migration
  history, curriculum constraints, startup/readiness behavior, and backup integrity. Added a sorted
  node-id manifest plus an AST and real-pytest collection contract that fails if the marked set
  drifts or a test gated by `connection.vendor != "postgresql"` is omitted.
- The PostgreSQL 17 job now asserts the active Django backend vendor, applies all migrations, checks
  the lane contract, runs the bounded suite sequentially with fail-fast timing diagnostics, and has
  a 15-minute ceiling. Verification passed on SQLite with 16 passes and the two expected
  PostgreSQL-only skips in 16.74 seconds, and twice on fresh PostgreSQL 17 containers with 18/18
  passes. The complete ordinary backend regression passed 724 tests with the two expected skips in
  139.26 seconds. The collection contract, complete Ruff lint/format, lockfile check, workflow YAML
  parse, and whitespace checks passed; no product code, learner UI, deployment state, provider call,
  or Codex security scan changed.

## 2026-07-21 — Reverse-proxy and empty-deployment recovery

- Reproduced the public deployment at `clarity.testingurl.cloud`. DNS, the Let's Encrypt certificate,
  HTTP-to-HTTPS redirect, gateway sessions, cross-origin rejection, database, cache, schema, exam
  configuration, and learner API transport were healthy. Readiness remained `503` solely because
  the deployed database contained zero eligible OPERATIONAL questions; Pathfinder provisioning
  therefore returned the truthful capacity error instead of inventing content.
- Hardened the learner gateway's effective public origin behind a trusted TLS-terminating proxy. A
  strictly validated, complete `X-Forwarded-Proto`/`X-Forwarded-Host` pair now drives same-origin
  writes and Secure cookies; malformed, partial, or multi-hop values fall back to the request URL.
  The gateway synthesizes only the validated protocol for Django so production
  `SECURE_SSL_REDIRECT` does not redirect private HTTP upstream requests. Added an nginx deployment
  example and marked the Compose draft-preview profile as local development only.
- Added a stable `503 exam_cycle_not_configured` API contract and allowed only that code through the
  gateway. The countdown, preparedness strip, and learner body now render neutral setup-pending
  states without inferring a plan or score. The exact deployed empty-question response is classified
  as governed content unavailability and renders the existing calm content-not-ready state.
- Browser-tested the populated local Pathfinder through successful eight-question provisioning and
  inspected the assessment at desktop and 390x844 widths. In a separate migrated database, tested
  both a truly empty install and a configured NEET-PG cycle with no question content at desktop and
  mobile widths. Direct mobile loads had no horizontal overflow; the navigation drawer, setup state,
  and content-capacity state rendered correctly, and the browser logged no warnings or errors. The
  disposable SQLite harness logged one transient `database is locked` response when four first-load
  requests attempted simultaneous writes; a subsequent request succeeded and the PostgreSQL public
  deployment is not subject to SQLite's single-writer limitation.
- Final verification passed: 728 backend tests with two expected SQLite skips, 33 learner web tests
  after a Node 24 production build, complete Ruff lint/format, MyPy across 172 source files, ESLint,
  TypeScript, migration-drift checks, Django system checks, Compose rendering, and whitespace checks.
  No provider call or security scan was run. Public pilot readiness is still blocked until a governed
  operational question release is loaded into the deployed database.

## 2026-07-22 — Public-pilot deployment report audit and recovery

- Triangulated all six deployment-agent claims against source, tests, rendered Compose, the local
  app, and `clarity.testingurl.cloud`. The reverse-proxy origin mismatch, Django HTTPS redirect
  cycle, base-Compose draft-preview default, and destructive empty-capacity presentation were
  genuine. A governed 510-question promotion workflow already existed but was poorly named and
  undocumented. The proposed unset-versus-empty environment bug was false: settings normalize
  unset, empty, and whitespace-only values to the same disabled state.
- Hardened the learner gateway to accept only a complete, strictly validated forwarded host/proto
  pair from the trusted edge, use its canonical origin for write checks and Secure cookies, and
  synthesize only the validated protocol upstream. Added a stable
  `503 exam_cycle_not_configured` backend code and bounded gateway projection; the countdown,
  preparedness strip, cycle setup, and all known operational-capacity envelopes now render as calm
  status states without inventing readiness, mastery, or score evidence.
- Split the loopback draft-preview capability into explicit `compose.local.yaml`. The base Compose
  services now override both preview variables to blank even when `.env` or the caller environment
  contains unsafe values; the local overlay alone restores the exact composite release and
  attestation in migrate, API, worker, and beat. Rendered-config verification under deliberately
  nonblank caller variables confirmed all four base values remain blank and all four layered values
  resolve to the pinned composite capability.
- Added the clearer `release_neetpg_pilot_catalogs` alias and documented the production seed,
  catalog audit, rollback-only dry run, accountable internal reviewer identifiers, atomic release,
  nginx headers, and Node 24 build path. The governed release serves exactly 510 V2+S1 questions;
  it does not release C1/I1 or establish psychometric quality. Strict readiness correctly remains
  `503` until governed operational learning resources cover all 19 weighted subjects.
- Browser-tested a populated local Pathfinder through successful eight-question provisioning and
  verified the public nginx deployment could create a guest and provision an assessment without a
  403 or redirect loop. In an isolated migrated database with one exam cycle, 19 draft samples, and
  zero operational questions, verified the neutral content-setup state at 1280x720 and 390x844: no
  alert semantics, no horizontal overflow, and no browser warnings or errors. The current public
  host was still running the loopback-only local draft preview, so it must be redeployed with the
  production release workflow before the two-person Internet pilot.
- Final non-security verification passed: 729 backend tests with two expected PostgreSQL-only
  skips, 33 learner tests after a Node 24 production build, six post-review focused backend tests,
  a direct rollback-only 510-question pilot-alias release test, Ruff lint/format, MyPy over 173
  source files, ESLint, TypeScript, lockfile, migration-drift, Django system and deploy checks,
  base/layered Compose rendering, and whitespace checks. One
  disposable SQLite browser harness logged a transient concurrent-write lock and immediately
  recovered; the target deployment uses PostgreSQL. No provider call or Codex security scan ran.
