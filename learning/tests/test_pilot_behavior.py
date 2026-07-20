from datetime import timedelta
from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import Learner
from assessments.models import Attempt
from assessments.models import TestForm as AssessmentForm
from assessments.tests.helpers import create_environment
from learning.behavior import (
    PLAN_BEHAVIOR_SNAPSHOT_METADATA_KEY,
    aggregate_learner_behavior,
)
from learning.models import (
    ActivityStatus,
    ActivityType,
    LearningEvidence,
    PlanActivity,
    StudyPlan,
)
from learning.services import EvidenceInput, generate_study_plan, record_evidence

pytestmark = pytest.mark.django_db


def _add_terminal_activity(
    plan: StudyPlan,
    *,
    sequence: int,
    status_value: str,
) -> PlanActivity:
    completed_at = timezone.now() if status_value == ActivityStatus.COMPLETED else None
    return PlanActivity.objects.create(
        plan=plan,
        sequence=sequence,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.MIXED_TEST,
        status=status_value,
        expected_minutes=10,
        rationale="Historical pilot activity.",
        completed_at=completed_at,
    )


def test_behavior_signals_remain_off_below_conservative_sample_floors():
    environment = create_environment(total_questions=3, subject_count=1, item_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    now = timezone.now()
    for index in range(2):
        LearningEvidence.objects.create(
            learner=learner,
            concept=environment.concepts[0],
            attempt_id_snapshot=uuid4(),
            is_correct=False,
            confidence=1,
            response_seconds=200,
            error_pattern="PACING",
            occurred_at=now - timedelta(seconds=index),
        )

    snapshot = aggregate_learner_behavior(learner, environment.exam_cycle, now=now)
    public = snapshot.public_snapshot()

    assert snapshot.effective_daily_minutes == 45
    assert snapshot.workload_reduced is False
    assert snapshot.pacing_support is False
    assert snapshot.confidence_support is False
    assert snapshot.feedback_first is False
    assert snapshot.lesson_transfer_observed is False
    assert public["applied_adjustments"] == []
    assert "does not create a weak-topic claim" in public["disclosure"]


def test_recent_answer_behavior_enables_generic_pace_confidence_and_feedback_support():
    environment = create_environment(total_questions=3, subject_count=1, item_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    now = timezone.now()
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=environment.concepts[index % len(environment.concepts)],
                attempt_id_snapshot=uuid4(),
                is_correct=index < 3,
                is_omitted=index >= 6,
                confidence=1 if index < 6 else 3,
                response_seconds=30,
                error_pattern="PACING" if index < 3 else "KNOWLEDGE_GAP",
                occurred_at=now - timedelta(seconds=index),
            )
            for index in range(8)
        ]
    )

    snapshot = aggregate_learner_behavior(learner, environment.exam_cycle, now=now)
    public = snapshot.public_snapshot()

    assert snapshot.pacing_support is True
    assert snapshot.confidence_support is True
    assert snapshot.feedback_first is True
    assert public["rates"] == {
        "adherence": None,
        "wrong_or_omitted": 0.625,
        "omitted": 0.25,
        "low_confidence": 0.75,
        "pace_pressure": 0.375,
    }
    assert any("pacing threshold" in row for row in public["applied_adjustments"])
    assert any("low-confidence ratings" in row for row in public["applied_adjustments"])
    assert any("wrong-or-omitted rate" in row for row in public["applied_adjustments"])


def test_skips_reduce_auto_scheduled_daily_load_and_explain_the_api_next_action():
    environment = create_environment(total_questions=3, subject_count=1, item_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    initial = generate_study_plan(learner, environment.exam_cycle)
    pathfinder = initial.activities.get()
    pathfinder.status = ActivityStatus.COMPLETED
    pathfinder.completed_at = timezone.now()
    pathfinder.save(update_fields=["status", "completed_at", "updated_at"])
    _add_terminal_activity(initial, sequence=2, status_value=ActivityStatus.COMPLETED)
    _add_terminal_activity(initial, sequence=3, status_value=ActivityStatus.SKIPPED)
    _add_terminal_activity(initial, sequence=4, status_value=ActivityStatus.SKIPPED)

    client = APIClient()
    client.force_authenticate(user=learner)
    response = client.get(reverse("current-plan"))

    assert response.status_code == status.HTTP_200_OK
    assert response.data["id"] != str(initial.pk)
    assert response.data["target_minutes_per_day"] == 35
    assert response.data["behavior"]["signals"]["workload_reduced"] is True
    assert response.data["behavior"]["sample"]["skipped_activities"] == 2
    first = response.data["activities"][0]
    assert first["metadata"]["behavior_adjustment"]["codes"] == ["WORKLOAD_REDUCED"]
    assert first["metadata"][PLAN_BEHAVIOR_SNAPSHOT_METADATA_KEY] == response.data["behavior"]

    next_response = client.get(reverse("next-action"))
    assert next_response.status_code == status.HTTP_200_OK
    assert next_response.data["behavior"] == response.data["behavior"]
    assert (
        "reduced this plan's daily auto-scheduled load from 45 to 35 minutes"
        in (next_response.data["why_this_next"])
    )
    totals: dict[object, int] = {}
    plan = StudyPlan.objects.get(pk=response.data["id"])
    for activity in plan.activities.all():
        learning_day = timezone.localdate(activity.scheduled_for)
        totals[learning_day] = totals.get(learning_day, 0) + activity.expected_minutes
    assert max(totals.values()) <= 35


def test_two_recent_abandoned_assessments_reduce_workload_without_topic_claims():
    environment = create_environment(total_questions=3, subject_count=1, item_count=3)
    learner = Learner.objects.create(daily_minutes=60)
    form = AssessmentForm.objects.create(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        title="Pilot abandonment fixture",
        duration_seconds=60,
        total_items=1,
    )
    for _index in range(2):
        Attempt.objects.create(
            learner=learner,
            test_form=form,
            status=Attempt.Status.ABANDONED,
            abandoned_at=timezone.now(),
        )

    behavior = aggregate_learner_behavior(learner, environment.exam_cycle)

    assert behavior.abandoned_assessments == 2
    assert behavior.terminal_activities == 0
    assert behavior.workload_reduced is True
    assert behavior.effective_daily_minutes == 45
    assert behavior.public_snapshot()["lesson_transfer_status_counts"] == {}


def test_completed_lesson_and_fresh_retests_adjust_only_evidence_qualified_concept_work():
    environment = create_environment(total_questions=3, subject_count=1, item_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    first_plan = generate_study_plan(learner, environment.exam_cycle)
    lesson = first_plan.activities.get()
    lesson.activity_type = ActivityType.LESSON
    lesson.concept = environment.concepts[0]
    lesson.status = ActivityStatus.COMPLETED
    lesson.completed_at = timezone.now()
    lesson.save(
        update_fields=[
            "activity_type",
            "concept",
            "status",
            "completed_at",
            "updated_at",
        ]
    )
    before_ids = [uuid4(), uuid4()]
    after_ids = [uuid4(), uuid4()]
    for index in range(3):
        record_evidence(
            learner=learner,
            concept=environment.concepts[0],
            data=EvidenceInput(is_correct=False),
            occurred_at=lesson.completed_at - timedelta(hours=index + 1),
            attempt_id=before_ids[index % 2],
        )
    for index in range(3):
        record_evidence(
            learner=learner,
            concept=environment.concepts[0],
            data=EvidenceInput(is_correct=True),
            occurred_at=lesson.completed_at + timedelta(minutes=index + 1),
            attempt_id=after_ids[index % 2],
        )

    behavior = aggregate_learner_behavior(
        learner,
        environment.exam_cycle,
        now=lesson.completed_at + timedelta(hours=1),
    )
    signal = behavior.concept_transfer[environment.concepts[0].pk]

    assert signal.status == "IMPROVING"
    assert signal.pre_answers == 3
    assert signal.post_answers == 3
    assert signal.post_attempts == 2
    assert behavior.priority_multiplier(environment.concepts[0].pk) == 0.75

    plan = generate_study_plan(
        learner,
        environment.exam_cycle,
        now=lesson.completed_at + timedelta(hours=1),
    )
    assert plan.weakness_snapshot[0]["concept_id"] == str(environment.concepts[0].pk)
    assert not plan.activities.filter(
        concept=environment.concepts[0],
        activity_type=ActivityType.LESSON,
    ).exists()
    guided = plan.activities.get(
        concept=environment.concepts[0],
        activity_type=ActivityType.GUIDED_PRACTICE,
    )
    assert "POST_LESSON_TRANSFER" in guided.metadata["behavior_adjustment"]["codes"]
    assert "3 fresh independent post-lesson answers" in guided.rationale
