from datetime import timedelta
from uuid import uuid4

import pytest
from django.utils import timezone

from accounts.models import Learner
from assessments.models import AttemptAnswer, OutboxEvent
from assessments.models import TestForm as AssessmentForm
from assessments.services import (
    assemble_test_form,
    complete_attempt,
    create_attempt,
    get_current_item,
    record_response,
    start_attempt,
)
from assessments.tests.helpers import create_environment
from learning.integration import invalidate_item_learning_evidence
from learning.models import (
    ActivityStatus,
    ActivityType,
    ForecastSnapshot,
    LearnerConceptState,
    LearningEvidence,
    MistakeEntry,
    MistakeStatus,
    StagnationAction,
    StagnationDecision,
    StudyPlan,
    StudyPlanStatus,
)
from learning.services import create_gated_forecast, generate_study_plan
from learning.tasks import process_assessment_outbox

pytestmark = pytest.mark.django_db


def test_completed_attempt_outbox_idempotently_drives_learning_plan_and_mistakes():
    environment = create_environment(total_questions=3, item_count=5, subject_count=3)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=3,
        seed="learning-integration",
    )
    attempt = create_attempt(learner=learner, test_form=form)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.id, learner=learner, now=started_at)
    first = form.form_items.select_related("item_version").order_by("global_position").first()
    wrong_option = first.item_version.options.filter(is_correct=False).first()
    record_response(
        attempt_id=attempt.id,
        learner=learner,
        item_version_id=first.item_version_id,
        selected_option_id=wrong_option.id,
        idempotency_key="integration-wrong",
        confidence=5,
        latency_ms=10_000,
        now=started_at + timedelta(seconds=10),
    )
    complete_attempt(
        attempt_id=attempt.id,
        learner=learner,
        now=started_at + timedelta(seconds=20),
    )

    assert attempt.answers.count() == 3
    assert attempt.answers.filter(state=AttemptAnswer.State.OMITTED).count() == 2
    assert OutboxEvent.objects.filter(topic="assessment.attempt.completed").count() == 1

    result = process_assessment_outbox()

    assert result == {"seen": 1, "processed": 1, "failed": 0}
    assert LearningEvidence.objects.filter(learner=learner).count() == 3
    assert MistakeEntry.objects.filter(learner=learner).count() == 1
    invalidated = invalidate_item_learning_evidence(
        first.item_version,
        reason="EDITORIAL_REVIEW_PENDING",
    )
    assert invalidated == 1
    assert LearningEvidence.objects.get(attempt_answer__form_item=first).is_valid is False
    state = LearnerConceptState.objects.get(learner=learner)
    assert state.evidence_count == 0
    assert state.mastery_mean == 0.5
    assert ForecastSnapshot.objects.get(learner=learner).is_ready is False
    assert (
        LearningEvidence.objects.filter(
            learner=learner,
            counts_for_mastery=False,
            error_pattern="NOT_REACHED",
        ).count()
        == 2
    )
    assert LearnerConceptState.objects.filter(learner=learner).count() == 1
    assert StudyPlan.objects.filter(learner=learner, status=StudyPlanStatus.ACTIVE).count() == 1
    assert ForecastSnapshot.objects.filter(learner=learner).count() == 1

    second = process_assessment_outbox()

    assert second == {"seen": 0, "processed": 0, "failed": 0}
    assert LearningEvidence.objects.filter(learner=learner).count() == 3
    assert MistakeEntry.objects.filter(learner=learner).count() == 1


def test_completed_review_advances_only_the_exact_frozen_mistake_due_epoch():
    environment = create_environment(total_questions=2, item_count=4, subject_count=2)
    learner = Learner.objects.create()
    now = timezone.now()
    first = MistakeEntry.objects.create(
        learner=learner,
        item_version=environment.items[0],
        concept=environment.concepts[0],
        source_attempt_id=uuid4(),
        error_pattern="KNOWLEDGE_GAP",
        status=MistakeStatus.RETEST_DUE,
        due_at=now - timedelta(hours=2),
        last_seen_at=now - timedelta(days=1),
    )
    second = MistakeEntry.objects.create(
        learner=learner,
        item_version=environment.items[1],
        concept=environment.concepts[0],
        source_attempt_id=uuid4(),
        error_pattern="KNOWLEDGE_GAP",
        status=MistakeStatus.RETEST_DUE,
        due_at=now - timedelta(hours=1),
        last_seen_at=now - timedelta(days=1),
    )
    plan = generate_study_plan(learner, environment.exam_cycle, now=now)
    activity = plan.activities.get(
        activity_type=ActivityType.DUE_REVIEW,
        metadata__mistake_retest=True,
    )
    assert set(activity.metadata["mistake_due_epochs"]) == {str(first.pk), str(second.pk)}

    redated_second_due_at = now + timedelta(days=5)
    second.due_at = redated_second_due_at
    second.save(update_fields=["due_at", "updated_at"])
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        learner=learner,
        weak_subject_ids=[environment.subjects[0].pk],
        target_concept_ids=[environment.concepts[0].pk],
        question_count=1,
        feature_snapshot={
            "plan_activity_id": str(activity.pk),
            "mistake_retest": True,
            "mistake_entry_ids": [str(first.pk), str(second.pk)],
        },
    )
    activity.test_form = form
    activity.status = ActivityStatus.IN_PROGRESS
    activity.save(update_fields=["test_form", "status", "updated_at"])
    attempt = create_attempt(learner=learner, test_form=form)
    start_attempt(attempt_id=attempt.pk, learner=learner, now=now)
    complete_attempt(attempt_id=attempt.pk, learner=learner, now=now + timedelta(minutes=1))

    assert process_assessment_outbox() == {"seen": 1, "processed": 1, "failed": 0}
    attempt.refresh_from_db()
    first.refresh_from_db()
    second.refresh_from_db()
    assert first.due_at == attempt.completed_at + timedelta(days=2)
    assert second.due_at == redated_second_due_at


def test_repeated_item_exposure_is_retained_but_cannot_inflate_mastery_evidence():
    environment = create_environment(total_questions=1, item_count=1, subject_count=1)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
    )

    for index in range(2):
        attempt = create_attempt(learner=learner, test_form=form)
        started_at = timezone.now() + timedelta(minutes=index)
        start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)
        delivery = get_current_item(attempt_id=attempt.pk, learner=learner)
        correct = delivery.form_item.item_version.options.get(is_correct=True)
        record_response(
            attempt_id=attempt.pk,
            learner=learner,
            item_version_id=delivery.form_item.item_version_id,
            selected_option_id=correct.pk,
            idempotency_key=f"repeat-exposure-{index}",
            now=started_at + timedelta(seconds=5),
        )
        complete_attempt(
            attempt_id=attempt.pk,
            learner=learner,
            now=started_at + timedelta(seconds=10),
        )
        assert process_assessment_outbox()["failed"] == 0

    evidence = LearningEvidence.objects.filter(learner=learner).order_by("occurred_at")
    assert evidence.count() == 2
    assert evidence.filter(counts_for_mastery=True).count() == 1
    repeated = evidence.get(counts_for_mastery=False)
    assert repeated.error_pattern == "REPEATED_EXPOSURE"
    assert repeated.evidence_weight == 0
    state = LearnerConceptState.objects.get(learner=learner)
    assert state.evidence_count == 1
    assert state.unassisted_evidence_count == 1


def test_editorial_invalidation_reconciles_unsupported_deprioritization_and_plan():
    environment = create_environment(total_questions=1, item_count=3, subject_count=1)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        mode=AssessmentForm.Mode.TARGETED,
        learner=learner,
        question_count=1,
    )
    attempt = create_attempt(learner=learner, test_form=form)
    start_attempt(attempt_id=attempt.pk, learner=learner)
    delivery = get_current_item(attempt_id=attempt.pk, learner=learner)
    complete_attempt(attempt_id=attempt.pk, learner=learner)
    item_version = delivery.form_item.item_version
    concept = environment.concepts[0]
    priority_started_at = timezone.now() - timedelta(days=11)
    attempt_ids = [attempt.pk, uuid4(), uuid4()]
    evidence_rows = [
        LearningEvidence(
            learner=learner,
            concept=concept,
            attempt_answer=delivery.answer,
            attempt_id_snapshot=attempt.pk,
            is_correct=False,
            occurred_at=priority_started_at + timedelta(hours=1),
        )
    ]
    evidence_rows.extend(
        LearningEvidence(
            learner=learner,
            concept=concept,
            attempt_id_snapshot=attempt_ids[index % len(attempt_ids)],
            is_correct=False,
            occurred_at=priority_started_at + timedelta(hours=index + 2),
        )
        for index in range(11)
    )
    LearningEvidence.objects.bulk_create(evidence_rows)
    state = LearnerConceptState.objects.create(
        learner=learner,
        concept=concept,
        beta_alpha=1,
        beta_beta=13,
        evidence_count=12,
        unassisted_evidence_count=12,
        distinct_attempt_count=3,
        baseline_mastery=0.5,
        priority_started_at=priority_started_at,
        status="DEPRIORITIZED",
    )
    decision = StagnationDecision.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        subject=environment.subjects[0],
        concept=concept,
        action=StagnationAction.DEPRIORITIZE,
        days_observed=11,
        evidence_count=12,
        distinct_attempt_count=3,
        baseline_mastery=0.5,
        current_mastery=state.mastery_mean,
        mastery_gain=state.mastery_mean - 0.5,
        expected_questions=1,
        expected_marks=4,
        rationale="Twelve valid independent answers previously supported this decision.",
    )
    mistake = MistakeEntry.objects.create(
        learner=learner,
        item_version=item_version,
        concept=concept,
        source_attempt_id=attempt.pk,
        error_pattern="KNOWLEDGE_GAP",
        status=MistakeStatus.RETEST_DUE,
        due_at=timezone.now(),
        last_seen_at=timezone.now(),
    )
    old_plan = generate_study_plan(learner, environment.exam_cycle)
    assert old_plan.activities.filter(
        activity_type=ActivityType.STRATEGY_ADVISORY,
        metadata__stagnation_decision_id=str(decision.pk),
    ).exists()
    forecast = create_gated_forecast(learner, environment.exam_cycle)

    invalidated = invalidate_item_learning_evidence(
        item_version,
        reason="EDITORIAL_KEY_DISPUTE_UPHELD",
    )

    assert invalidated == 1
    decision.refresh_from_db()
    state.refresh_from_db()
    mistake.refresh_from_db()
    forecast.refresh_from_db()
    old_plan.refresh_from_db()
    assert decision.active is False
    reconsideration = StagnationDecision.objects.get(
        learner=learner,
        concept=concept,
        action=StagnationAction.RESTORE,
        policy_version="editorial-reconciliation-v1",
    )
    assert reconsideration.active is False
    assert reconsideration.evidence_count == 11
    assert "does not claim mastery improved" in reconsideration.rationale
    assert state.evidence_count == 11
    assert mistake.status == MistakeStatus.RESOLVED
    assert forecast.is_ready is False
    assert forecast.out_of_distribution is True
    assert old_plan.status == StudyPlanStatus.SUPERSEDED
    replacement = StudyPlan.objects.get(learner=learner, status=StudyPlanStatus.ACTIVE)
    assert replacement.pk != old_plan.pk
    assert not replacement.activities.filter(
        metadata__stagnation_decision_id=str(decision.pk)
    ).exists()
    assert not replacement.activities.filter(metadata__mistake_retest=True).exists()
