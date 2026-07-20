# High-weightage candidate catalog C1

`neetpg-high-weightage-candidates-2026-c1` is a deterministic editorial candidate set. It adds
2,700 review-candidate variants across all 19 NEET-PG subjects. The owner's later no-name clinical
attestation includes this exact pinned component in the closed 3,234-question personal-use
composite. These variants expand retrieval practice coverage; they must not be represented as
2,700 independently authored medical facts or as formally promoted public content.

## Scope and limitations

- The release contains 180 fine-grained medical targets with 15 retrieval variants per target.
- Every candidate is derived from one of the two independently worded internal `2026-V2` seed
  forms and remains bound to that seed's taxonomy and clinical evidence.
- These are candidate variants, not 2,700 independent clinical facts. Reviewers must assess every
  stem, key, distractor, rationale, and evidence binding before any promotion.
- All 2,700 versions import as `DRAFT`, `is_current=False`, with medical, item-writing, source, and
  rights reviews `PENDING`. They are learner-serving only through the exact loopback/debug personal-
  use overlay; normal governed serving still excludes them.
- No item claims to be official, recalled, memory-based, prior-year, or an actual NEET-PG question.
- Subject allocations are low-confidence editorial estimates. NBEMS does not publish an official
  current subject-weightage table, so the estimates must remain labelled non-official.

## Distribution

| Subject | Candidates | Editorial estimate per 180 |
| --- | ---: | ---: |
| General Medicine | 375 | 25 |
| General Surgery | 300 | 20 |
| Obstetrics and Gynaecology | 270 | 18 |
| Community Medicine | 210 | 14 |
| Pathology | 195 | 13 |
| Pharmacology | 180 | 12 |
| Microbiology | 180 | 12 |
| Anatomy | 105 | 7 |
| Physiology | 105 | 7 |
| Biochemistry | 105 | 7 |
| Pediatrics | 90 | 6 |
| Ophthalmology | 90 | 6 |
| ENT | 90 | 6 |
| Orthopedics | 90 | 6 |
| Forensic Medicine | 75 | 5 |
| Psychiatry | 60 | 4 |
| Dermatology | 60 | 4 |
| Anaesthesiology | 60 | 4 |
| Radiodiagnosis | 60 | 4 |

The answer positions are exactly balanced at 675 each for A, B, C, and D. The release contains
1,710 high-weightage reinforcement candidates and 990 routine breadth candidates.

## Per-candidate metadata

The integrity manifest freezes the following information for every record:

- release, base-release, and base-manifest identity;
- seed slug and form, variant number, and item-writing archetype;
- subject, domain, topic, concept, learning objective, style, and cognitive level;
- complete evidence citation and verification date;
- answer key, option-specific rationales, difficulty, and expected response time; and
- a `why_asked` authoring intent with an explicit non-official weightage estimate.

The learner-facing `why_asked` response remains computed by assessment assembly from the learner's
state and current weightage profile. The candidate metadata is an editorial intent and does not
override that runtime explanation.

## Integrity controls

Static validation fails on:

- release-identity or manifest drift;
- missing, duplicated, malformed, or near-identical same-family stems;
- incomplete 15-variant concept families or archetype drift;
- answer-position, option, rationale, style, cognitive-level, or seed-lineage drift;
- taxonomy, evidence, subject-density, or `why_asked` drift; and
- prohibited examination-origin wording.

Database reconciliation additionally fails on missing or unexpected items, immutable content-hash
drift, source or taxonomy drift, answer-key drift, review decisions, current/operational lifecycle
state, or learner-serving eligibility.

## Commands

Validate the pinned static release without database writes:

```bash
uv run python manage.py audit_neetpg_high_weightage_v1
```

Exercise the complete taxonomy, import, and database reconciliation atomically, then roll back:

```bash
uv run python manage.py seed_neetpg_high_weightage_v1 --dry-run
```

Persist the exact review-pending projection and audit it:

```bash
uv run python manage.py seed_neetpg_high_weightage_v1
uv run python manage.py audit_neetpg_high_weightage_v1 --database
```

Seeding is idempotent. The manifest is pinned to
`8d65cf32154b619c2561bc2804ecaebde8eedf2b19df37f12dfbf95dd4dd5a6e`; any intentional content
change requires a new release identity and a newly reviewed manifest.
