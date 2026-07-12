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
