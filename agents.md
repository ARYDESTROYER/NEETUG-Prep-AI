# Agent Instructions

@journal.md
@memory.md

This repository is building a personalized NEET-PG examination and learning platform. The governed backend lives at the repository root; the learner frontend is an intentionally disposable unit under `web/` and must remain removable without breaking backend builds, migrations, workers, tests, readiness, or APIs.

Before starting development work, read `journal.md` to understand prior decisions, progress, experiments, blockers, and next steps. During development, use it as the project's personal engineering journal: add a dated entry after every meaningful unit of work, decision, investigation, test run, migration, or newly discovered blocker. Keep entries concise but specific enough that the next developer or agent can resume without reconstructing the context.

Use the ignored local `memory.md` as a short-lived working ledger for the current task and update it whenever the active hypothesis, changed files, verification state, or next action changes. It exists to survive context compaction, is not a substitute for the append-only journal, and must never contain secrets, credentials, API keys, access tokens, or sensitive learner data.

Do not rewrite or delete earlier journal entries. Correct an earlier entry with a new dated note so that the decision history remains visible. Never record secrets, API keys, access tokens, credentials, or sensitive student data in the journal.

The current product phase is full-stack implementation, content operations, calibration, and production readiness. Every frontend change must be inspected in the browser on the affected route at the reported viewport and at representative desktop and mobile widths, in addition to lint, type, build, and automated tests. Record visual-regression findings and fixes in `journal.md` so work remains recoverable after context compaction.

Prefer official NEET-PG/NBEMS/NMC sources for exam facts, label estimates as estimates, and treat coaching-provider weightage tables as non-authoritative. Protect question provenance, copyright, exam integrity, student privacy, and the uncertainty in any mastery or score prediction.
