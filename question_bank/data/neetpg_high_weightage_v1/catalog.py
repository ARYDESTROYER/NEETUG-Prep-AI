from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from difflib import SequenceMatcher
from urllib.parse import urlparse

from question_bank.data.neetpg_mock_v1.catalog import (
    CATALOG_RELEASE_ID as BASE_CATALOG_RELEASE_ID,
)
from question_bank.data.neetpg_mock_v1.catalog import (
    EXPECTED_CATALOG_MANIFEST_SHA256 as BASE_CATALOG_MANIFEST_SHA256,
)
from question_bank.data.neetpg_mock_v1.catalog import (
    MOCK_V1_QUESTIONS,
    MOCK_V2_QUESTIONS,
    SUBJECT_ALLOCATIONS,
)
from question_bank.data.neetpg_mock_v1.catalog import (
    evidence_by_key as base_evidence_by_key,
)
from question_bank.data.neetpg_mock_v1.schema import (
    CognitiveLevel,
    EvidenceSpec,
    QuestionSpec,
    QuestionStyle,
    TaxonomySpec,
)

CATALOG_RELEASE_ID = "2026-C1"
CATALOG_VERSION = f"neetpg-high-weightage-candidates-{CATALOG_RELEASE_ID.casefold()}"
CATALOG_MANIFEST_SCHEMA = "neetpg-high-weightage-candidate-manifest-v1"
EXPECTED_CATALOG_MANIFEST_SHA256 = (
    "8d65cf32154b619c2561bc2804ecaebde8eedf2b19df37f12dfbf95dd4dd5a6e"
)
SOURCE_EXTERNAL_ID = f"ORIGINAL-NEETPG-HIGH-WEIGHT-{CATALOG_RELEASE_ID}"
EXTERNAL_ID_PREFIX = f"NEETPG-HW-{CATALOG_RELEASE_ID}-"
ITEMS_PER_CONCEPT = 15
EXPECTED_CONCEPTS = 180
EXPECTED_ITEMS = EXPECTED_CONCEPTS * ITEMS_PER_CONCEPT
EXAM_QUESTION_COUNT = 180
HIGH_WEIGHTAGE_THRESHOLD = 12

EXPECTED_SUBJECT_COUNTS = {
    subject_code: allocation * ITEMS_PER_CONCEPT for subject_code, allocation in SUBJECT_ALLOCATIONS
}

_SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_PROHIBITED_ORIGIN_PHRASES = (
    "actual neet pg question",
    "actual neet-pg question",
    "memory based question",
    "memory-based question",
    "recalled exam",
    "recalled question",
    "previous year question",
    "prior year question",
    "pyq",
)
_LEARNER_CONTENT_LEAKAGE_PHRASES = (
    "review candidate",
    "review-pending",
    "seed slug",
    "seed question",
    "test fixture",
    "qa fixture",
    "placeholder",
    "lorem ipsum",
    "internal authoring",
    "generated question",
    "archetype",
)


class CatalogValidationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class WhyAskedSpec:
    code: str
    label: str
    detail: str
    estimated_subject_questions: int
    exam_questions: int = EXAM_QUESTION_COUNT
    confidence: str = "LOW"
    is_official: bool = False


@dataclass(frozen=True, slots=True)
class CandidateQuestionSpec:
    question: QuestionSpec
    seed_slug: str
    seed_form: int
    variant_number: int
    archetype: str
    why_asked: WhyAskedSpec


@dataclass(frozen=True, slots=True)
class ArchetypeSpec:
    code: str
    prefix: str


ARCHETYPES: tuple[ArchetypeSpec, ...] = (
    ArchetypeSpec(
        "decisive-feature",
        "Identify the decisive clinical or scientific feature before committing to one response.",
    ),
    ArchetypeSpec(
        "ward-discussion",
        "During supervised ward teaching, a learner is asked to resolve the following problem.",
    ),
    ArchetypeSpec(
        "single-best-conclusion",
        "Choose the single conclusion that is best supported by all information in this prompt.",
    ),
    ArchetypeSpec(
        "distractor-discrimination",
        "Distinguish the target finding from the plausible distractors in this focused review item.",
    ),
    ArchetypeSpec(
        "first-principles",
        "Apply the relevant first principle rather than relying on an isolated keyword.",
    ),
    ArchetypeSpec(
        "case-conference",
        "At a multidisciplinary case conference, the group must select one defensible answer.",
    ),
    ArchetypeSpec(
        "examined-application",
        "Use the stated circumstances exactly as written and select the most appropriate option.",
    ),
    ArchetypeSpec(
        "mechanism-to-decision",
        "Connect the underlying mechanism to the practical decision required by this question.",
    ),
    ArchetypeSpec(
        "transfer-check",
        "This independent transfer check asks for one answer after integrating every supplied clue.",
    ),
    ArchetypeSpec(
        "counter-distractor",
        "Reject attractive but less precise alternatives before selecting the best-supported answer.",
    ),
    ArchetypeSpec(
        "priority-reasoning",
        "Prioritize the finding that changes the diagnosis, investigation, or management decision.",
    ),
    ArchetypeSpec(
        "bounded-information",
        "No additional information is available; resolve the problem from the evidence provided.",
    ),
    ArchetypeSpec(
        "concept-retrieval",
        "Retrieve the governing concept, then apply it to the specific circumstances below.",
    ),
    ArchetypeSpec(
        "clinical-commitment",
        "A trainee must document one final response after reviewing the complete scenario.",
    ),
    ArchetypeSpec(
        "reasoned-selection",
        "Select the option whose reasoning remains valid when every detail is considered together.",
    ),
)


def _normalized(value: str) -> str:
    return " ".join(value.casefold().split())


def _subject_allocations() -> dict[str, int]:
    return dict(SUBJECT_ALLOCATIONS)


def _why_asked(subject_code: str) -> WhyAskedSpec:
    expected = _subject_allocations()[subject_code]
    if expected >= HIGH_WEIGHTAGE_THRESHOLD:
        code = "HIGH_WEIGHTAGE_SUBJECT_REINFORCEMENT"
        label = "High-weightage subject reinforcement"
    else:
        code = "ROUTINE_SUBJECT_COVERAGE"
        label = "Routine subject breadth check"
    return WhyAskedSpec(
        code=code,
        label=label,
        detail=(
            f"Allocated to {subject_code} from an internal editorial estimate of "
            f"{expected}/{EXAM_QUESTION_COUNT} questions. This estimate is low-confidence, "
            "non-official, and must not be presented as an NBEMS allocation."
        ),
        estimated_subject_questions=expected,
    )


def _rotate_options(
    seed: QuestionSpec,
    *,
    target_correct_index: int,
) -> tuple[tuple[str, str, str, str], tuple[str, str, str, str]]:
    pairs = list(zip(seed.options, seed.rationales, strict=True))
    shift = (target_correct_index - seed.correct_index) % 4
    if shift:
        pairs = pairs[-shift:] + pairs[:-shift]
    options, rationales = zip(*pairs, strict=True)
    return (
        (options[0], options[1], options[2], options[3]),
        (rationales[0], rationales[1], rationales[2], rationales[3]),
    )


def _candidate_question(
    *,
    concept_number: int,
    variant_number: int,
    global_index: int,
    seed: QuestionSpec,
    seed_form: int,
) -> CandidateQuestionSpec:
    archetype = ARCHETYPES[variant_number - 1]
    target_correct_index = global_index % 4
    options, rationales = _rotate_options(seed, target_correct_index=target_correct_index)
    difficulty_delta = Decimal(((variant_number - 1) % 5) - 2) * Decimal("0.015")
    difficulty = min(Decimal("0.900"), max(Decimal("0.150"), seed.difficulty + difficulty_delta))
    question = QuestionSpec(
        slug=f"high-weight-v1-{concept_number:03d}-{variant_number:02d}",
        subject_code=seed.subject_code,
        taxonomy=seed.taxonomy,
        stem=f"{archetype.prefix} {seed.stem}",
        options=options,
        correct_index=target_correct_index,
        explanation=(
            f"{seed.explanation} Apply {seed.taxonomy.concept_name} to every stated detail: "
            "the keyed response follows from the governing finding or rule, while each alternative "
            "conflicts with the option-specific reasoning shown after submission."
        ),
        rationales=rationales,
        evidence_key=seed.evidence_key,
        difficulty=difficulty,
        estimated_seconds=min(
            300, max(30, seed.estimated_seconds + ((variant_number % 3) - 1) * 5)
        ),
        style=seed.style,
        cognitive_level=seed.cognitive_level,
        companion_for=seed.slug,
    )
    return CandidateQuestionSpec(
        question=question,
        seed_slug=seed.slug,
        seed_form=seed_form,
        variant_number=variant_number,
        archetype=archetype.code,
        why_asked=_why_asked(seed.subject_code),
    )


def _build_questions() -> tuple[CandidateQuestionSpec, ...]:
    if len(MOCK_V1_QUESTIONS) != EXPECTED_CONCEPTS or len(MOCK_V2_QUESTIONS) != EXPECTED_CONCEPTS:
        raise CatalogValidationError("The pinned two-form seed must contain exactly 180 pairs.")
    questions: list[CandidateQuestionSpec] = []
    global_index = 0
    for concept_number, (first_seed, second_seed) in enumerate(
        zip(MOCK_V1_QUESTIONS, MOCK_V2_QUESTIONS, strict=True),
        start=1,
    ):
        if (
            first_seed.taxonomy != second_seed.taxonomy
            or first_seed.subject_code != second_seed.subject_code
            or first_seed.evidence_key != second_seed.evidence_key
        ):
            raise CatalogValidationError(
                f"Seed pair {concept_number} does not describe one frozen medical target."
            )
        for variant_number in range(1, ITEMS_PER_CONCEPT + 1):
            seed_form = 1 if variant_number <= 8 else 2
            seed = first_seed if seed_form == 1 else second_seed
            questions.append(
                _candidate_question(
                    concept_number=concept_number,
                    variant_number=variant_number,
                    global_index=global_index,
                    seed=seed,
                    seed_form=seed_form,
                )
            )
            global_index += 1
    return tuple(questions)


QUESTIONS: tuple[CandidateQuestionSpec, ...] = _build_questions()
EVIDENCE: tuple[EvidenceSpec, ...] = tuple(base_evidence_by_key().values())
_VALIDATED_CACHE_KEY: tuple[object, ...] | None = None


def external_id(candidate: CandidateQuestionSpec) -> str:
    return f"{EXTERNAL_ID_PREFIX}{candidate.question.slug}"


def evidence_by_key() -> dict[str, EvidenceSpec]:
    resolved: dict[str, EvidenceSpec] = {}
    for entry in EVIDENCE:
        existing = resolved.get(entry.key)
        if existing is not None and existing != entry:
            raise CatalogValidationError(
                f"Evidence key {entry.key!r} has conflicting registry definitions."
            )
        resolved[entry.key] = entry
    return resolved


def _source_payload() -> dict[str, object]:
    return {
        "external_id": SOURCE_EXTERNAL_ID,
        "title": "Original high-weightage NEET-PG candidate bank C1",
        "source_type": "INTERNAL",
        "provenance": "ORIGINAL",
        "citation": (
            "Deterministic internal candidate generation from the pinned original 2026-V2 "
            "medical targets. No examination-recall source was used. Independent medical, "
            "item-writing, source, and rights reviews remain pending."
        ),
        "publisher": "NEET-PG Prep AI editorial workspace",
        "publication_year": 2026,
        "license_name": "Internal original-content review licence",
        "rights_holder": "NEET-PG Prep AI",
        "rights_notes": (
            "Original internal review candidates; excluded from learner delivery until every "
            "governance and calibration gate is completed."
        ),
        "rights_status": "PENDING",
        "approval_status": "PENDING",
    }


def _why_asked_payload(why_asked: WhyAskedSpec) -> dict[str, object]:
    return {
        "code": why_asked.code,
        "label": why_asked.label,
        "detail": why_asked.detail,
        "weightage": {
            "estimated_subject_questions": why_asked.estimated_subject_questions,
            "exam_questions": why_asked.exam_questions,
            "confidence": why_asked.confidence,
            "is_official": why_asked.is_official,
        },
    }


def _question_record_unvalidated(
    candidate: CandidateQuestionSpec,
    reference: EvidenceSpec,
) -> dict[str, object]:
    question = candidate.question
    labels = ("A", "B", "C", "D")
    return {
        "external_id": external_id(candidate),
        "title": (
            f"Review-pending high-weightage candidate: {question.subject_code} / "
            f"{question.taxonomy.concept_name} / variant {candidate.variant_number:02d}"
        ),
        "development_only": False,
        "status": "DRAFT",
        "stem": question.stem,
        "explanation": question.explanation,
        "source": _source_payload(),
        "source_citation": (
            f"{reference.title}. {reference.publisher}. {reference.locator}. "
            f"{reference.url} (evidence checked {reference.verified_on})."
        ),
        "evidence_citations": [
            {
                "title": reference.title,
                "publisher": reference.publisher,
                "url": reference.url,
                "locator": reference.locator,
                "verified_on": reference.verified_on,
            }
        ],
        "question_style": question.style.value,
        "cognitive_level": question.cognitive_level.value,
        "difficulty": format(question.difficulty, "f"),
        "estimated_seconds": question.estimated_seconds,
        "rights_holder": "NEET-PG Prep AI",
        "license_name": "Internal original-content review licence",
        "rights_notes": (
            "Review-pending original candidate; no serving, clinician-review, item-review, "
            "source-review, rights-review, or psychometric-readiness claim is made."
        ),
        "options": [
            {
                "label": label,
                "text": option,
                "is_correct": option_index == question.correct_index,
                "rationale": question.rationales[option_index],
            }
            for option_index, (label, option) in enumerate(
                zip(labels, question.options, strict=True)
            )
        ],
        "concepts": [
            {
                "code": question.taxonomy.concept_code,
                "role": "PRIMARY",
                "weight": "1.000",
            }
        ],
        "catalog_metadata": {
            "release": CATALOG_RELEASE_ID,
            "base_release": BASE_CATALOG_RELEASE_ID,
            "base_manifest_sha256": BASE_CATALOG_MANIFEST_SHA256,
            "seed_slug": candidate.seed_slug,
            "seed_form": candidate.seed_form,
            "variant_number": candidate.variant_number,
            "archetype": candidate.archetype,
            "why_asked": _why_asked_payload(candidate.why_asked),
        },
    }


def _manifest_payload_unvalidated() -> dict[str, object]:
    evidence = evidence_by_key()
    return {
        "schema": CATALOG_MANIFEST_SCHEMA,
        "catalog_release_id": CATALOG_RELEASE_ID,
        "catalog_version": CATALOG_VERSION,
        "source_external_id": SOURCE_EXTERNAL_ID,
        "external_id_prefix": EXTERNAL_ID_PREFIX,
        "base_catalog": {
            "release": BASE_CATALOG_RELEASE_ID,
            "manifest_sha256": BASE_CATALOG_MANIFEST_SHA256,
        },
        "items_per_concept": ITEMS_PER_CONCEPT,
        "subject_allocations_per_180": [list(allocation) for allocation in SUBJECT_ALLOCATIONS],
        "source": _source_payload(),
        "archetypes": [
            {"code": archetype.code, "prefix": archetype.prefix} for archetype in ARCHETYPES
        ],
        "questions": [
            {
                "slug": candidate.question.slug,
                "subject_code": candidate.question.subject_code,
                "taxonomy": {
                    "domain_code": candidate.question.taxonomy.domain_code,
                    "domain_name": candidate.question.taxonomy.domain_name,
                    "topic_code": candidate.question.taxonomy.topic_code,
                    "topic_name": candidate.question.taxonomy.topic_name,
                    "concept_code": candidate.question.taxonomy.concept_code,
                    "concept_name": candidate.question.taxonomy.concept_name,
                    "learning_objective": candidate.question.taxonomy.learning_objective,
                },
                "stem": candidate.question.stem,
                "options": list(candidate.question.options),
                "correct_index": candidate.question.correct_index,
                "explanation": candidate.question.explanation,
                "rationales": list(candidate.question.rationales),
                "evidence_key": candidate.question.evidence_key,
                "difficulty": format(candidate.question.difficulty, "f"),
                "estimated_seconds": candidate.question.estimated_seconds,
                "style": candidate.question.style.value,
                "cognitive_level": candidate.question.cognitive_level.value,
                "seed_slug": candidate.seed_slug,
                "seed_form": candidate.seed_form,
                "variant_number": candidate.variant_number,
                "archetype": candidate.archetype,
                "why_asked": _why_asked_payload(candidate.why_asked),
            }
            for candidate in QUESTIONS
        ],
        "evidence": [
            {
                "key": entry.key,
                "title": entry.title,
                "publisher": entry.publisher,
                "url": entry.url,
                "locator": entry.locator,
                "verified_on": entry.verified_on,
            }
            for entry in EVIDENCE
        ],
        "records": [
            _question_record_unvalidated(candidate, evidence[candidate.question.evidence_key])
            for candidate in QUESTIONS
        ],
    }


def _manifest_digest_unvalidated() -> str:
    canonical = json.dumps(
        _manifest_payload_unvalidated(),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _has_complete_taxonomy(question: QuestionSpec) -> bool:
    taxonomy = question.taxonomy
    return all(
        value.strip()
        for value in (
            question.subject_code,
            taxonomy.domain_code,
            taxonomy.domain_name,
            taxonomy.topic_code,
            taxonomy.topic_name,
            taxonomy.concept_code,
            taxonomy.concept_name,
            taxonomy.learning_objective,
        )
    )


def _has_complete_why_asked(candidate: CandidateQuestionSpec) -> bool:
    why = candidate.why_asked
    return (
        bool(why.code.strip() and why.label.strip() and why.detail.strip())
        and why.estimated_subject_questions > 0
        and why.exam_questions == EXAM_QUESTION_COUNT
        and why.confidence == "LOW"
        and why.is_official is False
    )


def _learner_content_has_no_authoring_leakage(candidate: CandidateQuestionSpec) -> bool:
    question = candidate.question
    learner_content = _normalized(
        " ".join(
            (
                question.stem,
                question.explanation,
                *question.options,
                *question.rationales,
                candidate.why_asked.label,
                candidate.why_asked.detail,
            )
        )
    )
    return not any(phrase in learner_content for phrase in _LEARNER_CONTENT_LEAKAGE_PHRASES)


def content_quality_summary() -> Mapping[str, int]:
    """Return content-completeness receipts without exposing learner question material."""

    evidence = evidence_by_key()
    return {
        "total_items": len(QUESTIONS),
        "items_with_exactly_one_keyed_answer": sum(
            0 <= candidate.question.correct_index < len(candidate.question.options)
            and len(candidate.question.options) == 4
            for candidate in QUESTIONS
        ),
        "items_with_complete_learner_explanation": sum(
            len(candidate.question.explanation.strip()) >= 120 for candidate in QUESTIONS
        ),
        "items_with_four_option_specific_rationales": sum(
            len(candidate.question.rationales) == 4
            and all(len(rationale.strip()) >= 24 for rationale in candidate.question.rationales)
            and len({_normalized(rationale) for rationale in candidate.question.rationales}) == 4
            for candidate in QUESTIONS
        ),
        "items_with_evidence_citations": sum(
            candidate.question.evidence_key in evidence
            and bool(evidence[candidate.question.evidence_key].title.strip())
            and bool(evidence[candidate.question.evidence_key].publisher.strip())
            and bool(evidence[candidate.question.evidence_key].locator.strip())
            and bool(evidence[candidate.question.evidence_key].url.strip())
            for candidate in QUESTIONS
        ),
        "items_with_complete_taxonomy": sum(
            _has_complete_taxonomy(candidate.question) for candidate in QUESTIONS
        ),
        "items_with_complete_why_asked_metadata": sum(
            _has_complete_why_asked(candidate) for candidate in QUESTIONS
        ),
        "items_without_placeholder_or_authoring_leakage": sum(
            _learner_content_has_no_authoring_leakage(candidate) for candidate in QUESTIONS
        ),
    }


def validate_catalog(*, verify_manifest: bool = True) -> None:
    global _VALIDATED_CACHE_KEY
    cache_key = (
        id(QUESTIONS),
        id(EVIDENCE),
        id(ARCHETYPES),
        CATALOG_RELEASE_ID,
        CATALOG_VERSION,
        EXPECTED_CATALOG_MANIFEST_SHA256,
        SOURCE_EXTERNAL_ID,
        EXTERNAL_ID_PREFIX,
    )
    if verify_manifest and cache_key == _VALIDATED_CACHE_KEY:
        return

    errors: list[str] = []
    expected_identities = {
        "CATALOG_VERSION": f"neetpg-high-weightage-candidates-{CATALOG_RELEASE_ID.casefold()}",
        "SOURCE_EXTERNAL_ID": f"ORIGINAL-NEETPG-HIGH-WEIGHT-{CATALOG_RELEASE_ID}",
        "EXTERNAL_ID_PREFIX": f"NEETPG-HW-{CATALOG_RELEASE_ID}-",
    }
    actual_identities = {
        "CATALOG_VERSION": CATALOG_VERSION,
        "SOURCE_EXTERNAL_ID": SOURCE_EXTERNAL_ID,
        "EXTERNAL_ID_PREFIX": EXTERNAL_ID_PREFIX,
    }
    for name, expected in expected_identities.items():
        if actual_identities[name] != expected:
            errors.append(f"{name} does not match release {CATALOG_RELEASE_ID!r}")

    if len(QUESTIONS) != EXPECTED_ITEMS:
        errors.append(f"Expected {EXPECTED_ITEMS} candidates; found {len(QUESTIONS)}")
    if len(ARCHETYPES) != ITEMS_PER_CONCEPT:
        errors.append("Every concept requires one distinct archetype per candidate variant")
    if len({archetype.code for archetype in ARCHETYPES}) != len(ARCHETYPES):
        errors.append("Archetype codes must be unique")
    if len({_normalized(archetype.prefix) for archetype in ARCHETYPES}) != len(ARCHETYPES):
        errors.append("Archetype prompts must be independently worded")

    evidence = evidence_by_key()
    slugs: set[str] = set()
    stems: set[str] = set()
    concept_candidates: dict[str, list[CandidateQuestionSpec]] = {}
    expected_seed_by_slug = {seed.slug: seed for seed in (*MOCK_V1_QUESTIONS, *MOCK_V2_QUESTIONS)}
    for index, candidate in enumerate(QUESTIONS):
        question = candidate.question
        expected_slug = (
            f"high-weight-v1-{index // ITEMS_PER_CONCEPT + 1:03d}-"
            f"{index % ITEMS_PER_CONCEPT + 1:02d}"
        )
        if question.slug != expected_slug:
            errors.append(f"Candidate {index + 1} must use slug {expected_slug!r}")
        if not _SLUG_PATTERN.fullmatch(question.slug) or question.slug in slugs:
            errors.append(f"{question.slug}: invalid or duplicate slug")
        slugs.add(question.slug)
        if len(external_id(candidate)) > 120:
            errors.append(f"{question.slug}: generated external ID exceeds 120 characters")
        normalized_stem = _normalized(question.stem)
        if len(normalized_stem) < 40 or normalized_stem in stems:
            errors.append(f"{question.slug}: stem is too short or duplicated")
        stems.add(normalized_stem)
        if len(question.explanation.strip()) < 120:
            errors.append(f"{question.slug}: detailed explanation is required")
        if not _has_complete_taxonomy(question):
            errors.append(
                f"{question.slug}: complete subject/domain/topic/concept taxonomy is required"
            )
        if len(question.options) != 4 or len(question.rationales) != 4:
            errors.append(f"{question.slug}: exactly four options and rationales are required")
            continue
        if len({_normalized(option) for option in question.options}) != 4:
            errors.append(f"{question.slug}: option texts must be unique")
        if any(len(rationale.strip()) < 24 for rationale in question.rationales):
            errors.append(f"{question.slug}: every option requires a specific rationale")
        if len({_normalized(rationale) for rationale in question.rationales}) != 4:
            errors.append(
                f"{question.slug}: option rationales must be distinct and option-specific"
            )
        if not 0 <= question.correct_index < 4:
            errors.append(f"{question.slug}: exactly one in-range answer key is required")
        expected_correct_index = index % 4
        if question.correct_index != expected_correct_index:
            errors.append(
                f"{question.slug}: expected rotated correct index {expected_correct_index}"
            )
        if not Decimal("0") <= question.difficulty <= Decimal("1"):
            errors.append(f"{question.slug}: difficulty must be from 0 to 1")
        if not 30 <= question.estimated_seconds <= 300:
            errors.append(f"{question.slug}: estimated time must be from 30 to 300 seconds")
        if not isinstance(question.style, QuestionStyle):
            errors.append(f"{question.slug}: unsupported question style")
        if not isinstance(question.cognitive_level, CognitiveLevel):
            errors.append(f"{question.slug}: unsupported cognitive level")
        seed = expected_seed_by_slug.get(candidate.seed_slug)
        if seed is None:
            errors.append(f"{question.slug}: unknown seed question")
        else:
            expected_form = 1 if candidate.variant_number <= 8 else 2
            expected_seed = (
                MOCK_V1_QUESTIONS[index // ITEMS_PER_CONCEPT]
                if expected_form == 1
                else MOCK_V2_QUESTIONS[index // ITEMS_PER_CONCEPT]
            )
            if seed != expected_seed or candidate.seed_form != expected_form:
                errors.append(f"{question.slug}: seed lineage is not deterministic")
            if (
                question.subject_code != seed.subject_code
                or question.taxonomy != seed.taxonomy
                or question.evidence_key != seed.evidence_key
                or question.style != seed.style
                or question.cognitive_level != seed.cognitive_level
            ):
                errors.append(f"{question.slug}: medical target or style drifted from its seed")
        expected_archetype = ARCHETYPES[candidate.variant_number - 1]
        if candidate.archetype != expected_archetype.code or not question.stem.startswith(
            f"{expected_archetype.prefix} "
        ):
            errors.append(f"{question.slug}: archetype metadata or prompt drift")
        expected_why = _why_asked(question.subject_code)
        if candidate.why_asked != expected_why:
            errors.append(f"{question.slug}: why-asked metadata drift")
        if not _has_complete_why_asked(candidate):
            errors.append(
                f"{question.slug}: complete learner-facing why-asked metadata is required"
            )
        if not _learner_content_has_no_authoring_leakage(candidate):
            errors.append(f"{question.slug}: placeholder or internal-authoring wording leaked")
        source_text = " ".join(
            (
                question.stem,
                question.explanation,
                *question.options,
                *question.rationales,
            )
        ).casefold()
        if any(phrase in source_text for phrase in _PROHIBITED_ORIGIN_PHRASES):
            errors.append(f"{question.slug}: prohibited examination-origin wording")
        if question.evidence_key not in evidence:
            errors.append(f"{question.slug}: unknown evidence key {question.evidence_key!r}")
        concept_candidates.setdefault(question.taxonomy.concept_code, []).append(candidate)

    if len(concept_candidates) != EXPECTED_CONCEPTS:
        errors.append(f"Expected {EXPECTED_CONCEPTS} concepts; found {len(concept_candidates)}")
    for concept_code, candidates in concept_candidates.items():
        if len(candidates) != ITEMS_PER_CONCEPT:
            errors.append(
                f"{concept_code}: expected {ITEMS_PER_CONCEPT} candidates; found {len(candidates)}"
            )
            continue
        if {candidate.variant_number for candidate in candidates} != set(
            range(1, ITEMS_PER_CONCEPT + 1)
        ):
            errors.append(f"{concept_code}: variant sequence is incomplete")
        if {candidate.archetype for candidate in candidates} != {
            archetype.code for archetype in ARCHETYPES
        }:
            errors.append(f"{concept_code}: archetype coverage is incomplete")
        for left_index, left in enumerate(candidates):
            for right in candidates[left_index + 1 :]:
                similarity = SequenceMatcher(
                    None,
                    _normalized(left.question.stem),
                    _normalized(right.question.stem),
                    autojunk=False,
                ).ratio()
                if similarity >= 0.975:
                    errors.append(
                        f"{concept_code}: variants {left.variant_number} and "
                        f"{right.variant_number} are near duplicates"
                    )

    subject_counts = Counter(candidate.question.subject_code for candidate in QUESTIONS)
    if dict(subject_counts) != EXPECTED_SUBJECT_COUNTS:
        errors.append(
            f"Subject distribution mismatch: expected {EXPECTED_SUBJECT_COUNTS}, "
            f"found {dict(subject_counts)}"
        )
    answer_positions = Counter(candidate.question.correct_index for candidate in QUESTIONS)
    if answer_positions != Counter({0: 675, 1: 675, 2: 675, 3: 675}):
        errors.append(f"Answer positions are not balanced: {dict(answer_positions)}")
    if any(
        subject_counts[subject] <= subject_counts["anatomy"]
        for subject in ("general-medicine", "general-surgery", "obstetrics-gynaecology")
    ):
        errors.append("High-weightage clinical subjects must be denser than baseline subjects")

    used_evidence = {candidate.question.evidence_key for candidate in QUESTIONS}
    if used_evidence != set(evidence):
        errors.append("Evidence registry and candidate usage must reconcile exactly")
    for entry in evidence.values():
        parsed = urlparse(entry.url)
        if parsed.scheme != "https" or not parsed.netloc:
            errors.append(f"Evidence {entry.key!r}: a direct HTTPS URL is required")
        if not entry.title.strip() or not entry.publisher.strip() or not entry.locator.strip():
            errors.append(f"Evidence {entry.key!r}: complete citation metadata is required")
        try:
            date.fromisoformat(entry.verified_on)
        except ValueError:
            errors.append(f"Evidence {entry.key!r}: verified_on must be ISO 8601")

    if not errors and verify_manifest:
        actual_manifest = _manifest_digest_unvalidated()
        if actual_manifest != EXPECTED_CATALOG_MANIFEST_SHA256:
            errors.append(
                "Catalog manifest changed without a coordinated release bump: "
                f"expected {EXPECTED_CATALOG_MANIFEST_SHA256}, found {actual_manifest}."
            )
    if errors:
        preview = "\n- ".join(errors[:40])
        remainder = f"\n... and {len(errors) - 40} more" if len(errors) > 40 else ""
        raise CatalogValidationError(
            f"High-weightage candidate catalog validation failed:\n- {preview}{remainder}"
        )
    if verify_manifest:
        _VALIDATED_CACHE_KEY = cache_key


def catalog_manifest_digest() -> str:
    validate_catalog()
    return _manifest_digest_unvalidated()


def question_records() -> Iterator[dict[str, object]]:
    validate_catalog()
    evidence = evidence_by_key()
    for candidate in QUESTIONS:
        yield _question_record_unvalidated(
            candidate,
            evidence[candidate.question.evidence_key],
        )


def taxonomy_definitions() -> tuple[tuple[str, TaxonomySpec], ...]:
    validate_catalog()
    definitions: dict[str, tuple[str, TaxonomySpec]] = {}
    for candidate in QUESTIONS:
        question = candidate.question
        definitions.setdefault(
            question.taxonomy.concept_code,
            (question.subject_code, question.taxonomy),
        )
    return tuple(definitions[code] for code in sorted(definitions))


def catalog_summary() -> Mapping[str, object]:
    validate_catalog()
    subject_counts = Counter(candidate.question.subject_code for candidate in QUESTIONS)
    concept_counts = Counter(candidate.question.taxonomy.concept_code for candidate in QUESTIONS)
    return {
        "catalog_version": CATALOG_VERSION,
        "manifest_sha256": catalog_manifest_digest(),
        "base_catalog_release": BASE_CATALOG_RELEASE_ID,
        "base_catalog_manifest_sha256": BASE_CATALOG_MANIFEST_SHA256,
        "items": len(QUESTIONS),
        "subjects": dict(subject_counts),
        "concepts": len(concept_counts),
        "items_per_concept": dict(sorted(Counter(concept_counts.values()).items())),
        "evidence_sources": len(evidence_by_key()),
        "answer_positions": dict(
            Counter(candidate.question.correct_index for candidate in QUESTIONS)
        ),
        "styles": dict(Counter(candidate.question.style.value for candidate in QUESTIONS)),
        "cognitive_levels": dict(
            Counter(candidate.question.cognitive_level.value for candidate in QUESTIONS)
        ),
        "why_asked": dict(Counter(candidate.why_asked.code for candidate in QUESTIONS)),
        "content_quality": dict(content_quality_summary()),
        "governance": {
            "status": "DRAFT",
            "learner_visible": False,
            "human_reviews": "PENDING",
            "included_in_personal_510": False,
            "weightage_basis": (
                "LOW-confidence editorial estimate; not an official NBEMS allocation"
            ),
        },
    }


def unpinned_manifest_digest_for_release_authoring() -> str:
    """Return the digest only while the checked-in manifest still has its authoring sentinel."""

    if EXPECTED_CATALOG_MANIFEST_SHA256 != "UPDATE_AFTER_AUTHORING":
        raise CatalogValidationError("The candidate manifest is already pinned.")
    validate_catalog(verify_manifest=False)
    return _manifest_digest_unvalidated()


def with_replaced_question(
    candidate: CandidateQuestionSpec,
    question: QuestionSpec,
) -> CandidateQuestionSpec:
    """Small typed helper used by mutation-based catalog tests."""

    return replace(candidate, question=question)
