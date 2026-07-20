# NEET-PG Personalized Prep Backend: Research and Architecture Blueprint

Research snapshot: **12 July 2026**
Scope: product definition, exam fidelity, psychometrics, adaptive learning, AI, content rights, backend architecture, open-source stack, and delivery roadmap. Frontend design is intentionally out of scope.

> **Implementation note:** This document preserves the research and decision record. The implemented backend uses first-party hashed opaque learner sessions instead of the initially considered Supabase Auth boundary, and includes later audit-driven hardening. The current runnable contract and launch gates are summarized in the repository `README.md`; the append-only `journal.md` records subsequent decisions.

## Executive decision

Build a **modular Django monolith** that treats every answer as evidence, keeps scoring and learner modeling deterministic and reproducible, and uses an LLM only as a grounded teaching and explanation layer.

The core loop is:

```mermaid
flowchart LR
    A["10-minute Pathfinder"] --> B["Append-only evidence ledger"]
    B --> C["Ability and mastery estimates with uncertainty"]
    C --> D["Constraint-based study planner"]
    D --> E["Approved lessons, retrieval, and practice"]
    E --> F["Fresh remediation check"]
    F --> B
    B --> G["Periodic fixed full mock"]
    G --> H["Score forecast with prediction interval"]
    H --> D
```

The product should promise:

> We show what the evidence supports, what we currently suspect, and what we still need to measure. Then we continuously adapt what you learn and what we test next.

It should not promise that eight answers let an AI know “exactly” what a student lacks. A ten-minute test can route a student intelligently, but fine-grained diagnosis and a credible score forecast must be earned through progressive evidence.

Seven conclusions drive the architecture:

1. **NEET-PG 2026 changed materially.** It is 180 questions and 720 maximum marks, not the older 200/800 format.
2. **The 10-minute test is a Pathfinder, not a complete diagnosis.** At authentic 2026 pace it can contain only about eight questions.
3. **There is no official current subject-wise weightage.** Coaching tables and recall analyses are not NBEMS blueprints.
4. **Actual/recalled previous NEET-PG questions are a serious rights and exam-integrity risk.** The bank must use original or expressly licensed material.
5. **Assessment, learning, and forecasting are separate modes.** Hinted learning responses must never inflate an exam forecast.
6. **Psychometrics determines the estimates; the LLM explains them.** The LLM never calculates authoritative scores or writes mastery state.
7. **Content quality is the real moat and cost center.** A model can accelerate drafts and tagging, but clinicians and trained item writers must approve scored material.

## 1. Authoritative NEET-PG 2026 standard

NBEMS has scheduled NEET-PG 2026 for **30 August 2026**, in a single computer-based shift from **09:00 to 12:30 IST**. As of this research snapshot, that is 49 calendar days away. Applications close on 21 July, test-city information is due 11 August, admit cards 27 August, and results by 30 September. These details come from the [NBEMS conduct notice](https://natboard.edu.in/viewNotice.php?NBE=aS91U2J0Q1NJSStyKzJROEFETS9UUT09), the [official NEET-PG index](https://natboard.edu.in/viewnbeexam?exam=neetpg), and the [2026 Information Bulletin v2.1](https://drive.google.com/file/d/1WmFcaFZhEAaRFrBBgTGUENX81cQwQkVT/view?usp=sharing).

| Property | Official 2026 configuration |
|---|---|
| Delivery | Computer-based test at assigned centers |
| Language | English only |
| Questions | 180 one-best/correct/most-appropriate-answer MCQs |
| Options | Four per question |
| Duration | 210 minutes |
| Maximum score | 720, derived from 180 × 4 |
| Correct / wrong / omitted | +4 / -1 / 0 |
| Sections | Five time-bound groups, A through E |
| Per section | 36 questions in 42 minutes |
| Navigation | Review inside the active section only; no early advance |
| Locking | An expired section cannot be reopened or changed |

The bulletin retains an operational caveat that the number of time-restricted sections may vary. Therefore, none of these values should be hardcoded into assessment logic; they belong in a versioned exam blueprint.

### The important 2025-to-2026 change

| Field | 2025 | 2026 |
|---|---:|---:|
| Questions | 200 | 180 |
| Maximum marks | 800 | 720 |
| Questions per section | 40 | 36 |
| Minutes per section | 42 | 42 |
| Seconds per question | 63 | 70 |

Historic attempts and score mappings must remain tied to their exam cycle. A 2025 marks-to-rank curve cannot simply be rescaled and presented as a 2026 prediction. The [official 2025 result notice](https://www.natboard.edu.in/viewNotice.php?NBE=WnNqeCtjTjRvM0kwODBNTXYwN1AvQT09) also demonstrates why exam configuration must be mutable: the announced two-shift exam ultimately ran in one shift after a [Supreme Court direction](https://api.sci.gov.in/supremecourt/2025/22918/22918_2025_3_25_62171_Order_30-May-2025.pdf).

### Backend countdown contract

The countdown should be driven by an API record, not a frontend constant:

```text
exam_family: NEET_PG
cycle: 2026
starts_at: 2026-08-30T09:00:00+05:30
timezone: Asia/Kolkata
status: scheduled | postponed | completed | cancelled
source_url: official NBEMS notice
source_published_at: 2026-07-01
last_verified_at: timestamp
revision: integer
```

`GET /v1/exam-cycles/neet-pg-2026` should return both `starts_at` and `server_time`. The eventual client renders the countdown locally, switches state cleanly after the exam starts, and never shows a negative timer. A scheduled watchdog may detect NBEMS changes, but an administrator should confirm any date change before it is published.

## 2. What the app actually is

This is not only a test engine. It is a closed-loop measurement and learning system with three deliberately separated modes.

### Assessment mode

- Fixed full mocks and adaptive diagnostics.
- No hints, tutoring, or answer explanations while the measurement is active.
- Server-authoritative timers and immutable form versions.
- Outputs ability/readiness evidence with uncertainty.

### Learning mode

- Approved micro-lessons, worked examples, staged hints, retrieval practice, and spaced review.
- Can change the learner's knowledge state.
- Assisted and unassisted evidence is recorded separately.
- Outputs a dynamic mastery/retention estimate, not an exam score.

### Forecast mode

- Uses only comparable, sufficiently broad, preferably fresh assessment evidence.
- Excludes hinted, answer-exposed, and repeated-item responses.
- Produces a distribution and interval, never a guaranteed mark.

This separation prevents a common failure: showing apparent “improvement” because the student just saw the answer or received a hint.

## 3. Anonymous and logged-in user journey

### First visit without login

1. Create an anonymous auth identity and stable internal `learner_id` without collecting PII.
2. Return the active exam cycle and countdown metadata.
3. Ask only useful setup questions outside the timer: study stage, target cycle, daily available minutes, and optional self-reported priorities.
4. Start the 10-minute Pathfinder.
5. Show provisional findings, evidence coverage, and a first seven-day learning path.
6. Persist progress on that browser/device and offer account creation for cross-device sync.

Anonymous use should be real use, not a crippled demo. The limitations should be explicit: clearing browser data or changing devices can lose access, and anonymous data has a defined retention period.

### Converting to an account

The internal learner record remains stable; a verified email, OAuth, passkey, or other permanent identity is attached to it. Do not copy a summary from “guest” to “user.” Recompute derived mastery from the same append-only evidence ledger.

If the user signs into an already-existing account, run a recorded, idempotent merge transaction:

1. lock both learner records;
2. attach or move identity aliases;
3. preserve both attempt histories;
4. deduplicate exact event IDs and item exposures;
5. recompute derived state;
6. revoke the old anonymous token;
7. record an auditable merge operation.

The current conservative implementation completes this transition only when the existing account has no non-default profile or consent state and no learner-owned records beyond sessions. It then preserves the guest learner UUID and all of its evidence, retires the empty destination, rotates tokens, and writes a content-free append-only audit record. When both learner records contain history it returns a conflict without identity or evidence mutation; the broader two-history reconciliation described above still requires explicit deduplication and derived-state recomputation.

[Supabase Auth anonymous users](https://supabase.com/docs/guides/auth/auth-anonymous) directly support later identity linking, but they require CAPTCHA/rate limiting and scheduled cleanup; automatic anonymous-user cleanup is not provided. Keep the provider subject separate from the product's own learner UUID so authentication can be replaced without rewriting educational history.

### Minimal learner-facing contract

The home experience should remove decisions rather than expose the complexity of the learner model. It needs only:

1. the NEET-PG countdown;
2. one prominent **Next** card;
3. the estimated time and a short “Why this next?” explanation;
4. one persistent **Take a full NEET-PG mock** action.

The Next card can resolve to `learn`, `guided_practice`, `due_review`, `micro_diagnostic`, `targeted_test`, or a recommended `full_mock`. The planner decides which; the learner sees one coherent action. It should still allow `skip`, `not now`, and a daily-time adjustment so personalization does not become coercive.

Test history, question conversations, the mistake notebook, detailed progress, settings, and the source library belong in secondary navigation. They remain accessible without competing with the primary action.

The full-mock action remains available at any time, even when the planner recommends something else. Each launch should state that it is a 210-minute, five-section authentic simulation and use a fresh parallel form when possible. If the bank cannot provide a sufficiently fresh form, say that comparability is reduced instead of presenting repeated exposure as a new measurement. Unlimited access must not mean silently exhausting or reusing the best items.

The backend representation can be a single `next_action` resource containing its type, activity/resource or assessment ID, expected minutes, evidence-based rationale, expiry, planner-policy version, and safe alternatives. This keeps the eventual UI simple without making the recommendation opaque.

## 4. The 10-minute Pathfinder

The authentic 2026 allowance is 70 seconds per question. Ten minutes therefore supports about eight questions plus transitions. Even 12 short questions would provide less than one observation per 19-discipline curriculum area, so a precise all-subject radar chart would mostly visualize priors rather than the student.

### Recommended design

- Serve approximately eight high-quality anchor questions selected for broad information, not eight random questions.
- Use one **primary** diagnostic concept per item and secondary context tags. One integrated clinical vignette must not count as independent proof of every tagged concept.
- Capture answer, omission, latency, answer changes, review flag, and optional confidence.
- End at ten minutes even if the estimate is uncertain.
- Give a provisional routing result, not a 720-mark score.
- Insert small “sentinel” probes into subsequent sessions until curriculum coverage is adequate.
- Unlock progressively stronger claims as evidence grows.

### Evidence-aware result language

Good:

> Current evidence suggests autonomic pharmacology should be checked first. Confidence is low because this is based on two fresh questions.

Bad:

> You are weak in autonomic pharmacology.

Each topic result should include:

- posterior mean or readiness band;
- interval/uncertainty band;
- number of fresh independent items;
- difficulty range observed;
- most recent evidence date;
- assisted versus unassisted evidence;
- state: `insufficient_evidence`, `provisional_priority`, `developing`, `stable`, or `maintenance`.

Cognitive-diagnostic CAT research shows that Q-matrix quality, skill correlation, and multi-skill item composition strongly affect classification accuracy; broad multi-concept items can make short diagnosis less accurate, not more ([Huebner et al.](https://jcatpub.net/index.php/jcat/article/view/55)).

### Progressive diagnosis

The real onboarding lasts several sessions:

1. Pathfinder identifies the first useful branch.
2. Targeted probes distinguish a direct gap from a missing prerequisite.
3. Mixed sentinel items protect against tunnel vision in other subjects.
4. Fresh remediation checks test whether teaching transferred.
5. A fixed, blueprint-controlled checkpoint provides comparable evidence.
6. A full mock eventually anchors exam readiness and pacing.

The implemented full-scale baseline policy therefore treats “Pathfinder” as a staged
sequence rather than the first eight-item form alone. Before the broad baseline is marked
established, it requires at least 60 valid unassisted answers, at least two completed
assessments, and sampling across all 19 current subjects. “Sampled” means only that evidence
exists; it is not a mastery label. Exact concept personalization retains the stricter repeated-
evidence gate, and a repeated exposure to the same item version is kept for history/pacing but
cannot add mastery evidence.

## 5. Curriculum ontology, weightage, and question style

### Official scope

NBEMS defines the syllabus broadly as subject/knowledge areas from the NMC or erstwhile MCI MBBS curriculum. It does not publish a separate NEET-PG topic list. The current official reference is the [NMC Competency Based Medical Education Curriculum 2024](https://www.nmc.org.in/MCIRest/open/getDocument?path=%2FDocuments%2FPublic%2FPortal%2FE_Compendium_of_NMC_2024%2F10.+Curriculum.pdf), published 12 September 2024 and listed on the [NMC rules page](https://www.nmc.org.in/rules-regulations-nmc/1000/).

Its discipline headers aggregate to 19 disciplines, 404 topics, and 2,781 competencies. That is a useful official ontology, not an exam item allocation. The product taxonomy should be:

```text
curriculum version
  -> discipline
    -> official topic
      -> competency code
        -> product concept/subconcept
          -> prerequisite/confusion/transfer edges
            -> item and learning resource
```

Candidates may have studied under earlier curricula, so retain versioned MCI/NMC crosswalks. Do not republish the full NMC curriculum text as though it were open content; the official NMC curriculum page itself identifies copyright protection.

### There is no current official weightage table

Neither the 2025 nor 2026 bulletin gives subject-wise or topic-wise question counts. Groups A-E are timing/security partitions, not subject sections. NBEMS published an indicative, provisional distribution for the old 300-question 2017 exam, but it is obsolete and should not be scaled to 180 and called official ([2017 scheme](https://nbe.edu.in/neetpg/scheme-test.html)).

Every weight in the product therefore needs provenance:

```text
weightage_profile
  exam_cycle
  taxonomy_node
  weight
  provenance_type: official | editorial | licensed_empirical | internal_observed
  method
  sample_size
  confidence
  valid_from / valid_to
  reviewer
```

Use “estimated recent emphasis” or “editorial priority,” never “official NBEMS weightage,” unless NBEMS actually publishes one. Keep minimum coverage floors so an estimated high-weight area cannot starve the rest of the curriculum.

### Item style

The official specification only guarantees four-option English MCQs asking for the correct, best, or most appropriate response. It does not publish percentages for clinical vignettes, images, recall, application, or difficulty. Build an original, balanced bank containing:

- one-best-answer clinical vignettes;
- foundational and applied science;
- diagnosis, investigation, management, prevention, and interpretation tasks;
- licensed image-based items where educationally justified;
- integrated questions with one primary diagnostic construct;
- common misconception distractors, each reviewed for plausibility.

The [NBME health-science item-writing guide](https://info.nbme.org/rs/552-QHC-046/images/NBME_Item-Writing-Guide.pdf?version=0) is a useful quality reference, but it is not a NEET-PG blueprint.

## 6. Previous-year papers and rights: launch constraint

There is no open official previous-paper repository on the current NBEMS index. The 2025/2026 answer-key process gives authenticated candidates question IDs, answer keys, marked responses, and per-item scores—not publicly reusable question wording.

More importantly, clauses 9.7-9.10 of the [2026 bulletin](https://drive.google.com/file/d/1WmFcaFZhEAaRFrBBgTGUENX81cQwQkVT/view?usp=sharing) state that exam content is confidential and proprietary, and explicitly prohibit exam-preparation services from using, soliciting, disclosing, or distributing actual NEET-PG questions or answers from recent examinees.

Therefore the product should **not**:

- crowdsource recalled questions;
- scrape Telegram, coaching sites, videos, or PDFs for “PYQs”;
- purchase a bank without chain-of-title and redistribution rights;
- let an LLM paraphrase a recalled question and treat it as original;
- imply NBEMS endorsement;
- mirror protected NMC/NBEMS documents as study material.

Safe paths are:

- original NEET-PG-style items written against curriculum objectives;
- an expressly licensed third-party bank with commercial and adaptation rights;
- genuinely open-licensed educational sources with attribution and licence tracking;
- links to official notices rather than copies of protected exam material.

Every item and resource needs provenance, licence, author, reviewer, source edition, jurisdiction, effective date, and expiry/review date. Clinical images require explicit rights and de-identification. Indian copyright exceptions are fact-specific for a commercial platform; obtain Indian IP counsel before relying on them. This report is product-risk research, not legal advice.

## 7. Assessment engine

### Modes

| Mode | Selection | Feedback | Forecast eligible |
|---|---|---|---|
| Pathfinder | short, constrained adaptive/fixed anchors | after completion | not for a precise score |
| Topic diagnostic | adaptive within a scoped blueprint | after completion | ability evidence only |
| Learning drill | targeted and spaced | immediate/staged | no |
| Remediation check | fresh transfer items | after completion | mastery evidence; usually not score |
| Mixed sentinel test | broad constrained sample | after completion | partial |
| Full mock | fixed immutable 180-item form | after full submission | yes |

### Authentic full-mock mechanics

- Freeze the blueprint, scoring rule, item versions, option order, section membership, and feature flags at attempt creation.
- Store `started_at` and each `section_locked_at` on the server.
- Permit idempotent response updates only while the section is active.
- Do not preload future items or answer keys to the client.
- At 42 minutes, lock the section transactionally and reject late writes regardless of the browser clock.
- A review flag does not affect scoring.
- Score synchronously with `4 * correct - incorrect`; write an outbox event in the same transaction.
- Reveal explanations only after the configured assessment boundary.

The worker consumes the outbox event to recompute learner state, create the next plan, update projections, and emit analytics. This keeps scoring available even if the AI provider or job system is down.

### Post-exam review and question-scoped tutor

Every completed diagnostic, targeted test, or full mock should create a deterministic result first and an AI-assisted review second.

The result summary should show:

- score, correct/wrong/omitted counts, and negative-mark impact;
- section and question-level pacing;
- subject/concept evidence with uncertainty;
- correct-but-low-confidence or unusually slow answers, not only wrong answers;
- likely error pattern labels such as `knowledge_gap`, `misconception`, `pacing`, or `uncertain`, always phrased as hypotheses;
- the next recommended learning action.

The question review should include every question. Correct answers receive a concise rationale; wrong and omitted answers receive the selected answer, reviewed answer key, explanation, why the chosen distractor fails, key concept/prerequisite, approved citations, and a scheduled fresh retry. A student may bookmark or report an ambiguous item.

Each question can open a follow-up conversation whose context is limited to:

- the exact immutable item version and options;
- the learner's answer, timing, confidence, and assistance state;
- the approved rationale and source chunks;
- relevant approved prerequisite material.

The learner can ask “Why is B wrong?”, “Explain this more simply,” “What prerequisite am I missing?”, or request an unscored analogous example. The tutor should answer with citations and may use staged hints. A generated example remains unscored and cannot update authoritative mastery until it has passed the normal item-review process.

The AI cannot change or silently contradict an approved answer key. If cited evidence suggests the key or item may be flawed, it creates an editorial-review flag, tells the learner the item is under review, and excludes that item from high-stakes derived evidence until a clinician decides. Conversations begin only after the relevant assessment boundary, so they cannot leak answers into an active full mock.

Wrong, omitted, slow, and low-confidence items feed an automatic **Mistake Notebook** organized by concept and error pattern. The planner should usually retest the concept with a fresh item rather than encourage memorization of the same stem.

### Item lifecycle

```text
draft
  -> medical_review
  -> item_writing_review
  -> rights_review
  -> field_test
  -> calibrated
  -> operational
  -> retired | quarantined | compromised
```

Any edit to a stem, option, answer, image, explanation, or primary skill creates a new immutable `item_version`. Psychometric parameters never silently transfer to materially edited content.

Monitor facility, point-biserial discrimination, distractor behavior, time distribution, omission, local dependence, exposure, overlap, drift, and differential item functioning. CAT systems require content balancing, an item-selection criterion, and exposure control—not only “pick the next hardest question” ([CAT component review](https://pmc.ncbi.nlm.nih.gov/articles/PMC5968224/)).

## 8. Learner models

Use a staged approach. Do not call a heuristic score “AI mastery” or “IRT” before it has the data and validation those terms require.

### Stage A: defensible cold start

- Expert difficulty and cognitive-level priors.
- Classical item statistics as responses arrive.
- A transparent Bayesian evidence accumulator per primary concept.
- Explicit evidence count, recency, difficulty, assistance, and uncertainty.
- Optional Elo only as a provisional routing baseline, never the mastery truth.

### Stage B: learning-state model

Use Bayesian Knowledge Tracing or a transparent logistic knowledge-tracing model with forgetting. BKT represents initial mastery, learning transition, guess, slip, and optional forgetting. Pool parameters hierarchically so sparse topics cannot produce extreme fits. `pyBKT` can become a challenger/implementation aid once sequential data is sufficient.

Knowledge tracing and memory scheduling remain distinct:

- **BKT/LKT** estimates performance on a skill after learning opportunities.
- **FSRS** estimates retrievability of an atomic memory/review item.
- **IRT** estimates latent ability under assessment conditions.

Use [py-fsrs](https://github.com/open-spaced-repetition/py-fsrs) for atomic facts and recall cards, not for scheduling every clinical question as though it were a flashcard.

### Stage C: calibrated assessment model

Start with Rasch/1PL or regularized Bayesian 2PL after enough clean, representative, version-stable response data exists. Do not jump to an unconstrained 3PL merely because each MCQ has four options; guessing parameters are difficult to recover.

Later, a hierarchical or bifactor MIRT model can represent:

- general medical-test ability;
- subject/system factors;
- fine-grained learning skills in the separate practice model.

Estimate ability with EAP/MAP and retain standard error or posterior covariance. Model testlet/local dependence for related cases or image sets; otherwise uncertainty will look better than it really is ([local-dependence CAT study](https://pmc.ncbi.nlm.nih.gov/articles/PMC6413677/)).

Deep Knowledge Tracing is a later challenger, not the initial production truth. Although the original RNN approach improved predictions in several datasets ([DKT paper](https://proceedings.neurips.cc/paper_files/paper/2015/hash/bac9162b47c56fc8a4d2a519803d51b3-Abstract.html)), extended shallow models can be competitive and are easier to explain, and sequence leakage is a real validation risk.

### Adaptive selection

Select items by expected information gain subject to constraints:

```text
utility(item) =
  expected_information_gain
  * unmet_coverage
  * blueprint_priority
  * uncertainty_value
  * exposure/security_factor
  / expected_seconds
```

Constraints include minimum curriculum coverage, time, difficulty range, item-family/enemy rules, no recent repeats, image/media constraints, and exposure caps. At maturity, shadow-test assembly can construct a complete feasible remainder at every step. `OR-Tools` CP-SAT is well suited to this constrained selection.

## 9. Personalized learning path

Maintain an expert-owned concept graph. Edges can represent prerequisite, support, common confusion, or transfer. An LLM may suggest edges, but only a reviewer can publish them.

When a student misses a target concept:

1. inspect uncertainty and item quality;
2. probe the smallest plausible prerequisite set;
3. find the first weak boundary;
4. teach at that boundary;
5. perform independent retrieval;
6. use a varied transfer question;
7. revisit after spacing;
8. return to the original target on a fresh item.

Do not automatically infer that one wrong integrated item means every upstream skill is weak, or that one correct item proves every secondary tag.

A useful daily priority score is:

```text
priority(topic) =
  exam_relevance
  * probability_below_target
  * forgetting_risk
  * prerequisite_unlock_value
  * (1 + uncertainty_bonus)
  / estimated_study_minutes
```

The daily plan is a constrained knapsack/CP-SAT problem, not an LLM-generated list. It must respect available minutes, prerequisites, due reviews, content availability, coverage floors, activity length, fatigue, and plan stability. The LLM can narrate why the plan was chosen.

### How weak topics are taught

Do not choose between “AI teaches everything” and “AI only gives links.” Use a layered lesson:

1. **Personalized diagnosis:** a short statement of what the evidence suggests and what remains uncertain.
2. **Focused micro-lesson:** approved must-know material, adapted in depth and language to the learner's current level.
3. **Worked reasoning:** one or two examples and the common trap that produced the learner's mistake.
4. **Curated deeper links:** approved textbook sections, guidelines, videos, or open resources for detail, each with source, edition/date, reading time, licence, and health-check status.
5. **Retrieval and transfer:** a short independent check now, followed by a fresh delayed question.

Links are for depth and provenance, not a substitute for a coherent core lesson. The AI must summarize only approved source material retrieved by the backend; it should not freely search the web and invent a reading list at response time. If no reviewed source supports the requested explanation, the tutor abstains or routes the content gap to an editor.

Each learning cycle should contain:

1. concise approved explanation or worked example;
2. guided question with staged hints;
3. independent retrieval;
4. varied transfer item;
5. spaced review;
6. mastery checkpoint on fresh material;
7. periodic mixed and full-blueprint assessment.

Practice testing and distributed practice have strong evidence across settings ([Dunlosky et al.](https://www.psychologicalscience.org/publications/journals/pspi/learning-techniques.html); [spacing and retrieval review](https://www.nature.com/articles/s44159-022-00089-1.pdf)). Exact plan percentages should be tuned experimentally rather than presented as scientific constants.

### When a weak subject becomes stronger

Do not promote a topic after a streak. Require fresh, spaced, unassisted evidence and a validated lower confidence/credible bound. The state transition can be:

```text
provisional_priority -> active_remediation -> verification -> stable -> maintenance
```

Dashboard language should say “the evidence now supports moving this topic to maintenance,” and show which fresh checks caused that change.

## 10. Expected marks and improvement

### Forecast gate

Immediately after the Pathfinder, show:

- a provisional readiness band;
- actual coverage;
- uncertainty;
- “score forecast not yet reliable”; and
- what evidence is needed next.

Only unlock a numerical forecast after empirically validated coverage and prediction-interval criteria are met. A full mock gives an exact **internal mock score**, but an official-exam forecast remains uncertain.

### Forecast method

1. Estimate the learner's ability vector and posterior uncertainty.
2. Sample learner ability and item parameters.
3. Assemble/simulate many forms from the current versioned blueprint.
4. Simulate correct, wrong, and omitted responses.
5. apply the cycle's scoring policy;
6. return median plus 50% and 80/90% prediction intervals;
7. calibrate residuals against later independent full mocks and valid actual outcomes;
8. monitor interval coverage over time and by subgroup.

Return:

- `mock_equivalent_score`, out of 720 for the 2026 cycle;
- prediction quantiles;
- evidence volume and blueprint coverage;
- `as_of` timestamp;
- forecast model and calibration versions;
- out-of-distribution/drift warnings;
- “not an official result or guaranteed rank.”

Rank requires a credible current-cohort score distribution and exam-difficulty model. The absolute 2026 cutoffs and score-to-rank relation do not exist before the exam. The public [2025 score/rank result](https://natboard.edu.in/natboard-data/pdf/NEETPG2025RESULT/NEET-PG%202025%20Notice%20Board%20Result%20-%2019.08.2025%20-%20DS.pdf) can inform aggregate research only after identifiers are discarded; it must not be directly reused for 2026.

### Measuring improvement honestly

Raw accuracy on an adaptive test is not a progress measure because the questions become harder. Use:

- linked IRT ability on fresh anchors/parallel forms;
- posterior change with uncertainty;
- delayed retention checks;
- transfer items not used in teaching;
- periodic fixed-blueprint forms;
- reliable-change analysis where validated.

Good:

> Performance on calibrated medium-difficulty cardiology items increased; current evidence gives an 84% probability of improvement beyond the configured meaningful-change threshold.

Bad:

> AI increased your NEET-PG score by 20 marks.

Engagement, immediate assisted correctness, and session duration are not learning outcomes. A field experiment found that unrestricted GPT assistance could improve assisted performance while harming later unassisted performance; guarded tutor designs reduced that failure mode ([PNAS study](https://doi.org/10.1073/pnas.2422633122)).

## 11. AI and RAG architecture

### What the LLM should do

- Adapt an approved rationale to the learner's demonstrated level.
- Provide staged hints and Socratic prompts in learning mode.
- Turn structured evidence into readable, cautious feedback.
- Narrate a deterministically generated study plan.
- Answer from an approved, cited corpus.
- Draft tags, questions, explanations, and concept edges for human review.

### What it must not do

- Score deterministic MCQs.
- Mutate authoritative ability or mastery records.
- Invent weightage, expected marks, or rank.
- Auto-publish medical questions, explanations, or answer keys.
- Treat model confidence as psychometric uncertainty.
- provide personal patient diagnosis or accept identifiable patient data.

### Retrieval pipeline

1. Resolve concept IDs, learning objective, cognitive level, learner evidence, and jurisdiction.
2. Filter to approved sources with valid rights, edition, effective date, and review status.
3. Run hybrid PostgreSQL full-text and vector retrieval.
4. Rerank when necessary.
5. Generate into a strict schema.
6. Require claim-level source references.
7. verify that cited chunks support the generated claims.
8. Abstain on weak retrieval or source conflict.
9. Log source IDs, prompt version, model snapshot, latency, tokens, cost, schema result, and evaluator scores.

RAG reduces hallucination; it does not eliminate it. WHO explicitly warns about false, incomplete, biased outputs, automation bias, privacy, and cybersecurity risks in health and medical education ([WHO LMM guidance](https://www.who.int/publications/b/70584)).

### OpenAI API design

- Use the Responses API for new generation work; current OpenAI guidance recommends it over older Chat Completions for text-generation apps ([official text guide](https://developers.openai.com/api/docs/guides/text?api-mode=responses)).
- Require [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) with strict schemas for feedback, plan narration, citations, and content drafts.
- Keep prompts versioned in code with fixtures, review, and deployment controls. Current guidance says reusable API prompt objects are being deprecated, with `v1/prompts` scheduled to shut down on 30 November 2026.
- Pin an evaluated model snapshot in production instead of silently following a moving alias.
- Benchmark the current high-quality model against smaller models for each task; do not use one expensive model for every call.
- Set `store: false` where compatible and send a hashed learner/session identifier as `safety_identifier`.
- Keep the provider behind a narrow domain interface so model/provider changes do not affect scoring or learner state.
- Provide deterministic fallbacks: approved static explanations and the previously computed plan remain available during AI outages.

OpenAI states that API data is not used for model training unless a customer opts in; default abuse-monitoring logs may be retained up to 30 days, and some features store application state ([official data controls](https://platform.openai.com/docs/models/default-usage-policies-by-endpoint)). Do not send names, emails, patient data, or unnecessary raw learner history. India data residency and Zero Data Retention require account eligibility/approval and should be evaluated before production.

The API key stays server-side in a secret manager as `OPENAI_API_KEY`. It must never be sent to a browser, committed, logged, pasted into chat, or shared between team members. OpenAI's [key-safety guidance](https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety) recommends backend-only use, environment/secret storage, separate keys, restricted permissions, monitoring, and rotation.

### Release-blocking AI evaluations

Maintain clinician/editor-approved golden sets for:

- answer-key concordance;
- critical medical factual error rate;
- citation correctness and completeness;
- unsupported-claim/abstention behavior;
- exam-convention versus current-guideline conflict;
- hint leakage and premature answer revelation;
- schema compliance;
- prompt injection and retrieved-instruction attacks;
- bias and subgroup tone;
- personal-clinical-advice redirection;
- latency and cost budgets.

Use prompt/model changes only after offline evaluation, shadow traffic where lawful, and staged flags.

## 12. Recommended backend architecture

The application is editorial-, permissions-, workflow-, relational-, and admin-heavy. That favors Django over assembling those capabilities around a minimal API framework.

```mermaid
flowchart TB
    C["Web client - later"] --> E["CDN / WAF / rate limits"]
    E --> A["Django 5.2 LTS + DRF 3.17 modular monolith"]
    S["Editorial and operations staff"] --> ADM["Hardened Django admin"]
    ADM --> A
    A --> P["Managed PostgreSQL + pgvector"]
    A --> V["Valkey cache and broker"]
    A --> O["S3-compatible object storage"]
    A --> X["Transactional outbox"]
    X --> W["Celery workers and scheduler"]
    W --> P
    W --> O
    W --> AI["OpenAI Responses API"]
    A --> OBS["OpenTelemetry and product analytics"]
    W --> OBS
```

### Modules in one deployable application

- `identity`: learners, guest/permanent identities, consent, merge, deletion;
- `exams`: exam families, cycles, blueprints, sections, scoring policies, countdown;
- `taxonomy`: curriculum versions, concepts, competency crosswalks, graph edges;
- `content`: sources, rights, chunks, resources, review and expiry;
- `items`: item families, versions, options, assets, provenance, editorial workflow;
- `assessments`: form assembly, delivery, timers, response ledger, deterministic scoring;
- `psychometrics`: statistics, calibrations, ability estimates, drift and DIF;
- `mastery`: learning evidence, BKT/LKT state, FSRS state;
- `planner`: priorities, daily paths, constraints, checkpoints;
- `forecasting`: fixed-form linking, simulations, intervals and calibration;
- `ai`: retrieval, prompts, structured responses, citations, evals and cost controls;
- `analytics`: experiments, events, dashboards, outbox and audit.

Keep these as module boundaries, not network boundaries. Split a service only after measured scaling, security, or team-ownership pressure justifies the operational cost.

### Why not start with a full LMS or exam engine

- **Moodle 5.1** has an excellent question-bank lifecycle and quiz-statistics model worth studying, but its PHP/GPL generic-LMS architecture would constrain the tailored adaptive product.
- **Open edX** is a large AGPL platform with broad operational dependencies; it is far more than this backend needs.
- **TAO Core** was officially deprecated in January 2026 and replaced by a lighter community edition. It can be reconsidered later for institutional/QTI delivery, not used as the consumer learning core.
- Use [1EdTech QTI 3](https://www.1edtech.org/standards/qti/index) for import/export at system boundaries, not as the internal database schema.

## 13. Core data model

| Area | Important entities and invariants |
|---|---|
| Identity | `learner`, `auth_identity`, `consent_record`, `learner_merge`; learner UUID is stable and provider-independent |
| Exam | `exam_family`, `exam_cycle`, `blueprint_version`, `blueprint_requirement`, `scoring_policy`; every rule is cycle/version scoped |
| Taxonomy | `curriculum_version`, `discipline`, `topic`, `concept`, `competency_crosswalk`, `concept_edge`; edges are sourced and reviewed |
| Sources | `content_source`, `source_version`, `content_chunk`, `source_rights`; jurisdiction, licence, effective/review dates required |
| Learning material | `resource`, `resource_version`, `resource_concept`, `resource_review`; published versions immutable |
| Item bank | `item_family`, `item_version`, `item_option`, `item_concept_map`, `item_asset`, `item_provenance`; one primary diagnostic concept |
| Calibration | `item_calibration`, `calibration_run`, `model_version`; parameters tied to exact item version and population/time window |
| Delivery | `test_form`, `form_section`, `form_item`, `attempt`, `attempt_section`; form and feature flags frozen at attempt creation |
| Evidence | append-only `response_event`; enough data to replay all derived states |
| Learner state | `ability_estimate`, `learner_skill_state`, `review_state`; snapshots include model version and event offset |
| Planning | `study_plan`, `plan_activity`, `activity_event`; decision rationale and policy version stored |
| Forecast | `forecast_snapshot`; quantiles, coverage, OOD flag, model/calibration versions |
| AI | `prompt_version`, `retrieval_run`, `model_run`, `citation`, `eval_result`; no PII and no hidden state mutation |
| Operations | `outbox_event`, `audit_log`, `experiment_assignment`, `feature_snapshot`, `deletion_request` |

The response event should include:

```text
event_id, learner_id, attempt_id, item_version_id, section_id
served_at, first_seen_at, answered_at, server_received_at
selected_option | omitted, correctness, deterministic_points
latency_ms, answer_change_count, review_flag, confidence
hint_count, explanation_seen, assisted
selection_policy_version, model_version, experiment_assignment
client_version, idempotency_key
```

Derived state stores the last consumed event offset. Replaying events must reproduce the same score and, given pinned models/policies, the same derived learner state.

## 14. API surface for the first backend

### Identity and exam state

- `POST /v1/auth/anonymous`
- `POST /v1/auth/link`
- `POST /v1/learners/merge`
- `DELETE /v1/me/data`
- `GET /v1/exam-cycles/current?family=NEET_PG`
- `GET /v1/exam-cycles/{id}/blueprint`
- `GET /v1/me/next-action`
- `POST /v1/me/next-action/skip`

### Assessment

- `GET /v1/assessments` for bounded learner-scoped history
- `POST /v1/assessments` with mode and exam cycle
- `GET /v1/assessments/in-flight` for refresh/device recovery
- `POST /v1/assessments/full-mock` with resumable in-flight conflict metadata
- `POST /v1/assessments/{id}/start`
- `GET /v1/assessments/{id}/current-item`
- `PUT /v1/assessments/{id}/responses/{question_token}` with the attempt-scoped
  question and option tokens returned by delivery, plus an idempotency key
- `POST /v1/assessments/{id}/sections/{section_id}/complete`
- `POST /v1/assessments/{id}/complete`
- `GET /v1/assessments/{id}/result`
- `GET /v1/assessments/{id}/review`
- `POST /v1/assessments/{id}/items/{question_token}/report`
- `POST /v1/assessments/{id}/items/{question_token}/thread`
- `POST /v1/question-threads/{thread_id}/messages`
- `GET /v1/tutor/question-threads`
- `GET /v1/tutor/question-threads/{thread_id}`
- `GET /v1/tutor/question-threads/{thread_id}/messages`

### Learning and insight

- `GET /v1/me/evidence-coverage`
- `GET /v1/me/mastery-map`
- `GET /v1/me/forecasts/latest`
- `GET /v1/me/study-plan/today`
- `POST /v1/me/study-plan/activities/{id}/events`
- `GET /v1/me/mistake-notebook`
- `POST /v1/me/mistake-notebook/{mistake_id}/retest` for fresh exact-concept retrieval
- `GET /v1/resources/{id}`
- `POST /v1/tutor/messages`

### Editorial/operations

- source ingestion and rights review;
- item/version authoring and multi-role approval;
- blueprint and form assembly;
- field-test and calibration dashboards;
- exam-cycle/date verification;
- item quarantine and compromised-bank operations;
- idempotent clinician adjudication before quarantine/evidence invalidation;
- prompt/eval release gates;
- privacy and deletion operations.

The public API must never expose answer keys, future form items, internal item parameters, or unrestricted source chunks.

## 15. Open-source and managed stack

| Layer | Recommendation | Licence / important note |
|---|---|---|
| Application | [Django 5.2 LTS](https://docs.djangoproject.com/en/dev/releases/5.2/) + [DRF 3.17](https://www.django-rest-framework.org/community/release-notes/) | BSD-3; Django 5.2 receives at least three years of security updates |
| Database | managed PostgreSQL, Django ORM/migrations | PostgreSQL/BSD-3 |
| Search | PostgreSQL FTS + [pgvector](https://github.com/pgvector/pgvector) | PostgreSQL licence; keep auth, metadata, lexical and vector search together first |
| Auth | [Supabase Auth](https://github.com/supabase/auth) | MIT; anonymous linking is a strong fit; merge-to-existing-account remains custom |
| Jobs | [Celery](https://docs.celeryq.dev/en/stable/) | BSD-3; treat every task as at-least-once and idempotent |
| Cache/broker | [Valkey](https://valkey.io/) | BSD-3; integration-test Celery transport; RabbitMQ is a later queue-focused option |
| Storage | managed S3-compatible object store through `boto3` | app-level immutable versioning and content-addressed keys |
| Test assembly | [OR-Tools CP-SAT](https://developers.google.com/optimization/cp/cp_solver) | Apache-2 |
| CAT simulation | [catsim](https://pypi.org/project/catsim/) | BSD-3; useful components/simulation, but it does not estimate item parameters |
| Calibration | [PyMC](https://github.com/pymc-devs/pymc) first; R `mirt/mirtCAT` for offline research | Apache-2; `mirt`/`mirtCAT` are GPL-3+ and should remain isolated research tools if used |
| Knowledge tracing | [pyBKT](https://github.com/CAHLR/pyBKT) after data suffices | MIT; validate assumptions on this curriculum |
| Spacing | [py-fsrs](https://github.com/open-spaced-repetition/py-fsrs) | MIT; atomic review only |
| Ingestion | [Docling](https://github.com/docling-project/docling) + malware scan | MIT; preserve page/bounding-box, OCR, parser/model, hash and licence provenance |
| LLM | official OpenAI SDK + Pydantic schemas | use narrow typed services, not a large agent framework |
| LLM traces | [Langfuse](https://github.com/langfuse/langfuse) | MIT core with separate enterprise portions; redact learner data |
| LLM evals | [Promptfoo](https://github.com/promptfoo/promptfoo) + [Ragas](https://github.com/vibrantlabsai/ragas) | MIT / Apache-2 |
| Product analytics | PostHog Cloud initially | product analytics is never the source of truth; avoid raw learner traces |
| Feature flags | PostHog initially; [Flagsmith](https://github.com/flagsmith/flagsmith) if self-hosted separation is needed | snapshot assessment-affecting flags into each attempt |
| Observability | [OpenTelemetry](https://opentelemetry.io/docs/languages/python/instrumentation/) + Prometheus + managed logs/traces | Apache-2; note Grafana/Loki are AGPL-3 and Sentry server is source-available |
| Infrastructure | Docker Compose locally, separate web/worker images, [OpenTofu](https://github.com/opentofu/opentofu) | MPL-2; no Kubernetes initially |

Avoid adding Kafka, Kubernetes, Qdrant, Temporal, a full LMS fork, or automated IRT calibration until measured requirements justify them.

## 16. Security, privacy, and exam integrity

### Student privacy

- Minimize collection; a guest needs no name, email, college, or phone.
- Treat performance and inferred weakness profiles as sensitive even if the law does not assign a special category.
- Keep consent/notice versions and purpose per processing activity.
- Offer export and deletion to anonymous and registered users.
- Define retention separately for anonymous identities, response evidence, AI traces, analytics, and backups.
- Never use device fingerprinting merely to preserve a guest account.
- Never send PII or identifiable patient material to AI or analytics providers.

India's [Digital Personal Data Protection Rules 2025](https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa) use a phased commencement. The main processing duties are scheduled eighteen months after the 14 November 2025 Gazette notification, so the product should be designed for those obligations now rather than retrofitted near May 2027 ([commencement notification](https://www.meity.gov.in/static/uploads/2025/11/c56ceae6c383460ca69577428d36828b.pdf)). Obtain Indian privacy counsel before launch.

### Application security

- HttpOnly, Secure, SameSite cookies or a hardened BFF token pattern; never put long-lived provider tokens in unsafe storage.
- CSRF protection for cookie-authenticated writes.
- Per-object authorization on every learner, attempt, resource, and admin action.
- WAF plus learner, session, IP-risk, route, concurrency, and AI-cost rate limits.
- CAPTCHA/Turnstile on anonymous account creation.
- Signed, short-lived media/item URLs.
- Encryption in transit and at rest; managed secret store; least-privilege service accounts.
- Immutable audit log for answer-key, blueprint, content-rights, admin, and merge actions.
- Point-in-time database recovery and tested restoration.
- Dependency and secret scanning in CI.

### Assessment and bank integrity

- Never ship future items or answer keys to the browser.
- Track item and near-duplicate-family exposure.
- Randomesque selection among near-optimal items rather than repeatedly exposing the single best item.
- Quarantine suspected compromised items instead of silently recalibrating them.
- Separate staff roles for authoring, medical approval, rights review, and publication.
- Watermark sensitive editorial previews and log exports.

## 17. Validation and success metrics

### Educational validity

- content coverage against the versioned blueprint;
- item discrimination, distractor function, and timing;
- reliability/conditional standard error;
- delayed fresh-item retention and transfer;
- linked fixed-form ability change;
- subgroup calibration and DIF;
- interval coverage for forecasts.

The [Standards for Educational and Psychological Testing](https://www.testingstandards.net/) should guide claims about validity, reliability/precision, and fairness.

### Forecast quality

- MAE/RMSE;
- prediction interval coverage and width;
- Brier/log loss for probabilities;
- calibration plots;
- forward-time and learner-separated validation;
- subject, device, and subgroup slices;
- out-of-distribution rate.

### AI quality

- clinician-rated factuality;
- critical-error count;
- citation precision/recall and entailment;
- unsupported-claim and abstention rate;
- answer leakage;
- schema failure;
- prompt-injection resistance;
- cost and p95 latency.

### Product metrics

Plan completion, return rate, and session length are useful operational metrics but not proof of learning. The primary product outcome should be delayed, unassisted improvement on fresh parallel items. Run experiments with pre-specified outcomes, intent-to-treat analysis, sample-ratio checks, confidence intervals, and guardrails against repeated peeking.

## 18. Implementation roadmap

### Phase 0: foundations and content legality

- Confirm that the product is NEET-PG despite the repository folder currently saying `Neet_UG`.
- Obtain medical editorial leadership and Indian IP/privacy counsel.
- Decide original-bank versus licensed-bank strategy.
- Build a thin 19-discipline taxonomy crosswalk and one end-to-end vertical slice.
- Establish source/licence, item versioning, review roles, and audit requirements.
- Define the 2026 exam cycle and monitor the official demo expected after 15 August.

Exit condition: one concept can move from sourced material through approved lesson and item, attempt delivery, evidence, plan, and audit without any unreviewed medical claim becoming operational.

### Phase 1: defensible backend MVP

- Django/DRF modular monolith, PostgreSQL, Supabase Auth, Celery/Valkey, S3.
- Anonymous use and account linking.
- Versioned exam cycles, countdown endpoint, blueprint and deterministic scoring.
- Item bank/editorial admin and rights provenance.
- Eight-question Pathfinder with evidence-aware output.
- Append-only response ledger and transparent Bayesian concept evidence.
- Deterministic daily planner, approved resources, mixed sentinel checks.
- Full 180/720 mock delivery with server section locks.
- No precise expected-marks promise from short diagnostics.

### Phase 2: learning intelligence

- BKT/LKT challenger and forgetting model.
- FSRS for factual review.
- Concept prerequisite graph and targeted prerequisite probes.
- Grounded AI explanations/tutor with strict schemas and citations.
- Prompt/eval CI, traces, cost controls, fallbacks, and medical safety boundary.
- Fixed parallel checkpoints and honest progress views.
- Item field testing, CTT health reports, exposure monitoring.

### Phase 3: calibrated adaptation

- Anchor linking and Rasch/regularized 2PL calibration.
- Constrained CAT for diagnostics, not for authentic fixed full mocks.
- Shadow-test-style OR-Tools assembly and exposure controls.
- Posterior predictive 720-mark forecasts with calibrated intervals.
- Drift, local-dependence, DIF, and compromise monitoring.
- Randomized tests of learning policies using delayed unassisted outcomes.

### Phase 4: mature system, only when data supports it

- Hierarchical/bifactor MIRT.
- Validated Q-matrix and cognitive diagnosis.
- Deep knowledge-tracing challenger with leakage-safe learner/time splits.
- Current-cohort rank research only if a credible distribution exists.
- Institutional/QTI integration if the market requires it.

## 19. Decisions that should be made before scaffolding code

1. **Confirm scope:** NEET-PG or NEET-UG? The brief is consistently NEET-PG; the repository name says UG.
2. **Content strategy:** original questions, licensed bank, or both. Recalled PYQs are not an acceptable default.
3. **Editorial ownership:** named medical lead, reviewers per discipline, and item-writing standard.
4. **Pilot scope:** full 19-discipline launch or a smaller closed pilot. The bank, not the API, determines readiness.
5. **Authentication hosting:** managed Supabase Auth versus self-hosting and its operational burden.
6. **Data retention:** guest TTL, registered-user retention, AI trace retention, and deletion SLA.
7. **Forecast launch gate:** the empirical coverage and interval-calibration criteria required before displaying expected marks.
8. **Commercial/legal review:** copyright, licences, DPDP notices/consent, terms, disclaimers, and medical-education boundary.

## 20. Research confidence and unknowns

High confidence:

- 2026 date, time, 180 questions, 720 derived maximum, marking, five 42-minute sections, and section locking;
- no current official subject/topic weightage in the bulletin;
- no open official previous-paper bank on the NBEMS index;
- explicit current restrictions on preparation services using or soliciting actual exam content;
- need for uncertainty-aware progressive diagnosis and fixed comparable checkpoints.

Unknown until later:

- whether NBEMS changes the 2026 date or operational section configuration;
- exact live interface details until the official demo launches;
- 2026 absolute cutoffs and score-to-rank curve;
- actual current subject/cognitive distribution, because NBEMS does not publish it;
- the long-term NExT transition timeline;
- model and bank calibration quality until real, representative response data exists.

The backend should encode all of those as versioned, sourced, observable uncertainty—not assumptions hidden in code.
