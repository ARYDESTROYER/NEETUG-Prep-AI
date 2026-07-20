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
    PlanActivity,
    PlanActivityEvent,
    StagnationAction,
    StagnationDecision,
    StudyPlan,
    StudyPlanStatus,
)
from learning.services import (
    EvidenceInput,
    _fit_activities_to_days,
    generate_study_plan,
    next_pending_activity,
    record_evidence,
)

pytestmark = pytest.mark.django_db

INTENSIVE_REMEDIATION_TYPES = {
    ActivityType.LESSON,
    ActivityType.GUIDED_PRACTICE,
    ActivityType.DUE_REVIEW,
    ActivityType.REMEDIATION_CHECK,
    ActivityType.TARGETED_TEST,
}


def assert_daily_cap(plan: StudyPlan, daily_cap: int) -> None:
    daily_totals: dict[object, int] = {}
    for activity in plan.activities.all():
        scheduled_date = timezone.localdate(activity.scheduled_for)
        daily_totals[scheduled_date] = (
            daily_totals.get(scheduled_date, 0) + activity.expected_minutes
        )
    assert daily_totals
    assert max(daily_totals.values()) <= daily_cap


def record_minimum_weak_evidence(learner: Learner, concept):
    attempt_ids = [uuid4(), uuid4()]
    state = None
    for index in range(3):
        state = record_evidence(
            learner=learner,
            concept=concept,
            data=EvidenceInput(is_correct=False),
            attempt_id=attempt_ids[index % 2],
        )
    assert state is not None
    return state


def record_completed_mistake_review(
    learner: Learner,
    exam_cycle,
    concept,
    *,
    occurred_at,
) -> PlanActivity:
    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=exam_cycle,
        status=StudyPlanStatus.SUPERSEDED,
        starts_on=timezone.localdate(occurred_at),
        ends_on=timezone.localdate(occurred_at) + timedelta(days=1),
        target_minutes_per_day=learner.daily_minutes,
        rationale="Historical targeted mistake review.",
    )
    activity = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=occurred_at,
        activity_type=ActivityType.DUE_REVIEW,
        status=ActivityStatus.COMPLETED,
        subject=concept.topic.subject,
        concept=concept,
        expected_minutes=8,
        rationale="Retest an unresolved mistake.",
        metadata={"mistake_retest": True},
        completed_at=occurred_at,
    )
    PlanActivityEvent.objects.create(
        activity=activity,
        event_type="ASSESSMENT_COMPLETED",
        payload={"attempt_id": str(uuid4())},
        occurred_at=occurred_at,
    )
    return activity


def test_same_day_activities_follow_explicit_pedagogical_stage_order():
    raw = [
        {"day": 0, "type": ActivityType.TARGETED_TEST, "minutes": 1},
        {"day": 0, "type": ActivityType.GUIDED_PRACTICE, "minutes": 1},
        {"day": 0, "type": ActivityType.REMEDIATION_CHECK, "minutes": 1},
        {"day": 0, "type": ActivityType.LESSON, "minutes": 1},
        {"day": 0, "type": ActivityType.DUE_REVIEW, "minutes": 1},
        {
            "day": 0,
            "type": ActivityType.DUE_REVIEW,
            "minutes": 1,
            "metadata": {"mistake_retest": True},
        },
    ]

    scheduled, deferred = _fit_activities_to_days(raw, daily_cap=10, horizon_days=1)

    assert deferred == []
    assert [activity["type"] for activity in scheduled] == [
        ActivityType.DUE_REVIEW,
        ActivityType.LESSON,
        ActivityType.GUIDED_PRACTICE,
        ActivityType.DUE_REVIEW,
        ActivityType.REMEDIATION_CHECK,
        ActivityType.TARGETED_TEST,
    ]


def test_one_answer_and_assisted_only_states_continue_calibration_without_false_weakness():
    environment = create_environment(total_questions=2, subject_count=2, item_count=4)
    learner = Learner.objects.create(daily_minutes=45)
    record_evidence(
        learner=learner,
        concept=environment.concepts[0],
        data=EvidenceInput(is_correct=False),
        attempt_id=uuid4(),
    )
    for _index in range(5):
        record_evidence(
            learner=learner,
            concept=environment.concepts[1],
            data=EvidenceInput(is_correct=False, is_assisted=True),
            attempt_id=uuid4(),
        )

    plan = generate_study_plan(learner, environment.exam_cycle)

    assert plan.weakness_snapshot == []
    assert not plan.activities.filter(activity_type=ActivityType.PATHFINDER).exists()
    calibration = plan.activities.get(activity_type=ActivityType.MIXED_TEST)
    assert calibration.metadata["calibration_only"] is True
    assert calibration.metadata["minimum_evidence_required"] == 3
    assert calibration.metadata["minimum_attempts_required"] == 2
    assert not plan.activities.filter(activity_type__in=INTENSIVE_REMEDIATION_TYPES).exists()


def test_one_concept_cannot_end_full_scale_baseline_calibration():
    environment = create_environment(
        total_questions=180,
        subject_count=19,
        item_count=180,
    )
    learner = Learner.objects.create(daily_minutes=45)
    record_minimum_weak_evidence(learner, environment.concepts[0])

    plan = generate_study_plan(learner, environment.exam_cycle)

    assert plan.weakness_snapshot == []
    calibration = plan.activities.get(activity_type=ActivityType.MIXED_TEST)
    assert calibration.metadata["calibration_only"] is True
    assert calibration.metadata["independent_answers"] == 3
    assert calibration.metadata["minimum_independent_answers"] == 60
    assert calibration.metadata["subjects_sampled"] == 1
    assert calibration.metadata["minimum_subjects"] == 19
    assert not plan.activities.filter(activity_type__in=INTENSIVE_REMEDIATION_TYPES).exists()


def test_post_diagnostic_regeneration_drops_a_preserved_pending_pathfinder():
    environment = create_environment(total_questions=2, subject_count=2, item_count=4)
    learner = Learner.objects.create(daily_minutes=45)
    initial = generate_study_plan(learner, environment.exam_cycle)
    assert initial.activities.filter(activity_type=ActivityType.PATHFINDER).count() == 1

    record_evidence(
        learner=learner,
        concept=environment.concepts[0],
        data=EvidenceInput(is_correct=False),
        attempt_id=uuid4(),
    )
    regenerated = generate_study_plan(learner, environment.exam_cycle)

    assert not regenerated.activities.filter(activity_type=ActivityType.PATHFINDER).exists()
    assert regenerated.activities.filter(activity_type=ActivityType.MIXED_TEST).count() == 1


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


def test_regeneration_removes_intensive_work_when_a_concept_becomes_deprioritized():
    environment = create_environment(total_questions=3, subject_count=1, item_count=3)
    learner = Learner.objects.create(daily_minutes=5)
    state = record_minimum_weak_evidence(learner, environment.concepts[0])
    first_plan = generate_study_plan(learner, environment.exam_cycle)
    initial_types = {
        activity.metadata.get("original_activity_type", activity.activity_type)
        for activity in first_plan.activities.filter(concept=state.concept)
    }
    assert initial_types.issuperset(INTENSIVE_REMEDIATION_TYPES)

    priority_started_at = timezone.now() - timedelta(days=11)
    state.priority_started_at = priority_started_at
    state.status = MasteryStatus.ACTIVE_REMEDIATION
    state.save(update_fields=["priority_started_at", "status", "updated_at"])
    attempt_ids = [uuid4() for _ in range(3)]
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=state.concept,
                attempt_id_snapshot=attempt_ids[index % len(attempt_ids)],
                is_correct=False,
                occurred_at=priority_started_at + timedelta(hours=index + 1),
            )
            for index in range(12)
        ]
    )
    MistakeEntry.objects.create(
        learner=learner,
        item_version=environment.items[0],
        concept=state.concept,
        source_attempt_id=uuid4(),
        error_pattern="KNOWLEDGE_GAP",
        status=MistakeStatus.RETEST_DUE,
        due_at=timezone.now() - timedelta(minutes=1),
        last_seen_at=timezone.now() - timedelta(days=2),
    )

    regenerated = generate_study_plan(learner, environment.exam_cycle)

    state.refresh_from_db()
    assert state.status == MasteryStatus.DEPRIORITIZED
    assert not regenerated.activities.filter(
        concept=state.concept,
        activity_type__in=INTENSIVE_REMEDIATION_TYPES,
    ).exists()
    concept_activities = regenerated.activities.filter(concept=state.concept)
    assert not any(
        activity.metadata.get("original_activity_type") in INTENSIVE_REMEDIATION_TYPES
        for activity in concept_activities
    )
    advisory = concept_activities.get(activity_type=ActivityType.STRATEGY_ADVISORY)
    decision = StagnationDecision.objects.get(learner=learner, concept=state.concept)
    assert advisory.metadata["stagnation_decision_id"] == str(decision.pk)
    assert concept_activities.filter(activity_type=ActivityType.SENTINEL_TEST).count() == 1
    assert_daily_cap(regenerated, learner.daily_minutes)


def test_active_decision_outside_top_three_keeps_one_advisory_and_recurring_sentinel():
    environment = create_environment(total_questions=4, subject_count=4, item_count=4)
    learner = Learner.objects.create(daily_minutes=5)
    for concept in environment.concepts[:3]:
        LearnerConceptState.objects.create(
            learner=learner,
            concept=concept,
            status=MasteryStatus.ACTIVE_REMEDIATION,
        )
    deprioritized_state = LearnerConceptState.objects.create(
        learner=learner,
        concept=environment.concepts[3],
        status=MasteryStatus.DEPRIORITIZED,
    )
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=deprioritized_state.concept,
                is_correct=True,
                occurred_at=timezone.now() + timedelta(seconds=index),
            )
            for index in range(8)
        ]
    )
    decision = StagnationDecision.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        subject=environment.subjects[3],
        concept=deprioritized_state.concept,
        action=StagnationAction.DEPRIORITIZE,
        days_observed=11,
        evidence_count=12,
        distinct_attempt_count=3,
        baseline_mastery=0.5,
        current_mastery=0.3,
        mastery_gain=-0.2,
        expected_questions=1,
        expected_marks=4,
        rationale="Keep this low-return area on sentinel coverage only.",
        sentinel_interval_days=2,
    )

    first_plan = generate_study_plan(learner, environment.exam_cycle)

    assert str(deprioritized_state.concept_id) not in {
        row["concept_id"] for row in first_plan.weakness_snapshot[:3]
    }
    assert not first_plan.activities.filter(
        concept=deprioritized_state.concept,
        activity_type__in=INTENSIVE_REMEDIATION_TYPES,
    ).exists()
    decision_rows = first_plan.activities.filter(concept=deprioritized_state.concept)
    assert decision_rows.filter(activity_type=ActivityType.STRATEGY_ADVISORY).count() == 1
    sentinel = decision_rows.get(activity_type=ActivityType.SENTINEL_TEST)
    assert sentinel.metadata["stagnation_decision_id"] == str(decision.pk)
    assert_daily_cap(first_plan, learner.daily_minutes)

    sentinel.status = ActivityStatus.COMPLETED
    sentinel.completed_at = timezone.now()
    sentinel.save(update_fields=["status", "completed_at", "updated_at"])
    regenerated = generate_study_plan(learner, environment.exam_cycle)
    regenerated_again = generate_study_plan(learner, environment.exam_cycle)

    for plan in (regenerated, regenerated_again):
        rows = plan.activities.filter(concept=deprioritized_state.concept)
        assert rows.filter(activity_type=ActivityType.STRATEGY_ADVISORY).count() == 1
        assert rows.filter(activity_type=ActivityType.SENTINEL_TEST).count() == 1
        assert not rows.filter(activity_type__in=INTENSIVE_REMEDIATION_TYPES).exists()
        assert_daily_cap(plan, learner.daily_minutes)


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
    record_minimum_weak_evidence(learner, environment.concepts[0])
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
    record_minimum_weak_evidence(learner, environment.concepts[0])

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

    regenerated = generate_study_plan(learner, environment.exam_cycle)
    assert (
        regenerated.activities.filter(
            activity_type=ActivityType.STRATEGY_ADVISORY,
            metadata__original_activity_type=ActivityType.FULL_MOCK,
        ).count()
        == 1
    )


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
    PlanActivityEvent.objects.create(
        activity=first_review,
        event_type="ASSESSMENT_COMPLETED",
        payload={"attempt_id": str(uuid4())},
        occurred_at=first_review.completed_at,
    )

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


def test_regeneration_drops_a_pending_mistake_review_when_the_obligation_was_redated():
    environment = create_environment(total_questions=3, subject_count=1, item_count=4)
    learner = Learner.objects.create(daily_minutes=45)
    now = timezone.now()
    mistake = MistakeEntry.objects.create(
        learner=learner,
        item_version=environment.items[0],
        concept=environment.concepts[0],
        source_attempt_id=uuid4(),
        error_pattern="KNOWLEDGE_GAP",
        status=MistakeStatus.RETEST_DUE,
        due_at=now - timedelta(minutes=1),
        last_seen_at=now - timedelta(days=1),
    )
    original = generate_study_plan(learner, environment.exam_cycle, now=now)
    original_review = original.activities.get(
        activity_type=ActivityType.DUE_REVIEW,
        metadata__mistake_retest=True,
    )
    assert original_review.metadata["mistake_entry_ids"] == [str(mistake.pk)]

    mistake.due_at = now + timedelta(days=2)
    mistake.save(update_fields=["due_at", "updated_at"])
    regenerated = generate_study_plan(learner, environment.exam_cycle, now=now)

    assert not regenerated.activities.filter(
        activity_type=ActivityType.DUE_REVIEW,
        metadata__mistake_retest=True,
    ).exists()


def test_repeated_same_concept_mistake_reviews_rotate_then_resurface_after_spacing():
    environment = create_environment(total_questions=6, subject_count=3, item_count=12)
    learner = Learner.objects.create(daily_minutes=45)
    concept = environment.concepts[0]
    record_minimum_weak_evidence(learner, concept)
    mistake = MistakeEntry.objects.create(
        learner=learner,
        item_version=environment.items[0],
        concept=concept,
        source_attempt_id=uuid4(),
        error_pattern="KNOWLEDGE_GAP",
        status=MistakeStatus.RETEST_DUE,
        due_at=timezone.now() - timedelta(days=1),
        last_seen_at=timezone.now() - timedelta(days=1),
    )
    now = timezone.now()
    record_completed_mistake_review(
        learner,
        environment.exam_cycle,
        concept,
        occurred_at=now - timedelta(hours=2),
    )
    record_completed_mistake_review(
        learner,
        environment.exam_cycle,
        concept,
        occurred_at=now - timedelta(hours=1),
    )

    rotated = generate_study_plan(learner, environment.exam_cycle, now=now)

    next_activity = next_pending_activity(rotated, on_date=timezone.localdate(now))
    assert next_activity is not None
    assert next_activity.activity_type == ActivityType.MIXED_TEST
    assert next_activity.concept_id is None
    assert next_activity.metadata["mistake_review_rotation"] is True
    assert next_activity.metadata["selection_intent"] == "transfer_and_surprise"
    spaced_review = rotated.activities.get(
        activity_type=ActivityType.DUE_REVIEW,
        concept=concept,
        metadata__mistake_retest=True,
    )
    assert spaced_review.metadata["mistake_entry_ids"] == [str(mistake.pk)]
    assert spaced_review.metadata["review_rotation"]["recent_attempt_count"] == 2
    assert spaced_review.metadata["review_rotation"]["deferred_for_variety"] is True
    assert spaced_review.metadata["review_rotation"]["rotation_outcome"] == ("DEFERRED_FOR_VARIETY")
    assert spaced_review.metadata["review_rotation"]["resurface_learning_date"]
    assert "spaced resurfacing" in spaced_review.rationale
    assert spaced_review.scheduled_for > next_activity.scheduled_for
    assert not rotated.activities.filter(
        concept=concept,
        activity_type__in={
            ActivityType.LESSON,
            ActivityType.GUIDED_PRACTICE,
            ActivityType.REMEDIATION_CHECK,
            ActivityType.TARGETED_TEST,
        },
    ).exists()
    assert rotated.activities.filter(activity_type=ActivityType.FULL_MOCK).count() == 1

    next_activity.status = ActivityStatus.COMPLETED
    next_activity.completed_at = now
    next_activity.save(update_fields=["status", "completed_at", "updated_at"])
    resurfaced = generate_study_plan(
        learner,
        environment.exam_cycle,
        now=now + timedelta(days=2, minutes=1),
    )

    resurfaced_review = next_pending_activity(
        resurfaced,
        on_date=timezone.localdate(now + timedelta(days=2, minutes=1)),
    )
    assert resurfaced_review is not None
    assert resurfaced_review.activity_type == ActivityType.DUE_REVIEW
    assert resurfaced_review.concept_id == concept.pk
    assert resurfaced_review.metadata["review_rotation"]["deferred_for_variety"] is False
