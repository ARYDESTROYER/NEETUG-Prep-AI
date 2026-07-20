# External corpus staging audit

<!-- markdownlint-disable-file MD013 -->

This is the frozen, aggregate-only audit of the local external assessment-candidate
staging corpus on 13 July 2026. It records counts, shapes, mappings, governance
state, and artifact fingerprints. It deliberately contains no stem, option,
answer-key, rationale, or explanation text.

This corpus is not a learner question bank. It contains **zero operational
items**. Every external row remains quarantined and rights-pending, and none may
be described as a NEET-PG paper, a previous-year question (PYQ), a recalled
question, or an official NEET-PG question. See the
[external content source policy](external-content-source-policy.md) for the
source-by-source admission rationale.

## 2026 official exam contract and past-paper boundary

The authoritative source is the [NBEMS NEET-PG index](https://natboard.edu.in/viewnbeexam?exam=neetpg)
and its linked [NEET-PG 2026 Information Bulletin](https://drive.google.com/file/d/1WmFcaFZhEAaRFrBBgTGUENX81cQwQkVT/view?usp=sharing),
reviewed on 13 July 2026. The bulletin fixes the current planning contract as:

- examination date: **30 August 2026**, computer based, one day and one shift;
- **180** single-best-answer MCQs in English, each with four response options;
- **210 minutes** total and a derived maximum of **720 marks**;
- `+4` for a correct response, `-1` for an incorrect response, and `0` for an
  unattempted response; and
- five timed groups of 36 questions and 42 minutes each, with no return to a
  completed group. The bulletin also reserves operational discretion to vary
  the actual number of timed groups.

The syllabus statement points to NMC/erstwhile MCI MBBS subjects and knowledge
areas. It does **not** publish subject-wise or topic-wise question allocations.
Groups A-E are timing/security partitions, not subject sections.

Clauses 9.7-9.10 of the 2026 bulletin state that NEET-PG content is
confidential and proprietary, that NBEMS will not entertain requests to share
the question paper or answers, and that examination-preparation services must
not solicit, use, distribute, or provide access to actual or recent NEET-PG
questions or answers. The [standing NBEMS non-disclosure page](https://nbe.edu.in/neetpg/non-disclosure-agreement.html)
states the same core restriction.

**Research conclusion:** no public, reusable NBEMS previous-paper corpus was
identified. A search result, coaching download, candidate reconstruction, or
"memory-based PYQ" is not a rights grant. Consequently, this project cannot
truthfully populate an `appeared_in_neet_pg_2025` claim from public evidence.
For every staged external candidate the NEET-PG previous-paper status is
therefore **not asserted**, not `false`: the source may be a different country's
exam, an independent benchmark, or a mock, but it is never labelled a NEET-PG
PYQ without an exact NBEMS release and written reuse authority.

## Frozen totals

| Measure | Count | Interpretation |
| --- | ---: | --- |
| Dataset snapshots | 7 | Exact revision/config/split records |
| Source-row provenance observations | 29,238 | Every admitted source row, including duplicates |
| Typed source classifications | 29,238 | 100% of provenance observations; immutable `external-source-classification-v1` |
| Deduplicated candidate identities | 29,040 | Content-addressed staging records |
| Candidates with one source answer label | 29,040 | 100%; structural key presence, not clinical validation |
| Extra provenance observations retained after deduplication | 198 | Provenance was preserved, not discarded |
| Candidates with more than one provenance observation | 190 | Some candidates have more than two observations |
| Quarantined candidates | 29,040 | 100% of candidates |
| Rights-pending snapshots | 7 | 100% of snapshots |
| Append-only rights decisions | 0 | No dataset snapshot has been legally approved |
| Human-reviewed complete mappings | 0 | No candidate is adaptation-eligible |
| Immutable adaptations | 0 | No derived item has been authored |
| Adaptation decisions | 0 | No editor or independent approval exists |
| External governed drafts | 0 | No candidate has entered the normal item workflow |
| Operational items | 0 | Nothing in this corpus can be delivered to learners |
| Authoritative NEET-PG occurrence claims | 0 | No row is labelled NEET-PG/PYQ/last-paper content |

`report_external_candidates` produced these safe aggregates from PostgreSQL.
The exact pinned-source classifier reports 29,238 existing classifications,
zero conflicts, zero invalid metadata, and zero source-contract mismatches. All
29,238 are `NOT_NEETPG_SOURCE` with `NO_PUBLIC_OCCURRENCE_CLAIM`. Report and
classifier output contain neither question text nor answer-key values.

On 13 July 2026 the pinned CareQA and MediQAl network dry-runs independently
reprocessed and idempotently skipped exactly 5,621 and 17,017 rows,
respectively, with the allowlisted counts and hashes, zero row failures, and
zero identity conflicts. That revalidates retrieval and normalization; it does
not change quarantine, rights, mapping, explanation, or serving status.

## Source and split counts

| Source | Admitted rows | Unique candidates | Duplicate observations | Language |
| --- | ---: | ---: | ---: | --- |
| CareQA, closed English | 5,621 | 5,621 | 0 | English |
| MediQAl, `mcqu` | 17,017 | 16,828 | 189 | French |
| HEAD-QA, text-complete English | 6,600 | 6,591 | 9 | English |
| **Total** | **29,238** | **29,040** | **198** | 12,212 English; 16,828 French |

Deduplication is corpus-wide and content-addressed. The unique-candidate count
for a split is therefore not additive when the same content occurs in another
split. The exact admitted source-row counts are:

| Source/config | Train | Validation | Test | Total |
| --- | ---: | ---: | ---: | ---: |
| CareQA `CareQA_en` | 0 | 0 | 5,621 | 5,621 |
| MediQAl `mcqu` | 10,113 | 2,561 | 4,343 | 17,017 |
| HEAD-QA `en`, after exclusions | 2,589 | 1,336 | 2,675 | 6,600 |

## Pinned source schemas, answer evidence, and rights caveats

The following is the admission-time reading of the exact snapshots, not a
representation that any dataset has passed legal or clinical review.

| Source | Exact revision | Admitted schema and source years | Key/rationale availability | Licence evidence and unresolved issue |
| --- | --- | --- | --- | --- |
| [CareQA](https://huggingface.co/datasets/HPAI-BSC/CareQA/tree/1d976cc544ccb9dfc96e14439e6840e8a810cec5) | `1d976cc544ccb9dfc96e14439e6840e8a810cec5` | English `CareQA_en/test`; `exam_id`, question, `op1`-`op4`, `cop`, `year`, `category`, `unique_id`; Spanish FSE source years 2020-2024 | One indexed source key; no per-row explanation or option rationale | Dataset card asserts Apache-2.0. It does not by itself prove that the grant covers every Spanish Ministry source exam, GPT-4 translation, derivative, commercial delivery, or external-processor use. |
| [MediQAl](https://huggingface.co/datasets/ANR-MALADES/MediQAl/tree/5af34948a74c7b8807c476204a21149ffb00ea2c) | `5af34948a74c7b8807c476204a21149ffb00ea2c` | French `mcqu`; 12 string fields: `id`, `clinical_case`, question, answers A-E, `correct_answers`, `task`, `medical_subject`, `question_type`; no source year field | Exactly one source key in the admitted `mcqu` rows; no per-row explanation or option rationale | Card, [paper](https://www.nature.com/articles/s41597-026-06680-y), and [Zenodo record](https://doi.org/10.5281/zenodo.18220039) assert CC BY 4.0. The paper says questions were gathered from QCMlab and other public sites, so row-level licensor authority and reuse scope remain unverified. The paper's expert audit also reports wrong, outdated, insufficient-context, and out-of-domain examples. |
| [HEAD-QA](https://huggingface.co/datasets/EleutherAI/headqa/tree/3860ebd7b109f45dfa97a9c8cb31b564165ca0f1) | HF `3860ebd7b109f45dfa97a9c8cb31b564165ca0f1`; upstream `da54ff230ed62664ca6eebd7ccfd2b7081f2c651` | English `en`; `name`, `year`, `category`, `qid`, `qtext`, `ra`, and answer records (`aid`, `atext`); Spanish FSE source years 2013-2017 | One source answer ID; no per-row explanation or option rationale | HF licence is `other`; the upstream MIT licence is for repository software, not proof of question rights. Exact Spanish Ministry reuse terms, archive coverage, translation, attribution, and image rights require review. Exactly 165 image-dependent rows were excluded. |

CareQA and HEAD-QA are machine-translated from Spanish FSE material. The source
year describes that Spanish examination, not NEET-PG. MediQAl supplies no source
year, so the local record correctly leaves it unknown. All three sources provide
an answer-key field, but **none supplies a reviewed learner explanation** in the
admitted schema. The local `0 / 29,040` explanation count is therefore expected,
not an ingestion omission that may be filled by silently generating rationales.

The repository licence versus underlying-rights distinction is decisive. A
software or dataset-card licence may cover code, a database arrangement, or the
publisher's annotations without establishing that the publisher owns every
underlying examination item. Commercial delivery, derivative creation,
translation, internal storage, and external LLM/processor use remain five
separate default-deny capabilities in this project.

### Blocked large benchmarks

- [MedMCQA](https://github.com/medmcqa/medmcqa) reports 193,155 four-option
  medical MCQs, but describes training rows as mock/online-test-series content
  and the other splits as NEET-PG/AIIMS material. Its repository MIT badge and
  [HF Apache-2.0 assertion](https://huggingface.co/datasets/openlifescienceai/medmcqa)
  do not establish an underlying rights chain for the examinations, websites,
  test series, or books. Text ingestion remains blocked.
- [MedQA](https://github.com/jind11/MedQA) reports professional medical-board
  questions and textbooks distributed through a separate archive. The code
  repository licence does not establish redistribution rights for each exam or
  textbook record, and the external data artifact is not an immutable,
  source-by-source rights manifest. Text ingestion remains blocked.

Neither benchmark may be used as a shortcut to a 5,000-item learner bank or be
relabelled as original/mock content after paraphrasing.

### Collegedunia recalled-paper collection: blocked metadata audit

The [Collegedunia landing page](https://collegedunia.com/exams/neet-pg/question-paper)
and every paper asset reachable from its year table or linked year article were
audited on 13 July 2026. Seventeen PDFs were downloaded to an isolated temporary
directory solely for document inspection, hashed, and then removed. No question,
option, answer, explanation, or image was added to source-controlled artifacts,
the database, or application logs, and none was retained after the audit.

None of the files is authenticated as an official NBEMS release. The collection
mixes explicit memory-based/recalled/rebuilt material with unauthenticated
compilations. Its own pages contradict one another about whether NBEMS publishes
papers; the current official bulletin says the exam content is confidential and
proprietary and expressly restricts preparation services from using actual or
recent questions and answers. The site's
[Website Usage Policy](https://collegedunia.com/website-usage-policy) separately
forbids scraping/crawling/republication without written permission and says a
download does not convey commercial-use rights.

The following fingerprints identify only the reviewed documents. "Declared
items" is the file's own cover/instruction claim, not a verified count or an
authenticity finding.

| Year / asset | Pages | Declared or safely observed items | SHA-256 | Audit finding |
| --- | ---: | ---: | --- | --- |
| [2025 paper](https://image-static.collegedunia.com/public/image/NEET_PG_2025_Question_Paper_886678516337d30b4b692e892fd5518e.pdf) | 8 | 28 observed labels | `a7fd9ea50ed51a0a79b9a9b5991411101cf9497f601add4aba46c8be70f2351b` | Explicitly memory-based and partial |
| [2025 solved file](https://image-static.collegedunia.com/public/image/NEET_PG_2025_Question_Paper_with_Solutions_09c31bd65a76f1c0be512c73a96b2270.pdf) | 18 | 28 observed labels | `d8b809b574d76c271a84f35387254fc06a3cf1e9f9d99d24329951b229373fa2` | Same memory-based set; no evidence citations detected |
| [2024 Shift 1](https://image-static.collegedunia.com/public/image/neet-pg-2024-question-paper-shift-1questions-1782119242.pdf) | 58 | 142 declared | `3d95fd94d754fd02f064fdc7b0284fadabbe856989616a7cdae8029e845f6711` | Partial, unauthenticated reconstruction |
| [2023](https://assets.collegedunia.com/public/image/neet_pg_2023_1a48116a27c17169dfb5d22c9c7bc28e.pdf) | 69 | 200 declared | `acc292564a23694d3739deecb0b9d714c6d3332116bd740c76916de95f2733f3` | Article calls it memory-based; cover uses an incompatible UG-subject template |
| [2022](https://assets.collegedunia.com/public/image/NEET_PG_2022_PYQs_Copy_1__f2f2a6afb699668744e5d0833140f608.pdf) | 71 | 200 declared | `b3cc1ba31510a9877b4ebb4a04275f1dccebf21c1355a55684a831f280d2e1c3` | “PYQ” label without authentication or a rights chain |
| [2021](https://image-static.collegedunia.com/public/image/neet-pg-2021-question-paper-with-solutions-pdfquestions-1782204962.pdf) | 83 | 206 declared | `064be18113ad484d93a34dbcefc05038cbf4f3fd0269296a9b77e62d66fdc2b5` | Unauthenticated compilation |
| [2020](https://image-static.collegedunia.com/public/image/neet-pg-2020-question-paper-with-answer-key-pdfs-january-5questions-1782211415.pdf) | 99 | 299 declared | `d7412934e1de0db0c82aca5567dfee59890eb6bb00151bd1ec15e5190365812e` | Unauthenticated compilation |
| [2019](https://image-static.collegedunia.com/public/image/neet-pg-2019-question-paperquestions-1782215440.pdf) | 100 | 293 declared | `fc912180c4eb6a3be448533e97513c6c88754333a8b8a5d5a210aa1fbf50bac8` | Incomplete against the historical 300-question format; unauthenticated |
| [2018](https://image-static.collegedunia.com/public/image/1782220287_neet-pg-anatomy-embryology-pharyngeal-arches-and-neural-crest-derivatives_questions.pdf) | 88 | 295 declared | `28a0c8aad08c85786fe676bb9b3955d39eb4dd7f2ce217aca1daedc7a71b0f22` | Site describes recalled questions and says NBE did not release the paper |
| [2017](https://image-static.collegedunia.com/public/image/1782276679_neet-pg-2017_questions.pdf) | 90 | 300 declared | `6cb2a8490595087aa012f449a4a0e469ae082b0d3b203505db2874dc90541b3b` | Site describes a reconstruction from student recalls |
| [2016 solved compilation](https://images.collegedunia.com/public/college_data/images/entrance/sample_paper/1642238047NEET%20PG%202016.pdf) | 325 | Not relied upon | `dbcc6012d920db5d85ab1010dd541cc6ddff2083e10ce6a797320fc6522a66ac` | Reachable only through the year article; no provenance chain |
| [2016 answer key](https://assets.collegedunia.com/public/college_data/images/entrance/sample_paper/1642238046NEET%20PG%202016%20Answer%20Key-converted.pdf) | 10 | Not relied upon | `65d813ec3a4a0fbaa38793d6e4a7c39609971e09712b816fbc4f56dd9756b599` | Detached key without authenticated paper provenance |
| 2015 | 0 | 0 | n/a | Missing despite the landing page's 2010-2025 coverage claim |
| [2014](https://image-static.collegedunia.com/public/image/1782282868_neet-pg-2014_questions.pdf) | 51 | 200 declared | `be701432bb7a657a8932e5e2cecf4b8a29da6d7f6096d7627f308eda097703a0` | Unauthenticated compilation; unstable solution path |
| [2013](https://image-static.collegedunia.com/public/image/1782285163_neet-pg-2013_questions.pdf) | 51 | 200 declared | `ed751c224d75e328bd32e4beced3c3664eccb5b65efb9c6774dda1411e0f564b` | Site describes recalled/rebuilt material |
| [2012](https://image-static.collegedunia.com/public/image/1782287601_neet-pg-2012_questions.pdf) | 52 | 200 declared | `c37ebfba8e2b651aa8bb4e549e1c87c440e73f891b238d99301d2c643540d1f0` | Recall-based AIPGMEE material, not an authenticated NEET-PG paper |
| [2011](https://image-static.collegedunia.com/public/image/1782306651_neet-pg-2011_questions.pdf) | 77 | 296 declared | `a2a8a26357a85c48c4d98c994318829f57e037011458495c4f83c2163a9bd299` | Historical AIPGMEE compilation; unauthenticated |
| [2010](https://image-static.collegedunia.com/public/image/1782322618_neet-pg-2010_questions.pdf) | 79 | 300 declared | `90e175596acc7e8cf31b55c94650bf14b9d83e2724a59d5dafe16c7df27651c6` | Site calls it a recall paper; historical AIPGMEE, not authenticated NEET-PG |

The 2017-2019 and 2010-2014 files also include modern 180-question/3-hour-20-
minute boilerplate alongside their own historical 200-300-item counts. That
anachronism is further evidence that they are later editorial compilations, not
unaltered official papers. No answer or explanation from these files was
clinically accepted; no evidence-citation chain was present that would satisfy
the project's explanation standard.

The [official 2017 NBE bulletin](https://examarchive.natboard.edu.in/neetpg/pdf/NEET-PG%202017%20Information%20Bulletin.pdf)
also records that NBE conducted NEET-PG in 2012 for the 2013 admission session,
then conducted AIPGMEE in 2013, 2014, and 2015. Collegedunia's uniform
"NEET-PG 2010-2015" labelling therefore does not preserve the historical exam
identity and cannot support a year-occurrence claim.

The collection is registered as `BLOCKED_NO_TEXT_INGESTION`, with runtime fetch,
question storage, answer-key storage, adaptation, and learner serving all
disabled. It contributes **zero** snapshots, provenance rows, candidates,
adaptations, drafts, or operational items to the frozen totals above.

### User-supplied Prepp 2025 pair: blocked metadata receipt

On 18 July 2026, the two user-supplied Prepp PDFs below were fingerprinted as a
single non-content receipt. Offline inspection temporarily rendered and parsed
the supplied local files to verify their structure, branding, alignment, and
quality defects. Only filenames and aggregate file facts were recorded: no
extracted text, question, answer, explanation, or image was retained or staged,
and no runtime/network fetch was added. The filenames are recorded without
their local paths.

The pair declares 200 questions and is explicitly classified as **memory-based
recalled NEET-PG content**. The declared count is metadata supplied by the
documents, not a verified item count or evidence of an official NBEMS release.

| Role | Filename | Pages | Bytes | SHA-256 |
| --- | --- | ---: | ---: | --- |
| Question paper | `neet-pg-2025-question-paper-pdf-aug-03-2025-1781083284.pdf` | 80 | 2,531,625 | `a0cd38d096c60db9edec89bcdee76c1b5f03577a48b667892faa111efe201cff` |
| Answer key | `neet-pg-2025-answer-key-pdf-aug-03-2025-1781083495.pdf` | 8 | 543,234 | `f94be3005356a3796578cd6992d2d011251f4d49d91b00a84577b71afc867614` |

The receipt is registered as
`prepp/neet-pg-2025-memory-based-paper-pair` with
`BLOCKED_NO_TEXT_INGESTION`. Question text, answer keys, and images are not
stored; network retrieval and learner serving are disabled. The pair is not in
the external staging allowlist and contributes zero snapshots, provenance rows,
candidates, adaptations, drafts, or operational items.

### AfriMedQA: research candidate, not imported

[AfriMedQA v2](https://huggingface.co/datasets/afrimedqa/afrimedqa_v2) is a
potential future rights-review candidate, not an admitted source. The public
repository head observed on 13 July 2026 was
`3b4382fa0bb51bfc026f5813021ab0ec7be9de8f`; it was not pinned into the
allowlist and **zero AfriMedQA rows are present locally**. The current card shows
about 15.3k mixed English records spanning consumer queries, short answers, and
professional MCQs; `answer_options`, `correct_answer`, and `answer_rationale`
are nullable, so the headline row count is not an eligible MCQ count. The
[ACL paper](https://aclanthology.org/2025.acl-long.96/) and
[Google Research summary](https://research.google/pubs/afrimed-qa-a-pan-african-multi-specialty-medical-question-answering-benchmark-dataset/)
describe material sourced from more than 60 medical schools across multiple
African countries and specialties.

Before any import, counsel must reconcile the current consortium card's CC BY
4.0 assertion with the earlier
[Intron-hosted card](https://huggingface.co/datasets/intronhealth/afrimedqa_v2/blob/main/README.md),
which states CC BY-SA 4.0 and requests contact for commercial licences; verify
contributor and institution authority over each professional-exam item; classify
MCQ versus open/consumer rows; review privacy and harmful-content fields; and
decide the five explicit product capabilities. Medical-school origin also does
not make the questions NEET-PG aligned or a NEET-PG PYQ.

## Item shape and anomaly ledger

All 29,040 candidates are single-best-answer staging records and have exactly
one source correct-label reference. This is a structural check only; it is not a
clinical or editorial validation of any answer.

| Check | Count | Required treatment |
| --- | ---: | --- |
| Four-option candidates | 9,629 | Still require explanation, mapping, rights, and human reviews |
| Five-option candidates | 19,411 | Require an explicit reviewed four-option adaptation |
| Candidates without a source explanation | 29,040 | Require a newly authored, evidence-cited explanation |
| Candidates with at least one blank option text | 3 | Fail the adaptation precondition; cannot be used as-is |
| Candidates with normalized duplicate option text | 52 | Fail the adaptation precondition; require rejection or corrected new work |
| Duplicate-option candidates involving the keyed label | 19 | Subset of the 52; requires explicit clinical/editorial disposition |
| Mapping conflicts | 78 | `NEEDS_REVIEW`; automatic targets were cleared |
| Unmapped candidates | 4,089 | No curriculum or weightage use is permitted |
| Subject-mapped but not domain-mapped | 6,015 | Mapping remains incomplete |
| Topic-mapped candidates | 0 | No source label was promoted beyond available evidence |
| Concept-mapped candidates | 0 | A named human reviewer must choose the current concept |
| Same normalized stem, different full signature | 381 groups | 817 candidates / 831 provenance rows; never auto-merge |
| Exact duplicate candidate groups | 190 groups | 198 extra observations retained; 58 groups cross partitions |
| HEAD-QA image-dependent rows excluded | 165 | Remain outside staging until context and rights are cleared |

The 19,411 five-option candidates comprise all 16,828 MediQAl candidates and
2,583 HEAD-QA candidates. The other 4,008 HEAD-QA candidates and all 5,621
CareQA candidates have four options. All admitted records passed staging's
option-label, correct-label-cardinality, row-identity, count, and artifact-hash
checks. Staging deliberately preserves the blank-text and normalized-duplicate
anomalies above so they can be audited; adaptation rejects them. Passing the
other mechanical checks does not make their medical content correct.

The 381 same-stem groups have different full content signatures, such as option
or source-key structure. They are not exact duplicates and are not collapsed.
Exact duplicates retain every source observation, including the 58 groups seen
across more than one dataset partition.

HEAD-QA's 165 excluded rows are split as 68 train, 30 validation, and 67 test.
The source contained 6,765 English rows before exclusion; only 6,600
text-complete rows were admitted.

### Source-year coverage

These are provenance-observation counts, so retained duplicates remain visible:

| Source | Source year | Observations |
| --- | --- | ---: |
| CareQA | 2020 | 1,037 |
| CareQA | 2021 | 1,037 |
| CareQA | 2022 | 1,182 |
| CareQA | 2023 | 1,188 |
| CareQA | 2024 | 1,177 |
| HEAD-QA | 2013 | 1,284 |
| HEAD-QA | 2014 | 1,305 |
| HEAD-QA | 2015 | 1,336 |
| HEAD-QA | 2016 | 1,340 |
| HEAD-QA | 2017 | 1,335 |
| MediQAl | Missing from source row | 17,017 |

CareQA and HEAD-QA have a source year on every admitted observation. MediQAl has
none on all 17,017 observations; no year may be inferred or invented during
mapping or adaptation.

## Curriculum and editorial-weightage mapping

| Mapping state | CareQA | MediQAl | HEAD-QA | Total |
| --- | ---: | ---: | ---: | ---: |
| `PARTIAL` | 3,732 | 16,756 | 4,385 | 24,873 |
| `NEEDS_REVIEW` | 0 | 72 | 6 | 78 |
| `UNMAPPED` | 1,889 | 0 | 2,200 | 4,089 |
| `HUMAN_REVIEWED` | 0 | 0 | 0 | 0 |

| Mapping level present | CareQA | MediQAl | HEAD-QA | Total |
| --- | ---: | ---: | ---: | ---: |
| Subject and current weightage entry | 3,732 | 16,756 | 4,385 | 24,873 |
| Domain | 969 | 16,756 | 1,133 | 18,858 |
| Topic | 0 | 0 | 0 | 0 |
| Concept | 0 | 0 | 0 | 0 |

The automated resolver mapped 85.65% of candidates to a subject and the current
subject weightage entry, and 64.94% to a domain. These are proposals only. The
active profile is the low-confidence editorial planning profile, not an
NBEMS-published weightage table. Import frequency is never treated as exam
weightage, and neither `PARTIAL` nor `NEEDS_REVIEW` is promotion-eligible.

The automatic proposals cover 17 of the current 19 subjects and 33 of the
current 55 domains. General Surgery and Anaesthesiology have zero mapped
candidates. Distribution is highly skewed: General Medicine has 9,738 mapped
candidates, while Radiodiagnosis has 69, and 4,167 candidates have no retained
subject after conflicts and unmapped rows are combined. These counts describe
what the imported sources happen to contain. They are neither exam weightage nor
evidence that a subject is more important, and they must not drive form quotas.

### 2026 weightage evidence audit

NBEMS publishes the 180-question total and MBBS-curriculum scope, but no
subject allocation. A 13 July 2026 review of current secondary pages found that
widely repeated tables are not normalized to the new paper and cannot be loaded
as a 2026 blueprint:

| Secondary page | Reproducible contradiction | Decision |
| --- | --- | --- |
| [Careers360, updated 2 July 2026](https://medicine.careers360.com/articles/neet-pg-exam-pattern) | The page says 180 questions, but its 14-row subject table sums to **300**; the same page also retains an 800-mark/three-part description. | Reject as a current allocation; appears to preserve the obsolete 300-question table. |
| [Shiksha 2026 pattern page](https://www.shiksha.com/medicine-health-sciences/neet-pg-exam-pattern) | The displayed subject values sum to **200**, while surrounding text says 180; it also says five sections contain 42 questions and allow 40 minutes, contradicting the official 36 questions/42 minutes. | Reject as internally inconsistent and stale. |
| [PrepLadder 650+ strategy](https://www.prepladder.com/neet-pg-study-material/preparation-strategy/how-to-score-650-in-neet-pg) | It expressly models 200 questions/800 marks. Even the minimums of its listed subject ranges sum to **267**, so the ranges cannot be simultaneous whole-paper counts. | Treat only as qualitative coaching priority, not quantitative weightage. |
| [DigiNerve subject-wise weightage, published 27 November 2025](https://www.diginerve.com/blogs/neet-pg-subject-wise-weightage/) | The surrounding page describes 200 questions, while its 14 subject rows sum to **300** and repeat the same grouped historical pattern found on other secondary pages. | Retain as excluded secondary evidence only; do not scale or split its grouped Medicine/Surgery rows. |

The project therefore retains one deliberately conservative, versioned
`neet-pg-2026-editorial-allocation-v1` profile. It is an internal planning prior
constrained to 180, not a prediction of the paper and not evidence that a
subject can be skipped:

| Subject | Editorial questions | Subject | Editorial questions |
| --- | ---: | --- | ---: |
| Anatomy | 7 | Physiology | 7 |
| Biochemistry | 7 | Pharmacology | 12 |
| Pathology | 13 | Microbiology | 12 |
| Forensic Medicine and Toxicology | 5 | Community Medicine | 14 |
| General Medicine | 25 | Pediatrics | 6 |
| Psychiatry | 4 | Dermatology | 4 |
| General Surgery | 20 | Ophthalmology | 6 |
| Otorhinolaryngology (ENT) | 6 | Obstetrics and Gynaecology | 18 |
| Orthopedics | 6 | Anaesthesiology | 4 |
| Radiodiagnosis | 4 | **Total** | **180** |

Profile provenance is `EDITORIAL`, confidence is `LOW`, and each entry has an
internal numeric confidence of 0.35. It may seed balanced mocks and uncertainty-
aware planning only while every subject retains a minimum coverage floor.
Learner evidence must dominate personalization as it accumulates.

No subject may be dropped merely because this profile gives it a small count.
Any later low-priority advisory must require persistent learner-specific
evidence over time, sufficient fresh independent attempts, low observed gain,
and a reversible decision; it must retain sentinel coverage and learner
override. A low-confidence weight, a single diagnostic result, source scarcity,
or ten elapsed days by itself is never enough.

The normalized weightage evidence ledger contains eight immutable sources and
109 observations. The current NBEMS bulletin is format-only; the official 2017
distribution and six secondary tables are excluded because they use 200- or
300-question structures. Consequently, planning-eligible sources and included
observations are both zero. Two official PDF artifacts have verified SHA-256
and byte-size receipts; six mutable secondary pages have explicit
digest-unavailable receipts. Forty-one structured memberships make grouped
rows discoverable under allied subjects without assigning invented split
values. This ledger does not modify the current editorial profile.

## Immutable artifact fingerprints

The revisions and SHA-256 values below are the exact snapshot evidence. A source
hash, normalized hash, row count, source-row identity, or manifest mismatch
fails ingestion closed.

### CareQA

- Revision: `1d976cc544ccb9dfc96e14439e6840e8a810cec5`
- Configuration/split: `CareQA_en/test`
- Normalization: `identity-json-v1`

| Artifact | Rows | SHA-256 |
| --- | ---: | --- |
| Canonical `CareQA_en.json` and identity-normalized input | 5,621 | `1d694124ee73130d0fcff7bafa9f61d0de26d0f2f9398a24559e53bb9aea3c40` |
| Snapshot manifest | 5,621 | `cbd86731a35973d6e9cae67b15dd35d8ab60391911cc2b67c1bcde99c267fb06` |

### MediQAl

- Revision: `5af34948a74c7b8807c476204a21149ffb00ea2c`
- Configuration: `mcqu`
- Normalization: `identity-json-v1`
- Source of truth: immutable `mcqu/{split}.json` files at that revision. Mutable
  converter branches or `refs/convert` artifacts are not accepted.

| Split | Rows | Canonical source and normalized SHA-256 | Snapshot manifest SHA-256 |
| --- | ---: | --- | --- |
| Train | 10,113 | `7c8f5bae0255e297955da633101bd0d43784be9fe4972572465c1285783f13f2` | `f84027aa1c1f49e90d2626625886e1615d78a957f122198a01062e1d109b2b95` |
| Validation | 2,561 | `ef0af56870fe1b958a066a14c2099a00d5a2e82d90b96d67fa90e2c270f37015` | `584f07bbe111e521fcca4148c7744fb854c83a7d640b7fb3ccb333abbf557afd` |
| Test | 4,343 | `4801aee3e62f9e1d6ebc33c549f8f91767bd2ccc3be222d6c20db73abe078ed7` | `d8eca3ea8587a9da2002d5e1f91ebdf42e585efabe2c926a282317ee52f25e4f` |

### HEAD-QA

- Canonical revision: `3860ebd7b109f45dfa97a9c8cb31b564165ca0f1`
- Upstream repository revision:
  `da54ff230ed62664ca6eebd7ccfd2b7081f2c651`
- Configuration: `en`
- Normalization: `headqa-pyarrow-jsonl-v1+image-exclusion-v1`

| Split | Admitted | Source Parquet SHA-256 | Normalized JSONL SHA-256 | Snapshot manifest SHA-256 |
| --- | ---: | --- | --- | --- |
| Train | 2,589 | `ce61d980a13e0119c4e894c924e6ebcd5678be282e162031a26b7301c3bdae3d` | `32a4747e888e2f0abdbcfd33c9593c3457600f2b7044f8cae6d8181b9585d7b1` | `bc73bf01d1092af9fd64891795484a27b0d494cc3660ddd2e7fd43352fee9844` |
| Validation | 1,336 | `27bed84d8819f02c3d4daae75448abbca42febb599613b4a8e8db770f873816c` | `7026390ac1dbf17b2a7642b952fda320c97e9348a22875aac5ea7ec8391169d7` | `d1763bef1046c339f8b996502cf36af657f19c788244d3539e039c0cda7a8c3c` |
| Test | 2,675 | `e7d06037483f553b3927e197b1d9d918e5b75cc7926ccfe438d9f786e19f8d6d` | `dc4bcf6563decf828d0b3948052a5883930270608b4c7d740d937bab8fdc5dfd` | `747bab7bc649ea9e33a13e03b456af922e05e8dc40f50b362a3b4550c4ca4d38` |
| Upstream `HEAD_EN.zip` | 6,765 before exclusions | `21ca4e48930a3afe63d50d722b6b335ecb636e283489713ac3e8706db20ed92e` | n/a | n/a |
| Full image-exclusion manifest | 165 exclusions | `32c8515758b53f4a988c602aefcec07a9ef1365e541b142606382441415deed0` | n/a | n/a |

The split-specific exclusion-manifest hashes are:

- train: `ab709a062f960413a4a7e23e6d1bbe1a876c1ce7914b2a8bcad578a6a0249e3f`;
- validation:
  `308a0f1c6b0c28270a2fc0c2aca798775a55b08317a79676842a9f52424d707f`;
- test: `a039c9b10cf778bc5c084dde67d374c52028d15499ca33c542b228b0961c527b`.

## Quarantine and release rules

1. Only an allowlisted dataset, exact immutable revision, configuration, split,
   artifact fingerprint, normalization method, and expected row count may be
   staged. `main`, `latest`, mutable converter refs, and edited local artifacts
   are rejected.
2. Dataset-card licence text is stored only as an unapproved assertion. Each of
   the seven exact snapshots needs an append-only rights decision with verified
   holder, terms, scope, attribution, change notice, recheck/expiry policy, and
   takedown contact.
3. Deduplication never discards provenance. Conflicting source mappings are
   cleared and placed in `NEEDS_REVIEW`. Same-stem/different-signature groups
   remain separate for human review.
4. Automatic subject/domain/weightage proposals cannot authorize adaptation or
   delivery. A named reviewer must bind a complete current
   subject/domain/topic/concept/weightage hierarchy.
5. Source candidates are immutable. A separate immutable adaptation must retain
   source-row and source-key lineage, produce the four-option learner contract,
   add evidence-cited explanations and option rationales, and disclose every
   translation or modification. Blank or normalized-duplicate option text fails
   this adaptation precondition.
6. The adaptation author, editor, and independent reviewer must be distinct.
   Both append-only adaptation approvals are bound to the exact payload hash.
7. External promotion creates only a non-current governed `DRAFT`. Source
   editorial, source rights, medical, item-writing, item-citation, and item-rights
   approvals still have to pass before the ordinary operational promotion.
8. A rejected, expired, superseded, or due-for-recheck rights decision fails
   serving closed. Operational queries revalidate the exact snapshot,
   provenance, adaptation, mapping, approvals, and current rights decision.
9. Actual, recalled, memory-based, or purported NEET-PG/PYQ material is blocked
   from text ingestion. MedMCQA and MedQA are also blocked under the current
   source policy. No staging count or review changes that rule.

The executable sequence and current management-command signatures are in the
[content operations and calibration runbook](content-operations-and-calibration.md).

## Implementation and learner-readiness checklist

The 5,000-row numerical staging target is already exceeded, but none of the
following gates can be inferred from volume. Keep the learner readiness endpoint
closed until every applicable item and aggregate requirement is complete.

- [x] Freeze the official 2026 format, scoring, date, syllabus boundary, and
  timed-section caveat from the NBEMS bulletin.
- [x] Pin seven exact CareQA, MediQAl, and HEAD-QA partition snapshots; verify
  source/normalized hashes, manifest hashes, stable row identities, counts, and
  idempotent network retrieval without logging question text.
- [x] Preserve 29,238 provenance observations behind 29,040 deduplicated
  candidates; quarantine every candidate and keep all seven rights decisions
  pending.
- [ ] Obtain qualified rights review for each exact snapshot and separately
  grant or deny internal storage, derivatives, translation, commercial learner
  delivery, and external processor/LLM use. A dataset-card label is not this
  decision.
- [ ] Resolve 78 mapping conflicts and 4,089 unmapped candidates; complete the
  6,015 subject-only mappings; bind every usable row to a current, coherent
  subject/domain/topic/concept/profile hierarchy with a named human reviewer.
- [ ] Reject or re-author the three blank-option and 52 normalized-duplicate-
  option candidates; disposition every same-stem/different-signature cluster;
  retain all duplicate provenance.
- [ ] Create a separate evidence-cited four-option adaptation for each selected
  source candidate. This includes bilingual review where applicable, an
  independently verified key, a current clinical explanation, per-option
  rationales, exact source-key lineage, and an explicit change record. Current
  completion is 0 of 29,040.
- [ ] Obtain distinct editor and independent-clinician adaptation approvals,
  then the six ordinary source/item approvals. Promotion must first create a
  non-current governed draft; no bulk path may publish directly.
- [ ] Author or license additional original material to fill General Surgery,
  Anaesthesiology, other thin domains, all 19 subject floors, and an exposure
  buffer beyond one 180-item form. Imported category frequency must not set the
  quota.
- [ ] Approve versioned teaching resources and clinical evidence for every
  learner-facing explanation and weak-area lesson. Do not treat a generated
  summary as a source.
- [ ] Field-test only governed content; complete clinician-led review,
  representative psychometric calibration, ambiguity/differential-performance
  review, and correction/withdrawal procedures.
- [ ] Re-run aggregate readiness. Required terminal state is enough eligible
  operational items/resources, no subject-floor deficit, and qualified clinical,
  psychometric, privacy, and IP sign-off. Current terminal state remains **zero
  operational external items**.
- [ ] Keep learner labels exact: original mock or the approved licensed
  adaptation label, plus a separate frozen `why_asked`. Do not expose a
  NEET-PG-year/PYQ/last-paper claim unless NBEMS supplies the exact public source
  artifact and written reuse authority.
