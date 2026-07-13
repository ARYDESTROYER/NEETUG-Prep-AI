# Content operations and psychometric calibration

This runbook describes the safe path from an owned/licensed question payload to learner-serving NEET-PG content. It does not turn synthetic scaffolds, recalled questions, or unreviewed imports into medical content.

## Invariants

- Import is ingestion, not approval. Every imported revision starts as non-current `DRAFT` content.
- Import payloads cannot supply review decisions, reviewer identities, approval timestamps, or source approvals.
- Reusing the same canonical payload is idempotent. Changing governed item content creates a new revision and never mutates a published revision.
- Actual/recalled/memory-based NEET-PG questions and unclear-rights content fail validation.
- Clinical, item-writing, item citation, item rights, source editorial, and source rights decisions are append-only audit records with required notes and idempotency keys.
- The clinical and item-writing approvers must be different named people.
- Promotion is a separate command that reruns every structural, provenance, rights, review-field, and audit-evidence gate.
- Calibration is observational. It creates immutable snapshots and never changes `DRAFT`, `FIELD_TEST`, `OPERATIONAL`, or other serving status.
- Synthetic/development-only, unverified, recalled, draft, retired, and quarantined content is never calibration-eligible.

## 1. Validate and import a batch

Run the exact batch through the transactional dry run first:

```bash
uv run python manage.py import_question_bank questions.jsonl --dry-run
```

The JSON report contains:

- `created`: new item identities that would receive version 1;
- `revised`: existing items that would receive a new immutable revision;
- `skipped`: canonical payloads already present;
- `failed`: invalid rows, each with its one-based index, external ID when supplied, and error;
- `gate_blocked`: structurally valid rows that still need governance or requested a serving state the importer will not grant.

Dry-run writes are rolled back as one outer transaction while per-row savepoints preserve realistic duplicate and revision behavior inside the batch. Fix every failed row, archive the dry-run report with the batch/change ticket, and then execute the same file without `--dry-run`.

```bash
uv run python manage.py import_question_bank questions.jsonl --stop-on-error
```

`--stop-on-error` is useful for controlled releases. Omitting it collects all row-level failures while committing valid rows independently.

## 2. Record explicit human review

Use `review_question_content` for each decision. The operator supplies the target, one gate, a terminal decision (`APPROVED` or `REJECTED`), a named reviewer identity, useful notes, and a unique idempotency key.

Source gates:

```bash
uv run python manage.py review_question_content --source-id SOURCE_UUID --gate SOURCE_EDITORIAL --decision APPROVED --reviewer source-editor@example.org --notes "Primary citation and provenance verified" --idempotency-key TICKET-source-editorial-v1
uv run python manage.py review_question_content --source-id SOURCE_UUID --gate SOURCE_RIGHTS --decision APPROVED --reviewer rights@example.org --notes "Licence scope and reuse rights verified" --idempotency-key TICKET-source-rights-v1
```

Item-version gates:

```bash
uv run python manage.py review_question_content --item-version-id VERSION_UUID --gate MEDICAL --decision APPROVED --reviewer clinician@example.org --notes "Stem, key, rationales and explanation clinically verified" --idempotency-key TICKET-medical-v1
uv run python manage.py review_question_content --item-version-id VERSION_UUID --gate ITEM_WRITING --decision APPROVED --reviewer item-editor@example.org --notes "Single-best-answer and distractor quality verified" --idempotency-key TICKET-item-writing-v1
uv run python manage.py review_question_content --item-version-id VERSION_UUID --gate ITEM_SOURCE --decision APPROVED --reviewer citation-editor@example.org --notes "Item claims trace to the cited source" --idempotency-key TICKET-item-source-v1
uv run python manage.py review_question_content --item-version-id VERSION_UUID --gate ITEM_RIGHTS --decision APPROVED --reviewer rights@example.org --notes "Item-level ownership and licence metadata verified" --idempotency-key TICKET-item-rights-v1
```

Retrying an identical request with the same key returns the original audit record. Reusing a key for a different payload is rejected. Rejections remain in the decision history; a later corrected approval uses a new key. Published/quarantined versions and sources cited by locked content cannot be reviewed in place—create a new revision/source record.

The Django admin exposes audits and calibration snapshots read-only. It is not an approval editor.

## 3. Validate readiness and promote

Inspect aggregate operational readiness:

```bash
uv run python manage.py report_content_readiness
uv run python manage.py report_content_readiness --fail-not-ready
```

The report is safe for operational logs: it contains IDs, counts, deficits, and readiness booleans, never stems, options, answer keys, rationales, or explanations. It reports full-mock count readiness, per-subject deficits against the published editorial weightage profile, concept coverage, approved learning-resource coverage, and calibration coverage. `content_serving_ready` means only that these automated content gates pass. `psychometric_launch_ready` is deliberately `null`: software cannot infer qualified psychometric and clinical sign-off from the existence of calibration rows. The `--fail-not-ready` form gives CI/release tooling a nonzero result for the content-serving gates only.

Promotion remains per immutable version:

```bash
uv run python manage.py promote_question_version VERSION_UUID
```

Promotion fails closed unless all six audited approvals and every existing content gate pass. It is the only supported path to `OPERATIONAL`; the importer and calibrator cannot call it implicitly.

## 4. Calibrate and recalibrate

First preview eligible items and sample sizes:

```bash
uv run python manage.py calibrate_question_bank --min-responses 30 --operator psychometrics@example.org --dry-run
```

Optionally scope the run with repeatable `--item-version-id VERSION_UUID` arguments. Then persist snapshots:

```bash
uv run python manage.py calibrate_question_bank --min-responses 30 --operator psychometrics@example.org
```

The current classical-test-theory snapshot uses completed responses only when the item was actually exposed (`first_seen_at` is present). Correct answers contribute 1; incorrect answers and deliberate exposed omissions contribute 0. Never-shown rows created when scoring a timed-out or otherwise unfinished form are excluded, preventing both omission inflation and unseen-item deflation. The snapshot records exposed-response count, correct count, facility, `1 - facility` difficulty, and item/rest-score discrimination when the available form shape has nonzero variance. An evidence fingerprint includes response state/outcome and makes reruns idempotent. Additional completed responses produce a new immutable snapshot rather than overwriting history.

These statistics are diagnostics, not automatic medical/editorial decisions. Before production use, a qualified psychometrician must define representative sample thresholds, cohort/attempt inclusion rules, exposure controls, differential-item-functioning review, confidence intervals, parameter drift thresholds, and retirement/quarantine procedures. No threshold in this command auto-promotes, auto-retires, or rewrites an item.

## Launch boundary

Passing software checks is not clinical approval. Before learner launch, the operator still needs:

- enough independently authored/licensed and six-gate-approved items for the intended forms and exposure buffer—not merely one 180-item mock;
- approved, versioned teaching resources for every weighted subject;
- clinician-led content review and representative psychometric validation;
- privacy/data-protection, copyright/licensing, exam-integrity, security, load/cost, backup/restore, and disaster-recovery sign-off;
- an incident process for answer-key disputes, quarantine, evidence invalidation, corrections, and learner communication.

The 1,900 deterministic development scaffolds are useful for infrastructure and load testing only. They remain `development_only` drafts and must never be counted as a production question repository.
