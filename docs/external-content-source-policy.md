# External content source policy

Status: adopted for content staging on 13 July 2026. Recheck every source
before a new upstream revision is admitted. This is an engineering and
editorial control, not a substitute for qualified legal advice.

This policy governs external question sets and learning corpora. It deliberately
contains no question, option, answer, rationale, or reconstructed examination
text.

## Non-negotiable boundary

A downloadable dataset is not automatically reusable content. A repository or
dataset-card licence can cover code, annotations, or database structure without
proving that the publisher can license every underlying exam question, book
extract, abstract, image, or answer. Dataset-card metadata is evidence for a
rights review; it is never the review decision.

The application must keep three learner-facing concepts separate:

- **Question source** says where the item text came from and how it was changed.
- **Evidence source** identifies the reviewed clinical material supporting the
  key and explanation.
- **Why this was asked** explains the deterministic selection rationale. It is
  not provenance and must never be presented as provenance.

No source may be described as an official or previous-year NEET-PG paper unless
NBEMS has released that exact question text for this use or has granted a written
licence. No such reusable release was identified in this review.

## Admission states

<!-- markdownlint-disable MD013 -->

| State | Permitted handling | Learner-serving status |
| --- | --- | --- |
| `BLOCKED` | Retain a source-registry record, decision, URL, revision, and hashes only. Do not download or persist question text. | Never eligible. |
| `QUARANTINED_STAGING` | Pin and ingest into the isolated external-candidate tables with rights pending. Deduplicate, map, and review there. | Never eligible. |
| `LEARNING_SOURCE_STAGING` | Stage only the expressly permitted, answer-present material for resource review. | Cannot become an assessment item directly. |
| `GOVERNED_DRAFT` | A reviewed candidate may be copied into a new immutable internal draft with its provenance attached. | Still not eligible. |
| `OPERATIONAL` | Requires all existing source, rights, clinical, item-writing, citation, and publication gates. | Eligible only through the governed operational manager. |

<!-- markdownlint-enable MD013 -->

An external import must begin with `ExternalDatasetSnapshot.rights_status=PENDING`
and `ExternalQuestionCandidate.status=QUARANTINED`. A licence assertion copied
from a card belongs in `dataset_card_license_assertion`; it must not populate a
rights approval. Automatic taxonomy mapping also cannot advance a candidate out
of quarantine.

## Source decision register

The sizes below are counts verified at the pinned revisions or, for blocked
off-repository data, counts reported by the primary paper/repository.

<!-- markdownlint-disable MD013 -->

| Source | Canonical revision reviewed | Verified content shape | Decision | Permitted public label |
| --- | --- | --- | --- | --- |
| Actual, recalled, or purported NEET-PG questions | NBEMS bulletin in force at review time | No reusable official bank identified | `BLOCKED` | None |
| Collegedunia NEET-PG question-paper collection | Mutable landing page and 17 linked/embedded PDFs audited 13 July 2026; immutable audit hashes are recorded in `external-corpus-audit.md` | Third-party memory-based, recalled, rebuilt, or otherwise unauthenticated compilations; 2015 is absent and several files are internally inconsistent | `BLOCKED`; metadata only, with network retrieval disabled | None |
| MedMCQA | Repository `c59ef14ca1990266c4107c7864b45a20fd93e5e0`; HF mirror `91c6572c454088bf71b679ad90aa8dffcd0d5868` | 193,155 MCQs | `BLOCKED` | None |
| MedQA | Code repository `27b02f66aac217933c9648a06f82e9f720377925`; data distributed separately | 12,723 English, 34,251 simplified-Chinese, and 14,123 traditional-Chinese questions reported | `BLOCKED` | None |
| MediQAl | `ANR-MALADES/MediQAl@5af34948a74c7b8807c476204a21149ffb00ea2c` | 32,603 records across three configurations | `QUARANTINED_STAGING`; begin with `mcqu` only | `Licensed adaptation of MediQAl` after rights approval |
| CareQA | `HPAI-BSC/CareQA@1d976cc544ccb9dfc96e14439e6840e8a810cec5` | 5,621 English and 5,621 Spanish closed MCQs; 2,769 derived English open QA records | `QUARANTINED_STAGING`; closed English only | `Spanish FSE / CareQA — translated and adapted` after rights approval |
| HEAD-QA | `EleutherAI/headqa@3860ebd7b109f45dfa97a9c8cb31b564165ca0f1`; upstream `da54ff230ed62664ca6eebd7ccfd2b7081f2c651` | 6,765 English and 6,765 Spanish MCQs | `QUARANTINED_STAGING`; English only | `Spanish FSE / HEAD-QA — translated and adapted` after rights approval |
| MedQuAD | `abachaa/MedQuAD@577bd37b96c02d1833b2c9eed2de9f96964e96cb` | 47,441 XML QA pairs in the pinned tree; 16,407 have non-empty answers | `LEARNING_SOURCE_STAGING`; answer-present rows only | `Learning source: MedQuAD / <original agency>` after approval |
| PubMedQA | `pubmedqa/pubmedqa@1cbae8e92f72f20c8d3747cbb3bf5bc53554d997` | 1,000 expert-labelled, about 61,200 unlabelled, and about 211,300 artificial yes/no/maybe records | Metadata bridge only; no wholesale text ingestion | Cite the rights-cleared article, not PubMedQA, as evidence |
| OpenStax Anatomy and Physiology 2e | Live book terms reviewed 13 July 2026 | Textbook, not an MCQ bank | `BLOCKED` for copying/LLM ingestion without written permission; external links only | `External reading: OpenStax` when linking lawfully |

<!-- markdownlint-enable MD013 -->

### Non-admitted research candidate: AfriMedQA

[AfriMedQA v2](https://huggingface.co/datasets/afrimedqa/afrimedqa_v2) is a
potential rights-review candidate only. It is not allowlisted, no immutable
snapshot has been admitted, and zero rows are stored locally. The public head
observed on 13 July 2026 was
`3b4382fa0bb51bfc026f5813021ab0ec7be9de8f`. Its roughly 15.3k English rows
mix professional MCQs, short-answer material, and consumer queries; options,
keys, and rationales are nullable, so the repository total cannot be treated as
an eligible question-bank count.

Admission requires a new source-policy decision. In particular, counsel must
reconcile the consortium card's CC BY 4.0 assertion with the separate
[Intron-hosted card](https://huggingface.co/datasets/intronhealth/afrimedqa_v2/blob/main/README.md),
which states CC BY-SA 4.0 and provides a commercial-licence contact; verify
contributor and medical-school authority over every professional-exam item;
classify the mixed row types; and decide all five default-deny capabilities.
The [ACL publication](https://aclanthology.org/2025.acl-long.96/) describes a
pan-African benchmark sourced from more than 60 medical schools, not a NEET-PG
blueprint or previous-paper set. Do not fetch row text until that review adds an
exact revision, partitions, schemas, hashes, expected counts, and admission
decision to this policy.

### Why NEET-PG and MedMCQA are blocked

The official NEET-PG bulletin states that exam contents are proprietary and
confidential, says NBEMS will not share the question paper or answers, and
prohibits examination-preparation services from using, soliciting, disclosing,
or distributing actual or recent questions and answers. The 2026 language is on
pages 81–83 of the bulletin linked from the
[official NEET-PG page](https://natboard.edu.in/viewnbeexam?exam=neetpg). The
[2025 bulletin](https://nbe.edu.in/IB/IB%20NEET-PG%202025.pdf) contains the same
boundary in clauses 9.7–9.10. The later
[answer-key correction](https://natboard.edu.in/viewNotice.php?NBE=c3lqWEJZdnhxNko3WTRJVHN6U2YvUT09)
describes candidate-visible question ID numbers, the correct key, and responses;
it is not a public grant to reproduce question text.

The [MedMCQA repository](https://github.com/medmcqa/medmcqa) says that its
training data came from mock and online test series and describes the remaining
splits as NEET-PG and AIIMS material. Its exact HF mirror counts are train
182,822, test 6,150, and validation 4,183. The 11-field schema is `id`,
`question`, `opa`, `opb`, `opc`, `opd`, `cop`, `choice_type`, `exp`,
`subject_name`, and `topic_name`. The upstream repository uses an MIT badge, the
[HF mirror](https://huggingface.co/datasets/openlifescienceai/medmcqa) declares
Apache-2.0 in its metadata, and its narrative licensing section does not supply
a complete underlying rights chain. Neither software licence resolves the exam,
website, test-series, and book rights. No MedMCQA row may enter staging.

The [MedQA repository](https://github.com/jind11/MedQA) licenses repository code
but distributes exam QA data and textbooks through a separate, unversioned Drive
archive. The project reports professional medical-board questions from the
United States, mainland China, and Taiwan. A typical record uses `question`, an
`options` mapping, `answer`, `answer_idx`, and source metadata. The repository
does not provide a source-by-source redistribution chain for the external exam
and textbook data. No MedQA question or textbook text may enter staging, and it
must never be relabelled as NEET-PG material.

### Collegedunia NEET-PG collection audit

The [Collegedunia collection](https://collegedunia.com/exams/neet-pg/question-paper)
was reviewed as a possible source on 13 July 2026. It is not an official NBEMS
archive and provides no authenticated NBEMS release or upstream rights chain.
Its 2025 PDF labels itself memory-based; the site describes other years as
memory-based, recalled, or rebuilt; and the remaining files have no official
authentication. Public download access does not change that classification.

The collection also fails basic authenticity checks. Its title claims coverage
from 2010 through 2025, but 2015 is absent. The 2023 file uses instructions for
Biology, Physics, Chemistry, and Mathematics rather than a postgraduate medical
examination. The 2024 file contains 142 questions and the 2025 file contains 28,
despite surrounding pages presenting them as papers for a 200-question exam.
Several older files carry modern 180-question boilerplate that is anachronistic
to their own stated year and question count. Logos, formatting, and the label
"detailed solutions" are not evidence of official provenance or medical
validation.

The site's [Website Usage Policy](https://collegedunia.com/website-usage-policy)
also prohibits scraping, crawling, and republication without written
permission, and expressly says that downloading does not transfer commercial
use rights. The policy's own public-domain/fair-use rationale is not a licence
to this product and cannot cure the separate NBEMS confidentiality and ownership
chain.

The repository therefore retains only a hand-authored blocked-source record,
reviewed URLs, aggregate document facts, and hashes. It stores no question,
option, answer, explanation, or image from the collection and performs no
runtime fetch. Unblocking would require both explicit NBEMS authorization and a
written, verified chain granting Collegedunia the relevant storage,
redistribution, derivative, commercial-delivery, and external-processor rights.
Editorially rewording or asking an LLM to explain the recalled items would still
be a prohibited derivative workflow, not independent original authorship.

### User-supplied Prepp 2025 memory-based pair

The user-supplied Prepp NEET-PG 2025 question-paper and answer-key PDFs were
audited on 18 July 2026 as a metadata-only pair. Their filenames, page and byte
counts, SHA-256 fingerprints, and declared 200-question count are recorded in
the [external corpus audit](external-corpus-audit.md). Temporary offline parsing
was used only to validate the audit decision; no local path, extracted text,
question, answer, explanation, or image is retained in the repository.

The pair is explicitly classified as memory-based recalled NEET-PG content,
not as an official NBEMS paper. It is registered under
`prepp/neet-pg-2025-memory-based-paper-pair` as
`BLOCKED_NO_TEXT_INGESTION`, is absent from the staging allowlist, and cannot be
fetched, parsed, adapted, or served to learners. Question text, answer keys, and
images must remain unstored. The declared question count is not an authenticity
or clinical-validity finding, and personal use does not change the exam-content
or provenance boundary.

### MediQAl staging specification

Primary records are the
[MediQAl dataset card](https://huggingface.co/datasets/ANR-MALADES/MediQAl),
[Scientific Data paper](https://www.nature.com/articles/s41597-026-06680-y), and
[Zenodo record](https://doi.org/10.5281/zenodo.18220039). The dataset asserts
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

<!-- markdownlint-disable MD013 -->

| Configuration | Train | Validation | Test | Total | Admission |
| --- | ---: | ---: | ---: | ---: | --- |
| `mcqu` | 10,113 | 2,561 | 4,343 | 17,017 | Stage as single-answer candidates. |
| `mcqm` | 5,767 | 1,466 | 3,384 | 10,617 | Hold; multiple-select is outside the current NEET-PG item contract. |
| `oeq` | 0 | 0 | 4,969 | 4,969 | Hold; not an MCQ assessment source. |
| **All configurations** | — | — | — | **32,603** | Counts configurations, not independent approved items. |

<!-- markdownlint-enable MD013 -->

`mcqu` has 12 string fields: `id`, `clinical_case`, `question`, `answer_a`,
`answer_b`, `answer_c`, `answer_d`, `answer_e`, `correct_answers`, `task`,
`medical_subject`, and `question_type`. It is French, uses five options, and
labels items as Understanding or Reasoning across 41 specialties.

The paper says material was collected from QCMlab and other public sites rather
than directly from a canonical government question repository. A dataset-level
CC BY assertion therefore remains pending until a rights reviewer verifies the
licensor's authority over the applicable source rows. Quality review is also
mandatory: the reported expert sample found 124 of 150 answers correct; the
remaining sample included wrong, outdated, insufficient-context, and
out-of-reviewer-domain cases. The reported automated question-type labelling
error was 8.4%.

Do not delete option E mechanically. A bilingual clinician and item writer must
translate and, if justified, author a new four-option item. The record must retain
the original five-option row hash, item ID, revision, translation method,
translator/reviewer, every changed field, and date. If cleared, attribution must
name MediQAl, link the pinned source and CC BY 4.0, and state that the content was
translated or modified. It must also say that it is not an official NEET-PG
question.

### CareQA staging specification

The [CareQA dataset](https://huggingface.co/datasets/HPAI-BSC/CareQA) and
[NAACL paper](https://aclanthology.org/2025.naacl-short.10/) describe Spanish
Specialized Healthcare Training (FSE) examinations from 2020–2024. The card
asserts Apache-2.0, but a rights reviewer must still verify that the grant and the
Spanish Ministry's reuse terms attach to the exact source PDFs and translated
rows.

<!-- markdownlint-disable MD013 -->

| Configuration/split | Rows | Shape | Admission |
| --- | ---: | --- | --- |
| `CareQA_en/test` | 5,621 | English, four-option closed MCQ | Stage. |
| `CareQA_es/test` | 5,621 | Spanish originals corresponding to the closed set | Preserve for translation comparison; do not double-count. |
| `CareQA_en_open/test` | 2,769 | Derived English open QA | Hold; not an MCQ source. |

<!-- markdownlint-enable MD013 -->

The closed schema is `exam_id:int64`, `question:string`, `op1:string`,
`op2:string`, `op3:string`, `op4:string`, `cop:int64`, `year:int64`,
`category:string`, and `unique_id:string`. The six categories are biology,
chemistry, medicine, nursing, pharmacology, and psychology. The card says image
or diagram questions, annulled questions, and malformed parses were excluded.

The English translation used GPT-4. In a 360-record sample reviewed by at least
three annotators, the authors report 83.1% unanimous approval and 96.7% approval
by at least two reviewers. Those aggregate results do not approve an individual
row. Each row still needs bilingual clinical, translation, key, currentness,
item-writing, citation, and rights review. The learner label must identify
Spanish FSE and CareQA, state that the item was translated/adapted, and explicitly
avoid NEET or PYQ wording.

### HEAD-QA staging specification

Primary records are the [HEAD-QA project](https://aghie.github.io/head-qa/),
[upstream repository](https://github.com/aghie/head-qa), and
[ACL paper](https://aclanthology.org/P19-1092/). Use the canonical HF ID
`EleutherAI/headqa`, config `en`, at the pinned revision above.

| Configuration | Train | Validation | Test | Total |
| --- | ---: | ---: | ---: | ---: |
| `en` | 2,657 | 1,366 | 2,742 | 6,765 |
| `es` | 2,657 | 1,366 | 2,742 | 6,765 |

The seven-field schema is `name:string`, `year:string`, `category:string`,
`qid:int64`, `qtext:string`, `ra:int64`, and
`answers:list<{aid:int64, atext:string}>`. Categories include medicine, nursing,
psychology, chemistry, pharmacology, and biology. Some examination years have
five choices and later years have four. Image-dependent records must remain
excluded until the exact image rights are verified.

The HF card correctly uses the non-standard licence value `other`; the MIT
licence in the upstream software repository must not be treated as the question
licence. The project relies on Spanish Ministry reuse conditions. The current
[Ministry terms](https://inclasns.sanidad.gob.es/terms) permit commercial and
non-commercial reuse subject to no denaturalization, source citation, and the
last-update date, but the rights reviewer must verify that those terms govern the
exact archived exam documents. The upstream project records its source-document
update date as 14 January 2019. Preserve it in attribution.

The English set was machine translated and received only sampled quality review.
A bilingual clinician must verify every admitted item, formula, unit, key,
option, and currentness. The learner label must identify Spanish FSE and HEAD-QA,
the source year, translation/adaptation, and the source update date. It must not
say NEET-PG, official NEET, or previous-year NEET.

### MedQuAD learning-source specification

Use the [canonical MedQuAD repository](https://github.com/abachaa/MedQuAD), not
a community HF conversion. The repository and
[paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC6805558/) describe material from
12 NIH and other US-government health sites and declare
[CC BY 4.0](https://github.com/abachaa/MedQuAD/blob/577bd37b96c02d1833b2c9eed2de9f96964e96cb/LICENSE.txt).

The README reports 47,457 pairs. A complete parse of all 11,274 XML files at the
pinned revision found 47,441 `QAPair` nodes: 16,407 with a non-empty answer and
31,034 without one. The difference must be recorded as an audit caveat, not
silently normalized.

| Subset deliberately missing answers | Empty answers |
| --- | ---: |
| A.D.A.M. Medical Encyclopedia | 17,348 |
| MedlinePlus Drugs | 12,889 |
| MedlinePlus Herbs and Supplements | 792 |
| Other empty records in GARD | 5 |
| **Total excluded** | **31,034** |

The repository explicitly says the first three groups had answers removed to
respect MedlinePlus copyright. Never crawl, reconstruct, infer, or purchase those
answers through this ingestion path, even though their URLs remain in the XML.

The XML shape is: `Document` attributes `id`, `source`, and `url`; `Focus`;
`FocusAnnotations` with UMLS CUIs, semantic types, and semantic group; then
`QAPairs/QAPair` with `pid`, a `Question` carrying `qid` and `qtype`, and an
`Answer`. Preserve these identifiers and the original agency URL.

MedQuAD is consumer-health explanatory material, not NEET-level MCQ content. It
may support a reviewed lesson or explanation after source-level currentness and
clinical review. Any assessment item inspired by that material is a separately
authored `Original mock question`; it needs its own evidence links and all item
gates. Direct adaptations must also retain MedQuAD/agency attribution, the CC BY
link, and a statement of changes.

### PubMedQA and OpenStax limits

[PubMedQA](https://github.com/pubmedqa/pubmedqa) is a yes/no/maybe research QA
task, not a four-option examination bank. Its labelled JSON records are keyed by
PMID and contain `QUESTION`, `CONTEXTS`, `LABELS`, `MESHES`, `LONG_ANSWER`,
`YEAR`, `final_decision`, and auxiliary prediction fields. The repository's MIT
licence does not make every publisher-authored abstract reusable. The
[NCBI policy](https://www.ncbi.nlm.nih.gov/home/about/policies/) explains that
NLM does not claim copyright in PubMed abstracts and that publishers or authors
may hold it. Store PMID and licence metadata only; fetch evidence from the
original article after verifying article-level CC0 or CC BY terms. Do not copy a
PubMedQA abstract, conclusion, or generated answer into the question bank.

The current [OpenStax Anatomy and Physiology 2e
preface](https://openstax.org/books/anatomy-and-physiology-2e/pages/preface)
uses CC BY-NC-SA 4.0 and places an additional restriction on LLM ingestion
without permission. Non-commercial terms do not authorize this product's
commercial ingestion. The application may offer an ordinary external link when
the site's terms permit it; it may not copy, summarize into the local corpus, or
send the work to a model without written permission and a new rights review.

## Required local provenance

Every admitted snapshot must record, before row ingestion:

- canonical dataset ID, repository URL, dataset-card URL, and immutable revision;
- exact config and split, language, content role, expected row count, manifest
  hash, adapter name, and adapter version;
- the card's licence name, URL, and exact assertion as an unapproved claim;
- rights decision, decision notes, reviewer identity, review date, and expiry or
  recheck date;
- five independent, default-deny rights capabilities: internal review/storage,
  derivative creation, translation, commercial learner delivery, and external
  processor/LLM use. Free-text scope, a licence label, or another capability
  must never be used to infer one of these permissions;
- a source-level takedown contact and any attribution, notice, share-alike,
  non-denaturalization, or change-marking obligation.

Every staged row must record:

- stable upstream row ID and index, source-record hash, source URL, source year,
  source taxonomy strings, and any answer/currentness caveat;
- immutable normalized-content hash and stem fingerprint;
- every provenance observation when duplicate content appears in more than one
  snapshot; deduplication must not discard provenance;
- source and target language, translation method/model when applicable, prompt
  or procedure version, changed fields, translator, clinical verifier, and dates;
- mapping target and version for subject, domain, topic, concept, and weightage,
  with confidence, method, conflicts, human reviewer, and review timestamp;
- a reversible status trail from quarantine through rejection or governed-draft
  promotion.

The immutable source-classification projection must additionally record the
true source exam family/name/authority/jurisdiction, original and staged
languages, translation method, source question identifier/category/year,
cognitive class when supplied, and the evidence basis for any NEET-PG
relationship. Current admitted snapshots are all explicitly
`NOT_NEETPG_SOURCE`; an exact-occurrence claim is permitted only for an
authoritative official NBEMS release and written reuse authority.

Counts and the manifest hash must be checked before commit. Missing, extra, or
duplicate source rows fail the batch closed. Imports must never follow `main`,
`latest`, or a mutable Drive object at runtime. No raw stem, option, answer, or
explanation belongs in application logs, error telemetry, readiness reports, or
the journal.

## Mapping and weightage rules

External subject or topic labels are hints, not NEET-PG taxonomy. An adapter may
propose a mapping, but only a human-reviewed mapping may become a governed draft.
The reviewer must check that domain, topic, and concept form one valid hierarchy.

Weightage is versioned independently from the item. NBEMS does not publish a
current official subject/topic weightage table, so internal allocations must be
labelled as editorial estimates with source, methodology, confidence, and
effective dates. Import volume must not become weightage, and a large external
category must not dominate assessment assembly merely because it is available.

Adaptive selection may use only operational items and the active versioned
weightage profile. Weakness targeting must balance estimated exam value,
uncertainty, freshness, exposure, spaced retrieval, sentinel coverage, and
content availability. It must not weaken provenance or review thresholds.

## Learner-facing source and reason contract

Every delivered item must expose a non-answer-bearing source indicator and one
primary selection reason. Review pages may show fuller citations after the item
is terminal.

Approved source-label patterns are:

- `Original mock question` for independently authored internal items;
- `Licensed adaptation of MediQAl` plus licence and change details;
- `Spanish FSE / CareQA — translated and adapted`;
- `Spanish FSE / HEAD-QA — translated and adapted`;
- `Learning source: MedQuAD / <original agency>` for lesson evidence, not as an
  assessment provenance shortcut.

The label must link to a source details record containing the canonical URL,
upstream ID, pinned revision, licence/terms, source year, review date, and change
history. It must not claim sponsor endorsement.

Approved `why_asked` patterns are:

- `Diagnostic breadth — checks an unmeasured high-weight topic.`
- `Weak-topic practice — recent evidence shows this domain needs attention.`
- `Spaced recheck — measures whether a previously weak concept is improving.`
- `Routine strength check — protects performance in a currently stronger subject.`
- `Weightage coverage — samples an important part of the active exam blueprint.`
- `Full-mock calibration — selected for balanced whole-exam coverage.`

The reason is computed and stored at form assembly time so it remains auditable.
It must not be generated after the response, reveal the key, overstate mastery,
or imply that an editorial weightage estimate is official.

Forbidden labels include `NEET-PG 2025 paper`, `previous-year NEET-PG`,
`official NEET question`, `PYQ`, `recalled NEET`, or any equivalent unless an
exact NBEMS rights grant and source artifact have passed review. Marketing copy
is subject to the same rule.

## Human review and release gates

Rights clearance for a snapshot does not approve its rows. Before a staged
assessment candidate may become a governed draft, named reviewers must complete:

1. source-document and row-level rights verification;
2. source integrity, parsing, source-year, and currentness review;
3. bilingual translation review where applicable;
4. human curriculum and weightage mapping review;
5. clinical verification of stem, options, single best answer, rationale, units,
   guideline currency, and ambiguity;
6. item-writing review of cueing, distractors, option homogeneity, scope, and
   independence from the source wording;
7. citation/evidence verification and exact learner-facing attribution; and
8. transformation and duplicate/leakage review.

The software independently enforces the structured grant at each transition.
Derivative permission is required before an adaptation can be stored;
`TRANSLATION` and `COMBINED` transformations also require translation permission;
and commercial learner-delivery permission is required before a reviewed
external derivative can become a governed draft. External processor/LLM use is
forbidden unless that separate capability is true. Promotion freezes all five
values onto the immutable item version and binds them into the material-terms
and content-review fingerprints; serving revalidates the latest decision, bound
decision, frozen columns, and canonical material-term payload exactly.

Promotion into the governed bank creates a non-current `DRAFT`; it does not
grant operational status. Operational promotion still requires the repository's
six append-only approvals: source editorial, source rights, item medical,
item-writing, item citation, and item rights. Clinical and item-writing reviewers
must be different people. Full-mock launch additionally requires qualified
psychometric and clinical sign-off; calibration row counts cannot infer that
approval.

Any licence conflict, source takedown, answer-key dispute, translation defect,
material guideline change, or provenance mismatch quarantines the affected
version, stops new exposure, and triggers the existing evidence-invalidation and
learner-correction process. A correction creates a new immutable revision; it
never rewrites the historical item.
