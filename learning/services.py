from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Any

from django.conf import settings
from django.db import transaction
from django.db.models import Case, Count, IntegerField, Q, QuerySet, Sum, Value, When
from django.utils import timezone

from accounts.models import Learner
from curriculum.models import Concept, ExamBlueprint, ExamCycle, WeightageEntry, WeightageProfile
from learning.models import (
    ActivityStatus,
    ActivityType,
    ForecastSnapshot,
    LearnerConceptState,
    LearningEvidence,
    MasteryStatus,
    MistakeEntry,
    MistakeStatus,
    PlanActivity,
    StagnationAction,
    StagnationDecision,
    StudyPlan,
    StudyPlanStatus,
)
from question_bank.models import LearningResource


@dataclass(frozen=True)
class EvidenceInput:
    is_correct: bool
    is_omitted: bool = False
    is_assisted: bool = False
    confidence: int | None = None
    response_seconds: float | None = None
    expected_seconds: float = 70.0
    difficulty: float = 0.0
    was_exposed: bool = True


@dataclass(frozen=True)
class StagnationAssessment:
    should_deprioritize: bool
    reason: str
    days_observed: int
    expected_marks: float
    evidence_count: int
    distinct_attempt_count: int


@dataclass(frozen=True)
class IndependentEvidenceSummary:
    """A beta posterior built only from valid, unassisted, attempted answers."""

    alpha: float = 1.0
    beta: float = 1.0
    evidence_count: int = 0
    distinct_attempt_count: int = 0

    @property
    def mastery_mean(self) -> float:
        return self.alpha / (self.alpha + self.beta)

    @property
    def mastery_variance(self) -> float:
        total = self.alpha + self.beta
        return (self.alpha * self.beta) / (total * total * (total + 1.0))


def _independent_evidence(learner: Any) -> QuerySet[LearningEvidence]:
    return LearningEvidence.objects.filter(
        learner=learner,
        counts_for_mastery=True,
        is_valid=True,
        is_assisted=False,
        is_omitted=False,
    )


def independent_evidence_summaries(
    learner: Any,
    concept_ids: list[Any] | tuple[Any, ...] | None = None,
) -> dict[Any, IndependentEvidenceSummary]:
    """Return independent posteriors in one query, keyed by concept UUID."""

    evidence = _independent_evidence(learner)
    if concept_ids is not None:
        evidence = evidence.filter(concept_id__in=concept_ids)
    rows = evidence.values("concept_id").annotate(
        correct_weight=Sum("evidence_weight", filter=Q(is_correct=True)),
        incorrect_weight=Sum("evidence_weight", filter=Q(is_correct=False)),
        answer_count=Count("id"),
        attempt_count=Count(
            "attempt_id_snapshot",
            distinct=True,
            filter=Q(attempt_id_snapshot__isnull=False),
        ),
    )
    return {
        row["concept_id"]: IndependentEvidenceSummary(
            alpha=1.0 + float(row["correct_weight"] or 0.0),
            beta=1.0 + float(row["incorrect_weight"] or 0.0),
            evidence_count=int(row["answer_count"]),
            distinct_attempt_count=int(row["attempt_count"]),
        )
        for row in rows
    }


def independent_evidence_summary(
    learner: Any,
    concept: Any,
    *,
    since: datetime | None = None,
    before: datetime | None = None,
) -> IndependentEvidenceSummary:
    evidence = _independent_evidence(learner).filter(concept=concept)
    if since is not None:
        evidence = evidence.filter(occurred_at__gte=since)
    if before is not None:
        evidence = evidence.filter(occurred_at__lt=before)
    row = evidence.aggregate(
        correct_weight=Sum("evidence_weight", filter=Q(is_correct=True)),
        incorrect_weight=Sum("evidence_weight", filter=Q(is_correct=False)),
        answer_count=Count("id"),
        attempt_count=Count(
            "attempt_id_snapshot",
            distinct=True,
            filter=Q(attempt_id_snapshot__isnull=False),
        ),
    )
    return IndependentEvidenceSummary(
        alpha=1.0 + float(row["correct_weight"] or 0.0),
        beta=1.0 + float(row["incorrect_weight"] or 0.0),
        evidence_count=int(row["answer_count"]),
        distinct_attempt_count=int(row["attempt_count"]),
    )


def current_blueprint(exam_cycle: ExamCycle) -> ExamBlueprint | None:
    return exam_cycle.current_blueprint


def current_weightage_profile(exam_cycle: ExamCycle) -> WeightageProfile | None:
    blueprint = current_blueprint(exam_cycle)
    if blueprint is None:
        return None
    return (
        blueprint.weightage_profiles.filter(is_current=True, is_published=True)
        .order_by("-version", "-created_at")
        .first()
    )


def classify_error_pattern(data: EvidenceInput) -> str:
    if not data.was_exposed:
        return "NOT_REACHED"
    if data.is_correct and data.confidence is not None and data.confidence <= 2:
        return "FRAGILE_CORRECT"
    if data.is_correct:
        return "CORRECT"
    if data.is_omitted:
        return (
            "PACING" if (data.response_seconds or 0) >= data.expected_seconds else "KNOWLEDGE_GAP"
        )
    if data.response_seconds is not None and data.response_seconds < data.expected_seconds * 0.35:
        return "RUSHED"
    if data.confidence is not None and data.confidence >= 4:
        return "PROBABLE_MISCONCEPTION"
    return "KNOWLEDGE_GAP"


def evidence_weight(data: EvidenceInput) -> float:
    if not data.was_exposed:
        return 0.0
    weight = 1.0
    if data.is_assisted:
        weight *= 0.25
    if data.is_omitted:
        weight *= 0.75
    difficulty_factor = max(0.6, min(1.4, 1.0 + (data.difficulty * 0.2)))
    return round(weight * difficulty_factor, 4)


def expected_score_from_accuracy(
    accuracy: float,
    question_count: float,
    *,
    marks_correct: float = 4.0,
    marks_incorrect: float = -1.0,
) -> float:
    """Return the negative-marking-aware expectation when all items are attempted."""

    accuracy = max(0.0, min(1.0, accuracy))
    per_question = accuracy * marks_correct + (1.0 - accuracy) * marks_incorrect
    return question_count * per_question


@transaction.atomic
def record_evidence(
    *,
    learner: Any,
    concept: Any,
    data: EvidenceInput,
    occurred_at: datetime | None = None,
    attempt_id: Any = None,
    response_event: Any = None,
    attempt_answer: Any = None,
) -> LearnerConceptState:
    occurred_at = occurred_at or timezone.now()
    if not data.was_exposed:
        raise ValueError("Never-exposed pacing evidence must not create a concept mastery state.")
    state, _ = LearnerConceptState.objects.select_for_update().get_or_create(
        learner=learner,
        concept=concept,
    )
    old_mean = state.mastery_mean
    weight = evidence_weight(data)

    LearningEvidence.objects.create(
        learner=learner,
        concept=concept,
        response_event=response_event,
        attempt_answer=attempt_answer,
        attempt_id_snapshot=attempt_id,
        is_correct=data.is_correct,
        is_omitted=data.is_omitted,
        is_assisted=data.is_assisted,
        confidence=data.confidence,
        response_seconds=data.response_seconds,
        evidence_weight=weight,
        counts_for_mastery=True,
        error_pattern=classify_error_pattern(data),
        occurred_at=occurred_at,
    )

    if data.is_correct:
        state.beta_alpha += weight
    else:
        state.beta_beta += weight
    state.evidence_count += 1
    if not data.is_assisted and not data.is_omitted:
        state.unassisted_evidence_count += 1
    if attempt_id is not None:
        state.distinct_attempt_count = (
            LearningEvidence.objects.filter(learner=learner, concept=concept)
            .filter(
                counts_for_mastery=True,
                is_valid=True,
                is_assisted=False,
                is_omitted=False,
            )
            .exclude(attempt_id_snapshot=None)
            .values("attempt_id_snapshot")
            .distinct()
            .count()
        )
    state.last_evidence_at = occurred_at

    if state.priority_started_at is None and not data.is_correct:
        state.priority_started_at = occurred_at
        state.baseline_mastery = old_mean
        state.status = MasteryStatus.PROVISIONAL_PRIORITY
    if state.mastery_mean > old_mean + 0.02:
        state.last_improvement_at = occurred_at

    mean_after = state.beta_alpha / (state.beta_alpha + state.beta_beta)
    if state.evidence_count < 3:
        state.status = MasteryStatus.INSUFFICIENT_EVIDENCE
    elif mean_after < 0.60:
        state.status = MasteryStatus.ACTIVE_REMEDIATION
    elif mean_after < 0.75:
        state.status = MasteryStatus.VERIFICATION
    elif state.unassisted_evidence_count >= 8:
        state.status = MasteryStatus.MAINTENANCE
    else:
        state.status = MasteryStatus.STABLE
    state.save()
    independent = independent_evidence_summary(learner, concept)
    if not data.is_assisted and not data.is_omitted and independent.mastery_mean >= 0.60:
        active_decisions = list(
            StagnationDecision.objects.select_for_update().filter(
                learner=learner,
                concept=concept,
                action=StagnationAction.DEPRIORITIZE,
                active=True,
            )
        )
        for decision in active_decisions:
            decision.active = False
            decision.save(update_fields=["active", "updated_at"])
            StagnationDecision.objects.create(
                learner=learner,
                exam_cycle=decision.exam_cycle,
                subject=decision.subject,
                concept=concept,
                action=StagnationAction.RESTORE,
                days_observed=decision.days_observed,
                evidence_count=independent.evidence_count,
                distinct_attempt_count=independent.distinct_attempt_count,
                baseline_mastery=decision.current_mastery,
                current_mastery=independent.mastery_mean,
                mastery_gain=independent.mastery_mean - decision.current_mastery,
                expected_questions=decision.expected_questions,
                expected_marks=decision.expected_marks,
                rationale=(
                    "Fresh independent evidence moved estimated mastery back above the "
                    "remediation threshold, so intensive study is eligible to return."
                ),
                sentinel_interval_days=decision.sentinel_interval_days,
                active=False,
            )
    if not data.is_assisted and not data.is_omitted and independent.mastery_mean >= 0.75:
        state.priority_started_at = None
        state.baseline_mastery = independent.mastery_mean
        state.save(update_fields=["priority_started_at", "baseline_mastery", "updated_at"])
    return state


def assess_stagnation(
    state: LearnerConceptState,
    weightage: WeightageEntry,
    *,
    now: datetime | None = None,
) -> StagnationAssessment:
    now = now or timezone.now()
    min_days = getattr(settings, "STAGNATION_MIN_DAYS", 10)
    min_evidence = getattr(settings, "STAGNATION_MIN_EVIDENCE", 12)
    min_attempts = getattr(settings, "STAGNATION_MIN_ATTEMPTS", 3)
    max_gain = getattr(settings, "STAGNATION_MAX_MASTERY_GAIN", 0.05)
    low_weight_max_marks = getattr(settings, "LOW_WEIGHT_MAX_MARKS", 24.0)
    expected_marks = float(weightage.expected_marks)

    if state.priority_started_at is None:
        return StagnationAssessment(
            False,
            "No intensive-remediation period has started.",
            0,
            expected_marks,
            0,
            0,
        )

    days = max(0, (now.date() - state.priority_started_at.date()).days)
    if getattr(state, "pk", None):
        window = independent_evidence_summary(
            state.learner,
            state.concept,
            since=state.priority_started_at,
        )
        current = independent_evidence_summary(state.learner, state.concept)
        baseline = independent_evidence_summary(
            state.learner,
            state.concept,
            before=state.priority_started_at,
        )
        answer_count = window.evidence_count
        attempt_count = window.distinct_attempt_count
        mastery_mean = current.mastery_mean
        mastery_gain = current.mastery_mean - baseline.mastery_mean
    else:
        answer_count = state.unassisted_evidence_count
        attempt_count = state.distinct_attempt_count
        mastery_mean = state.mastery_mean
        mastery_gain = state.mastery_gain
    checks = [
        (days >= min_days, f"needs at least {min_days} elapsed days"),
        (
            answer_count >= min_evidence,
            f"needs at least {min_evidence} fresh unassisted answers",
        ),
        (
            attempt_count >= min_attempts,
            f"needs evidence across at least {min_attempts} tests",
        ),
        (mastery_gain <= max_gain, "mastery has improved meaningfully"),
        (mastery_mean < 0.60, "current mastery is no longer low"),
        (expected_marks <= low_weight_max_marks, "subject weight is too high to deprioritize"),
    ]
    failed = [reason for passed, reason in checks if not passed]
    if failed:
        return StagnationAssessment(
            False,
            "; ".join(failed),
            days,
            expected_marks,
            answer_count,
            attempt_count,
        )
    return StagnationAssessment(
        True,
        (
            f"After {days} days and {answer_count} fresh answers across "
            f"{attempt_count} tests, estimated mastery changed by only "
            f"{mastery_gain:+.1%}. This subject is estimated at {expected_marks:.0f} marks, "
            "so intensive time is better moved to higher-return areas while weekly sentinel checks continue."
        ),
        days,
        expected_marks,
        answer_count,
        attempt_count,
    )


@transaction.atomic
def evaluate_stagnation_for_learner(
    learner: Any, exam_cycle: ExamCycle
) -> list[StagnationDecision]:
    profile = current_weightage_profile(exam_cycle)
    if profile is None:
        return []
    decisions: list[StagnationDecision] = []
    states = LearnerConceptState.objects.filter(
        learner=learner,
        concept__topic__subject__exam_family=exam_cycle.exam_family,
    ).select_related("concept__topic__subject")
    for state in states:
        subject = state.concept.topic.subject
        try:
            weightage = profile.entries.get(subject=subject)
        except WeightageEntry.DoesNotExist:
            continue
        result = assess_stagnation(state, weightage)
        if not result.should_deprioritize:
            continue
        existing = StagnationDecision.objects.filter(
            learner=learner,
            exam_cycle=exam_cycle,
            concept=state.concept,
            action=StagnationAction.DEPRIORITIZE,
            active=True,
        ).first()
        if existing:
            decisions.append(existing)
            continue
        current = independent_evidence_summary(learner, state.concept)
        baseline = independent_evidence_summary(
            learner,
            state.concept,
            before=state.priority_started_at,
        )
        decision = StagnationDecision.objects.create(
            learner=learner,
            exam_cycle=exam_cycle,
            subject=subject,
            concept=state.concept,
            action=StagnationAction.DEPRIORITIZE,
            days_observed=result.days_observed,
            evidence_count=result.evidence_count,
            distinct_attempt_count=result.distinct_attempt_count,
            baseline_mastery=baseline.mastery_mean,
            current_mastery=current.mastery_mean,
            mastery_gain=current.mastery_mean - baseline.mastery_mean,
            expected_questions=float(weightage.expected_questions),
            expected_marks=result.expected_marks,
            rationale=result.reason,
            sentinel_interval_days=getattr(settings, "SENTINEL_INTERVAL_DAYS", 7),
        )
        state.status = MasteryStatus.DEPRIORITIZED
        state.save(update_fields=["status", "updated_at"])
        decisions.append(decision)
    return decisions


def _priority_score(
    summary: IndependentEvidenceSummary, expected_questions: float, total_questions: int
) -> float:
    mastery_gap = max(0.0, 0.75 - summary.mastery_mean)
    uncertainty = min(0.25, math.sqrt(summary.mastery_variance))
    exam_relevance = max(0.01, expected_questions / max(total_questions, 1))
    return exam_relevance * (mastery_gap + uncertainty)


def _active_states(learner: Any, exam_cycle: ExamCycle) -> QuerySet[LearnerConceptState]:
    return LearnerConceptState.objects.filter(
        learner=learner,
        concept__topic__subject__exam_family=exam_cycle.exam_family,
        concept__is_current=True,
        concept__is_active=True,
        concept__topic__is_current=True,
        concept__topic__is_active=True,
        concept__topic__subject__is_current=True,
        concept__topic__subject__is_active=True,
    ).select_related("concept__topic__subject")


def approved_resource_for(concept: Concept) -> LearningResource | None:
    return (
        LearningResource.objects.operational()
        .filter(concepts=concept)
        .select_related("source")
        .order_by("estimated_minutes", "title")
        .first()
    )


def concept_for_mistake(entry: MistakeEntry) -> Concept | None:
    if entry.concept_id:
        return entry.concept
    primary = (
        entry.item_version.concept_links.filter(role="PRIMARY")
        .select_related("concept__topic__subject")
        .first()
    )
    return primary.concept if primary else None


_CONCEPT_STAGE_RANK: dict[str, int] = {
    ActivityType.LESSON: 1,
    ActivityType.GUIDED_PRACTICE: 2,
    ActivityType.DUE_REVIEW: 3,
    ActivityType.REMEDIATION_CHECK: 4,
    ActivityType.TARGETED_TEST: 5,
}

_INTENSIVE_REMEDIATION_ACTIVITIES: set[str] = {
    ActivityType.LESSON,
    ActivityType.GUIDED_PRACTICE,
    ActivityType.DUE_REVIEW,
    ActivityType.REMEDIATION_CHECK,
    ActivityType.TARGETED_TEST,
}

_INDIVISIBLE_ASSESSMENTS: set[str] = {
    ActivityType.PATHFINDER,
    ActivityType.GUIDED_PRACTICE,
    ActivityType.DUE_REVIEW,
    ActivityType.TARGETED_TEST,
    ActivityType.REMEDIATION_CHECK,
    ActivityType.SENTINEL_TEST,
    ActivityType.MIXED_TEST,
    ActivityType.FULL_MOCK,
}


def _plan_has_in_flight_work(plan: StudyPlan) -> bool:
    if plan.activities.filter(status=ActivityStatus.IN_PROGRESS).exists():
        return True
    from assessments.models import Attempt

    return Attempt.objects.filter(
        learner=plan.learner,
        status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
    ).exists()


def _completed_stage_by_concept(learner: Any, exam_cycle: ExamCycle) -> dict[Any, int]:
    result: dict[Any, int] = {}
    rows = PlanActivity.objects.filter(
        plan__learner=learner,
        plan__exam_cycle=exam_cycle,
        status=ActivityStatus.COMPLETED,
        concept__isnull=False,
        activity_type__in=_CONCEPT_STAGE_RANK,
    ).values_list("concept_id", "activity_type")
    for concept_id, activity_type in rows:
        result[concept_id] = max(result.get(concept_id, 0), _CONCEPT_STAGE_RANK[activity_type])
    return result


def _preserve_pending_activities(
    plan: StudyPlan | None,
    *,
    now: datetime,
    completed_stage: dict[Any, int],
) -> list[dict[str, Any]]:
    if plan is None:
        return []
    preserved: list[dict[str, Any]] = []
    pending = plan.activities.filter(status=ActivityStatus.PENDING).select_related(
        "subject", "concept", "resource"
    )
    for activity in pending:
        decision_id = activity.metadata.get("stagnation_decision_id")
        if (
            decision_id
            and not StagnationDecision.objects.filter(
                pk=decision_id,
                active=True,
                user_overridden=False,
            ).exists()
        ):
            continue
        if (
            activity.activity_type == ActivityType.SENTINEL_TEST
            and activity.concept_id
            and not decision_id
            and not StagnationDecision.objects.filter(
                learner=plan.learner,
                exam_cycle=plan.exam_cycle,
                concept_id=activity.concept_id,
                action=StagnationAction.DEPRIORITIZE,
                active=True,
                user_overridden=False,
            ).exists()
        ):
            # Legacy sentinel rows predate decision IDs in metadata.
            continue
        mistake_ids = activity.metadata.get("mistake_entry_ids", [])
        if (
            mistake_ids
            and not MistakeEntry.objects.filter(
                pk__in=mistake_ids,
                learner=plan.learner,
                status__in={MistakeStatus.OPEN, MistakeStatus.RETEST_DUE},
            ).exists()
        ):
            continue
        stage = _CONCEPT_STAGE_RANK.get(activity.activity_type)
        if stage and activity.concept_id and stage <= completed_stage.get(activity.concept_id, 0):
            continue
        scheduled_date = timezone.localdate(activity.scheduled_for)
        preserved.append(
            {
                "day": max(0, (scheduled_date - now.date()).days),
                "type": activity.activity_type,
                "minutes": activity.expected_minutes,
                "subject": activity.subject,
                "concept": activity.concept,
                "resource": activity.resource,
                "rationale": activity.rationale,
                "metadata": {
                    **activity.metadata,
                    "preserved_from_activity_id": str(activity.pk),
                },
            }
        )
    return preserved


def _activity_concept(activity: dict[str, Any]) -> Concept | None:
    state = activity.get("state")
    return activity.get("concept") or (state.concept if state else None)


def _is_intensive_remediation_activity(activity: dict[str, Any]) -> bool:
    metadata = activity.get("metadata", {})
    original_type = metadata.get("original_activity_type")
    return (
        activity["type"] in _INTENSIVE_REMEDIATION_ACTIVITIES
        or original_type in _INTENSIVE_REMEDIATION_ACTIVITIES
    )


def _activity_key(activity: dict[str, Any]) -> tuple[Any, ...]:
    concept = _activity_concept(activity)
    subject = activity.get("subject")
    return (
        activity["type"],
        getattr(concept, "pk", None),
        getattr(subject, "pk", None),
    )


def _normalize_to_daily_cap(activity: dict[str, Any], daily_cap: int) -> dict[str, Any]:
    activity = {**activity, "metadata": dict(activity.get("metadata", {}))}
    if activity["minutes"] <= daily_cap:
        return activity
    original_type = activity["type"]
    original_minutes = activity["minutes"]
    if original_type in _INDIVISIBLE_ASSESSMENTS:
        activity.update(
            {
                "type": ActivityType.STRATEGY_ADVISORY,
                "minutes": min(3, daily_cap),
                "rationale": (
                    f"{ActivityType(original_type).label} needs about {original_minutes} uninterrupted minutes, "
                    f"which exceeds your {daily_cap}-minute daily cap. It was not auto-scheduled; "
                    "increase the cap for that day or launch the full mock/on-demand test separately."
                ),
            }
        )
        activity["metadata"].update(
            {
                "activity_not_auto_scheduled": True,
                "original_activity_type": original_type,
                "original_expected_minutes": original_minutes,
                "daily_cap": daily_cap,
                "full_mock_always_available": original_type == ActivityType.FULL_MOCK,
            }
        )
    else:
        activity["minutes"] = daily_cap
        activity["metadata"].update(
            {
                "timeboxed_to_daily_cap": True,
                "original_expected_minutes": original_minutes,
                "daily_cap": daily_cap,
            }
        )
    return activity


def _due_mistake_activities(
    learner: Any,
    exam_cycle: ExamCycle,
    *,
    now: datetime,
) -> list[dict[str, Any]]:
    entries = list(
        MistakeEntry.objects.filter(
            learner=learner,
            status__in={MistakeStatus.OPEN, MistakeStatus.RETEST_DUE},
            due_at__lte=now,
            item_version__status="OPERATIONAL",
            item_version__is_current=True,
        )
        .select_related("concept__topic__subject", "item_version")
        .prefetch_related("item_version__concept_links__concept__topic__subject")
        .order_by("due_at", "-occurrence_count")
    )
    grouped: dict[Any, dict[str, Any]] = {}
    for entry in entries:
        concept = concept_for_mistake(entry)
        if concept is None or concept.topic.subject.exam_family_id != exam_cycle.exam_family_id:
            continue
        bucket = grouped.setdefault(
            concept.pk,
            {
                "concept": concept,
                "subject": concept.topic.subject,
                "entries": [],
                "earliest_due_at": entry.due_at,
            },
        )
        bucket["entries"].append(entry)
        bucket["earliest_due_at"] = min(bucket["earliest_due_at"], entry.due_at)

    activities: list[dict[str, Any]] = []
    ordered = sorted(
        grouped.values(),
        key=lambda bucket: (
            bucket["earliest_due_at"],
            -sum(entry.occurrence_count for entry in bucket["entries"]),
        ),
    )
    for rank, bucket in enumerate(ordered[:5]):
        mistake_entries = bucket["entries"]
        primary_entry = mistake_entries[0]
        activities.append(
            {
                "day": rank,
                "type": ActivityType.DUE_REVIEW,
                "minutes": 8,
                "concept": bucket["concept"],
                "subject": bucket["subject"],
                "rationale": (
                    f"Retest {len(mistake_entries)} due mistake"
                    f"{'s' if len(mistake_entries) != 1 else ''} with fresh, independent questions."
                ),
                "metadata": {
                    "mistake_retest": True,
                    "mistake_entry_ids": [str(entry.pk) for entry in mistake_entries],
                    "mistake_count": len(mistake_entries),
                    "earliest_due_at": bucket["earliest_due_at"].isoformat(),
                    "retest_url": (f"/api/v1/me/mistake-notebook/{primary_entry.pk}/retest/"),
                    "evidence_policy": "fresh_unassisted_attempted_answers",
                    "manual_mastery_override": False,
                },
            }
        )
    return activities


def _fit_activities_to_days(
    activities: list[dict[str, Any]],
    *,
    daily_cap: int,
    horizon_days: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    used_minutes = [0 for _ in range(horizon_days)]
    scheduled: list[dict[str, Any]] = []
    deferred: list[dict[str, Any]] = []
    for raw in sorted(activities, key=lambda item: (item["day"], item["type"])):
        activity = _normalize_to_daily_cap(raw, daily_cap)
        desired_day = max(0, min(int(activity["day"]), horizon_days - 1))
        assigned_day = next(
            (
                day
                for day in range(desired_day, horizon_days)
                if used_minutes[day] + activity["minutes"] <= daily_cap
            ),
            None,
        )
        if assigned_day is None:
            deferred.append(activity)
            continue
        activity["day"] = assigned_day
        used_minutes[assigned_day] += activity["minutes"]
        scheduled.append(activity)
    return scheduled, deferred


@transaction.atomic
def generate_study_plan(
    learner: Any,
    exam_cycle: ExamCycle,
    *,
    now: datetime | None = None,
    horizon_days: int = 14,
) -> StudyPlan:
    now = now or timezone.now()
    learner = Learner.objects.select_for_update().get(pk=learner.pk)
    days_to_exam = max(1, (exam_cycle.starts_at.date() - now.date()).days)
    horizon_days = min(horizon_days, days_to_exam)
    current_plan = (
        StudyPlan.objects.select_for_update()
        .filter(learner=learner, status=StudyPlanStatus.ACTIVE)
        .first()
    )
    if current_plan is not None and _plan_has_in_flight_work(current_plan):
        return current_plan

    completed_stage = _completed_stage_by_concept(learner, exam_cycle)
    preserved = _preserve_pending_activities(
        current_plan,
        now=now,
        completed_stage=completed_stage,
    )
    if current_plan is not None:
        current_plan.status = StudyPlanStatus.SUPERSEDED
        current_plan.save(update_fields=["status", "updated_at"])
    evaluate_stagnation_for_learner(learner, exam_cycle)

    profile = current_weightage_profile(exam_cycle)
    weight_by_subject: dict[Any, WeightageEntry] = {}
    if profile:
        weight_by_subject = {entry.subject_id: entry for entry in profile.entries.all()}

    blueprint = current_blueprint(exam_cycle)
    total_questions = blueprint.total_questions if blueprint else 180
    states = list(_active_states(learner, exam_cycle))
    summaries = independent_evidence_summaries(learner, [state.concept_id for state in states])
    scored: list[
        tuple[
            float,
            LearnerConceptState,
            WeightageEntry | None,
            IndependentEvidenceSummary,
        ]
    ] = []
    for state in states:
        subject_id = state.concept.topic.subject_id
        weight = weight_by_subject.get(subject_id)
        expected = float(weight.expected_questions) if weight else 1.0
        summary = summaries.get(state.concept_id, IndependentEvidenceSummary())
        score = _priority_score(summary, expected, total_questions)
        scored.append((score, state, weight, summary))
    scored.sort(key=lambda row: row[0], reverse=True)

    weakness_snapshot = [
        {
            "concept_id": str(state.concept_id),
            "concept": state.concept.name,
            "subject": state.concept.topic.subject.name,
            "mastery": round(summary.mastery_mean, 4),
            "uncertainty": round(math.sqrt(summary.mastery_variance), 4),
            "evidence_count": summary.evidence_count,
            "measurement_basis": "valid_unassisted_attempted_answers",
            "status": state.status,
            "priority_score": round(score, 6),
            "expected_questions": float(weight.expected_questions) if weight else None,
            "weightage_provenance": profile.provenance if profile else None,
        }
        for score, state, weight, summary in scored[:10]
    ]

    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=exam_cycle,
        starts_on=now.date(),
        ends_on=now.date() + timedelta(days=horizon_days - 1),
        target_minutes_per_day=getattr(learner, "daily_minutes", 60) or 60,
        weakness_snapshot=weakness_snapshot,
        rationale=(
            "This plan prioritizes demonstrated gaps by estimated exam relevance, uncertainty, "
            "retention, and time cost. Weightage is editorial unless explicitly marked official."
        ),
    )

    activities: list[dict[str, Any]] = _due_mistake_activities(
        learner,
        exam_cycle,
        now=now,
    )
    activities.extend(preserved)
    active_decision_rows = list(
        StagnationDecision.objects.filter(
            learner=learner,
            exam_cycle=exam_cycle,
            action=StagnationAction.DEPRIORITIZE,
            active=True,
            user_overridden=False,
        )
        .select_related("concept", "subject")
        .order_by("created_at", "pk")
    )
    active_decisions = {
        decision.concept_id: decision
        for decision in active_decision_rows
        if decision.concept_id is not None
    }
    deprioritized_concept_ids = set(active_decisions)
    activities = [
        activity
        for activity in activities
        if not (
            _is_intensive_remediation_activity(activity)
            and getattr(_activity_concept(activity), "pk", None) in deprioritized_concept_ids
        )
    ]
    for decision_rank, decision in enumerate(active_decision_rows):
        base_day = min(decision_rank, horizon_days - 1)
        activities.extend(
            [
                {
                    "day": base_day,
                    "type": ActivityType.STRATEGY_ADVISORY,
                    "minutes": 3,
                    "concept": decision.concept,
                    "subject": decision.subject,
                    "rationale": decision.rationale,
                    "metadata": {"stagnation_decision_id": str(decision.pk)},
                },
                {
                    "day": min(
                        base_day + decision.sentinel_interval_days,
                        horizon_days - 1,
                    ),
                    "type": ActivityType.SENTINEL_TEST,
                    "minutes": min(8, plan.target_minutes_per_day),
                    "concept": decision.concept,
                    "subject": decision.subject,
                    "rationale": (
                        "A small sentinel check ensures this deprioritized area is not forgotten."
                    ),
                    "metadata": {"stagnation_decision_id": str(decision.pk)},
                },
            ]
        )

    if not states:
        activities.append(
            {
                "day": 0,
                "type": ActivityType.PATHFINDER,
                "minutes": 10,
                "rationale": "Complete the initial readiness scan so the plan can use demonstrated evidence.",
            }
        )
    else:
        selected = [
            row
            for row in scored
            if row[3].mastery_mean < 0.75
            or row[1].status
            in {
                MasteryStatus.PROVISIONAL_PRIORITY,
                MasteryStatus.ACTIVE_REMEDIATION,
                MasteryStatus.VERIFICATION,
                MasteryStatus.DEPRIORITIZED,
            }
        ][:3]
        for rank, (_, state, weight, _) in enumerate(selected):
            subject = state.concept.topic.subject
            concept_decision = active_decisions.get(state.concept_id)
            base_day = min(rank, horizon_days - 1)
            if concept_decision:
                continue
            expected_questions_estimate = float(weight.expected_questions) if weight else None
            resource = approved_resource_for(state.concept)
            weight_note = (
                f" Editorial profile estimates {expected_questions_estimate:g} questions; this is not an official NBEMS allocation."
                if expected_questions_estimate is not None
                else ""
            )
            activities.extend(
                [
                    {
                        "day": base_day,
                        "type": ActivityType.LESSON,
                        "minutes": 20,
                        "state": state,
                        "subject": subject,
                        "resource": resource,
                        "rationale": f"Build the weakest prerequisite boundary first.{weight_note}",
                        "metadata": {
                            "content_ready": resource is not None,
                            "source_review_required": resource is None,
                        },
                    },
                    {
                        "day": base_day,
                        "type": ActivityType.GUIDED_PRACTICE,
                        "minutes": 12,
                        "state": state,
                        "subject": subject,
                        "rationale": "Apply the lesson with feedback before independent measurement.",
                    },
                    {
                        "day": min(base_day + 2, horizon_days - 1),
                        "type": ActivityType.DUE_REVIEW,
                        "minutes": 10,
                        "state": state,
                        "subject": subject,
                        "rationale": "Spaced retrieval checks retention after the first lesson.",
                    },
                    {
                        "day": min(base_day + 4, horizon_days - 1),
                        "type": ActivityType.REMEDIATION_CHECK,
                        "minutes": 12,
                        "state": state,
                        "subject": subject,
                        "rationale": "A fresh unassisted item tests transfer rather than memorization.",
                    },
                    {
                        "day": min(base_day + 6, horizon_days - 1),
                        "type": ActivityType.TARGETED_TEST,
                        "minutes": 12,
                        "state": state,
                        "subject": subject,
                        "rationale": "A later independent targeted test checks transfer to fresh questions.",
                    },
                ]
            )
        activities.append(
            {
                "day": min(6, horizon_days - 1),
                "type": ActivityType.MIXED_TEST,
                "minutes": 25,
                "rationale": "Broad sentinel sampling protects subjects outside the current focus.",
            }
        )
        activities.append(
            {
                "day": horizon_days - 1,
                "type": ActivityType.FULL_MOCK,
                "minutes": blueprint.duration_minutes if blueprint else 210,
                "rationale": "A fixed full mock provides comparable readiness and pacing evidence. It remains available anytime.",
            }
        )

    monotonic_activities: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()
    for activity in activities:
        concept = _activity_concept(activity)
        stage = _CONCEPT_STAGE_RANK.get(activity["type"])
        if (
            stage
            and concept
            and not activity.get("metadata", {}).get("mistake_retest")
            and stage <= completed_stage.get(concept.pk, 0)
        ):
            continue
        key = _activity_key(activity)
        if key in seen:
            continue
        seen.add(key)
        monotonic_activities.append(activity)

    daily_cap = plan.target_minutes_per_day
    minimum_days = max(
        horizon_days,
        math.ceil(
            sum(min(item["minutes"], daily_cap) for item in monotonic_activities)
            / max(daily_cap, 1)
        ),
    )
    horizon_days = min(days_to_exam, minimum_days)
    plan.ends_on = now.date() + timedelta(days=horizon_days - 1)
    activities, deferred = _fit_activities_to_days(
        monotonic_activities,
        daily_cap=daily_cap,
        horizon_days=horizon_days,
    )
    if deferred:
        deferred_labels = ", ".join(str(item["type"]) for item in deferred)
        plan.rationale += (
            f" {len(deferred)} lower-priority activities were explicitly deferred because the "
            f"remaining exam horizon could not fit them within the daily cap: {deferred_labels}."
        )
    plan.save(update_fields=["ends_on", "rationale", "updated_at"])

    activities.sort(key=lambda item: (item["day"], item["type"]))
    for sequence, activity in enumerate(activities, start=1):
        activity_state = activity.get("state")
        concept = activity.get("concept") or (activity_state.concept if activity_state else None)
        scheduled_date = now.date() + timedelta(days=activity["day"])
        scheduled_for = timezone.make_aware(
            datetime.combine(scheduled_date, time(hour=6)), timezone.get_current_timezone()
        )
        PlanActivity.objects.create(
            plan=plan,
            sequence=sequence,
            scheduled_for=scheduled_for,
            activity_type=activity["type"],
            subject=activity.get("subject"),
            concept=concept,
            resource=activity.get("resource"),
            expected_minutes=activity["minutes"],
            rationale=activity["rationale"],
            metadata=activity.get("metadata", {}),
        )
    return plan


def next_pending_activity(plan: StudyPlan) -> PlanActivity | None:
    return (
        plan.activities.filter(status__in={ActivityStatus.IN_PROGRESS, ActivityStatus.PENDING})
        .annotate(
            status_priority=Case(
                When(status=ActivityStatus.IN_PROGRESS, then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            )
        )
        .order_by("status_priority", "scheduled_for", "sequence")
        .first()
    )


def create_gated_forecast(learner: Any, exam_cycle: ExamCycle) -> ForecastSnapshot:
    states = list(_active_states(learner, exam_cycle))
    summaries = independent_evidence_summaries(learner, [state.concept_id for state in states])
    concept_total = max(
        1,
        Concept.objects.filter(
            topic__subject__exam_family=exam_cycle.exam_family,
            is_current=True,
            is_active=True,
            topic__is_current=True,
            topic__is_active=True,
            topic__subject__is_current=True,
            topic__subject__is_active=True,
        ).count(),
    )
    covered = sum(
        1
        for state in states
        if summaries.get(state.concept_id, IndependentEvidenceSummary()).evidence_count >= 3
    )
    evidence_count = sum(
        summaries.get(state.concept_id, IndependentEvidenceSummary()).evidence_count
        for state in states
    )
    coverage = min(1.0, covered / concept_total)
    ready = coverage >= 0.60 and evidence_count >= 60
    note = (
        "Provisional all-items-attempted internal estimate using low-confidence editorial "
        "weightage; not an official score, rank prediction, or calibrated interval."
        if ready
        else "Score forecast is locked until broader fresh, unassisted assessment evidence is available."
    )
    median = None
    lower_50 = upper_50 = lower_80 = upper_80 = None
    if ready:
        blueprint = current_blueprint(exam_cycle)
        max_score = float(blueprint.maximum_marks if blueprint else 720)
        marks_correct = float(blueprint.scoring_policy.marks_correct) if blueprint else 4.0
        marks_incorrect = float(blueprint.scoring_policy.marks_incorrect) if blueprint else -1.0
        question_count = blueprint.total_questions if blueprint else 180
        min_score = marks_incorrect * question_count
        profile = current_weightage_profile(exam_cycle)
        states_by_subject: dict[Any, list[IndependentEvidenceSummary]] = {}
        for state in states:
            states_by_subject.setdefault(state.concept.topic.subject_id, []).append(
                summaries.get(state.concept_id, IndependentEvidenceSummary())
            )
        if profile:
            median = 0.0
            for entry in profile.entries.all():
                subject_states = states_by_subject.get(entry.subject_id, [])
                subject_accuracy = (
                    sum(summary.mastery_mean for summary in subject_states) / len(subject_states)
                    if subject_states
                    else 0.5
                )
                median += expected_score_from_accuracy(
                    subject_accuracy,
                    float(entry.expected_questions),
                    marks_correct=marks_correct,
                    marks_incorrect=marks_incorrect,
                )
        else:
            mean_mastery = sum(
                summaries.get(state.concept_id, IndependentEvidenceSummary()).mastery_mean
                for state in states
            ) / max(len(states), 1)
            median = expected_score_from_accuracy(
                mean_mastery,
                float(question_count),
                marks_correct=marks_correct,
                marks_incorrect=marks_incorrect,
            )
        median = max(min_score, min(max_score, median))
        uncertainty = max_score * max(0.08, 0.25 * (1.0 - coverage))
        lower_50, upper_50 = (
            max(min_score, median - uncertainty * 0.67),
            min(max_score, median + uncertainty * 0.67),
        )
        lower_80, upper_80 = (
            max(min_score, median - uncertainty * 1.28),
            min(max_score, median + uncertainty * 1.28),
        )
    return ForecastSnapshot.objects.create(
        learner=learner,
        exam_cycle=exam_cycle,
        is_ready=ready,
        median_score=median,
        lower_50=lower_50,
        upper_50=upper_50,
        lower_80=lower_80,
        upper_80=upper_80,
        evidence_coverage=coverage,
        evidence_count=evidence_count,
        confidence_note=note,
        as_of=timezone.now(),
    )
