from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal
from enum import StrEnum


class QuestionStyle(StrEnum):
    CLINICAL_VIGNETTE = "CLINICAL_VIGNETTE"
    DIRECT = "DIRECT"
    DATA_INTERPRETATION = "DATA_INTERPRETATION"
    CALCULATION = "CALCULATION"
    SEQUENTIAL_REASONING = "SEQUENTIAL_REASONING"


class CognitiveLevel(StrEnum):
    RECALL = "RECALL"
    UNDERSTANDING = "UNDERSTANDING"
    APPLICATION = "APPLICATION"
    REASONING = "REASONING"


@dataclass(frozen=True, slots=True)
class EvidenceSpec:
    key: str
    title: str
    publisher: str
    url: str
    locator: str
    verified_on: str = "2026-07-14"


@dataclass(frozen=True, slots=True)
class TaxonomySpec:
    domain_code: str
    domain_name: str
    topic_code: str
    topic_name: str
    concept_code: str
    concept_name: str
    learning_objective: str


@dataclass(frozen=True, slots=True)
class QuestionSpec:
    slug: str
    subject_code: str
    taxonomy: TaxonomySpec
    stem: str
    options: tuple[str, str, str, str]
    correct_index: int
    explanation: str
    rationales: tuple[str, str, str, str]
    evidence_key: str
    difficulty: Decimal
    estimated_seconds: int
    style: QuestionStyle
    cognitive_level: CognitiveLevel
    companion_for: str | None = None


def evidence(
    key: str,
    title: str,
    publisher: str,
    url: str,
    locator: str,
    *,
    verified_on: str = "2026-07-14",
) -> EvidenceSpec:
    return EvidenceSpec(
        key=key,
        title=title,
        publisher=publisher,
        url=url,
        locator=locator,
        verified_on=verified_on,
    )


def q(
    *,
    slug: str,
    subject: str,
    domain: tuple[str, str],
    topic: tuple[str, str],
    concept: tuple[str, str],
    objective: str,
    stem: str,
    options: tuple[str, str, str, str],
    correct: int,
    explanation: str,
    rationales: tuple[str, str, str, str],
    evidence: str,
    difficulty: str,
    seconds: int = 70,
    style: QuestionStyle = QuestionStyle.CLINICAL_VIGNETTE,
    cognitive: CognitiveLevel = CognitiveLevel.APPLICATION,
) -> QuestionSpec:
    """Keep the large static catalog readable while retaining a strict typed shape."""

    return QuestionSpec(
        slug=slug,
        subject_code=subject,
        taxonomy=TaxonomySpec(
            domain_code=domain[0],
            domain_name=domain[1],
            topic_code=topic[0],
            topic_name=topic[1],
            concept_code=concept[0],
            concept_name=concept[1],
            learning_objective=objective,
        ),
        stem=stem,
        options=options,
        correct_index=correct,
        explanation=explanation,
        rationales=rationales,
        evidence_key=evidence,
        difficulty=Decimal(difficulty),
        estimated_seconds=seconds,
        style=style,
        cognitive_level=cognitive,
    )


def companion_q(
    *,
    original: QuestionSpec,
    slug: str,
    stem: str,
    options: tuple[str, str, str, str],
    correct: int,
    explanation: str,
    rationales: tuple[str, str, str, str],
    difficulty: str,
    seconds: int | None = None,
    style: QuestionStyle | None = None,
    cognitive: CognitiveLevel | None = None,
) -> QuestionSpec:
    """Author a fresh retest while binding it to the original medical target and evidence."""

    return QuestionSpec(
        slug=slug,
        subject_code=original.subject_code,
        taxonomy=original.taxonomy,
        stem=stem,
        options=options,
        correct_index=correct,
        explanation=explanation,
        rationales=rationales,
        evidence_key=original.evidence_key,
        difficulty=Decimal(difficulty),
        estimated_seconds=seconds or original.estimated_seconds,
        style=style or original.style,
        cognitive_level=cognitive or original.cognitive_level,
        companion_for=original.slug,
    )


def retarget_question(
    question: QuestionSpec,
    *,
    concept_code: str,
    concept_name: str,
    learning_objective: str,
) -> QuestionSpec:
    """Replace only the primary medical target while preserving the authored item."""

    return replace(
        question,
        taxonomy=replace(
            question.taxonomy,
            concept_code=concept_code,
            concept_name=concept_name,
            learning_objective=learning_objective,
        ),
    )
