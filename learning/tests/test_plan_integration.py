from datetime import timedelta
from uuid import uuid4

import pytest
from django.utils import timezone

from accounts.models import Learner
from assessments.tests.helpers import create_environment
from learning.models import (
    ActivityStatus,
    ActivityType,
    LearnerConceptState,
    LearningEvidence,
    MasteryStatus,
    MistakeEntry,
    MistakeStatus,
    StagnationAction,
    StagnationDecision,
    StudyPlan,
)
from learning.services import (
    EvidenceInput,
    generate_study_plan,
    next_pending_activity,
    record_evidence,
)

pytestmark = pytest.mark.django_db


def test_low_weight_stagnation_becomes_visible_advisory_with_sentinel_not_abandonment():
    environment = create_environment(total_questions=3, subject_count=1, item_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    priority_started_at = timezone.now() - timedelta(days=11)
    state = LearnerConceptState.objects.create(
        learner=learner,
        concept=environment.concepts[0],
        beta_alpha=2,
        beta_beta=8,
        evidence_count=14,
        unassisted_evidence_count=14,
        distinct_attempt_count=4,
        baseline_mastery=0.5,
        priority_started_at=priority_started_at,
        status=MasteryStatus.ACTIVE_REMEDIATION,
    )
    attempt_ids = [uuid4() for _ in range(4)]
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=environment.concepts[0],
                attempt_id_snapshot=attempt_ids[index % len(attempt_ids)],
                is_correct=False,
                occurred_at=priority_started_at + timedelta(hours=index + 1),
            )
            for index in range(14)
        ]
    )

    plan = generate_study_plan(learner, environment.exam_cycle)

    decision = StagnationDecision.objects.get(
        learner=learner,
        concept=environment.concepts[0],
    )
    state.refresh_from_db()
    assert decision.action == StagnationAction.DEPRIORITIZE
    assert decision.expected_marks == 12
    assert decision.days_observed >= 10
    assert decision.user_overridden is False
    assert state.status == MasteryStatus.DEPRIORITIZED
    assert plan.activities.filter(activity_type=ActivityType.STRATEGY_ADVISORY).exists()
    assert plan.activities.filter(activity_type=ActivityType.SENTINEL_TEST).exists()
    assert not plan.activities.filter(
        activity_type=ActivityType.LESSON,
        concept=environment.concepts[0],
    ).exists()


def test_fresh_success_restores_a_deprioritized_concept_and_only_one_plan_stays_active():
    environment = create_environment(total_questions=3, subject_count=1, item_count=3)
    learner = Learner.objects.create()
    LearnerConceptState.objects.create(
        learner=learner,
        concept=environment.concepts[0],
        beta_alpha=2,
        beta_beta=2,
        evidence_count=12,
        unassisted_evidence_count=12,
        distinct_attempt_count=3,
        baseline_mastery=0.5,
        priority_started_at=timezone.now() - timedelta(days=11),
        status=MasteryStatus.DEPRIORITIZED,
    )
    decision = StagnationDecision.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        subject=environment.subjects[0],
        concept=environment.concepts[0],
        action=StagnationAction.DEPRIORITIZE,
        days_observed=11,
        evidence_count=12,
        distinct_attempt_count=3,
        baseline_mastery=0.5,
        current_mastery=0.5,
        mastery_gain=0,
        expected_questions=3,
        expected_marks=12,
        rationale="Prior stagnation decision.",
    )

    updated = record_evidence(
        learner=learner,
        concept=environment.concepts[0],
        data=EvidenceInput(is_correct=True),
    )
    first_plan = generate_study_plan(learner, environment.exam_cycle)
    second_plan = generate_study_plan(learner, environment.exam_cycle)

    decision.refresh_from_db()
    assert updated.mastery_mean >= 0.60
    assert decision.active is False
    assert StagnationDecision.objects.filter(
        learner=learner,
        concept=environment.concepts[0],
        action=StagnationAction.RESTORE,
    ).exists()
    first_plan.refresh_from_db()
    assert first_plan.status != second_plan.status
    assert second_plan.status == "ACTIVE"
    assert StudyPlan.objects.filter(learner=learner, status="ACTIVE").count() == 1


def test_regeneration_advances_completed_stage_and_preserves_future_review_work():
    environment = create_environment(total_questions=3, subject_count=1, item_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    record_evidence(
        learner=learner,
        concept=environment.concepts[0],
        data=EvidenceInput(is_correct=False),
    )
    first_plan = generate_study_plan(learner, environment.exam_cycle)
    lesson = first_plan.activities.get(
        concept=environment.concepts[0], activity_type=ActivityType.LESSON
    )
    lesson.status = ActivityStatus.COMPLETED
    lesson.completed_at = timezone.now()
    lesson.save(update_fields=["status", "completed_at", "updated_at"])
    due_review = first_plan.activities.get(
        concept=environment.concepts[0], activity_type=ActivityType.DUE_REVIEW
    )

    regenerated = generate_study_plan(learner, environment.exam_cycle)

    assert regenerated.id != first_plan.id
    assert not regenerated.activities.filter(
        concept=environment.concepts[0], activity_type=ActivityType.LESSON
    ).exists()
    assert regenerated.activities.filter(
        concept=environment.concepts[0], activity_type=ActivityType.GUIDED_PRACTICE
    ).exists()
    preserved_review = regenerated.activities.get(
        concept=environment.concepts[0], activity_type=ActivityType.DUE_REVIEW
    )
    assert preserved_review.metadata["preserved_from_activity_id"] == str(due_review.id)
    assert regenerated.activities.filter(
        concept=environment.concepts[0], activity_type=ActivityType.REMEDIATION_CHECK
    ).exists()
    assert regenerated.activities.filter(
        concept=environment.concepts[0], activity_type=ActivityType.TARGETED_TEST
    ).exists()


def test_daily_cap_is_hard_and_long_full_mock_is_explicitly_left_on_demand():
    environment = create_environment(
        total_questions=3,
        subject_count=1,
        item_count=3,
        section_minutes=[210],
    )
    learner = Learner.objects.create(daily_minutes=45)
    record_evidence(
        learner=learner,
        concept=environment.concepts[0],
        data=EvidenceInput(is_correct=False),
    )

    plan = generate_study_plan(learner, environment.exam_cycle)

    daily_totals: dict[object, int] = {}
    for activity in plan.activities.all():
        scheduled_date = timezone.localdate(activity.scheduled_for)
        daily_totals[scheduled_date] = (
            daily_totals.get(scheduled_date, 0) + activity.expected_minutes
        )
    assert daily_totals
    assert max(daily_totals.values()) <= learner.daily_minutes
    assert not plan.activities.filter(activity_type=ActivityType.FULL_MOCK).exists()
    advisory = plan.activities.get(
        activity_type=ActivityType.STRATEGY_ADVISORY,
        metadata__original_activity_type=ActivityType.FULL_MOCK,
    )
    assert advisory.metadata["activity_not_auto_scheduled"] is True
    assert advisory.metadata["full_mock_always_available"] is True
    assert advisory.metadata["original_expected_minutes"] == 210


def test_assisted_success_cannot_restore_a_deprioritized_concept():
    environment = create_environment(total_questions=3, subject_count=1, item_count=3)
    learner = Learner.objects.create()
    state = LearnerConceptState.objects.create(
        learner=learner,
        concept=environment.concepts[0],
        status=MasteryStatus.DEPRIORITIZED,
    )
    decision = StagnationDecision.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        subject=environment.subjects[0],
        concept=environment.concepts[0],
        action=StagnationAction.DEPRIORITIZE,
        days_observed=11,
        evidence_count=12,
        distinct_attempt_count=3,
        baseline_mastery=0.5,
        current_mastery=0.4,
        mastery_gain=-0.1,
        expected_questions=3,
        expected_marks=12,
        rationale="Prior independent stagnation decision.",
    )

    for _ in range(12):
        state = record_evidence(
            learner=learner,
            concept=environment.concepts[0],
            data=EvidenceInput(is_correct=True, is_assisted=True),
        )

    decision.refresh_from_db()
    assert state.mastery_mean > 0.75
    assert decision.active is True
    assert not StagnationDecision.objects.filter(
        learner=learner,
        action=StagnationAction.RESTORE,
    ).exists()

    record_evidence(
        learner=learner,
        concept=environment.concepts[0],
        data=EvidenceInput(is_correct=True, is_assisted=False),
    )
    decision.refresh_from_db()
    assert decision.active is False


def test_due_mistake_is_prioritized_and_survives_completed_concept_stage_without_breaking_cap():
    environment = create_environment(total_questions=3, subject_count=1, item_count=4)
    learner = Learner.objects.create(daily_minutes=10)
    mistake = MistakeEntry.objects.create(
        learner=learner,
        item_version=environment.items[0],
        concept=environment.concepts[0],
        source_attempt_id=uuid4(),
        error_pattern="KNOWLEDGE_GAP",
        status=MistakeStatus.RETEST_DUE,
        due_at=timezone.now() - timedelta(minutes=1),
        last_seen_at=timezone.now() - timedelta(days=2),
    )
    first_plan = generate_study_plan(learner, environment.exam_cycle)
    first_review = first_plan.activities.get(
        activity_type=ActivityType.DUE_REVIEW,
        concept=environment.concepts[0],
    )
    first_review.status = ActivityStatus.COMPLETED
    first_review.completed_at = timezone.now()
    first_review.save(update_fields=["status", "completed_at", "updated_at"])

    regenerated = generate_study_plan(learner, environment.exam_cycle)

    due_review = regenerated.activities.get(
        activity_type=ActivityType.DUE_REVIEW,
        concept=environment.concepts[0],
    )
    assert due_review.metadata["mistake_retest"] is True
    assert due_review.metadata["mistake_entry_ids"] == [str(mistake.pk)]
    assert due_review.metadata["manual_mastery_override"] is False
    assert next_pending_activity(regenerated) == due_review
    totals: dict[object, int] = {}
    for activity in regenerated.activities.all():
        day = timezone.localdate(activity.scheduled_for)
        totals[day] = totals.get(day, 0) + activity.expected_minutes
    assert max(totals.values()) <= learner.daily_minutes
