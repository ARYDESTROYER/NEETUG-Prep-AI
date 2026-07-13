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
