# Content operations and psychometric calibration

<!-- markdownlint-disable-file MD013 -->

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

## External candidate quarantine and adaptation

The external-candidate pipeline is separate from the governed importer above. It
can stage pinned source rows for deduplication, taxonomy work, and rights review,
but it cannot make any row learner-visible. A successful fetch still produces
`rights_status=PENDING`, `status=QUARANTINED`, and zero operational items.
The frozen local counts and artifact fingerprints are recorded in the
[external corpus staging audit](external-corpus-audit.md).

The release sequence is deliberately one-way and fail-closed:

| Stage | Required operator action | Result | Learner-serving |
| --- | --- | --- | --- |
| 1. Staging | Fetch or import one exact allowlisted partition | Rights-pending snapshot plus quarantined candidates and immutable provenance | No |
| 2. Mapping review | Remap aggregates, then bind one current concept with a named reviewer | Complete human-reviewed subject/domain/topic/concept/weightage hierarchy | No |
| 3. Rights decision | Record an append-only decision for the exact snapshot | Approved or rejected rights projection with scope and recheck evidence | No |
| 4. Adaptation | Author a separate immutable, evidence-cited, four-option derivative | Payload-hashed adaptation linked to one candidate and source row | No |
| 5. Adaptation approvals | Obtain `EDITOR`, then `INDEPENDENT`, approval from distinct people | Both append-only decisions bound to the exact payload hash | No |
| 6. Governed draft | Promote the exact candidate/provenance/adaptation tuple | Non-current `DRAFT` with external lineage; never direct publication | No |
| 7. Six standard reviews | Approve source editorial, source rights, medical, item-writing, item citation, and item rights gates | Fully audited governed version | No |
| 8. Operational promotion | Run `promote_question_version` after every gate passes | `OPERATIONAL` only through the ordinary governed manager | Only now |

Fetch the two allowlisted immutable JSON sources directly from their reviewed
commits:

```bash
uv run python manage.py fetch_external_candidates \
  --dataset HPAI-BSC/CareQA \
  --revision 1d976cc544ccb9dfc96e14439e6840e8a810cec5 \
  --config CareQA_en --split test --stop-on-error

uv run python manage.py fetch_external_candidates \
  --dataset ANR-MALADES/MediQAl \
  --revision 5af34948a74c7b8807c476204a21149ffb00ea2c \
  --config mcqu --stop-on-error
```

HEAD-QA uses immutable Parquet source artifacts and an audited normalized JSONL
conversion. The conversion must remove exactly the image-dependent rows listed
in `question_bank/data/headqa_image_exclusions.jsonl`; both the original and
normalized SHA-256 values are enforced by the allowlist. Import each split with
the exact source file, immutable locator, and versioned procedure:

```bash
uv run python manage.py import_external_candidates headqa/train.jsonl \
  --dataset EleutherAI/headqa \
  --revision 3860ebd7b109f45dfa97a9c8cb31b564165ca0f1 \
  --config en --split train --source-file headqa/train.parquet \
  --source-file-locator https://huggingface.co/datasets/EleutherAI/headqa/resolve/3860ebd7b109f45dfa97a9c8cb31b564165ca0f1/en/train.parquet \
  --normalization-method headqa-pyarrow-jsonl-v1+image-exclusion-v1 \
  --stop-on-error
```

Repeat for `validation` and `test` with their matching files and split names.
Never substitute `main`, `latest`, `refs/convert`, a mutable Drive object, or a
locally edited artifact. Count, source-row identity, source hash, normalized
hash, and exclusion-manifest mismatches fail closed before approval.

Re-run the deterministic local subject/domain/weightage mapping and inspect only
safe aggregate output:

```bash
uv run python manage.py remap_external_candidates --dry-run
uv run python manage.py remap_external_candidates
uv run python manage.py classify_external_candidates --dry-run
uv run python manage.py classify_external_candidates
uv run python manage.py report_external_candidates
```

The classifier reads provenance metadata, never candidate stems/options/keys.
It requires the exact allowlisted revision, partition, adapter, language,
content role, normalization procedure, artifact hashes, admission report, and
actual row count. Its typed source-exam projection records language,
translation method, source category/year/identifier, cognitive class, and an
explicit NEET-PG relationship. A dataset name alone cannot produce a pinned
classification, and no public source is inferred to have appeared in a
NEET-PG paper.

Load and report the separate append-only weightage research ledger:

```bash
uv run python manage.py seed_neetpg_weightage_evidence
uv run python manage.py report_neetpg_weightage_evidence --format json
```

The built-in manifest is hard-bound to the exact current NEET-PG 2026
family/cycle/blueprint/profile versions. It stores official format evidence,
excluded historical/secondary estimates, artifact receipts, and grouped-subject
membership only. It never publishes or rewrites a weightage profile.

Automatic mapping is a proposal. It deliberately stops at the granularity
actually present in the source; it does not invent a topic or concept. A named
editor must select a current concept before adaptation:

```bash
uv run python manage.py review_external_candidate_mapping CANDIDATE_UUID \
  --concept CURRENT_CONCEPT_CODE \
  --reviewer taxonomy-editor@example.org \
  --notes "Source label, hierarchy, and current editorial weightage checked"
```

Rights review is append-only and dataset-snapshot specific. An approval command
requires a real rights holder, licence/terms URL, publisher, attribution, change
notice, permitted scope, recheck/expiry policy, and takedown contact. Do not run
this illustrative template until counsel has verified the exact source chain:

Every capability is an independent, explicit Boolean and defaults to `false`.
Neither an open-licence label nor free-text scope implies any capability. Select
only the flags supported by the reviewed grant: internal review/storage,
derivative creation, translation, commercial learner delivery, and sending
source content to an external processor or LLM are separate decisions.

```bash
uv run python manage.py review_external_dataset_rights SNAPSHOT_UUID \
  --decision APPROVED --reviewer rights-counsel@example.org \
  --notes "Exact source chain and reuse scope verified" \
  --idempotency-key RIGHTS-TICKET-SNAPSHOT-v1 \
  --provenance-basis OPEN_LICENSE --rights-holder "VERIFIED HOLDER" \
  --license-name "VERIFIED TERMS" --license-url https://example.org/verified-terms \
  --publisher "VERIFIED PUBLISHER" --attribution "REQUIRED ATTRIBUTION" \
  --change-disclosure "Translation and adaptation changes disclosed" \
  --approved-scope "EXACT APPROVED PRODUCT SCOPE" --recheck-at 2026-10-01 \
  --source-updated-at 2024-01-01 --takedown-contact rights@example.org \
  --permit-internal-review-storage --permit-derivative-creation \
  --permit-translation --permit-commercial-learner-delivery
```

Omit `--permit-external-processor` unless the exact terms explicitly permit that
use. The pipeline does not infer processor permission from translation or
derivative rights. A rejected decision cannot grant any capability.

The source candidate itself is immutable. Author a separate four-option
derivative with a reviewed explanation, per-option rationale, exact source-key
lineage, and clinical evidence citations; then obtain two independent,
payload-hash-bound decisions:

```bash
uv run python manage.py create_external_candidate_adaptation CANDIDATE_UUID adaptation.json \
  --provenance PROVENANCE_UUID --authored-by medical-author@example.org \
  --transformation-method COMBINED --transformation-version editorial-procedure-v1 \
  --transformation-notes "Translated, normalized to four options, and rationales authored" \
  --idempotency-key ADAPTATION-TICKET-v1

uv run python manage.py review_external_candidate_adaptation ADAPTATION_UUID \
  --gate EDITOR --decision APPROVED --reviewer item-editor@example.org \
  --notes "Wording, source-key lineage, distractors, and change record checked" \
  --idempotency-key ADAPTATION-TICKET-editor-v1

uv run python manage.py review_external_candidate_adaptation ADAPTATION_UUID \
  --gate INDEPENDENT --decision APPROVED --reviewer clinician@example.org \
  --notes "Clinical key, rationale, currency, ambiguity, and evidence checked" \
  --idempotency-key ADAPTATION-TICKET-clinical-v1

uv run python manage.py promote_external_candidate CANDIDATE_UUID \
  --provenance PROVENANCE_UUID --adaptation ADAPTATION_UUID
```

That final command creates only a non-current governed `DRAFT`. The ordinary six
content-review gates in the next section still apply before operational
promotion. Serving queries recheck the exact candidate/provenance/adaptation
chain, both adaptation approval hashes, the latest rights decision and its
expiry/recheck dates, every frozen capability/material term, and the human
mapping/weightage snapshot. Creating any adaptation requires explicit derivative
permission; `TRANSLATION` and `COMBINED` also require translation permission.
Governed-draft promotion additionally requires commercial learner-delivery
permission. A later material-term or capability change quarantines linked
content for fresh review.

The adaptation JSON object must contain `target_language`, `stem`, exactly four
ordered `options` (`A` through `D`, each with text and rationale),
`correct_label`, an `option_lineage` mapping for all four target labels,
`explanation`, and at least one HTTPS `evidence_citations` record with a title.
The command snapshots the current concept, editorial weightage entry, taxonomy
map version, source candidate hash, and exact source-row hash. It never edits the
staged source record.

### Current external command signatures

Run `uv run python manage.py COMMAND --help` for Django's authoritative rendering.
The current application-level arguments are:

```text
fetch_external_candidates
  --dataset DATASET --revision SHA40
  [--config CONFIG]... [--split SPLIT]...
  [--batch-size N] [--timeout SECONDS] [--max-rows N]
  [--taxonomy-map PATH] [--dry-run] [--stop-on-error]
  [--allow-count-mismatch]

import_external_candidates PATH
  --dataset DATASET --revision SHA40 --config CONFIG --split SPLIT
  [--batch-size N] [--taxonomy-map PATH]
  [--source-file PATH] [--source-file-locator LOCATOR]
  [--normalization-method METHOD] [--allow-count-mismatch]
  [--dry-run] [--stop-on-error]

remap_external_candidates [--batch-size N] [--dry-run]
classify_external_candidates [--batch-size N] [--dry-run]
report_external_candidates

review_external_candidate_mapping CANDIDATE_UUID
  --concept CONCEPT_CODE --reviewer IDENTITY --notes TEXT

review_external_dataset_rights SNAPSHOT_UUID
  --decision {APPROVED,REJECTED} --reviewer IDENTITY --notes TEXT
  --idempotency-key KEY
  [--provenance-basis {LICENSED,OPEN_LICENSE,PUBLIC_DOMAIN}]
  [--rights-holder TEXT] [--license-name TEXT] [--license-url HTTPS_URL]
  [--publisher TEXT] [--attribution TEXT] [--change-disclosure TEXT]
  [--approved-scope TEXT] [--expires-at YYYY-MM-DD]
  [--recheck-at YYYY-MM-DD] [--source-updated-at YYYY-MM-DD]
  [--takedown-contact TEXT]
  [--permit-internal-review-storage] [--permit-derivative-creation]
  [--permit-translation] [--permit-commercial-learner-delivery]
  [--permit-external-processor]

create_external_candidate_adaptation CANDIDATE_UUID PAYLOAD_JSON
  --provenance PROVENANCE_UUID --authored-by IDENTITY
  --transformation-method {RATIONALE,TRANSLATION,FOUR_OPTION,COMBINED}
  --transformation-version VERSION --transformation-notes TEXT
  --idempotency-key KEY

review_external_candidate_adaptation ADAPTATION_UUID
  --gate {EDITOR,INDEPENDENT} --decision {APPROVED,REJECTED}
  --reviewer IDENTITY --notes TEXT --idempotency-key KEY

promote_external_candidate CANDIDATE_UUID
  --provenance PROVENANCE_UUID --adaptation ADAPTATION_UUID
```

`--max-rows` and `--allow-count-mismatch` exist for bounded investigation only.
They must not be used to create an approvable snapshot; rights approval requires
the allowlisted exact count and complete artifact/exclusion evidence.

Keep three values separate in every downstream UI and audit:

- question source: exact dataset, revision, split, source row/year, terms, and
  transformation;
- evidence source: reviewed clinical references supporting the key and
  explanation; and
- `why_asked`: the frozen selection reason, such as diagnostic breadth,
  weak-topic practice, spaced recheck, routine strength protection, weightage
  coverage, or full-mock balance.

None of CareQA, MediQAl, or HEAD-QA may be labelled as a NEET-PG paper, a PYQ, or
an official NEET-PG question. Actual or recalled NEET-PG content, MedMCQA, and
MedQA remain blocked from text ingestion.

## Independently authored mock bank v2

The repository includes 360 English, four-option, single-best-answer items arranged
as two complete 180-question authoring forms. Each form follows the official
180-question/five-section delivery shape and independently realizes the current
LOW-confidence editorial subject allocation. That subject split is not an official
NBEMS weightage table and must always retain its disclaimer.

The second form contains one independently authored companion for every fine-grained
medical target in the first form. Companions preserve subject, taxonomy, and evidence,
but use a different scenario, dataset, or decision and cannot merely reorder the first
item's options. This gives the adaptive engine one fresh exact-target retest after a
learner consumes the first full form; it is not an exposure buffer for repeated long-term
testing.

Validate the static catalog without touching the database:

```bash
uv run python manage.py audit_neetpg_mock_v1
```

Validate the taxonomy and governed import in a transaction that rolls back all
writes:

```bash
uv run python manage.py seed_neetpg_mock_v1 --dry-run
```

Then persist the fine-grained authoring taxonomy and all 360 drafts:

```bash
uv run python manage.py seed_neetpg_mock_v1
```

Reconcile every database field against the release-bound static catalog immediately
after import and after any pre-review operator rerun:

```bash
uv run python manage.py audit_neetpg_mock_v1 --database
```

The seed command performs this exact reconciliation inside its own transaction, so an
exact-hash skip cannot hide lifecycle or review drift. The explicit audit command is
also available for operators. Both fail on missing, unexpected, drifted, reviewed,
current, or operational catalog rows. Once formal review starts, create a governed new
revision instead of rerunning this draft seed. Each item records
subject/domain/topic/concept,
question style, cognitive level, estimated difficulty/time, four option-specific
rationales, a detailed explanation, and an exact evidence citation. The catalog
also freezes five balanced 36-item authoring manifests per form (ten total) and
balances authored key positions 45/45/45/45 within each form. Learner delivery
independently randomizes questions and options.

`CATALOG_RELEASE_ID` derives the catalog version, content-source ID, and every item
external-ID prefix. After a release has been seeded, any authored-content change must
use a new release ID and a newly reviewed manifest digest; do not reuse the prior IDs or
silently create version 2 under the bootstrap catalog. Ordinary post-import editorial
work belongs in the governed revision and review workflow.

These records are `ORIGINAL`, non-current `DRAFT` items with every human and
source/rights decision pending. They are not permanent synthetic scaffolds, so
qualified reviewers can take them through the ordinary governed workflow below;
however, they remain absent from every learner pool until that workflow is
genuinely complete. The AI-assisted authoring process is not a medical review.

### Original application bank O1

Release `2026-O1` adds one further 180-item, 19-subject application/reasoning
bank. Every item has one keyed answer, four option-specific rationales, a
learner explanation, a fine-grained taxonomy binding, and a dated evidence
citation. It is independently authored against the existing medical objectives;
it does not copy, paraphrase, transform, or make occurrence claims from the
user-supplied Prepp 2025 memory-based paper/key pair. That pair remains a
metadata-only blocked-source receipt.

Validate or transactionally exercise O1 without retaining writes:

```bash
uv run python manage.py audit_neetpg_original_drills_v1
uv run python manage.py seed_neetpg_original_drills_v1 --dry-run
```

Persist and then reconcile the exact pinned draft projection:

```bash
uv run python manage.py seed_neetpg_original_drills_v1
uv run python manage.py audit_neetpg_original_drills_v1 --database
```

O1 is deliberately not part of the exact four-component, 3,234-item
closed-personal-use composite. Seeding it creates review-pending, non-current
drafts and zero learner-serving items. A separate review/release decision is
required before changing that boundary. Static integrity and answer review do
not establish psychometric quality: item facility/discrimination, score-prediction
validation, and preparation-quality guarantees remain unavailable until
representative pilot responses exist.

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

- enough independently authored/licensed and six-gate-approved items for the intended forms and exposure buffer—not merely these two initial 180-item forms;
- approved, versioned teaching resources for every weighted subject;
- clinician-led content review and representative psychometric validation;
- privacy/data-protection, copyright/licensing, exam-integrity, security, load/cost, backup/restore, and disaster-recovery sign-off;
- an incident process for answer-key disputes, quarantine, evidence invalidation, corrections, and learner communication.

The 1,900 deterministic development scaffolds are useful for infrastructure and load testing only. They remain `development_only` drafts and must never be counted as a production question repository.
