from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from collections.abc import Iterator, Mapping
from datetime import date
from decimal import Decimal
from difflib import SequenceMatcher
from urllib.parse import urlparse

from question_bank.data.neetpg_mock_v1.catalog import (
    EVIDENCE,
    EXPECTED_SUBJECT_COUNTS,
    MOCK_V1_QUESTIONS,
    MOCK_V2_QUESTIONS,
)
from question_bank.data.neetpg_mock_v1.schema import EvidenceSpec, QuestionSpec, TaxonomySpec
from question_bank.data.neetpg_original_drills_v1.medicine_allied import (
    QUESTIONS as MEDICINE_QUESTIONS,
)
from question_bank.data.neetpg_original_drills_v1.preclinical import (
    QUESTIONS as PRECLINICAL_QUESTIONS,
)
from question_bank.data.neetpg_original_drills_v1.surgery_allied import (
    QUESTIONS as SURGERY_QUESTIONS,
)

CATALOG_RELEASE_ID = "2026-O1"
CATALOG_VERSION = f"neetpg-original-application-bank-{CATALOG_RELEASE_ID.casefold()}"
CATALOG_MANIFEST_SCHEMA = "neetpg-original-application-bank-manifest-v1"
EXPECTED_CATALOG_MANIFEST_SHA256 = (
    "e4e9f7d314606fdb952ce2ef265bdfe7c5a61c53866b57330560620f4e2131ac"
)
SOURCE_EXTERNAL_ID = f"ORIGINAL-NEETPG-APPLICATION-BANK-{CATALOG_RELEASE_ID}"
EXTERNAL_ID_PREFIX = f"NEETPG-ORIGINAL-{CATALOG_RELEASE_ID}-"
EXPECTED_ITEMS = 180

QUESTIONS: tuple[QuestionSpec, ...] = (
    *PRECLINICAL_QUESTIONS,
    *MEDICINE_QUESTIONS,
    *SURGERY_QUESTIONS,
)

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
    "prepp.in",
    "prepp question",
)


class CatalogValidationError(ValueError):
    pass


def _normalized(value: str) -> str:
    return " ".join(value.casefold().split())


def external_id(question: QuestionSpec) -> str:
    return f"{EXTERNAL_ID_PREFIX}{question.slug}"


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
        "title": "Independently authored NEET-PG application bank O1",
        "source_type": "INTERNAL",
        "provenance": "ORIGINAL",
        "citation": (
            "Original internal item-writing record based on independently researched medical "
            "objectives and authoritative evidence. No recalled or purported examination text, "
            "answer key, explanation, or image was used."
        ),
        "publisher": "NEET-PG Prep AI editorial workspace",
        "publication_year": 2026,
        "license_name": "Internal original-content review licence",
        "rights_holder": "NEET-PG Prep AI",
        "rights_notes": "Original review-pending drafts; governed learner delivery is pending.",
        "rights_status": "PENDING",
        "approval_status": "PENDING",
    }


def _question_record_unvalidated(
    question: QuestionSpec,
    reference: EvidenceSpec,
) -> dict[str, object]:
    labels = ("A", "B", "C", "D")
    return {
        "external_id": external_id(question),
        "title": (
            f"Review-pending original application item: {question.subject_code} / "
            f"{question.taxonomy.concept_name}"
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
            "Independently authored draft; medical, item-writing, citation, and rights reviews "
            "remain pending."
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
    }


def _manifest_payload_unvalidated() -> dict[str, object]:
    evidence = evidence_by_key()
    return {
        "schema": CATALOG_MANIFEST_SCHEMA,
        "catalog_release_id": CATALOG_RELEASE_ID,
        "catalog_version": CATALOG_VERSION,
        "source_external_id": SOURCE_EXTERNAL_ID,
        "external_id_prefix": EXTERNAL_ID_PREFIX,
        "source": _source_payload(),
        "questions": [
            {
                "slug": question.slug,
                "subject_code": question.subject_code,
                "taxonomy": {
                    "domain_code": question.taxonomy.domain_code,
                    "domain_name": question.taxonomy.domain_name,
                    "topic_code": question.taxonomy.topic_code,
                    "topic_name": question.taxonomy.topic_name,
                    "concept_code": question.taxonomy.concept_code,
                    "concept_name": question.taxonomy.concept_name,
                    "learning_objective": question.taxonomy.learning_objective,
                },
                "stem": question.stem,
                "options": list(question.options),
                "correct_index": question.correct_index,
                "explanation": question.explanation,
                "rationales": list(question.rationales),
                "evidence_key": question.evidence_key,
                "difficulty": format(question.difficulty, "f"),
                "estimated_seconds": question.estimated_seconds,
                "style": question.style.value,
                "cognitive_level": question.cognitive_level.value,
                "companion_for": question.companion_for,
            }
            for question in QUESTIONS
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
            _question_record_unvalidated(question, evidence[question.evidence_key])
            for question in QUESTIONS
        ],
    }


def _manifest_digest_unvalidated() -> str:
    canonical = json.dumps(
        _manifest_payload_unvalidated(),
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_catalog(*, verify_manifest: bool = True) -> None:
    errors: list[str] = []
    if len(QUESTIONS) != EXPECTED_ITEMS:
        errors.append(f"Expected {EXPECTED_ITEMS} questions; found {len(QUESTIONS)}")

    subject_counts = Counter(question.subject_code for question in QUESTIONS)
    if dict(subject_counts) != EXPECTED_SUBJECT_COUNTS:
        errors.append(
            f"Subject allocation mismatch: expected {EXPECTED_SUBJECT_COUNTS}, "
            f"found {dict(subject_counts)}"
        )
    key_counts = Counter(question.correct_index for question in QUESTIONS)
    if key_counts != Counter({0: 45, 1: 45, 2: 45, 3: 45}):
        errors.append(f"Answer positions must be balanced 45 each; found {dict(key_counts)}")

    evidence = evidence_by_key()
    slugs: set[str] = set()
    stems: set[str] = set()
    for position, question in enumerate(QUESTIONS, start=1):
        base_v1 = MOCK_V1_QUESTIONS[position - 1]
        base_v2 = MOCK_V2_QUESTIONS[position - 1]
        expected_slug = f"original-drill-v1-{position:03d}"
        if question.slug != expected_slug:
            errors.append(f"Position {position} must use slug {expected_slug!r}")
        if question.slug in slugs:
            errors.append(f"{question.slug}: duplicate slug")
        slugs.add(question.slug)
        if not _SLUG_PATTERN.fullmatch(question.slug):
            errors.append(f"{question.slug}: invalid slug")
        if len(external_id(question)) > 120:
            errors.append(f"{question.slug}: external ID exceeds 120 characters")
        if question.companion_for != base_v1.slug:
            errors.append(f"{question.slug}: companion_for must be {base_v1.slug!r}")
        if question.subject_code != base_v1.subject_code:
            errors.append(f"{question.slug}: subject does not match the bound target")
        if question.taxonomy != base_v1.taxonomy:
            errors.append(f"{question.slug}: taxonomy does not match the bound target")
        if question.evidence_key != base_v1.evidence_key:
            errors.append(f"{question.slug}: evidence does not match the bound target")
        if question.correct_index != (position - 1) % 4:
            errors.append(f"{question.slug}: answer position does not follow the A/B/C/D cycle")

        normalized_stem = _normalized(question.stem)
        if len(normalized_stem) < 45:
            errors.append(f"{question.slug}: stem is too short")
        if normalized_stem in stems:
            errors.append(f"{question.slug}: duplicate normalized stem")
        stems.add(normalized_stem)
        for existing in (base_v1, base_v2):
            if (
                SequenceMatcher(
                    None,
                    normalized_stem,
                    _normalized(existing.stem),
                    autojunk=False,
                ).ratio()
                >= 0.78
            ):
                errors.append(f"{question.slug}: stem is too similar to an existing form")
            if {_normalized(option) for option in question.options} == {
                _normalized(option) for option in existing.options
            }:
                errors.append(f"{question.slug}: option set merely reuses an existing form")

        if len(question.explanation.strip()) < 120:
            errors.append(f"{question.slug}: explanation must contain detailed reasoning")
        if len(question.options) != 4 or len(question.rationales) != 4:
            errors.append(f"{question.slug}: exactly four options and rationales are required")
            continue
        normalized_options = [_normalized(option) for option in question.options]
        if any(not option for option in normalized_options):
            errors.append(f"{question.slug}: option text cannot be empty")
        if len(set(normalized_options)) != 4:
            errors.append(f"{question.slug}: option texts must be unique")
        if any(len(rationale.strip()) < 32 for rationale in question.rationales):
            errors.append(f"{question.slug}: every option needs a specific rationale")
        if not Decimal("0.35") <= question.difficulty <= Decimal("0.90"):
            errors.append(f"{question.slug}: difficulty must be from 0.35 to 0.90")
        if not 45 <= question.estimated_seconds <= 300:
            errors.append(f"{question.slug}: estimated time must be from 45 to 300 seconds")
        source_text = " ".join(
            (
                question.stem,
                question.explanation,
                *question.options,
                *question.rationales,
            )
        ).casefold()
        if any(phrase in source_text for phrase in _PROHIBITED_ORIGIN_PHRASES):
            errors.append(f"{question.slug}: prohibited exam-origin wording")
        if question.evidence_key not in evidence:
            errors.append(f"{question.slug}: unknown evidence key {question.evidence_key!r}")

    concept_codes = [question.taxonomy.concept_code for question in QUESTIONS]
    expected_concepts = [question.taxonomy.concept_code for question in MOCK_V1_QUESTIONS]
    if concept_codes != expected_concepts:
        errors.append("O1 must cover every base evidence target exactly once and in order")

    used_evidence = {question.evidence_key for question in QUESTIONS}
    if used_evidence != set(evidence):
        errors.append("O1 evidence registry must be used exactly by the authored bank")
    for entry in evidence.values():
        parsed = urlparse(entry.url)
        if parsed.scheme != "https" or not parsed.netloc:
            errors.append(f"Evidence {entry.key!r}: a direct HTTPS URL is required")
        if not entry.title.strip() or not entry.publisher.strip() or not entry.locator.strip():
            errors.append(f"Evidence {entry.key!r}: title, publisher, and locator are required")
        try:
            date.fromisoformat(entry.verified_on)
        except ValueError:
            errors.append(f"Evidence {entry.key!r}: verified_on must be ISO 8601")

    if not errors and verify_manifest:
        actual_manifest = _manifest_digest_unvalidated()
        if actual_manifest != EXPECTED_CATALOG_MANIFEST_SHA256:
            errors.append(
                "Catalog manifest changed without an explicit repin: "
                f"expected {EXPECTED_CATALOG_MANIFEST_SHA256}, found {actual_manifest}."
            )
    if errors:
        preview = "\n- ".join(errors[:50])
        remainder = f"\n... and {len(errors) - 50} more" if len(errors) > 50 else ""
        raise CatalogValidationError(
            f"Original application bank validation failed:\n- {preview}{remainder}"
        )


def catalog_manifest_digest() -> str:
    validate_catalog(verify_manifest=False)
    return _manifest_digest_unvalidated()


def question_records() -> Iterator[dict[str, object]]:
    validate_catalog()
    evidence = evidence_by_key()
    for question in QUESTIONS:
        yield _question_record_unvalidated(question, evidence[question.evidence_key])


def taxonomy_definitions() -> Iterator[tuple[str, TaxonomySpec]]:
    validate_catalog()
    seen: set[str] = set()
    for question in QUESTIONS:
        if question.taxonomy.concept_code in seen:
            continue
        seen.add(question.taxonomy.concept_code)
        yield question.subject_code, question.taxonomy


def catalog_summary() -> Mapping[str, object]:
    validate_catalog()
    return {
        "catalog_version": CATALOG_VERSION,
        "manifest_sha256": catalog_manifest_digest(),
        "items": len(QUESTIONS),
        "banks": 1,
        "items_per_bank": EXPECTED_ITEMS,
        "subject_allocation": EXPECTED_SUBJECT_COUNTS,
        "subjects": dict(Counter(question.subject_code for question in QUESTIONS)),
        "concepts": len({question.taxonomy.concept_code for question in QUESTIONS}),
        "evidence_sources": len(evidence_by_key()),
        "styles": dict(Counter(question.style.value for question in QUESTIONS)),
        "cognitive_levels": dict(Counter(question.cognitive_level.value for question in QUESTIONS)),
        "answer_positions": dict(Counter(question.correct_index for question in QUESTIONS)),
        "content_quality": {
            "items_with_exactly_one_keyed_answer": sum(
                len(question.options) == 4
                and sum(index == question.correct_index for index in range(4)) == 1
                for question in QUESTIONS
            ),
            "items_with_complete_learner_explanation": sum(
                len(question.explanation.strip()) >= 120 for question in QUESTIONS
            ),
            "items_with_four_option_specific_rationales": sum(
                len(question.rationales) == 4
                and all(len(rationale.strip()) >= 32 for rationale in question.rationales)
                and len({_normalized(rationale) for rationale in question.rationales}) == 4
                for question in QUESTIONS
            ),
            "items_with_evidence_citations": sum(
                question.evidence_key in evidence_by_key() for question in QUESTIONS
            ),
            "items_with_complete_taxonomy": sum(
                all(
                    value.strip()
                    for value in (
                        question.subject_code,
                        question.taxonomy.domain_code,
                        question.taxonomy.domain_name,
                        question.taxonomy.topic_code,
                        question.taxonomy.topic_name,
                        question.taxonomy.concept_code,
                        question.taxonomy.concept_name,
                        question.taxonomy.learning_objective,
                    )
                )
                for question in QUESTIONS
            ),
        },
        "calibration": {
            "pilot_item_statistics": "NOT_AVAILABLE",
            "score_prediction_validation": "NOT_ESTABLISHED",
            "preparation_quality_guarantee": False,
        },
        "governance": {
            "status": "DRAFT",
            "human_reviews": "PENDING",
            "learner_serving": False,
            "derived_from_supplied_memory_based_paper": False,
        },
    }
