from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import Learner
from assessments.models import Attempt, AttemptResult
from assessments.models import TestForm as AssessmentForm
from assessments.tests.helpers import create_environment
from learning.models import LearnerConceptState, LearningEvidence
from learning.services import completed_full_mock_calibration, create_gated_forecast

pytestmark = pytest.mark.django_db


def _published_full_mock(
    environment,
    *,
    assisted: bool = False,
    total_items: int = 180,
    score_comparability: str = "fresh",
):
    return AssessmentForm.objects.create(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.FULL_MOCK,
        status=AssessmentForm.Status.PUBLISHED,
        title="Calibration full mock",
        duration_seconds=12_600,
        total_items=total_items,
        blueprint_snapshot={"total_questions": 180},
        scoring_policy_snapshot={
            "marks_correct": "4.00",
            "marks_incorrect": "-1.00",
            "marks_unanswered": "0.00",
        },
        feature_snapshot={
            "assisted": assisted,
            "score_comparability": score_comparability,
        },
        published_at=timezone.now(),
    )


def _add_completed_mock(
    *,
    learner,
    environment,
    score: int,
    completed_at,
    assisted: bool = False,
    invalid: bool = False,
    evidence_count: int = 180,
    total_items: int = 180,
    tamper_result: bool = False,
    score_comparability: str = "fresh",
):
    form = _published_full_mock(
        environment,
        assisted=assisted,
        total_items=total_items,
        score_comparability=score_comparability,
    )
    attempt = Attempt.objects.create(
        learner=learner,
        test_form=form,
        status=Attempt.Status.COMPLETED,
        started_at=completed_at - timedelta(hours=3, minutes=30),
        completed_at=completed_at,
    )
    correct = (score + 180) // 5
    incorrect = 180 - correct
    AttemptResult.objects.create(
        attempt=attempt,
        score=Decimal(score + int(tamper_result)),
        maximum_score=Decimal("720.00"),
        correct_count=correct,
        incorrect_count=incorrect,
        omitted_count=0,
        duration_seconds=12_600,
        scoring_policy_snapshot={
            "marks_correct": "4.00",
            "marks_incorrect": "-1.00",
            "marks_unanswered": "0.00",
        },
        scored_at=completed_at,
    )
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=environment.concepts[0],
                attempt_id_snapshot=attempt.pk,
                is_correct=index < correct,
                is_assisted=assisted,
                counts_for_mastery=False,
                is_valid=not (invalid and index == 0),
                evidence_weight=0.0,
                occurred_at=completed_at,
            )
            for index in range(evidence_count)
        ]
    )
    return attempt


@pytest.fixture
def full_mock_environment():
    return create_environment(total_questions=180, subject_count=1, item_count=1)


def test_no_full_mock_keeps_forecast_locked_and_discloses_empty_calibration(
    full_mock_environment,
):
    learner = Learner.objects.create()

    snapshot = create_gated_forecast(learner, full_mock_environment.exam_cycle)

    assert snapshot.is_ready is False
    assert snapshot.median_score is None
    assert snapshot.calibration["status"] == "NO_ELIGIBLE_FULL_MOCKS"
    assert snapshot.calibration["eligible_mock_count"] == 0
    assert snapshot.calibration["can_inform_forecast"] is False
    assert "not population-level" in snapshot.calibration["disclosure"]


def test_one_and_two_full_mocks_are_observed_but_cannot_drive_forecast(full_mock_environment):
    learner = Learner.objects.create()
    now = timezone.now()
    _add_completed_mock(
        learner=learner,
        environment=full_mock_environment,
        score=300,
        completed_at=now - timedelta(days=7),
    )

    one = create_gated_forecast(learner, full_mock_environment.exam_cycle)

    assert one.is_ready is False
    assert one.median_score is None
    assert one.calibration["status"] == "SINGLE_FULL_MOCK"
    assert one.calibration["latest_observed_score"] == 300
    assert one.calibration["recent_weighted_score"] == 300
    assert one.calibration["can_inform_forecast"] is False

    _add_completed_mock(
        learner=learner,
        environment=full_mock_environment,
        score=350,
        completed_at=now,
    )
    two = create_gated_forecast(learner, full_mock_environment.exam_cycle)

    assert two.is_ready is False
    assert two.median_score is None
    assert two.calibration["status"] == "LIMITED_FULL_MOCK_SAMPLE"
    assert two.calibration["eligible_mock_count"] == 2
    assert 300 < two.calibration["recent_weighted_score"] < 350
    assert two.calibration["can_inform_forecast"] is False
    assert "three are required" in two.confidence_note


def test_three_valid_full_mocks_create_conservative_direct_estimate_and_api_metadata(
    full_mock_environment,
):
    learner = Learner.objects.create()
    now = timezone.now()
    for index, score in enumerate((300, 350, 400)):
        _add_completed_mock(
            learner=learner,
            environment=full_mock_environment,
            score=score,
            completed_at=now - timedelta(days=14 - index * 7),
        )

    snapshot = create_gated_forecast(learner, full_mock_environment.exam_cycle)

    assert snapshot.is_ready is True
    assert snapshot.calibration["status"] == "EARLY_FULL_MOCK_SIGNAL"
    assert snapshot.calibration["eligible_mock_count"] == 3
    assert snapshot.calibration["can_inform_forecast"] is True
    assert snapshot.calibration["forecast_role"] == "DIRECT_FULL_MOCK_ESTIMATE"
    assert 350 < snapshot.median_score < 400
    assert snapshot.lower_80 < snapshot.median_score < snapshot.upper_80
    assert snapshot.upper_80 - snapshot.lower_80 >= 180
    assert "population-level" in snapshot.confidence_note

    client = APIClient()
    client.force_authenticate(user=learner)
    forecast_response = client.get(reverse("forecast"))
    progress_response = client.get(reverse("progress"))

    assert forecast_response.status_code == 200
    assert forecast_response.data["calibration"]["eligible_mock_count"] == 3
    assert progress_response.status_code == 200
    assert progress_response.data["score_forecast"]["calibration"]["status"] == (
        "EARLY_FULL_MOCK_SIGNAL"
    )
    assert progress_response.data["forecast_history"][-1]["full_mock_calibration"] == {
        "status": "EARLY_FULL_MOCK_SIGNAL",
        "eligible_mock_count": 3,
        "latest_observed_score": 400.0,
    }


def test_assisted_invalid_incomplete_nonstandard_reused_and_tampered_mocks_are_excluded(
    full_mock_environment,
):
    learner = Learner.objects.create()
    now = timezone.now()
    _add_completed_mock(
        learner=learner,
        environment=full_mock_environment,
        score=300,
        completed_at=now - timedelta(days=5),
    )
    _add_completed_mock(
        learner=learner,
        environment=full_mock_environment,
        score=300,
        completed_at=now - timedelta(days=4),
        assisted=True,
    )
    _add_completed_mock(
        learner=learner,
        environment=full_mock_environment,
        score=300,
        completed_at=now - timedelta(days=3),
        invalid=True,
    )
    _add_completed_mock(
        learner=learner,
        environment=full_mock_environment,
        score=300,
        completed_at=now - timedelta(days=2),
        evidence_count=179,
    )
    _add_completed_mock(
        learner=learner,
        environment=full_mock_environment,
        score=300,
        completed_at=now - timedelta(days=1),
        total_items=179,
    )
    _add_completed_mock(
        learner=learner,
        environment=full_mock_environment,
        score=300,
        completed_at=now,
        tamper_result=True,
    )
    _add_completed_mock(
        learner=learner,
        environment=full_mock_environment,
        score=300,
        completed_at=now + timedelta(days=1),
        score_comparability="reduced_item_freshness",
    )

    calibration = completed_full_mock_calibration(learner, full_mock_environment.exam_cycle)

    assert calibration["eligible_mock_count"] == 1
    assert calibration["completed_full_mock_count"] == 7
    assert calibration["excluded_mock_count"] == 6
    assert calibration["exclusions"] == {
        "nonstandard_length": 1,
        "reduced_item_freshness": 1,
        "assisted": 1,
        "incomplete_evidence": 1,
        "invalid_evidence": 1,
        "result_integrity": 1,
    }
    assert calibration["status"] == "SINGLE_FULL_MOCK"
    assert calibration["can_inform_forecast"] is False


def test_three_full_mocks_blend_with_ready_independent_concept_estimate(
    full_mock_environment,
):
    learner = Learner.objects.create()
    concept = full_mock_environment.concepts[0]
    LearnerConceptState.objects.create(learner=learner, concept=concept)
    now = timezone.now()
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=concept,
                attempt_id_snapshot=uuid4(),
                is_correct=False,
                occurred_at=now - timedelta(days=30),
            )
            for _ in range(60)
        ]
    )
    for index, score in enumerate((300, 350, 400)):
        _add_completed_mock(
            learner=learner,
            environment=full_mock_environment,
            score=score,
            completed_at=now - timedelta(days=14 - index * 7),
        )

    snapshot = create_gated_forecast(learner, full_mock_environment.exam_cycle)

    assert snapshot.is_ready is True
    assert snapshot.evidence_coverage == 1
    assert snapshot.evidence_count == 60
    assert snapshot.calibration["forecast_role"] == "BLENDED_WITH_CONCEPT_ESTIMATE"
    assert snapshot.calibration["blend_weight"] == 0.35
    assert -180 < snapshot.median_score < snapshot.calibration["recent_weighted_score"]
    assert snapshot.lower_80 < snapshot.median_score < snapshot.upper_80
