from __future__ import annotations

from decimal import Decimal

from question_bank.data.neetpg_mock_v1.schema import (
    CognitiveLevel,
    QuestionSpec,
    QuestionStyle,
    companion_q,
)

Distractor = tuple[str, str]


def original_drill(
    *,
    original: QuestionSpec,
    position: int,
    stem: str,
    answer: str,
    answer_rationale: str,
    distractors: tuple[Distractor, Distractor, Distractor],
    explanation: str,
    difficulty: str,
    seconds: int | None = None,
    style: QuestionStyle | None = None,
    cognitive: CognitiveLevel | None = None,
) -> QuestionSpec:
    """Build one independently framed O1 item on an existing evidence-backed target.

    The helper controls answer-position balance and keeps taxonomy/evidence bound to the
    independently researched base target. Callers still author a fresh scenario, answer,
    distractors, explanation, and option-specific reasoning; this is not a text transformation
    utility and must never receive recalled or purported examination content.
    """

    if not 1 <= position <= 180:
        raise ValueError("O1 positions must be between 1 and 180")
    correct = (position - 1) % 4
    options = [distractor[0] for distractor in distractors]
    rationales = [f"Incorrect: {distractor[1]}" for distractor in distractors]
    options.insert(correct, answer)
    rationales.insert(correct, f"Correct: {answer_rationale}")
    return companion_q(
        original=original,
        slug=f"original-drill-v1-{position:03d}",
        stem=stem,
        options=(options[0], options[1], options[2], options[3]),
        correct=correct,
        explanation=explanation,
        rationales=(rationales[0], rationales[1], rationales[2], rationales[3]),
        difficulty=str(Decimal(difficulty)),
        seconds=seconds,
        style=style or QuestionStyle.CLINICAL_VIGNETTE,
        cognitive=cognitive or CognitiveLevel.REASONING,
    )
