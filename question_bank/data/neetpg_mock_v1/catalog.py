from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from difflib import SequenceMatcher
from urllib.parse import urlparse

from question_bank.data.neetpg_mock_v1.medicine_allied import (
    EVIDENCE as MEDICINE_EVIDENCE,
)
from question_bank.data.neetpg_mock_v1.medicine_allied import (
    QUESTIONS as MEDICINE_V1_QUESTIONS,
)
from question_bank.data.neetpg_mock_v1.medicine_allied_v2 import (
    QUESTIONS as MEDICINE_V2_QUESTIONS,
)
from question_bank.data.neetpg_mock_v1.preclinical import EVIDENCE as PRECLINICAL_EVIDENCE
from question_bank.data.neetpg_mock_v1.preclinical import QUESTIONS as PRECLINICAL_V1_QUESTIONS
from question_bank.data.neetpg_mock_v1.preclinical_v2 import (
    QUESTIONS as PRECLINICAL_V2_QUESTIONS,
)
from question_bank.data.neetpg_mock_v1.schema import EvidenceSpec, QuestionSpec, TaxonomySpec
from question_bank.data.neetpg_mock_v1.surgery_allied import EVIDENCE as SURGERY_EVIDENCE
from question_bank.data.neetpg_mock_v1.surgery_allied import QUESTIONS as SURGERY_V1_QUESTIONS
from question_bank.data.neetpg_mock_v1.surgery_allied_v2 import (
    QUESTIONS as SURGERY_V2_QUESTIONS,
)

CATALOG_RELEASE_ID = "2026-V2"
CATALOG_VERSION = f"neetpg-original-mock-{CATALOG_RELEASE_ID.casefold()}"
CATALOG_MANIFEST_SCHEMA = "neetpg-original-mock-manifest-v2"
# This digest binds the version label to the complete authored content, evidence registry, and
# deterministic five-section layout. After a release has been seeded, an intentional content edit
# must bump CATALOG_RELEASE_ID (which derives every persistent identity) and replace this digest in
# the same reviewed change; never create a silent revision under an already-seeded external ID.
EXPECTED_CATALOG_MANIFEST_SHA256 = (
    "4d46fa0fb84b85f9bda411a587c76fd745d23fd19e01f4534c59924fdb1389f6"
)
SOURCE_EXTERNAL_ID = f"ORIGINAL-NEETPG-MOCK-{CATALOG_RELEASE_ID}"
EXTERNAL_ID_PREFIX = f"NEETPG-MOCK-{CATALOG_RELEASE_ID}-"
SECTION_COUNT = 5
ITEMS_PER_SECTION = 36

SUBJECT_ALLOCATIONS: tuple[tuple[str, int], ...] = (
    ("anatomy", 7),
    ("physiology", 7),
    ("biochemistry", 7),
    ("pharmacology", 12),
    ("pathology", 13),
    ("microbiology", 12),
    ("forensic-medicine", 5),
    ("community-medicine", 14),
    ("general-medicine", 25),
    ("pediatrics", 6),
    ("psychiatry", 4),
    ("dermatology", 4),
    ("general-surgery", 20),
    ("ophthalmology", 6),
    ("ent", 6),
    ("obstetrics-gynaecology", 18),
    ("orthopedics", 6),
    ("anaesthesiology", 4),
    ("radiodiagnosis", 4),
)
EXPECTED_SUBJECT_COUNTS = dict(SUBJECT_ALLOCATIONS)

MOCK_V1_QUESTIONS: tuple[QuestionSpec, ...] = (
    *PRECLINICAL_V1_QUESTIONS,
    *MEDICINE_V1_QUESTIONS,
    *SURGERY_V1_QUESTIONS,
)
MOCK_V2_QUESTIONS: tuple[QuestionSpec, ...] = (
    *PRECLINICAL_V2_QUESTIONS,
    *MEDICINE_V2_QUESTIONS,
    *SURGERY_V2_QUESTIONS,
)
MOCK_FORMS: tuple[tuple[QuestionSpec, ...], ...] = (MOCK_V1_QUESTIONS, MOCK_V2_QUESTIONS)
QUESTIONS: tuple[QuestionSpec, ...] = (*MOCK_V1_QUESTIONS, *MOCK_V2_QUESTIONS)
EVIDENCE: tuple[EvidenceSpec, ...] = (
    *PRECLINICAL_EVIDENCE,
    *MEDICINE_EVIDENCE,
    *SURGERY_EVIDENCE,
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
)


class CatalogValidationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class MockSection:
    form_number: int
    number: int
    questions: tuple[QuestionSpec, ...]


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


def _validate_taxonomy(questions: tuple[QuestionSpec, ...], errors: list[str]) -> None:
    concepts: dict[str, tuple[str, TaxonomySpec]] = {}
    topics: dict[tuple[str, str], tuple[str, str]] = {}
    domains: dict[tuple[str, str], str] = {}
    concept_counts: Counter[str] = Counter()
    for question in questions:
        taxonomy = question.taxonomy
        concept_counts[taxonomy.concept_code] += 1
        concept_definition = (question.subject_code, taxonomy)
        previous_concept = concepts.setdefault(taxonomy.concept_code, concept_definition)
        if previous_concept != concept_definition:
            errors.append(f"{question.slug}: conflicting definition for concept code")
        topic_key = (question.subject_code, taxonomy.topic_code)
        topic_definition = (taxonomy.topic_name, taxonomy.domain_code)
        previous_topic = topics.setdefault(topic_key, topic_definition)
        if previous_topic != topic_definition:
            errors.append(f"{question.slug}: conflicting definition for topic code")
        domain_key = (question.subject_code, taxonomy.domain_code)
        previous_domain = domains.setdefault(domain_key, taxonomy.domain_name)
        if previous_domain != taxonomy.domain_name:
            errors.append(f"{question.slug}: conflicting definition for domain code")
        for code_name, code in (
            ("domain", taxonomy.domain_code),
            ("topic", taxonomy.topic_code),
            ("concept", taxonomy.concept_code),
        ):
            if not _SLUG_PATTERN.fullmatch(code):
                errors.append(f"{question.slug}: invalid {code_name} code {code!r}")
        if not taxonomy.learning_objective.strip():
            errors.append(f"{question.slug}: learning objective is empty")

    unpaired = sorted(code for code, count in concept_counts.items() if count != 2)
    if unpaired:
        errors.append(
            "Every fine-grained primary concept must have exactly one item in each form: "
            f"{unpaired[:8]}"
        )


def validate_catalog() -> None:
    errors: list[str] = []
    questions = QUESTIONS
    evidence = evidence_by_key()
    expected_release_identities = {
        "CATALOG_VERSION": f"neetpg-original-mock-{CATALOG_RELEASE_ID.casefold()}",
        "SOURCE_EXTERNAL_ID": f"ORIGINAL-NEETPG-MOCK-{CATALOG_RELEASE_ID}",
        "EXTERNAL_ID_PREFIX": f"NEETPG-MOCK-{CATALOG_RELEASE_ID}-",
    }
    actual_release_identities = {
        "CATALOG_VERSION": CATALOG_VERSION,
        "SOURCE_EXTERNAL_ID": SOURCE_EXTERNAL_ID,
        "EXTERNAL_ID_PREFIX": EXTERNAL_ID_PREFIX,
    }
    for identity_name, expected_identity in expected_release_identities.items():
        if actual_release_identities[identity_name] != expected_identity:
            errors.append(f"{identity_name} does not match catalog release {CATALOG_RELEASE_ID!r}")
    if len(questions) != 360:
        errors.append(f"Expected 360 bank questions across two forms; found {len(questions)}")

    expected_key_by_slug: dict[str, int] = {}
    for form_number, form_questions in enumerate(MOCK_FORMS, start=1):
        if len(form_questions) != 180:
            errors.append(
                f"Mock form {form_number} must contain 180 questions; found {len(form_questions)}"
            )
        subject_counts = Counter(question.subject_code for question in form_questions)
        if dict(subject_counts) != EXPECTED_SUBJECT_COUNTS:
            errors.append(
                f"Mock form {form_number} subject allocation mismatch: expected "
                f"{EXPECTED_SUBJECT_COUNTS}, found {dict(subject_counts)}"
            )
        key_counts = Counter(question.correct_index for question in form_questions)
        if key_counts != Counter({0: 45, 1: 45, 2: 45, 3: 45}):
            errors.append(
                f"Mock form {form_number} answer positions must be balanced 45 each; "
                f"found {dict(key_counts)}"
            )
        for index, question in enumerate(form_questions, start=1):
            expected_key_by_slug[question.slug] = (index - 1 + form_number - 1) % 4

    original_by_slug = {question.slug: question for question in MOCK_V1_QUESTIONS}
    original_slugs = set(original_by_slug)
    paired_originals: set[str] = set()
    for index, companion in enumerate(MOCK_V2_QUESTIONS, start=1):
        expected_original = MOCK_V1_QUESTIONS[index - 1]
        expected_companion_slug = f"mock-v2-{index:03d}"
        if companion.slug != expected_companion_slug:
            errors.append(
                f"Companion position {index} must use slug {expected_companion_slug!r}; "
                f"found {companion.slug!r}"
            )
        if companion.companion_for != expected_original.slug:
            errors.append(
                f"{companion.slug}: companion_for must be {expected_original.slug!r}, "
                f"found {companion.companion_for!r}"
            )
            continue
        original = original_by_slug[companion.companion_for]
        paired_originals.add(original.slug)
        if companion.subject_code != original.subject_code:
            errors.append(f"{companion.slug}: companion subject does not match its original")
        if companion.taxonomy != original.taxonomy:
            errors.append(f"{companion.slug}: companion taxonomy does not match its original")
        if companion.evidence_key != original.evidence_key:
            errors.append(f"{companion.slug}: companion evidence does not match its original")
        if _normalized(companion.stem) == _normalized(original.stem):
            errors.append(f"{companion.slug}: companion stem is not independently worded")
        elif (
            SequenceMatcher(
                None,
                _normalized(companion.stem),
                _normalized(original.stem),
                autojunk=False,
            ).ratio()
            >= 0.80
        ):
            errors.append(f"{companion.slug}: companion stem is too similar to its original")
        if {_normalized(option) for option in companion.options} == {
            _normalized(option) for option in original.options
        }:
            errors.append(f"{companion.slug}: companion options merely reorder the original set")
    if paired_originals != set(original_by_slug):
        errors.append("The companion form does not cover every original target exactly once")

    slugs: set[str] = set()
    stems: set[str] = set()
    for index, question in enumerate(questions, start=1):
        if not _SLUG_PATTERN.fullmatch(question.slug):
            errors.append(f"Question {index}: invalid slug {question.slug!r}")
        if question.slug in slugs:
            errors.append(f"Question {index}: duplicate slug {question.slug!r}")
        slugs.add(question.slug)
        if len(external_id(question)) > 120:
            errors.append(f"{question.slug}: generated external ID exceeds 120 characters")

        normalized_stem = _normalized(question.stem)
        if len(normalized_stem) < 30:
            errors.append(f"{question.slug}: stem is too short")
        if normalized_stem in stems:
            errors.append(f"{question.slug}: duplicate normalized stem")
        stems.add(normalized_stem)
        if len(question.explanation.strip()) < 100:
            errors.append(f"{question.slug}: explanation must contain detailed reasoning")
        if len(question.options) != 4 or len(question.rationales) != 4:
            errors.append(f"{question.slug}: exactly four options and rationales are required")
            continue
        normalized_options = [_normalized(option) for option in question.options]
        if any(not option for option in normalized_options):
            errors.append(f"{question.slug}: option text cannot be empty")
        if len(set(normalized_options)) != 4:
            errors.append(f"{question.slug}: option texts must be unique")
        if not 0 <= question.correct_index <= 3:
            errors.append(f"{question.slug}: correct index must be 0 through 3")
        elif question.correct_index != expected_key_by_slug.get(question.slug):
            errors.append(
                f"{question.slug}: answer position must follow its form's rotated A/B/C/D cycle"
            )
        if question.slug in original_slugs and question.companion_for is not None:
            errors.append(f"{question.slug}: original form item cannot declare companion_for")
        if question.slug not in original_slugs and question.companion_for is None:
            errors.append(f"{question.slug}: companion form item must declare companion_for")
        if any(len(rationale.strip()) < 24 for rationale in question.rationales):
            errors.append(f"{question.slug}: every option needs a specific rationale")
        if not Decimal("0") <= question.difficulty <= Decimal("1"):
            errors.append(f"{question.slug}: difficulty must be from 0 to 1")
        if not 30 <= question.estimated_seconds <= 300:
            errors.append(f"{question.slug}: estimated time must be from 30 to 300 seconds")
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

    used_evidence_keys = {question.evidence_key for question in questions}
    unused_evidence_keys = sorted(set(evidence) - used_evidence_keys)
    if unused_evidence_keys:
        errors.append(f"Evidence registry contains unused entries: {unused_evidence_keys[:8]}")

    _validate_taxonomy(questions, errors)
    if not errors:
        try:
            actual_manifest = _catalog_manifest_digest_unvalidated()
        except CatalogValidationError as exc:
            errors.append(str(exc))
        else:
            if actual_manifest != EXPECTED_CATALOG_MANIFEST_SHA256:
                errors.append(
                    "Catalog manifest changed without a coordinated version bump: "
                    f"expected {EXPECTED_CATALOG_MANIFEST_SHA256}, found {actual_manifest}. "
                    "Bump CATALOG_VERSION and update EXPECTED_CATALOG_MANIFEST_SHA256."
                )
    if errors:
        preview = "\n- ".join(errors[:40])
        remainder = f"\n... and {len(errors) - 40} more" if len(errors) > 40 else ""
        raise CatalogValidationError(f"Mock catalog validation failed:\n- {preview}{remainder}")


def _rebalance_subjects_within_key_slots(
    sections: list[list[QuestionSpec]],
    section_subject_counts: list[Counter[str]],
) -> None:
    """Minimize subject clustering without changing section size or key balance.

    Swapping two items with the same answer position preserves the exact nine-per-key section
    constraint. The separable squared-count objective reaches the balanced distribution for the
    frozen forms and fails closed below if a future catalog cannot satisfy it.
    """

    while True:
        best_swap: tuple[int, str, str, int, int, int, int] | None = None
        for left_section in range(SECTION_COUNT):
            for right_section in range(left_section + 1, SECTION_COUNT):
                left_counts = section_subject_counts[left_section]
                right_counts = section_subject_counts[right_section]
                for left_index, left_question in enumerate(sections[left_section]):
                    for right_index, right_question in enumerate(sections[right_section]):
                        if (
                            left_question.correct_index != right_question.correct_index
                            or left_question.subject_code == right_question.subject_code
                        ):
                            continue
                        left_subject = left_question.subject_code
                        right_subject = right_question.subject_code
                        before = (
                            left_counts[left_subject] ** 2
                            + right_counts[left_subject] ** 2
                            + left_counts[right_subject] ** 2
                            + right_counts[right_subject] ** 2
                        )
                        after = (
                            (left_counts[left_subject] - 1) ** 2
                            + (right_counts[left_subject] + 1) ** 2
                            + (left_counts[right_subject] + 1) ** 2
                            + (right_counts[right_subject] - 1) ** 2
                        )
                        improvement = after - before
                        candidate = (
                            improvement,
                            left_question.slug,
                            right_question.slug,
                            left_section,
                            right_section,
                            left_index,
                            right_index,
                        )
                        if improvement < 0 and (best_swap is None or candidate < best_swap):
                            best_swap = candidate
        if best_swap is None:
            return

        (
            _improvement,
            _left_slug,
            _right_slug,
            left_section,
            right_section,
            left_index,
            right_index,
        ) = best_swap
        left_question = sections[left_section][left_index]
        right_question = sections[right_section][right_index]
        sections[left_section][left_index], sections[right_section][right_index] = (
            right_question,
            left_question,
        )
        section_subject_counts[left_section][left_question.subject_code] -= 1
        section_subject_counts[left_section][right_question.subject_code] += 1
        section_subject_counts[right_section][right_question.subject_code] -= 1
        section_subject_counts[right_section][left_question.subject_code] += 1


def _mock_sections_unvalidated(
    form_number: int,
    form_questions: tuple[QuestionSpec, ...],
) -> tuple[MockSection, ...]:
    sections: list[list[QuestionSpec]] = [[] for _ in range(SECTION_COUNT)]
    section_subject_counts: list[Counter[str]] = [Counter() for _ in range(SECTION_COUNT)]
    section_key_counts: list[Counter[int]] = [Counter() for _ in range(SECTION_COUNT)]
    subject_order = {subject: index for index, (subject, _count) in enumerate(SUBJECT_ALLOCATIONS)}
    original_order = {question.slug: index for index, question in enumerate(form_questions)}

    for key_index in range(4):
        candidates = sorted(
            (question for question in form_questions if question.correct_index == key_index),
            key=lambda question: (
                subject_order[question.subject_code],
                original_order[question.slug],
            ),
        )
        for question in candidates:
            eligible = [
                section_index
                for section_index in range(SECTION_COUNT)
                if section_key_counts[section_index][key_index] < 9
            ]
            section_index = min(
                eligible,
                key=lambda candidate: (
                    section_subject_counts[candidate][question.subject_code],
                    len(sections[candidate]),
                    (candidate - subject_order[question.subject_code]) % SECTION_COUNT,
                ),
            )
            sections[section_index].append(question)
            section_subject_counts[section_index][question.subject_code] += 1
            section_key_counts[section_index][key_index] += 1

    _rebalance_subjects_within_key_slots(sections, section_subject_counts)
    for subject_code in EXPECTED_SUBJECT_COUNTS:
        counts = [section_counts[subject_code] for section_counts in section_subject_counts]
        if max(counts) - min(counts) > 1:
            raise CatalogValidationError(
                f"Form {form_number} cannot balance subject {subject_code!r} across sections: "
                f"{counts}."
            )

    manifests: list[MockSection] = []
    for section_index, questions in enumerate(sections, start=1):
        ordered = tuple(
            sorted(
                questions,
                key=lambda question: hashlib.sha256(
                    f"{CATALOG_VERSION}:{form_number}:{section_index}:{question.slug}".encode()
                ).hexdigest(),
            )
        )
        if len(ordered) != ITEMS_PER_SECTION:
            raise CatalogValidationError(
                f"Section {section_index} has {len(ordered)} items, expected {ITEMS_PER_SECTION}."
            )
        if Counter(question.correct_index for question in ordered) != Counter(
            {0: 9, 1: 9, 2: 9, 3: 9}
        ):
            raise CatalogValidationError(
                f"Section {section_index} answer positions are unbalanced."
            )
        manifests.append(
            MockSection(
                form_number=form_number,
                number=section_index,
                questions=ordered,
            )
        )
    return tuple(manifests)


def mock_sections(form_number: int = 1) -> tuple[MockSection, ...]:
    """Return one form's five deterministic, mixed 36-item authoring manifests.

    Each section receives exactly nine keys in every original answer position. Learner delivery
    still randomizes option order, so these positions are authoring-quality controls only.
    """

    if not 1 <= form_number <= len(MOCK_FORMS):
        raise CatalogValidationError(f"Unknown mock form {form_number}.")
    validate_catalog()
    return _mock_sections_unvalidated(form_number, MOCK_FORMS[form_number - 1])


def _catalog_manifest_payload_unvalidated() -> dict[str, object]:
    evidence = evidence_by_key()
    sections = tuple(
        section
        for form_number, form_questions in enumerate(MOCK_FORMS, start=1)
        for section in _mock_sections_unvalidated(form_number, form_questions)
    )
    return {
        "schema": CATALOG_MANIFEST_SCHEMA,
        "catalog_release_id": CATALOG_RELEASE_ID,
        "catalog_version": CATALOG_VERSION,
        "source_external_id": SOURCE_EXTERNAL_ID,
        "external_id_prefix": EXTERNAL_ID_PREFIX,
        "source": _source_payload(),
        "subject_allocations": [list(allocation) for allocation in SUBJECT_ALLOCATIONS],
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
        "sections": [
            {
                "form_number": section.form_number,
                "number": section.number,
                "question_slugs": [question.slug for question in section.questions],
            }
            for section in sections
        ],
    }


def _catalog_manifest_digest_unvalidated() -> str:
    canonical = json.dumps(
        _catalog_manifest_payload_unvalidated(),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def catalog_manifest_digest() -> str:
    """Return the release-bound digest after all catalog invariants have passed."""

    validate_catalog()
    return _catalog_manifest_digest_unvalidated()


def _source_payload() -> dict[str, object]:
    return {
        "external_id": SOURCE_EXTERNAL_ID,
        "title": "AI-assisted independently authored NEET-PG-style two-form mock bank v2",
        "source_type": "INTERNAL",
        "provenance": "ORIGINAL",
        "citation": (
            "Original internal item-writing record. No recalled or purported examination "
            "content was used; independent clinical, source, rights, and item-writing review "
            "is pending."
        ),
        "publisher": "NEET-PG Prep AI editorial workspace",
        "publication_year": 2026,
        "license_name": "Internal original-content review licence",
        "rights_holder": "NEET-PG Prep AI",
        "rights_notes": "Original review-pending drafts; no learner delivery before approval.",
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
            f"Review-pending original mock: {question.subject_code} / "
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
            "AI-assisted independent draft; medical, item-writing, citation, and rights "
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


def question_records() -> Iterator[dict[str, object]]:
    validate_catalog()
    evidence = evidence_by_key()
    for question in QUESTIONS:
        reference = evidence[question.evidence_key]
        yield _question_record_unvalidated(question, reference)


def catalog_summary() -> Mapping[str, object]:
    validate_catalog()
    sections = tuple(
        section
        for form_number, form_questions in enumerate(MOCK_FORMS, start=1)
        for section in _mock_sections_unvalidated(form_number, form_questions)
    )
    concept_counts = Counter(question.taxonomy.concept_code for question in QUESTIONS)
    return {
        "catalog_version": CATALOG_VERSION,
        "manifest_sha256": catalog_manifest_digest(),
        "items": len(QUESTIONS),
        "mock_forms": len(MOCK_FORMS),
        "items_per_form": 180,
        "subject_allocation_per_form": EXPECTED_SUBJECT_COUNTS,
        "subjects": dict(Counter(question.subject_code for question in QUESTIONS)),
        "domains": len(
            {(question.subject_code, question.taxonomy.domain_code) for question in QUESTIONS}
        ),
        "topics": len(
            {(question.subject_code, question.taxonomy.topic_code) for question in QUESTIONS}
        ),
        "concepts": len(concept_counts),
        "items_per_concept": dict(sorted(Counter(concept_counts.values()).items())),
        "evidence_sources": len(evidence_by_key()),
        "styles": dict(Counter(question.style.value for question in QUESTIONS)),
        "cognitive_levels": dict(Counter(question.cognitive_level.value for question in QUESTIONS)),
        "answer_positions": dict(Counter(question.correct_index for question in QUESTIONS)),
        "sections": [
            {
                "form_number": section.form_number,
                "number": section.number,
                "items": len(section.questions),
                "answer_positions": dict(
                    Counter(question.correct_index for question in section.questions)
                ),
            }
            for section in sections
        ],
        "governance": {
            "status": "DRAFT",
            "learner_visible": False,
            "human_reviews": "PENDING",
            "weightage_basis": "LOW-confidence editorial estimate; not official NBEMS allocation",
        },
    }


def taxonomy_definitions() -> tuple[tuple[str, TaxonomySpec], ...]:
    """Return one canonical definition per concept for the database seed command."""

    validate_catalog()
    definitions: dict[str, tuple[str, TaxonomySpec]] = {}
    for question in QUESTIONS:
        definitions.setdefault(
            question.taxonomy.concept_code,
            (question.subject_code, question.taxonomy),
        )
    return tuple(definitions[code] for code in sorted(definitions))
