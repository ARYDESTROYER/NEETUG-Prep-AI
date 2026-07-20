from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import cast

from question_bank.data.neetpg_mock_v1.schema import (
    CognitiveLevel,
    QuestionSpec,
    QuestionStyle,
    companion_q,
    q,
)


@dataclass(frozen=True, slots=True)
class DistractorSpec:
    text: str
    rationale: str


@dataclass(frozen=True, slots=True)
class RequestedConceptSpec:
    number: int
    subject: str
    domain: tuple[str, str]
    topic: tuple[str, str]
    concept: tuple[str, str]
    objective: str
    evidence_key: str
    stems: tuple[str, str, str]
    correct_answer: str
    correct_rationale: str
    explanation: str
    distractors: tuple[
        DistractorSpec,
        DistractorSpec,
        DistractorSpec,
        DistractorSpec,
        DistractorSpec,
        DistractorSpec,
    ]
    difficulty: tuple[Decimal, Decimal, Decimal] = (
        Decimal("0.45"),
        Decimal("0.55"),
        Decimal("0.65"),
    )
    seconds: tuple[int, int, int] = (70, 75, 80)
    styles: tuple[QuestionStyle, QuestionStyle, QuestionStyle] = (
        QuestionStyle.CLINICAL_VIGNETTE,
        QuestionStyle.DIRECT,
        QuestionStyle.SEQUENTIAL_REASONING,
    )
    cognitive_levels: tuple[CognitiveLevel, CognitiveLevel, CognitiveLevel] = (
        CognitiveLevel.APPLICATION,
        CognitiveLevel.UNDERSTANDING,
        CognitiveLevel.REASONING,
    )


_DISTRACTOR_SELECTIONS = ((0, 1, 2), (1, 3, 4), (0, 4, 5))


def build_triplet(spec: RequestedConceptSpec) -> tuple[QuestionSpec, QuestionSpec, QuestionSpec]:
    """Build three independently framed checks with deterministic answer positions."""

    built: list[QuestionSpec] = []
    for variant_index, variant in enumerate("abc"):
        global_index = (spec.number - 1) * 3 + variant_index + 1
        correct_index = (global_index - 1) % 4
        selected = [spec.distractors[index] for index in _DISTRACTOR_SELECTIONS[variant_index]]
        options = [distractor.text for distractor in selected]
        rationales = [distractor.rationale for distractor in selected]
        options.insert(correct_index, spec.correct_answer)
        rationales.insert(correct_index, spec.correct_rationale)
        typed_options = cast(tuple[str, str, str, str], tuple(options))
        typed_rationales = cast(tuple[str, str, str, str], tuple(rationales))
        slug = f"requested-v1-{spec.number:03d}-{variant}"
        explanation = spec.explanation
        if variant_index == 0:
            question = q(
                slug=slug,
                subject=spec.subject,
                domain=spec.domain,
                topic=spec.topic,
                concept=spec.concept,
                objective=spec.objective,
                stem=spec.stems[variant_index],
                options=typed_options,
                correct=correct_index,
                explanation=explanation,
                rationales=typed_rationales,
                evidence=spec.evidence_key,
                difficulty=format(spec.difficulty[variant_index], "f"),
                seconds=spec.seconds[variant_index],
                style=spec.styles[variant_index],
                cognitive=spec.cognitive_levels[variant_index],
            )
        else:
            question = companion_q(
                original=built[0],
                slug=slug,
                stem=spec.stems[variant_index],
                options=typed_options,
                correct=correct_index,
                explanation=explanation,
                rationales=typed_rationales,
                difficulty=format(spec.difficulty[variant_index], "f"),
                seconds=spec.seconds[variant_index],
                style=spec.styles[variant_index],
                cognitive=spec.cognitive_levels[variant_index],
            )
        built.append(question)
    return built[0], built[1], built[2]
