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

from question_bank.data.neetpg_mock_v1.schema import EvidenceSpec, QuestionSpec, TaxonomySpec
from question_bank.data.neetpg_requested_concepts_v1.part_01_17 import (
    EVIDENCE as PART_01_17_EVIDENCE,
)
from question_bank.data.neetpg_requested_concepts_v1.part_01_17 import (
    QUESTIONS as PART_01_17_QUESTIONS,
)
from question_bank.data.neetpg_requested_concepts_v1.part_18_34 import (
    EVIDENCE as PART_18_34_EVIDENCE,
)
from question_bank.data.neetpg_requested_concepts_v1.part_18_34 import (
    QUESTIONS as PART_18_34_QUESTIONS,
)
from question_bank.data.neetpg_requested_concepts_v1.part_35_50 import (
    EVIDENCE as PART_35_50_EVIDENCE,
)
from question_bank.data.neetpg_requested_concepts_v1.part_35_50 import (
    QUESTIONS as PART_35_50_QUESTIONS,
)

CATALOG_RELEASE_ID = "2026-S1"
CATALOG_VERSION = f"neetpg-requested-concepts-{CATALOG_RELEASE_ID.casefold()}"
CATALOG_MANIFEST_SCHEMA = "neetpg-requested-concepts-manifest-v1"
# The digest prevents an already-seeded release identifier from being silently reused for new text.
EXPECTED_CATALOG_MANIFEST_SHA256 = (
    "716fc20282ddfc94652f40071d5cacdc0531d16b9ee1bec73e2bc827d225bab1"
)
SOURCE_EXTERNAL_ID = f"ORIGINAL-NEETPG-REQUESTED-CONCEPTS-{CATALOG_RELEASE_ID}"
EXTERNAL_ID_PREFIX = f"NEETPG-REQUESTED-{CATALOG_RELEASE_ID}-"

EXPECTED_ITEMS = 150
EXPECTED_CONCEPTS = 50
VARIANTS_PER_CONCEPT = 3
TAXONOMY_SOURCE_FIELDS: tuple[tuple[str, object], ...] = (
    ("source_title", "Internal adaptive supplement S1 authoring taxonomy"),
    ("source_url", ""),
    ("source_published_at", None),
    ("source_verified_at", None),
    (
        "source_notes",
        (
            "Fine-grained taxonomy for independently authored, review-pending "
            "learner-requested concepts. It is an internal diagnostic model, not an "
            "official NBEMS syllabus partition."
        ),
    ),
)
TAXONOMY_DOMAIN_DESCRIPTION = "Fine-grained adaptive-supplement authoring domain."
TAXONOMY_TOPIC_DESCRIPTION = "Fine-grained adaptive-supplement authoring topic."
TAXONOMY_CONCEPT_DESCRIPTION = (
    "Primary diagnostic target for the independently authored adaptive supplement."
)
TAXONOMY_DOMAIN_DISPLAY_ORDER = 60
TAXONOMY_TOPIC_DISPLAY_ORDER = 60
TAXONOMY_CONCEPT_DISPLAY_ORDER = 1
QUESTIONS: tuple[QuestionSpec, ...] = (
    *PART_01_17_QUESTIONS,
    *PART_18_34_QUESTIONS,
    *PART_35_50_QUESTIONS,
)
EVIDENCE: tuple[EvidenceSpec, ...] = (
    *PART_01_17_EVIDENCE,
    *PART_18_34_EVIDENCE,
    *PART_35_50_EVIDENCE,
)

_VALID_SUBJECT_CODES = frozenset(
    {
        "anatomy",
        "physiology",
        "biochemistry",
        "pharmacology",
        "pathology",
        "microbiology",
        "forensic-medicine",
        "community-medicine",
        "general-medicine",
        "pediatrics",
        "psychiatry",
        "dermatology",
        "general-surgery",
        "ophthalmology",
        "ent",
        "obstetrics-gynaecology",
        "orthopedics",
        "anaesthesiology",
        "radiodiagnosis",
    }
)
_SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_EXPECTED_SLUG_PATTERN = re.compile(r"^requested-v1-(\d{3})-([abc])$")
_PROHIBITED_ORIGIN_PHRASES = (
    "actual neet",
    "recalled question",
    "recalled exam",
    "memory based question",
    "memory-based question",
    "previous year question",
    "prior year question",
    "pyq",
    "marrow",
    "collegedunia",
)


class CatalogValidationError(ValueError):
    pass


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


def _normalized(value: str) -> str:
    return " ".join(value.casefold().split())


def _source_payload() -> dict[str, object]:
    return {
        "external_id": SOURCE_EXTERNAL_ID,
        "title": "Independently authored NEET-PG adaptive concept supplement S1",
        "source_type": "INTERNAL",
        "provenance": "ORIGINAL",
        "citation": (
            "Original internal item-writing record derived from learner-requested medical "
            "objectives. No third-party question wording, explanation, answer key, media, or "
            "patient material was reused; all human reviews remain pending."
        ),
        "publisher": "NEET-PG Prep AI editorial workspace",
        "publication_year": 2026,
        "license_name": "Internal original-content review licence",
        "rights_holder": "NEET-PG Prep AI",
        "rights_notes": "Original review-pending drafts; no governed learner delivery yet.",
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
            f"Review-pending adaptive supplement: {question.subject_code} / "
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
            "Independently authored draft; medical, item-writing, citation, and rights "
            "reviews remain pending."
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
    evidence_registry = evidence_by_key()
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
            _question_record_unvalidated(question, evidence_registry[question.evidence_key])
            for question in QUESTIONS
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


def validate_catalog(*, verify_manifest: bool = True) -> None:
    errors: list[str] = []
    evidence_registry = evidence_by_key()
    if f"neetpg-requested-concepts-{CATALOG_RELEASE_ID.casefold()}" != CATALOG_VERSION:
        errors.append("CATALOG_VERSION does not derive from CATALOG_RELEASE_ID")
    if f"ORIGINAL-NEETPG-REQUESTED-CONCEPTS-{CATALOG_RELEASE_ID}" != SOURCE_EXTERNAL_ID:
        errors.append("SOURCE_EXTERNAL_ID does not derive from CATALOG_RELEASE_ID")
    if f"NEETPG-REQUESTED-{CATALOG_RELEASE_ID}-" != EXTERNAL_ID_PREFIX:
        errors.append("EXTERNAL_ID_PREFIX does not derive from CATALOG_RELEASE_ID")
    if len(QUESTIONS) != EXPECTED_ITEMS:
        errors.append(f"Expected {EXPECTED_ITEMS} questions; found {len(QUESTIONS)}")
    if len(evidence_registry) != EXPECTED_CONCEPTS:
        errors.append(
            f"Expected {EXPECTED_CONCEPTS} distinct evidence entries; "
            f"found {len(evidence_registry)}"
        )

    by_concept: dict[str, list[QuestionSpec]] = {}
    evidence_concepts: dict[str, set[str]] = {}
    slugs: set[str] = set()
    stems: set[str] = set()
    for index, question in enumerate(QUESTIONS, start=1):
        expected_concept_number = (index - 1) // VARIANTS_PER_CONCEPT + 1
        expected_variant = "abc"[(index - 1) % VARIANTS_PER_CONCEPT]
        expected_slug = f"requested-v1-{expected_concept_number:03d}-{expected_variant}"
        if question.slug != expected_slug:
            errors.append(
                f"Question {index} must use slug {expected_slug!r}; found {question.slug!r}"
            )
        if not _SLUG_PATTERN.fullmatch(question.slug) or not _EXPECTED_SLUG_PATTERN.fullmatch(
            question.slug
        ):
            errors.append(f"{question.slug}: invalid supplement slug")
        if question.slug in slugs:
            errors.append(f"{question.slug}: duplicate slug")
        slugs.add(question.slug)
        if len(external_id(question)) > 120:
            errors.append(f"{question.slug}: generated external ID is too long")
        if question.subject_code not in _VALID_SUBJECT_CODES:
            errors.append(f"{question.slug}: unknown subject {question.subject_code!r}")

        taxonomy = question.taxonomy
        by_concept.setdefault(taxonomy.concept_code, []).append(question)
        evidence_concepts.setdefault(question.evidence_key, set()).add(taxonomy.concept_code)
        for label, code in (
            ("domain", taxonomy.domain_code),
            ("topic", taxonomy.topic_code),
            ("concept", taxonomy.concept_code),
        ):
            if not _SLUG_PATTERN.fullmatch(code) or not code.startswith("req-"):
                errors.append(f"{question.slug}: invalid or unscoped {label} code {code!r}")
        if not taxonomy.learning_objective.strip():
            errors.append(f"{question.slug}: learning objective is empty")

        normalized_stem = _normalized(question.stem)
        if len(normalized_stem) < 40:
            errors.append(f"{question.slug}: stem is too short")
        if normalized_stem in stems:
            errors.append(f"{question.slug}: duplicate normalized stem")
        stems.add(normalized_stem)
        if len(question.explanation.strip()) < 140:
            errors.append(f"{question.slug}: explanation must contain detailed reasoning")
        if len(question.options) != 4 or len(question.rationales) != 4:
            errors.append(f"{question.slug}: exactly four options and rationales are required")
            continue
        normalized_options = [_normalized(option) for option in question.options]
        if any(not option for option in normalized_options):
            errors.append(f"{question.slug}: option text cannot be empty")
        if len(set(normalized_options)) != 4:
            errors.append(f"{question.slug}: option texts must be unique")
        expected_correct_index = (index - 1) % 4
        if question.correct_index != expected_correct_index:
            errors.append(
                f"{question.slug}: expected rotated correct index {expected_correct_index}; "
                f"found {question.correct_index}"
            )
        if any(len(rationale.strip()) < 30 for rationale in question.rationales):
            errors.append(f"{question.slug}: every option needs a specific rationale")
        if not Decimal("0") <= question.difficulty <= Decimal("1"):
            errors.append(f"{question.slug}: difficulty must be between zero and one")
        if not 30 <= question.estimated_seconds <= 300:
            errors.append(f"{question.slug}: estimated time must be 30 to 300 seconds")
        authored_text = " ".join(
            (question.stem, question.explanation, *question.options, *question.rationales)
        ).casefold()
        if any(phrase in authored_text for phrase in _PROHIBITED_ORIGIN_PHRASES):
            errors.append(f"{question.slug}: prohibited third-party or exam-origin wording")
        if question.evidence_key not in evidence_registry:
            errors.append(f"{question.slug}: unknown evidence key {question.evidence_key!r}")

    if len(by_concept) != EXPECTED_CONCEPTS:
        errors.append(f"Expected {EXPECTED_CONCEPTS} concepts; found {len(by_concept)}")
    for concept_code, variants in sorted(by_concept.items()):
        if len(variants) != VARIANTS_PER_CONCEPT:
            errors.append(
                f"{concept_code}: expected {VARIANTS_PER_CONCEPT} variants; found {len(variants)}"
            )
            continue
        original, first_retest, second_retest = variants
        if original.companion_for is not None:
            errors.append(f"{original.slug}: original variant cannot declare companion_for")
        for companion in (first_retest, second_retest):
            if companion.companion_for != original.slug:
                errors.append(f"{companion.slug}: companion_for must be {original.slug!r}")
            if companion.subject_code != original.subject_code:
                errors.append(f"{companion.slug}: subject does not match original variant")
            if companion.taxonomy != original.taxonomy:
                errors.append(f"{companion.slug}: taxonomy does not match original variant")
            if companion.evidence_key != original.evidence_key:
                errors.append(f"{companion.slug}: evidence does not match original variant")
        for left_index, left in enumerate(variants):
            for right in variants[left_index + 1 :]:
                similarity = SequenceMatcher(
                    None,
                    _normalized(left.stem),
                    _normalized(right.stem),
                    autojunk=False,
                ).ratio()
                if similarity >= 0.80:
                    errors.append(
                        f"{left.slug}/{right.slug}: variant stems are too similar ({similarity:.2f})"
                    )
                if {_normalized(option) for option in left.options} == {
                    _normalized(option) for option in right.options
                }:
                    errors.append(
                        f"{left.slug}/{right.slug}: variants merely reorder the same option set"
                    )

    for evidence_key in sorted(set(evidence_registry) - set(evidence_concepts)):
        errors.append(f"evidence key {evidence_key!r} is not used by any concept")
    for evidence_key, concept_codes in sorted(evidence_concepts.items()):
        if evidence_key in evidence_registry and len(concept_codes) != 1:
            errors.append(
                f"evidence key {evidence_key!r} is shared by multiple concepts: "
                f"{', '.join(sorted(concept_codes))}"
            )

    blocked_publishers = {"marrow", "collegedunia"}
    for entry in evidence_registry.values():
        parsed = urlparse(entry.url)
        if parsed.scheme != "https" or not parsed.netloc:
            errors.append(f"Evidence {entry.key!r}: URL must be absolute HTTPS")
        if not entry.locator.strip():
            errors.append(f"Evidence {entry.key!r}: locator is empty")
        if any(blocked in entry.publisher.casefold() for blocked in blocked_publishers):
            errors.append(f"Evidence {entry.key!r}: prohibited publisher")
        try:
            verified_on = date.fromisoformat(entry.verified_on)
        except ValueError:
            errors.append(f"Evidence {entry.key!r}: invalid verification date")
        else:
            if verified_on > date.today():
                errors.append(f"Evidence {entry.key!r}: verification date is in the future")

    if verify_manifest:
        actual_digest = _manifest_digest_unvalidated()
        if actual_digest != EXPECTED_CATALOG_MANIFEST_SHA256:
            errors.append(
                "Catalog manifest digest mismatch; bump the release for intentional edits or "
                "replace the sentinel during the initial release review"
            )

    if errors:
        preview = "\n- ".join(errors[:50])
        remainder = f"\n... and {len(errors) - 50} more" if len(errors) > 50 else ""
        raise CatalogValidationError(
            f"Requested-concept catalog validation failed:\n- {preview}{remainder}"
        )


def catalog_manifest_digest() -> str:
    validate_catalog()
    return _manifest_digest_unvalidated()


def question_records() -> Iterator[dict[str, object]]:
    validate_catalog()
    registry = evidence_by_key()
    for question in QUESTIONS:
        yield _question_record_unvalidated(question, registry[question.evidence_key])


def taxonomy_definitions() -> tuple[tuple[str, TaxonomySpec], ...]:
    validate_catalog()
    definitions: dict[str, tuple[str, TaxonomySpec]] = {}
    for question in QUESTIONS:
        definitions.setdefault(
            question.taxonomy.concept_code,
            (question.subject_code, question.taxonomy),
        )
    return tuple(definitions[code] for code in sorted(definitions))


def catalog_summary() -> Mapping[str, object]:
    validate_catalog()
    concept_counts = Counter(question.taxonomy.concept_code for question in QUESTIONS)
    return {
        "catalog_version": CATALOG_VERSION,
        "manifest_sha256": catalog_manifest_digest(),
        "items": len(QUESTIONS),
        "concepts": len(concept_counts),
        "variants_per_concept": dict(sorted(Counter(concept_counts.values()).items())),
        "subjects": dict(Counter(question.subject_code for question in QUESTIONS)),
        "domains": len(
            {(question.subject_code, question.taxonomy.domain_code) for question in QUESTIONS}
        ),
        "topics": len(
            {(question.subject_code, question.taxonomy.topic_code) for question in QUESTIONS}
        ),
        "evidence_sources": len(evidence_by_key()),
        "styles": dict(Counter(question.style.value for question in QUESTIONS)),
        "cognitive_levels": dict(Counter(question.cognitive_level.value for question in QUESTIONS)),
        "answer_positions": dict(Counter(question.correct_index for question in QUESTIONS)),
        "governance": {
            "status": "DRAFT",
            "learner_visible": False,
            "human_reviews": "PENDING",
            "third_party_media_reused": False,
        },
    }
