from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace

from django.utils import timezone

from learning.services import (
    EvidenceInput,
    assess_stagnation,
    classify_error_pattern,
    evidence_weight,
    expected_score_from_accuracy,
)


def state_for_stagnation(**overrides):
    values = {
        "learner": SimpleNamespace(timezone="Asia/Kolkata"),
        "priority_started_at": timezone.now() - timedelta(days=11),
        "unassisted_evidence_count": 14,
        "distinct_attempt_count": 4,
        "mastery_gain": 0.01,
        "mastery_mean": 0.42,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def weightage(expected_marks: str = "20.00"):
    return SimpleNamespace(
        expected_marks=Decimal(expected_marks),
        expected_questions=Decimal(expected_marks) / Decimal("4"),
    )


def test_low_weight_stagnation_requires_time_evidence_and_multiple_tests():
    result = assess_stagnation(state_for_stagnation(), weightage())

    assert result.should_deprioritize is True
    assert result.days_observed == 11
    assert result.expected_marks == 20.0


def test_stagnation_policy_never_drops_a_high_weight_subject():
    result = assess_stagnation(state_for_stagnation(), weightage("100.00"))

    assert result.should_deprioritize is False
    assert "weight is too high" in result.reason


def test_stagnation_policy_does_not_fire_before_ten_elapsed_days():
    state = state_for_stagnation(priority_started_at=timezone.now() - timedelta(days=9))

    result = assess_stagnation(state, weightage())

    assert result.should_deprioritize is False
    assert "at least 10 elapsed days" in result.reason


def test_stagnation_policy_keeps_working_topics_in_plan():
    result = assess_stagnation(state_for_stagnation(mastery_gain=0.12), weightage())

    assert result.should_deprioritize is False
    assert "improved meaningfully" in result.reason


def test_error_pattern_uses_behavior_and_confidence_without_ai():
    assert classify_error_pattern(EvidenceInput(is_correct=True, confidence=1)) == "FRAGILE_CORRECT"
    assert (
        classify_error_pattern(EvidenceInput(is_correct=False, confidence=5, response_seconds=60))
        == "PROBABLE_MISCONCEPTION"
    )
    assert classify_error_pattern(EvidenceInput(is_correct=False, response_seconds=10)) == "RUSHED"


def test_assisted_practice_has_less_mastery_weight_than_unassisted_testing():
    assisted = evidence_weight(EvidenceInput(is_correct=True, is_assisted=True))
    independent = evidence_weight(EvidenceInput(is_correct=True, is_assisted=False))

    assert assisted == independent * 0.25


def test_score_expectation_accounts_for_neetpg_negative_marking():
    assert expected_score_from_accuracy(1.0, 180) == 720
    assert expected_score_from_accuracy(0.0, 180) == -180
    assert expected_score_from_accuracy(0.5, 180) == 270


def test_never_reached_item_is_pacing_not_false_knowledge_evidence():
    data = EvidenceInput(is_correct=False, is_omitted=True, was_exposed=False)

    assert classify_error_pattern(data) == "NOT_REACHED"
    assert evidence_weight(data) == 0.0
