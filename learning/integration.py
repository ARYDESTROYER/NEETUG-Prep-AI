from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from assessments.models import Attempt, AttemptAnswer, ResponseEvent
from learning.models import (
    ActivityStatus,
    ForecastSnapshot,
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
    MISTAKE_REVIEW_RESURFACE_INTERVAL,
    EvidenceInput,
    assess_stagnation,
    classify_error_pattern,
    create_gated_forecast,
    current_weightage_profile,
    generate_study_plan,
    independent_evidence_summary,
    invalidated_full_mock_calibration,
    record_evidence,
)
from question_bank.models import ItemConcept


@dataclass(frozen=True)
class AttemptLearningOutcome:
    attempt_id: str
    evidence_created: int
    mistakes_created_or_updated: int
    skipped_unmapped_items: int
    plan_id: str | None
    forecast_id: str | None


@transaction.atomic
def process_abandoned_attempt(attempt: Attempt) -> str | None:
    """Advance a linked plan after an assessment is explicitly abandoned."""

    attempt = (
        Attempt.objects.select_for_update()
        .select_related("learner", "test_form")
        .get(pk=attempt.pk)
    )
    if attempt.status != Attempt.Status.ABANDONED:
        raise ValueError("Only an abandoned attempt can advance an abandoned plan activity.")
    plan_activity_id = attempt.test_form.feature_snapshot.get("plan_activity_id")
    if not plan_activity_id:
        return None
    activity = (
        PlanActivity.objects.select_for_update()
        .filter(
            id=plan_activity_id,
            plan__learner=attempt.learner,
            test_form=attempt.test_form,
            status__in={ActivityStatus.PENDING, ActivityStatus.IN_PROGRESS},
        )
        .first()
    )
    if activity is None:
        return None
    activity.status = ActivityStatus.SKIPPED
    activity.completed_at = None
    activity.save(update_fields=["status", "completed_at", "updated_at"])
    PlanActivityEvent.objects.create(
        activity=activity,
        event_type="ASSESSMENT_ABANDONED",
        payload={"attempt_id": str(attempt.pk)},
        occurred_at=attempt.abandoned_at or timezone.now(),
    )
    return str(activity.pk)


@transaction.atomic
def rebuild_concept_state(learner_id, concept_id) -> None:
    state = (
        LearnerConceptState.objects.select_for_update()
        .filter(
            learner_id=learner_id,
            concept_id=concept_id,
        )
        .first()
    )
    if state is None:
        return
    evidence = list(
        LearningEvidence.objects.filter(
            learner_id=learner_id,
            concept_id=concept_id,
            is_valid=True,
            counts_for_mastery=True,
        ).order_by("occurred_at", "created_at")
    )
    state.beta_alpha = 1.0 + sum(row.evidence_weight for row in evidence if row.is_correct)
    state.beta_beta = 1.0 + sum(row.evidence_weight for row in evidence if not row.is_correct)
    state.evidence_count = len(evidence)
    independent_answers = [row for row in evidence if not row.is_assisted and not row.is_omitted]
    state.unassisted_evidence_count = len(independent_answers)
    state.distinct_attempt_count = len(
        {row.attempt_id_snapshot for row in independent_answers if row.attempt_id_snapshot}
    )
    state.last_evidence_at = evidence[-1].occurred_at if evidence else None
    independent = independent_evidence_summary(state.learner, state.concept)
    mean = state.mastery_mean
    if state.evidence_count < 3:
        state.status = MasteryStatus.INSUFFICIENT_EVIDENCE
    elif mean < 0.60:
        state.status = MasteryStatus.ACTIVE_REMEDIATION
    elif mean < 0.75:
        state.status = MasteryStatus.VERIFICATION
    elif state.unassisted_evidence_count >= 8:
        state.status = MasteryStatus.MAINTENANCE
    else:
        state.status = MasteryStatus.STABLE
    if independent.mastery_mean >= 0.75:
        state.priority_started_at = None
        state.baseline_mastery = independent.mastery_mean
    state.save()


def reconcile_deprioritization_after_invalidation(learner_id, concept_id) -> int:
    """Revoke strategy decisions that the remaining valid evidence cannot support."""

    state = (
        LearnerConceptState.objects.select_related("learner", "concept__topic__subject")
        .filter(learner_id=learner_id, concept_id=concept_id)
        .first()
    )
    if state is None:
        return 0
    summary = independent_evidence_summary(state.learner, state.concept)
    reconciled = 0
    decisions = StagnationDecision.objects.select_for_update().filter(
        learner_id=learner_id,
        concept_id=concept_id,
        action=StagnationAction.DEPRIORITIZE,
        active=True,
    )
    for decision in decisions.select_related("exam_cycle"):
        profile = current_weightage_profile(decision.exam_cycle)
        weightage = profile.entries.filter(subject=decision.subject).first() if profile else None
        assessment = assess_stagnation(state, weightage) if weightage else None
        if assessment is not None and assessment.should_deprioritize:
            continue
        decision.active = False
        decision.save(update_fields=["active", "updated_at"])
        unsupported_reason = (
            assessment.reason
            if assessment is not None
            else "The current published weightage profile no longer supports this decision."
        )
        StagnationDecision.objects.create(
            learner=state.learner,
            exam_cycle=decision.exam_cycle,
            subject=decision.subject,
            concept=state.concept,
            action=StagnationAction.RESTORE,
            days_observed=decision.days_observed,
            evidence_count=summary.evidence_count,
            distinct_attempt_count=summary.distinct_attempt_count,
            baseline_mastery=decision.current_mastery,
            current_mastery=summary.mastery_mean,
            mastery_gain=summary.mastery_mean - decision.current_mastery,
            expected_questions=decision.expected_questions,
            expected_marks=decision.expected_marks,
            rationale=(
                "Editorial invalidation removed evidence that supported deprioritization. "
                "Intensive study is restored for reconsideration; this record does not claim "
                f"mastery improved. Remaining-policy result: {unsupported_reason}"
            ),
            sentinel_interval_days=decision.sentinel_interval_days,
            active=False,
            policy_version="editorial-reconciliation-v1",
        )
        reconciled += 1
    return reconciled


@transaction.atomic
def invalidate_item_learning_evidence(item_version, *, reason: str) -> int:
    evidence = LearningEvidence.objects.filter(
        attempt_answer__form_item__item_version=item_version,
        is_valid=True,
    )
    pairs = list(
        evidence.values_list(
            "learner_id",
            "concept_id",
            "concept__topic__subject__exam_family_id",
        ).distinct()
    )
    invalidated = evidence.update(
        is_valid=False,
        invalidated_at=timezone.now(),
        invalidation_reason=reason[:128],
        updated_at=timezone.now(),
    )
    MistakeEntry.objects.filter(item_version=item_version).exclude(
        status=MistakeStatus.RESOLVED
    ).update(status=MistakeStatus.RESOLVED, updated_at=timezone.now())
    affected_plan_ids: set[object] = set()
    for learner_id, concept_id, exam_family_id in pairs:
        rebuild_concept_state(learner_id, concept_id)
        reconcile_deprioritization_after_invalidation(learner_id, concept_id)
        ForecastSnapshot.objects.filter(
            learner_id=learner_id,
            exam_cycle__exam_family_id=exam_family_id,
        ).update(
            is_ready=False,
            out_of_distribution=True,
            median_score=None,
            lower_50=None,
            upper_50=None,
            lower_80=None,
            upper_80=None,
            calibration=invalidated_full_mock_calibration(),
            confidence_note=(
                "Forecast locked because an item contributing evidence entered editorial review."
            ),
            updated_at=timezone.now(),
        )
        affected_plan_ids.update(
            StudyPlan.objects.filter(
                learner_id=learner_id,
                exam_cycle__exam_family_id=exam_family_id,
                status=StudyPlanStatus.ACTIVE,
            ).values_list("pk", flat=True)
        )
    for plan in StudyPlan.objects.filter(pk__in=affected_plan_ids).select_related(
        "learner", "exam_cycle"
    ):
        generate_study_plan(plan.learner, plan.exam_cycle)
    return invalidated


def _latest_response_event(answer: AttemptAnswer) -> ResponseEvent | None:
    return (
        ResponseEvent.objects.filter(
            attempt=answer.attempt,
            form_item=answer.form_item,
        )
        .order_by("-server_received_at", "-created_at")
        .first()
    )


def _primary_concept(answer: AttemptAnswer):
    link = (
        answer.form_item.item_version.concept_links.filter(role=ItemConcept.Role.PRIMARY)
        .select_related("concept")
        .first()
    )
    return link.concept if link else None


def _upsert_mistake(answer: AttemptAnswer, concept, error_pattern: str) -> None:
    now = timezone.now()
    entry, created = MistakeEntry.objects.get_or_create(
        learner=answer.attempt.learner,
        item_version=answer.form_item.item_version,
        defaults={
            "concept": concept,
            "source_attempt_id": answer.attempt_id,
            "error_pattern": error_pattern,
            "status": MistakeStatus.RETEST_DUE,
            "due_at": now + timedelta(days=2),
            "last_seen_at": now,
        },
    )
    if created:
        return
    entry.concept = concept
    entry.source_attempt_id = answer.attempt_id
    entry.error_pattern = error_pattern
    entry.status = MistakeStatus.RETEST_DUE
    entry.occurrence_count += 1
    entry.due_at = now + timedelta(days=2)
    entry.last_seen_at = now
    entry.save()


def _reschedule_fulfilled_mistake_obligations(
    activity: PlanActivity,
    *,
    fulfilled_at: datetime,
) -> None:
    """Advance only the exact mistake due epochs frozen onto this review.

    Mastery resolution is deliberately separate. A failed or omitted review can leave
    the mistake unresolved, but fulfilling its current retrieval obligation must not
    leave the same epoch immediately overdue. If another path already re-dated an entry,
    the frozen epoch mismatch prevents this older activity from overwriting it.
    """

    metadata = activity.metadata or {}
    if not metadata.get("mistake_retest"):
        return
    frozen_epochs = metadata.get("mistake_due_epochs")
    if not isinstance(frozen_epochs, dict) or not frozen_epochs:
        return
    entries = MistakeEntry.objects.select_for_update().filter(
        pk__in=frozen_epochs,
        learner=activity.plan.learner,
        status__in={MistakeStatus.OPEN, MistakeStatus.RETEST_DUE},
    )
    for entry in entries:
        frozen_due_at = parse_datetime(str(frozen_epochs.get(str(entry.pk), "")))
        if frozen_due_at is None or timezone.is_naive(frozen_due_at):
            continue
        if entry.due_at != frozen_due_at:
            continue
        entry.due_at = fulfilled_at + MISTAKE_REVIEW_RESURFACE_INTERVAL
        entry.save(update_fields=["due_at", "updated_at"])


@transaction.atomic
def process_completed_attempt(attempt: Attempt) -> AttemptLearningOutcome:
    """Turn a completed deterministic assessment into idempotent learning state."""

    attempt = (
        Attempt.objects.select_for_update()
        .select_related("learner", "test_form__exam_cycle")
        .get(pk=attempt.pk)
    )
    if attempt.status != Attempt.Status.COMPLETED:
        raise ValueError("Learning evidence can only be derived from a completed attempt.")

    plan_activity_id = attempt.test_form.feature_snapshot.get("plan_activity_id")
    if plan_activity_id:
        linked_activity = (
            PlanActivity.objects.select_for_update()
            .filter(
                id=plan_activity_id,
                plan__learner=attempt.learner,
                test_form=attempt.test_form,
                status__in={ActivityStatus.PENDING, ActivityStatus.IN_PROGRESS},
            )
            .first()
        )
        if linked_activity is not None:
            fulfilled_at = attempt.completed_at or timezone.now()
            _reschedule_fulfilled_mistake_obligations(
                linked_activity,
                fulfilled_at=fulfilled_at,
            )
            linked_activity.status = ActivityStatus.COMPLETED
            linked_activity.completed_at = fulfilled_at
            linked_activity.save(update_fields=["status", "completed_at", "updated_at"])
            PlanActivityEvent.objects.create(
                activity=linked_activity,
                event_type="ASSESSMENT_COMPLETED",
                payload={"attempt_id": str(attempt.pk)},
                occurred_at=attempt.completed_at or timezone.now(),
            )

    evidence_created = 0
    mistakes_updated = 0
    skipped_unmapped = 0
    answers = (
        attempt.answers.select_related(
            "form_item__item_version",
            "attempt_section",
        )
        .prefetch_related("form_item__item_version__concept_links__concept")
        .order_by("form_item__global_position")
    )
    assisted = bool(attempt.test_form.feature_snapshot.get("assisted", False))

    for answer in answers:
        if LearningEvidence.objects.filter(attempt_answer=answer).exists():
            continue
        concept = _primary_concept(answer)
        if concept is None:
            skipped_unmapped += 1
            continue

        response_event = _latest_response_event(answer)
        was_exposed = answer.first_seen_at is not None
        if not was_exposed:
            LearningEvidence.objects.create(
                learner=attempt.learner,
                concept=concept,
                response_event=response_event,
                attempt_answer=answer,
                attempt_id_snapshot=attempt.pk,
                is_correct=False,
                is_omitted=True,
                is_assisted=assisted,
                confidence=answer.confidence,
                response_seconds=None,
                evidence_weight=0.0,
                counts_for_mastery=False,
                error_pattern="NOT_REACHED",
                occurred_at=attempt.completed_at or timezone.now(),
            )
            evidence_created += 1
            continue

        is_omitted = answer.state != AttemptAnswer.State.ANSWERED
        is_correct = bool(answer.is_correct) if not is_omitted else False
        item_version = answer.form_item.item_version
        repeated_exposure = LearningEvidence.objects.filter(
            learner=attempt.learner,
            attempt_answer__form_item__item_version=item_version,
            attempt_answer__first_seen_at__isnull=False,
            is_valid=True,
        ).exists()
        if repeated_exposure:
            LearningEvidence.objects.create(
                learner=attempt.learner,
                concept=concept,
                response_event=response_event,
                attempt_answer=answer,
                attempt_id_snapshot=attempt.pk,
                is_correct=is_correct,
                is_omitted=is_omitted,
                is_assisted=assisted,
                confidence=answer.confidence,
                response_seconds=(answer.total_time_ms / 1000 if answer.total_time_ms else None),
                evidence_weight=0.0,
                counts_for_mastery=False,
                error_pattern="REPEATED_EXPOSURE",
                occurred_at=attempt.completed_at or timezone.now(),
            )
            evidence_created += 1
            if not is_correct:
                _upsert_mistake(answer, concept, "REPEATED_EXPOSURE")
                mistakes_updated += 1
            continue
        data = EvidenceInput(
            is_correct=is_correct,
            is_omitted=is_omitted,
            is_assisted=assisted,
            confidence=answer.confidence,
            response_seconds=(answer.total_time_ms / 1000 if answer.total_time_ms else None),
            expected_seconds=float(item_version.estimated_seconds),
            difficulty=float(item_version.difficulty),
            was_exposed=was_exposed,
        )
        record_evidence(
            learner=attempt.learner,
            concept=concept,
            data=data,
            occurred_at=attempt.completed_at or timezone.now(),
            attempt_id=attempt.pk,
            response_event=response_event,
            attempt_answer=answer,
        )
        evidence_created += 1

        if not is_correct:
            _upsert_mistake(answer, concept, classify_error_pattern(data))
            mistakes_updated += 1
        elif (
            not assisted
            and independent_evidence_summary(attempt.learner, concept).mastery_mean >= 0.60
        ):
            MistakeEntry.objects.filter(
                learner=attempt.learner,
                concept=concept,
            ).exclude(status=MistakeStatus.RESOLVED).exclude(source_attempt_id=attempt.pk).update(
                status=MistakeStatus.RESOLVED,
                updated_at=timezone.now(),
            )

    plan: StudyPlan | None = None
    forecast: ForecastSnapshot | None = None
    if evidence_created:
        plan = generate_study_plan(attempt.learner, attempt.test_form.exam_cycle)
        forecast = create_gated_forecast(attempt.learner, attempt.test_form.exam_cycle)

    return AttemptLearningOutcome(
        attempt_id=str(attempt.pk),
        evidence_created=evidence_created,
        mistakes_created_or_updated=mistakes_updated,
        skipped_unmapped_items=skipped_unmapped,
        plan_id=str(plan.pk) if plan else None,
        forecast_id=str(forecast.pk) if forecast else None,
    )
