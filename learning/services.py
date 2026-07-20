from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.db import transaction
from django.db.models import Case, Count, IntegerField, Q, QuerySet, Sum, Value, When
from django.utils import timezone

from accounts.models import Learner
from curriculum.models import (
    Concept,
    ExamBlueprint,
    ExamCycle,
    Subject,
    WeightageEntry,
    WeightageProfile,
)
from learning.behavior import (
    PLAN_BEHAVIOR_SNAPSHOT_METADATA_KEY,
    LearnerBehaviorSnapshot,
    aggregate_learner_behavior,
)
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
    PlanActivityEvent,
    StagnationAction,
    StagnationDecision,
    StudyPlan,
    StudyPlanStatus,
)
from question_bank.models import LearningResource
from question_bank.services.content_access import (
    LOCAL_DRAFT_LESSON_CANDIDATE_KIND,
    LOCAL_DRAFT_LESSON_KIND_METADATA_KEY,
    assessment_item_versions,
)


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


@dataclass(frozen=True)
class AdaptiveTarget:
    """A server-derived concept target backed by independent evidence and weightage."""

    subject_id: Any
    concept_id: Any
    domain_id: Any | None
    priority_score: float
    mastery_mean: float
    evidence_count: int
    expected_questions: float


@dataclass(frozen=True)
class TargetingCapacity:
    """Capacity for an exact-weakness-first assessment with governed transfer fallback."""

    requested_concept_ids: tuple[str, ...]
    question_count: int
    target_focus_required: int
    target_minimum_per_concept: int
    fresh_target_item_count: int
    fresh_transfer_item_count: int
    fresh_sentinel_item_count: int
    fresh_item_counts: dict[str, int]
    recurring_wrong_counts: dict[str, int]
    is_sufficient: bool
    status: str

    def snapshot(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "is_sufficient": self.is_sufficient,
            "requested_concept_ids": list(self.requested_concept_ids),
            "question_count": self.question_count,
            "target_focus_required": self.target_focus_required,
            "target_minimum_per_concept": self.target_minimum_per_concept,
            "fresh_target_item_count": self.fresh_target_item_count,
            "fresh_transfer_item_count": self.fresh_transfer_item_count,
            "fresh_sentinel_item_count": self.fresh_sentinel_item_count,
            "fresh_item_counts": self.fresh_item_counts,
            "recurring_wrong_counts": self.recurring_wrong_counts,
            "freshness_basis": "first_seen_item_versions",
        }


class ExamConfigurationUnavailable(RuntimeError):
    """Raised when learner planning would otherwise invent an exam shape."""


FULL_MOCK_QUESTION_COUNT = 180
FULL_MOCK_MINIMUM_FOR_FORECAST = 3
FULL_MOCK_RECENT_WINDOW = 8
FULL_MOCK_RECENCY_DECAY = 0.72
FORECAST_MINIMUM_CONCEPT_COVERAGE = 0.60
FORECAST_MINIMUM_INDEPENDENT_EVIDENCE = 60
PREPAREDNESS_BASELINE_SHARE = 0.20


def _empty_full_mock_calibration(*, completed_count: int = 0) -> dict[str, Any]:
    return {
        "status": "NO_ELIGIBLE_FULL_MOCKS",
        "eligible_mock_count": 0,
        "completed_full_mock_count": completed_count,
        "excluded_mock_count": completed_count,
        "exclusions": {
            "nonstandard_length": 0,
            "reduced_item_freshness": 0,
            "assisted": 0,
            "incomplete_evidence": 0,
            "invalid_evidence": 0,
            "result_integrity": 0,
        },
        "required_mock_count_for_forecast": FULL_MOCK_MINIMUM_FOR_FORECAST,
        "can_inform_forecast": False,
        "latest_observed_score": None,
        "recent_weighted_score": None,
        "recent_window_count": 0,
        "effective_sample_size": 0.0,
        "lower_80": None,
        "upper_80": None,
        "blend_weight": 0.0,
        "forecast_role": "NOT_USED",
        "method": {
            "question_count": FULL_MOCK_QUESTION_COUNT,
            "score_source": "immutable_deterministic_attempt_result",
            "recency_decay": FULL_MOCK_RECENCY_DECAY,
            "recent_window_limit": FULL_MOCK_RECENT_WINDOW,
            "interval": "conservative_heuristic_prediction_interval",
        },
        "disclosure": (
            "Only completed, unassisted 180-question full mocks with fresh items and complete "
            "valid evidence are eligible. Fewer than three eligible mocks are shown as "
            "observations but do not drive the score forecast. This is not population-level "
            "psychometric calibration."
        ),
    }


def _full_mock_sample_status(sample_size: int) -> str:
    if sample_size <= 0:
        return "NO_ELIGIBLE_FULL_MOCKS"
    if sample_size == 1:
        return "SINGLE_FULL_MOCK"
    if sample_size == 2:
        return "LIMITED_FULL_MOCK_SAMPLE"
    if sample_size <= 4:
        return "EARLY_FULL_MOCK_SIGNAL"
    return "DEVELOPING_FULL_MOCK_SIGNAL"


def invalidated_full_mock_calibration() -> dict[str, Any]:
    calibration = _empty_full_mock_calibration()
    calibration["status"] = "EVIDENCE_INVALIDATED"
    calibration["disclosure"] = (
        "Full-mock calibration is locked because an item contributing evidence entered "
        "editorial review. No prior mock-derived estimate is exposed from this snapshot."
    )
    return calibration


def _full_mock_blend_weight(sample_size: int) -> float:
    if sample_size < FULL_MOCK_MINIMUM_FOR_FORECAST:
        return 0.0
    return min(0.75, 0.35 + (sample_size - FULL_MOCK_MINIMUM_FOR_FORECAST) * 0.15)


def completed_full_mock_calibration(learner: Any, exam_cycle: ExamCycle) -> dict[str, Any]:
    """Summarize direct score evidence without changing deterministic assessment scoring.

    A whole mock is excluded when item freshness is reduced or any of its 180
    learning-evidence rows is absent, assisted, or invalid. This deliberately prefers no
    calibration signal over a score assembled from partially trusted evidence.
    """

    from assessments.models import Attempt, AttemptResult, TestForm

    attempts = list(
        Attempt.objects.filter(
            learner=learner,
            status=Attempt.Status.COMPLETED,
            test_form__exam_cycle=exam_cycle,
            test_form__mode=TestForm.Mode.FULL_MOCK,
        )
        .select_related("result", "test_form")
        .order_by("completed_at", "created_at")
    )
    calibration = _empty_full_mock_calibration(completed_count=len(attempts))
    if not attempts:
        return calibration

    evidence_rows = (
        LearningEvidence.objects.filter(attempt_id_snapshot__in=[row.pk for row in attempts])
        .values("attempt_id_snapshot")
        .annotate(
            evidence_count=Count("id"),
            assisted_count=Count("id", filter=Q(is_assisted=True)),
            invalid_count=Count("id", filter=Q(is_valid=False)),
        )
    )
    evidence_by_attempt = {row["attempt_id_snapshot"]: row for row in evidence_rows}
    exclusions = calibration["exclusions"]
    eligible_scores: list[float] = []
    blueprint = current_blueprint(exam_cycle)
    if blueprint is None:
        exclusions["result_integrity"] = len(attempts)
        return calibration
    maximum_score = float(blueprint.maximum_marks)

    for attempt in attempts:
        if attempt.test_form.total_items != FULL_MOCK_QUESTION_COUNT:
            exclusions["nonstandard_length"] += 1
            continue
        if (
            str(
                attempt.test_form.feature_snapshot.get(
                    "score_comparability",
                    "fresh",
                )
            )
            != "fresh"
        ):
            exclusions["reduced_item_freshness"] += 1
            continue
        evidence = evidence_by_attempt.get(attempt.pk, {})
        if bool(attempt.test_form.feature_snapshot.get("assisted")) or int(
            evidence.get("assisted_count", 0)
        ):
            exclusions["assisted"] += 1
            continue
        if int(evidence.get("evidence_count", 0)) != FULL_MOCK_QUESTION_COUNT:
            exclusions["incomplete_evidence"] += 1
            continue
        if int(evidence.get("invalid_count", 0)):
            exclusions["invalid_evidence"] += 1
            continue
        try:
            result = attempt.result
        except AttemptResult.DoesNotExist:
            exclusions["result_integrity"] += 1
            continue
        policy = result.scoring_policy_snapshot
        try:
            marks_correct = Decimal(str(policy["marks_correct"]))
            marks_incorrect = Decimal(str(policy["marks_incorrect"]))
            marks_unanswered = Decimal(str(policy["marks_unanswered"]))
        except (InvalidOperation, KeyError, TypeError, ValueError):
            exclusions["result_integrity"] += 1
            continue
        result_total = result.correct_count + result.incorrect_count + result.omitted_count
        recomputed_score = (
            result.correct_count * marks_correct
            + result.incorrect_count * marks_incorrect
            + result.omitted_count * marks_unanswered
        )
        if (
            result_total != FULL_MOCK_QUESTION_COUNT
            or result.score != recomputed_score
            or result.maximum_score != blueprint.maximum_marks
        ):
            exclusions["result_integrity"] += 1
            continue
        eligible_scores.append(float(result.score))

    sample_size = len(eligible_scores)
    calibration["eligible_mock_count"] = sample_size
    calibration["excluded_mock_count"] = len(attempts) - sample_size
    calibration["status"] = _full_mock_sample_status(sample_size)
    if not eligible_scores:
        return calibration

    recent_scores = eligible_scores[-FULL_MOCK_RECENT_WINDOW:]
    weights = [
        FULL_MOCK_RECENCY_DECAY ** (len(recent_scores) - index - 1)
        for index in range(len(recent_scores))
    ]
    weight_sum = sum(weights)
    weighted_score = (
        sum(weight * score for weight, score in zip(weights, recent_scores, strict=True))
        / weight_sum
    )
    weight_square_sum = sum(weight * weight for weight in weights)
    effective_sample_size = (weight_sum * weight_sum) / weight_square_sum
    variance_denominator = weight_sum - (weight_square_sum / weight_sum)
    weighted_variance = (
        sum(
            weight * ((score - weighted_score) ** 2)
            for weight, score in zip(weights, recent_scores, strict=True)
        )
        / variance_denominator
        if variance_denominator > 0
        else 0.0
    )
    observed_standard_deviation = math.sqrt(max(0.0, weighted_variance))
    uncertainty_floor_fraction = (
        0.20
        if sample_size == 1
        else 0.16
        if sample_size == 2
        else 0.13
        if sample_size == 3
        else 0.11
        if sample_size == 4
        else 0.09
    )
    half_width_80 = max(
        maximum_score * uncertainty_floor_fraction, 1.2816 * observed_standard_deviation
    )
    scoring = blueprint.scoring_policy
    minimum_score = FULL_MOCK_QUESTION_COUNT * min(
        float(scoring.marks_correct),
        float(scoring.marks_incorrect),
        float(scoring.marks_unanswered),
    )
    can_inform = sample_size >= FULL_MOCK_MINIMUM_FOR_FORECAST
    calibration.update(
        {
            "can_inform_forecast": can_inform,
            "latest_observed_score": round(eligible_scores[-1], 2),
            "recent_weighted_score": round(weighted_score, 2),
            "recent_window_count": len(recent_scores),
            "effective_sample_size": round(effective_sample_size, 2),
            "lower_80": round(max(minimum_score, weighted_score - half_width_80), 2),
            "upper_80": round(min(maximum_score, weighted_score + half_width_80), 2),
            "blend_weight": round(_full_mock_blend_weight(sample_size), 2),
        }
    )
    return calibration


def learner_timezone(learner: Any) -> ZoneInfo:
    try:
        return ZoneInfo(str(learner.timezone))
    except ZoneInfoNotFoundError:
        # Persisted values are validated by accounts.Learner; this protects legacy rows.
        return ZoneInfo("Asia/Kolkata")


def learner_local_date(learner: Any, value: datetime | None = None) -> date:
    return timezone.localdate(value or timezone.now(), timezone=learner_timezone(learner))


def _end_of_learner_day(learner: Any, learning_date: date) -> datetime:
    return timezone.make_aware(
        datetime.combine(learning_date + timedelta(days=1), time.min),
        learner_timezone(learner),
    )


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


def require_current_blueprint(exam_cycle: ExamCycle) -> ExamBlueprint:
    blueprint = current_blueprint(exam_cycle)
    if blueprint is None:
        raise ExamConfigurationUnavailable(
            "A current published exam blueprint is required for learner planning."
        )
    return blueprint


def current_weightage_profile(exam_cycle: ExamCycle) -> WeightageProfile | None:
    blueprint = current_blueprint(exam_cycle)
    if blueprint is None:
        return None
    return (
        blueprint.weightage_profiles.filter(is_current=True, is_published=True)
        .order_by("-version", "-created_at")
        .first()
    )


def targeting_capacity(
    learner: Any,
    exam_cycle: ExamCycle,
    concept_ids: list[Any] | tuple[Any, ...],
    *,
    question_count: int,
    exact_targeting: bool = False,
) -> TargetingCapacity:
    """Project exact-focus and transfer capacity against the learner's serving history.

    This is a usability preflight, not an authorization boundary. Assembly repeats all
    governance and freshness checks transactionally. A thin exact pool is no longer a
    dead-end: the status discloses when domain, subject, or broad transfer items will carry
    the remaining assessment. Only an empty governed catalogue or an invalid request blocks.
    """

    from assessments.models import AttemptAnswer

    requested_ids = tuple(sorted({str(value) for value in concept_ids}))
    if not requested_ids:
        return TargetingCapacity(
            requested_concept_ids=(),
            question_count=question_count,
            target_focus_required=0,
            target_minimum_per_concept=0,
            fresh_target_item_count=0,
            fresh_transfer_item_count=0,
            fresh_sentinel_item_count=0,
            fresh_item_counts={},
            recurring_wrong_counts={},
            is_sufficient=True,
            status="NOT_REQUESTED",
        )

    concepts = list(
        Concept.objects.filter(
            pk__in=requested_ids,
            topic__subject__exam_family=exam_cycle.exam_family,
            is_current=True,
            is_active=True,
            topic__is_current=True,
            topic__is_active=True,
            topic__subject__is_current=True,
            topic__subject__is_active=True,
        ).values_list("pk", "topic__subject_id")
    )
    valid_ids = {str(concept_id) for concept_id, _subject_id in concepts}
    if valid_ids != set(requested_ids):
        return TargetingCapacity(
            requested_concept_ids=requested_ids,
            question_count=question_count,
            target_focus_required=question_count,
            target_minimum_per_concept=0,
            fresh_target_item_count=0,
            fresh_transfer_item_count=0,
            fresh_sentinel_item_count=0,
            fresh_item_counts={concept_id: 0 for concept_id in requested_ids},
            recurring_wrong_counts={concept_id: 0 for concept_id in requested_ids},
            is_sufficient=False,
            status="INVALID_TARGET_CONCEPT",
        )

    exposed_versions = AttemptAnswer.objects.filter(
        attempt__learner=learner,
        first_seen_at__isnull=False,
    ).values_list("form_item__item_version_id", flat=True)
    fresh_pool = assessment_item_versions().exclude(pk__in=exposed_versions)
    target_rows = (
        fresh_pool.filter(
            concept_links__role="PRIMARY",
            concept_links__concept_id__in=requested_ids,
        )
        .values("concept_links__concept_id")
        .annotate(item_count=Count("pk", distinct=True))
    )
    fresh_item_counts = {concept_id: 0 for concept_id in requested_ids}
    for row in target_rows:
        fresh_item_counts[str(row["concept_links__concept_id"])] = int(row["item_count"])

    weak_subject_ids = {subject_id for _concept_id, subject_id in concepts}
    governed_fresh_pool = fresh_pool.filter(
        concept_links__role="PRIMARY",
        concept_links__concept__topic__subject__exam_family=exam_cycle.exam_family,
        concept_links__concept__is_current=True,
        concept_links__concept__is_active=True,
        concept_links__concept__topic__is_current=True,
        concept_links__concept__topic__is_active=True,
        concept_links__concept__topic__subject__is_current=True,
        concept_links__concept__topic__subject__is_active=True,
    )
    transfer_count = (
        governed_fresh_pool.filter(
            concept_links__concept__topic__subject_id__in=weak_subject_ids,
        )
        .exclude(concept_links__concept_id__in=requested_ids)
        .distinct()
        .count()
    )
    sentinel_count = (
        governed_fresh_pool.exclude(concept_links__concept__topic__subject_id__in=weak_subject_ids)
        .distinct()
        .count()
    )
    wrong_rows = (
        AttemptAnswer.objects.filter(
            attempt__learner=learner,
            is_correct=False,
            form_item__item_version__concept_links__role="PRIMARY",
            form_item__item_version__concept_links__concept_id__in=requested_ids,
        )
        .values("form_item__item_version__concept_links__concept_id")
        .annotate(wrong_count=Count("pk", distinct=True))
    )
    recurring_wrong_counts = {concept_id: 0 for concept_id in requested_ids}
    for row in wrong_rows:
        recurring_wrong_counts[str(row["form_item__item_version__concept_links__concept_id"])] = (
            int(row["wrong_count"])
        )
    base_per_concept_cap = 2 if exact_targeting else 3
    exact_capacity = sum(
        1 if recurring_wrong_counts[concept_id] >= 3 else base_per_concept_cap
        for concept_id in requested_ids
    )
    focus_required = min(
        question_count,
        max(len(requested_ids), math.ceil(question_count * 0.4)),
        exact_capacity,
    )
    target_count = len(requested_ids)
    minimum_per_concept = 1 if target_count else 0
    fresh_target_count = sum(fresh_item_counts.values())
    eligible_catalog_count = (
        assessment_item_versions()
        .filter(
            concept_links__role="PRIMARY",
            concept_links__concept__topic__subject__exam_family=exam_cycle.exam_family,
            concept_links__concept__is_current=True,
            concept_links__concept__is_active=True,
            concept_links__concept__topic__is_current=True,
            concept_links__concept__topic__is_active=True,
            concept_links__concept__topic__subject__is_current=True,
            concept_links__concept__topic__subject__is_active=True,
        )
        .distinct()
        .count()
    )
    exact_ready = fresh_target_count >= focus_required and all(
        count >= minimum_per_concept for count in fresh_item_counts.values()
    )
    if target_count > question_count:
        status = "TOO_MANY_TARGETS_FOR_FORM"
    elif eligible_catalog_count == 0:
        status = "NO_ELIGIBLE_CATALOG_ITEMS"
    elif exact_ready:
        status = "READY_EXACT_FOCUS"
    else:
        status = "READY_WITH_TRANSFER"
    return TargetingCapacity(
        requested_concept_ids=requested_ids,
        question_count=question_count,
        target_focus_required=focus_required,
        target_minimum_per_concept=minimum_per_concept,
        fresh_target_item_count=fresh_target_count,
        fresh_transfer_item_count=transfer_count,
        fresh_sentinel_item_count=sentinel_count,
        fresh_item_counts=fresh_item_counts,
        recurring_wrong_counts=recurring_wrong_counts,
        is_sufficient=status in {"READY_EXACT_FOCUS", "READY_WITH_TRANSFER"},
        status=status,
    )


def baseline_calibration_status(learner: Any, exam_cycle: ExamCycle) -> dict[str, Any]:
    """Describe broad baseline progress without turning one short test into mastery.

    The production NEET-PG policy requires a meaningful answer sample and every current
    subject to be represented before the broad baseline is called established. Exact
    concept weaknesses keep their stricter, separate evidence threshold.
    """

    from assessments.models import Attempt, AttemptAnswer

    blueprint = require_current_blueprint(exam_cycle)
    profile = current_weightage_profile(exam_cycle)
    subjects = list(
        Subject.objects.filter(
            exam_family=exam_cycle.exam_family,
            is_current=True,
            is_active=True,
        ).order_by("display_order", "name")
    )
    evidence = _independent_evidence(learner).filter(
        concept__topic__subject__exam_family=exam_cycle.exam_family,
        concept__is_current=True,
        concept__is_active=True,
        concept__topic__is_current=True,
        concept__topic__is_active=True,
        concept__topic__subject__is_current=True,
        concept__topic__subject__is_active=True,
    )
    subject_evidence = {
        row["concept__topic__subject_id"]: {
            "answer_count": int(row["answer_count"]),
            "assessment_count": int(row["assessment_count"]),
        }
        for row in evidence.values("concept__topic__subject_id").annotate(
            answer_count=Count("id"),
            assessment_count=Count(
                "attempt_id_snapshot",
                distinct=True,
                filter=Q(attempt_id_snapshot__isnull=False),
            ),
        )
    }
    answer_count = evidence.count()
    evidence_assessment_count = (
        evidence.exclude(attempt_id_snapshot=None).values("attempt_id_snapshot").distinct().count()
    )
    completed_assessment_count = Attempt.objects.filter(
        learner=learner,
        status=Attempt.Status.COMPLETED,
        test_form__exam_cycle__exam_family=exam_cycle.exam_family,
    ).count()
    assessment_count = max(evidence_assessment_count, completed_assessment_count)
    summaries = independent_evidence_summaries(
        learner,
        list(evidence.order_by().values_list("concept_id", flat=True).distinct()),
    )
    established_concept_count = sum(
        _summary_meets_adaptive_threshold(summary) for summary in summaries.values()
    )

    current_concept_ids = list(
        Concept.objects.filter(
            topic__subject__exam_family=exam_cycle.exam_family,
            is_current=True,
            is_active=True,
            topic__is_current=True,
            topic__is_active=True,
            topic__subject__is_current=True,
            topic__subject__is_active=True,
        ).values_list("pk", flat=True)
    )
    catalog_rows = (
        assessment_item_versions()
        .filter(
            concept_links__role="PRIMARY",
            concept_links__concept_id__in=current_concept_ids,
        )
        .values("concept_links__concept_id")
        .annotate(item_count=Count("pk", distinct=True))
    )
    catalog_counts = {
        row["concept_links__concept_id"]: int(row["item_count"]) for row in catalog_rows
    }
    exposed_versions = AttemptAnswer.objects.filter(
        attempt__learner=learner,
        first_seen_at__isnull=False,
    ).values_list("form_item__item_version_id", flat=True)
    fresh_rows = (
        assessment_item_versions()
        .exclude(pk__in=exposed_versions)
        .filter(
            concept_links__role="PRIMARY",
            concept_links__concept_id__in=current_concept_ids,
        )
        .values("concept_links__concept_id")
        .annotate(item_count=Count("pk", distinct=True))
    )
    fresh_counts = {row["concept_links__concept_id"]: int(row["item_count"]) for row in fresh_rows}
    minimum_concept_evidence, minimum_concept_attempts = _adaptive_target_minimums()
    capable_concept_count = sum(
        catalog_counts.get(concept_id, 0) >= minimum_concept_evidence
        for concept_id in current_concept_ids
    )
    if not any(catalog_counts.values()):
        capacity_status = "NO_ELIGIBLE_ITEMS"
    elif not capable_concept_count:
        capacity_status = "THRESHOLD_UNREACHABLE"
    elif capable_concept_count < len(current_concept_ids):
        capacity_status = "PARTIAL_CAPACITY"
    else:
        capacity_status = "READY"

    full_scale_neetpg = blueprint.total_questions >= 180 and len(subjects) >= 19
    configured_minimum_answers = max(
        1,
        int(getattr(settings, "BASELINE_MIN_INDEPENDENT_ANSWERS", 60)),
    )
    minimum_answers = (
        configured_minimum_answers if full_scale_neetpg else min(3, blueprint.total_questions)
    )
    minimum_assessments = max(
        2,
        int(getattr(settings, "BASELINE_MIN_COMPLETED_ASSESSMENTS", 2)),
    )
    minimum_subjects = len(subjects) if full_scale_neetpg else min(1, len(subjects))
    sampled_subject_count = sum(subject.pk in subject_evidence for subject in subjects)
    is_baseline_ready = (
        answer_count >= minimum_answers
        and assessment_count >= minimum_assessments
        and sampled_subject_count >= minimum_subjects
    )
    if answer_count == 0:
        phase = "PATHFINDER"
    elif not is_baseline_ready:
        phase = "CALIBRATING"
    elif established_concept_count:
        phase = "PERSONALIZED"
    else:
        phase = "BASELINE_ESTABLISHED"

    weights = (
        {entry.subject_id: entry for entry in profile.entries.select_related("subject").all()}
        if profile
        else {}
    )
    total_expected_questions = (
        sum(float(entry.expected_questions) for entry in weights.values())
        if weights
        else float(blueprint.total_questions)
    )
    sampled_expected_questions = sum(
        float(weights[subject.pk].expected_questions)
        for subject in subjects
        if subject.pk in subject_evidence and subject.pk in weights
    )
    subject_rows = []
    for subject in subjects:
        entry = weights.get(subject.pk)
        observed = subject_evidence.get(subject.pk, {"answer_count": 0, "assessment_count": 0})
        expected_questions = float(entry.expected_questions) if entry else None
        subject_rows.append(
            {
                "subject_id": str(subject.pk),
                "subject": subject.name,
                "expected_questions": expected_questions,
                "expected_marks": float(entry.expected_marks) if entry else None,
                "paper_share": (
                    round(expected_questions / max(total_expected_questions, 1.0), 4)
                    if expected_questions is not None
                    else None
                ),
                "independent_answers": observed["answer_count"],
                "assessment_count": observed["assessment_count"],
                "sampled": observed["answer_count"] > 0,
            }
        )
    subject_rows.sort(
        key=lambda row: (
            -(row["expected_questions"] or 0),
            row["subject"],
        )
    )
    return {
        "phase": phase,
        "is_baseline_ready": is_baseline_ready,
        "independent_answers": answer_count,
        "minimum_independent_answers": minimum_answers,
        "completed_assessments": assessment_count,
        "minimum_completed_assessments": minimum_assessments,
        "subjects_sampled": sampled_subject_count,
        "subjects_total": len(subjects),
        "minimum_subjects": minimum_subjects,
        "weighted_subject_coverage": (
            round(sampled_expected_questions / max(total_expected_questions, 1.0), 4)
            if weights
            else round(sampled_subject_count / max(len(subjects), 1), 4)
        ),
        "established_concepts": established_concept_count,
        "personalization_capacity": {
            "status": capacity_status,
            "minimum_distinct_items_per_concept": minimum_concept_evidence,
            "minimum_distinct_assessments_per_concept": minimum_concept_attempts,
            "concepts_total": len(current_concept_ids),
            "concepts_with_sufficient_catalog_items": capable_concept_count,
            "concepts_with_fresh_items": sum(
                fresh_counts.get(concept_id, 0) > 0 for concept_id in current_concept_ids
            ),
            "minimum_catalog_items_per_concept": (
                min(catalog_counts.get(concept_id, 0) for concept_id in current_concept_ids)
                if current_concept_ids
                else 0
            ),
            "maximum_catalog_items_per_concept": (
                max(catalog_counts.get(concept_id, 0) for concept_id in current_concept_ids)
                if current_concept_ids
                else 0
            ),
            "catalog_coverage": round(capable_concept_count / max(len(current_concept_ids), 1), 4),
            "catalog_ready_for_all_concepts": (
                bool(current_concept_ids) and capable_concept_count == len(current_concept_ids)
            ),
            "disclosure": (
                "Capacity counts distinct currently eligible item versions; it does not claim "
                "learner mastery. Exact-concept weakness requires independent evidence across "
                "assessments and is not inferred when the catalog cannot meet that threshold."
            ),
        },
        "weightage": {
            "profile_name": profile.name if profile else None,
            "provenance": profile.provenance if profile else None,
            "confidence": profile.confidence if profile else None,
            "is_official": profile.is_official if profile else False,
            "total_questions": blueprint.total_questions,
            "disclaimer": profile.disclaimer if profile else None,
        },
        "subjects": subject_rows,
        "disclosure": (
            "Sampled means at least one valid, unassisted answer; it is not a mastery claim. "
            "Personalized weak-area claims require repeated evidence across assessments."
        ),
    }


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

    learning_date = learner_local_date(state.learner, now)
    priority_date = learner_local_date(state.learner, state.priority_started_at)
    days = max(0, (learning_date - priority_date).days)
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


def _adaptive_target_minimums() -> tuple[int, int]:
    """Return conservative independent-evidence floors for weak-area claims."""

    minimum_evidence = max(
        3,
        int(getattr(settings, "ADAPTIVE_TARGET_MIN_EVIDENCE", 3)),
    )
    minimum_attempts = max(
        2,
        int(getattr(settings, "ADAPTIVE_TARGET_MIN_ATTEMPTS", 2)),
    )
    return minimum_evidence, minimum_attempts


def _summary_meets_adaptive_threshold(summary: IndependentEvidenceSummary) -> bool:
    minimum_evidence, minimum_attempts = _adaptive_target_minimums()
    return (
        summary.evidence_count >= minimum_evidence
        and summary.distinct_attempt_count >= minimum_attempts
    )


def summary_supports_weak_targeting(summary: IndependentEvidenceSummary) -> bool:
    """Return whether independent evidence can defensibly support a weak-area label."""

    return _summary_meets_adaptive_threshold(summary) and summary.mastery_mean < 0.75


def _active_deprioritized_concept_ids(learner: Any, exam_cycle: ExamCycle) -> set[Any]:
    return set(
        StagnationDecision.objects.filter(
            learner=learner,
            exam_cycle=exam_cycle,
            action=StagnationAction.DEPRIORITIZE,
            active=True,
            user_overridden=False,
            concept_id__isnull=False,
        ).values_list("concept_id", flat=True)
    )


def adaptive_target_is_eligible(
    learner: Any,
    exam_cycle: ExamCycle,
    concept_id: Any,
) -> bool:
    """Revalidate that a concept can support a current server-owned weak-area claim."""

    state = _active_states(learner, exam_cycle).filter(concept_id=concept_id).first()
    if state is None or state.status == MasteryStatus.DEPRIORITIZED:
        return False
    if concept_id in _active_deprioritized_concept_ids(learner, exam_cycle):
        return False
    summary = independent_evidence_summary(learner, state.concept)
    return summary_supports_weak_targeting(summary)


def ranked_adaptive_targets(
    learner: Any,
    exam_cycle: ExamCycle,
    *,
    limit: int = 3,
    weightage_profile: WeightageProfile | None = None,
) -> list[AdaptiveTarget]:
    """Rank one evidenced concept per subject for server-owned assessment targeting.

    Assisted, omitted, invalid, and cross-family evidence is excluded by the independent
    evidence summary and active-state scope. A weak-area claim additionally requires at
    least three independent answers across at least two attempts. Editorial weightage
    affects priority but is retained as an estimate rather than treated as an official
    allocation. Deprioritized concepts remain eligible only for explicit sentinel checks.
    """

    if limit < 1:
        return []
    states = list(_active_states(learner, exam_cycle))
    summaries = independent_evidence_summaries(
        learner,
        [state.concept_id for state in states],
    )
    deprioritized_concept_ids = _active_deprioritized_concept_ids(learner, exam_cycle)
    blueprint = current_blueprint(exam_cycle)
    if blueprint is None:
        return []
    profile = weightage_profile or current_weightage_profile(exam_cycle)
    expected_by_subject = (
        {entry.subject_id: float(entry.expected_questions) for entry in profile.entries.all()}
        if profile
        else {}
    )
    total_questions = blueprint.total_questions
    candidates: list[AdaptiveTarget] = []
    for state in states:
        summary = summaries.get(state.concept_id)
        if summary is None or not summary_supports_weak_targeting(summary):
            continue
        if (
            state.status == MasteryStatus.DEPRIORITIZED
            or state.concept_id in deprioritized_concept_ids
        ):
            continue
        subject_id = state.concept.topic.subject_id
        expected_questions = expected_by_subject.get(subject_id, 1.0)
        candidates.append(
            AdaptiveTarget(
                subject_id=subject_id,
                concept_id=state.concept_id,
                domain_id=state.concept.topic.domain_id,
                priority_score=_priority_score(
                    summary,
                    expected_questions,
                    total_questions,
                ),
                mastery_mean=summary.mastery_mean,
                evidence_count=summary.evidence_count,
                expected_questions=expected_questions,
            )
        )
    candidates.sort(
        key=lambda target: (
            -target.priority_score,
            target.mastery_mean,
            -target.expected_questions,
            str(target.concept_id),
        )
    )
    selected: list[AdaptiveTarget] = []
    selected_subjects: set[Any] = set()
    for target in candidates:
        if target.subject_id in selected_subjects:
            continue
        selected.append(target)
        selected_subjects.add(target.subject_id)
        if len(selected) == limit:
            break
    return selected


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


PLANNER_POLICY_VERSION = "planner-v4-review-rotation"

_MISTAKE_REVIEW_ROTATION_THRESHOLD = 2
_MISTAKE_REVIEW_REPEAT_WINDOW = timedelta(days=2)
MISTAKE_REVIEW_RESURFACE_INTERVAL = timedelta(days=2)


_ACTIVITY_STAGE_PRIORITY: dict[str, int] = {
    ActivityType.PATHFINDER: 10,
    ActivityType.STRATEGY_ADVISORY: 20,
    ActivityType.LESSON: 30,
    ActivityType.GUIDED_PRACTICE: 40,
    ActivityType.DUE_REVIEW: 50,
    ActivityType.REMEDIATION_CHECK: 60,
    ActivityType.TARGETED_TEST: 70,
    ActivityType.SENTINEL_TEST: 80,
    ActivityType.MIXED_TEST: 90,
    ActivityType.FULL_MOCK: 100,
    ActivityType.REST: 110,
}


def _activity_schedule_key(activity: dict[str, Any]) -> tuple[int, int, str]:
    """Sort same-day work in an explicit pedagogical sequence.

    Due mistake retests remain the first action because they are already scheduled
    retrieval obligations. New remediation then moves from instruction through
    guided work to independent measurement instead of relying on alphabetical enum
    values.
    """

    metadata = activity.get("metadata") or {}
    priority = (
        0
        if metadata.get("mistake_retest")
        else _ACTIVITY_STAGE_PRIORITY.get(activity["type"], 1_000)
    )
    return int(activity["day"]), priority, str(activity["type"])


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
                due_at__lte=now,
            ).exists()
        ):
            # Mistake entries are re-dated whenever a new error is recorded. A
            # superseded plan's pending card must not bypass that current spacing
            # obligation merely because the entry remains unresolved.
            continue
        stage = _CONCEPT_STAGE_RANK.get(activity.activity_type)
        if stage and activity.concept_id and stage <= completed_stage.get(activity.concept_id, 0):
            continue
        scheduled_date = learner_local_date(plan.learner, activity.scheduled_for)
        learning_date = learner_local_date(plan.learner, now)
        metadata = dict(activity.metadata or {})
        base_rationale = metadata.pop("base_rationale", activity.rationale)
        metadata.pop("behavior_adjustment", None)
        metadata.pop(PLAN_BEHAVIOR_SNAPSHOT_METADATA_KEY, None)
        preserved.append(
            {
                "day": max(0, (scheduled_date - learning_date).days),
                "type": activity.activity_type,
                "minutes": activity.expected_minutes,
                "subject": activity.subject,
                "concept": activity.concept,
                "resource": activity.resource,
                "rationale": base_rationale,
                "metadata": {
                    **metadata,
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
    metadata = activity.get("metadata") or {}
    effective_type = metadata.get("original_activity_type", activity["type"])
    return (
        effective_type,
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
        behavior_adjustment = activity["metadata"].get("behavior_adjustment")
        behavior_reasons = (
            behavior_adjustment.get("reasons", []) if isinstance(behavior_adjustment, dict) else []
        )
        behavior_suffix = " " + " ".join(behavior_reasons) if behavior_reasons else ""
        activity.update(
            {
                "type": ActivityType.STRATEGY_ADVISORY,
                "minutes": min(3, daily_cap),
                "rationale": (
                    f"{ActivityType(original_type).label} needs about {original_minutes} uninterrupted minutes, "
                    f"which exceeds your {daily_cap}-minute daily cap. It was not auto-scheduled; "
                    "increase the cap for that day or launch the full mock/on-demand test "
                    f"separately.{behavior_suffix}"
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


def _apply_behavior_adjustments(
    activity: dict[str, Any],
    *,
    behavior: LearnerBehaviorSnapshot,
    evidence_qualified_concept_ids: set[Any],
) -> dict[str, Any]:
    """Freeze the exact pilot behavior that changed one recommendation rationale."""

    adjusted = {**activity, "metadata": dict(activity.get("metadata", {}))}
    base_rationale = str(adjusted["metadata"].get("base_rationale") or adjusted["rationale"])
    concept = _activity_concept(adjusted)
    concept_id = getattr(concept, "pk", None)
    changes = behavior.activity_adjustments(
        activity_type=adjusted["type"],
        concept_id=concept_id,
        concept_is_evidence_qualified=concept_id in evidence_qualified_concept_ids,
    )
    adjusted["metadata"]["base_rationale"] = base_rationale
    if changes:
        adjusted["metadata"]["behavior_adjustment"] = {
            "policy_version": behavior.public_snapshot()["policy_version"],
            "codes": [change["code"] for change in changes],
            "reasons": [change["reason"] for change in changes],
        }
        adjusted["rationale"] = " ".join(
            [base_rationale, *(change["reason"] for change in changes)]
        )
    else:
        adjusted["metadata"].pop("behavior_adjustment", None)
        adjusted["rationale"] = base_rationale
    return adjusted


def _due_mistake_activities(
    learner: Any,
    exam_cycle: ExamCycle,
    *,
    now: datetime,
) -> list[dict[str, Any]]:
    eligible_version_ids = assessment_item_versions().order_by().values("pk")
    entries = list(
        MistakeEntry.objects.filter(
            learner=learner,
            status__in={MistakeStatus.OPEN, MistakeStatus.RETEST_DUE},
            due_at__lte=now,
            item_version_id__in=eligible_version_ids,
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
        recent_events = []
        seen_activity_ids: set[Any] = set()
        event_rows = (
            PlanActivityEvent.objects.filter(
                activity__plan__learner=learner,
                activity__plan__exam_cycle=exam_cycle,
                activity__activity_type=ActivityType.DUE_REVIEW,
                activity__concept=bucket["concept"],
                event_type__in={"ASSESSMENT_COMPLETED", "ASSESSMENT_ABANDONED"},
                occurred_at__gte=now - _MISTAKE_REVIEW_REPEAT_WINDOW,
            )
            .select_related("activity")
            .order_by("-occurred_at", "-created_at")
        )
        for event in event_rows:
            if event.activity_id in seen_activity_ids:
                continue
            if not (event.activity.metadata or {}).get("mistake_retest"):
                continue
            seen_activity_ids.add(event.activity_id)
            recent_events.append(event)
            if len(recent_events) == _MISTAKE_REVIEW_ROTATION_THRESHOLD:
                break

        resurface_at = None
        resurface_date = None
        deferred_for_variety = False
        review_day = rank
        if len(recent_events) >= _MISTAKE_REVIEW_ROTATION_THRESHOLD:
            resurface_at = recent_events[0].occurred_at + MISTAKE_REVIEW_RESURFACE_INTERVAL
            deferred_for_variety = resurface_at > now
            if deferred_for_variety:
                resurface_date = learner_local_date(learner, resurface_at)
                learning_date = learner_local_date(learner, now)
                review_day = max(rank, 1, (resurface_date - learning_date).days)

        rationale = (
            "This unresolved mistake remains queued for spaced resurfacing after a short "
            "transfer-and-variety interval."
            if deferred_for_variety
            else (
                f"Retest {len(mistake_entries)} due mistake"
                f"{'s' if len(mistake_entries) != 1 else ''} with fresh, independent questions."
            )
        )
        activities.append(
            {
                "day": review_day,
                "type": ActivityType.DUE_REVIEW,
                "minutes": 8,
                "concept": bucket["concept"],
                "subject": bucket["subject"],
                "rationale": rationale,
                "metadata": {
                    "mistake_retest": True,
                    "mistake_entry_ids": [str(entry.pk) for entry in mistake_entries],
                    "mistake_due_epochs": {
                        str(entry.pk): entry.due_at.isoformat() for entry in mistake_entries
                    },
                    "mistake_count": len(mistake_entries),
                    "earliest_due_at": bucket["earliest_due_at"].isoformat(),
                    "retest_url": (f"/api/v1/me/mistake-notebook/{primary_entry.pk}/retest/"),
                    "evidence_policy": "fresh_unassisted_attempted_answers",
                    "manual_mastery_override": False,
                    "review_rotation": {
                        "policy_version": "mistake-review-rotation-v1",
                        "threshold": _MISTAKE_REVIEW_ROTATION_THRESHOLD,
                        "recent_attempt_count": len(recent_events),
                        "deferred_for_variety": deferred_for_variety,
                        "resurface_at": resurface_at.isoformat() if resurface_at else None,
                        "resurface_learning_date": (
                            resurface_date.isoformat() if resurface_date else None
                        ),
                        "rotation_outcome": (
                            "DEFERRED_FOR_VARIETY"
                            if deferred_for_variety
                            else ("RESURFACE_NOW" if resurface_at else "NOT_TRIGGERED")
                        ),
                    },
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
    for raw in sorted(activities, key=_activity_schedule_key):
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
    blueprint = require_current_blueprint(exam_cycle)
    learning_date = learner_local_date(learner, now)
    exam_date = learner_local_date(learner, exam_cycle.starts_at)
    days_to_exam = max(1, (exam_date - learning_date).days)
    horizon_days = min(horizon_days, days_to_exam)
    current_plan = (
        StudyPlan.objects.select_for_update()
        .filter(learner=learner, status=StudyPlanStatus.ACTIVE)
        .first()
    )
    if current_plan is not None and _plan_has_in_flight_work(current_plan):
        return current_plan

    completed_stage = _completed_stage_by_concept(learner, exam_cycle)
    preserved = (
        []
        if current_plan is not None and current_plan.policy_version != PLANNER_POLICY_VERSION
        else _preserve_pending_activities(
            current_plan,
            now=now,
            completed_stage=completed_stage,
        )
    )
    if current_plan is not None:
        current_plan.status = StudyPlanStatus.SUPERSEDED
        current_plan.save(update_fields=["status", "updated_at"])
    evaluate_stagnation_for_learner(learner, exam_cycle)
    behavior = aggregate_learner_behavior(learner, exam_cycle, now=now)

    profile = current_weightage_profile(exam_cycle)
    weight_by_subject: dict[Any, WeightageEntry] = {}
    if profile:
        weight_by_subject = {entry.subject_id: entry for entry in profile.entries.all()}

    total_questions = blueprint.total_questions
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
        score = _priority_score(summary, expected, total_questions) * behavior.priority_multiplier(
            state.concept_id
        )
        scored.append((score, state, weight, summary))
    scored.sort(key=lambda row: row[0], reverse=True)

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
    deprioritized_concept_ids.update(
        state.concept_id for state in states if state.status == MasteryStatus.DEPRIORITIZED
    )
    measured_scored = [row for row in scored if _summary_meets_adaptive_threshold(row[3])]
    has_independent_evidence = (
        _independent_evidence(learner)
        .filter(
            concept__topic__subject__exam_family=exam_cycle.exam_family,
        )
        .exists()
    )
    calibration = baseline_calibration_status(learner, exam_cycle)
    eligible_scored = [
        row
        for row in measured_scored
        if calibration["is_baseline_ready"]
        and row[3].mastery_mean < 0.75
        and row[1].status != MasteryStatus.DEPRIORITIZED
        and row[1].concept_id not in deprioritized_concept_ids
    ]
    minimum_evidence, minimum_attempts = _adaptive_target_minimums()

    weakness_snapshot = [
        {
            "concept_id": str(state.concept_id),
            "concept": state.concept.name,
            "subject": state.concept.topic.subject.name,
            "mastery": round(summary.mastery_mean, 4),
            "uncertainty": round(math.sqrt(summary.mastery_variance), 4),
            "evidence_count": summary.evidence_count,
            "distinct_attempt_count": summary.distinct_attempt_count,
            "minimum_evidence_required": minimum_evidence,
            "minimum_attempts_required": minimum_attempts,
            "measurement_basis": "valid_unassisted_attempted_answers",
            "status": state.status,
            "priority_score": round(score, 6),
            "expected_questions": float(weight.expected_questions) if weight else None,
            "weightage_provenance": profile.provenance if profile else None,
        }
        for score, state, weight, summary in eligible_scored[:10]
    ]

    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=exam_cycle,
        starts_on=learning_date,
        ends_on=learning_date + timedelta(days=horizon_days - 1),
        target_minutes_per_day=behavior.effective_daily_minutes,
        weakness_snapshot=weakness_snapshot,
        policy_version=PLANNER_POLICY_VERSION,
        rationale=(
            "The Pathfinder is a staged baseline, not a one-test diagnosis. "
            f"This plan prioritizes gaps supported by at least {minimum_evidence} fresh, "
            f"unassisted answers across at least {minimum_attempts} attempts, then considers "
            "estimated exam relevance, uncertainty, retention, and time cost. Weightage is "
            "editorial unless explicitly marked official."
            + (
                " Pilot behavior adjustments: " + " ".join(behavior.applied_adjustments())
                if behavior.applied_adjustments()
                else (
                    " No pilot behavior change was applied because the conservative activity, "
                    "answer, confidence, or post-lesson sample floors were not met."
                )
            )
        ),
    )

    activities: list[dict[str, Any]] = _due_mistake_activities(
        learner,
        exam_cycle,
        now=now,
    )
    rotating_concept_ids = {
        getattr(_activity_concept(activity), "pk", None)
        for activity in activities
        if (activity.get("metadata", {}).get("review_rotation") or {}).get("deferred_for_variety")
    }
    rotating_concept_ids.discard(None)
    if rotating_concept_ids:
        activities.append(
            {
                "day": 0,
                "type": ActivityType.MIXED_TEST,
                "minutes": 20,
                "rationale": (
                    "Switch to broad transfer and surprise coverage now because repeated "
                    "same-topic review can inflate familiarity without proving generalization. "
                    "The unresolved mistake remains scheduled for spaced resurfacing."
                ),
                "metadata": {
                    "mistake_review_rotation": True,
                    "rotated_concept_ids": sorted(map(str, rotating_concept_ids)),
                    "selection_intent": "transfer_and_surprise",
                },
            }
        )
    activities.extend(preserved)
    if has_independent_evidence:
        # A completed assessment is durable evidence that onboarding happened. Never carry a
        # stale pending Pathfinder from an older plan into the post-diagnostic plan.
        activities = [
            activity for activity in activities if activity["type"] != ActivityType.PATHFINDER
        ]
    eligible_concept_ids = {row[1].concept_id for row in eligible_scored}
    activities = [
        activity
        for activity in activities
        if not (
            _is_intensive_remediation_activity(activity)
            and (
                getattr(_activity_concept(activity), "pk", None) in deprioritized_concept_ids
                or (
                    not activity.get("metadata", {}).get("mistake_retest")
                    and getattr(_activity_concept(activity), "pk", None) not in eligible_concept_ids
                )
            )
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

    if not has_independent_evidence:
        activities.append(
            {
                "day": 0,
                "type": ActivityType.PATHFINDER,
                "minutes": 10,
                "rationale": "Complete the initial readiness scan so the plan can use demonstrated evidence.",
            }
        )
    elif not calibration["is_baseline_ready"] or not measured_scored:
        if not calibration["is_baseline_ready"]:
            calibration_rationale = (
                "Continue the staged Pathfinder baseline: "
                f"{calibration['independent_answers']} of "
                f"{calibration['minimum_independent_answers']} independent answers and "
                f"{calibration['subjects_sampled']} of {calibration['minimum_subjects']} "
                "required subjects are currently sampled."
            )
        else:
            calibration_rationale = (
                "The broad baseline is established, but no exact concept yet has enough "
                "distinct repeated evidence for a weak-area claim. Continue measurement "
                "without inventing a personalized weakness."
            )
        activities.extend(
            [
                {
                    "day": 0,
                    "type": ActivityType.MIXED_TEST,
                    "minutes": 25,
                    "rationale": calibration_rationale,
                    "metadata": {
                        "calibration_only": True,
                        "calibration_phase": calibration["phase"],
                        "independent_answers": calibration["independent_answers"],
                        "minimum_independent_answers": calibration["minimum_independent_answers"],
                        "subjects_sampled": calibration["subjects_sampled"],
                        "minimum_subjects": calibration["minimum_subjects"],
                        "minimum_evidence_required": minimum_evidence,
                        "minimum_attempts_required": minimum_attempts,
                    },
                },
                {
                    "day": horizon_days - 1,
                    "type": ActivityType.FULL_MOCK,
                    "minutes": blueprint.duration_minutes,
                    "rationale": (
                        "A fixed full mock supplies broad readiness and pacing evidence. It "
                        "remains available anytime."
                    ),
                },
            ]
        )
    else:
        selected = eligible_scored[:3]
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
                            **(
                                {
                                    LOCAL_DRAFT_LESSON_KIND_METADATA_KEY: (
                                        LOCAL_DRAFT_LESSON_CANDIDATE_KIND
                                    )
                                }
                                if resource is None
                                else {}
                            ),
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
                "minutes": blueprint.duration_minutes,
                "rationale": "A fixed full mock provides comparable readiness and pacing evidence. It remains available anytime.",
            }
        )

    if rotating_concept_ids:
        activities = [
            activity
            for activity in activities
            if not (
                getattr(_activity_concept(activity), "pk", None) in rotating_concept_ids
                and _is_intensive_remediation_activity(activity)
                and not activity.get("metadata", {}).get("mistake_retest")
            )
        ]

    activities = [
        _apply_behavior_adjustments(
            activity,
            behavior=behavior,
            evidence_qualified_concept_ids=eligible_concept_ids,
        )
        for activity in activities
    ]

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
    plan.ends_on = learning_date + timedelta(days=horizon_days - 1)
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

    activities.sort(key=_activity_schedule_key)
    behavior_snapshot = behavior.public_snapshot()
    for sequence, activity in enumerate(activities, start=1):
        activity_state = activity.get("state")
        concept = activity.get("concept") or (activity_state.concept if activity_state else None)
        scheduled_date = learning_date + timedelta(days=activity["day"])
        scheduled_for = timezone.make_aware(
            datetime.combine(scheduled_date, time(hour=6)), learner_timezone(learner)
        )
        metadata = dict(activity.get("metadata", {}))
        if sequence == 1:
            metadata[PLAN_BEHAVIOR_SNAPSHOT_METADATA_KEY] = behavior_snapshot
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
            metadata=metadata,
        )
    return plan


def activity_is_due(
    activity: PlanActivity,
    *,
    on_date: date | None = None,
) -> bool:
    """Return whether an activity is available in the learner's local learning day."""

    effective_date = on_date or learner_local_date(activity.plan.learner)
    return activity.scheduled_for < _end_of_learner_day(activity.plan.learner, effective_date)


def next_pending_activity(
    plan: StudyPlan,
    *,
    on_date: date | None = None,
    for_update: bool = False,
) -> PlanActivity | None:
    """Return in-flight work or the first pending activity due by today.

    In-progress work is always recoverable even if its original schedule is unusual;
    fresh pending work is never surfaced before its scheduled learning day.
    """

    effective_date = on_date or learner_local_date(plan.learner)
    due_before = _end_of_learner_day(plan.learner, effective_date)
    activities = plan.activities.all()
    if for_update:
        activities = activities.select_for_update(of=("self",))
    return (
        activities.filter(
            Q(status=ActivityStatus.IN_PROGRESS)
            | Q(
                status=ActivityStatus.PENDING,
                scheduled_for__lt=due_before,
            )
        )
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


def next_scheduled_activity(
    plan: StudyPlan,
    *,
    after_date: date | None = None,
) -> PlanActivity | None:
    """Return the first future pending activity for truthful no-action responses."""

    effective_date = after_date or learner_local_date(plan.learner)
    future_from = _end_of_learner_day(plan.learner, effective_date)
    return (
        plan.activities.filter(
            status=ActivityStatus.PENDING,
            scheduled_for__gte=future_from,
        )
        .order_by("scheduled_for", "sequence")
        .first()
    )


def create_gated_forecast(learner: Any, exam_cycle: ExamCycle) -> ForecastSnapshot:
    blueprint = current_blueprint(exam_cycle)
    calibration = completed_full_mock_calibration(learner, exam_cycle)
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
    mastery_ready = (
        blueprint is not None
        and coverage >= FORECAST_MINIMUM_CONCEPT_COVERAGE
        and evidence_count >= FORECAST_MINIMUM_INDEPENDENT_EVIDENCE
    )
    mock_ready = blueprint is not None and bool(calibration["can_inform_forecast"])
    ready = mastery_ready or mock_ready
    if blueprint is None:
        note = "Score forecast is locked because no current published exam blueprint is available."
    elif mock_ready and mastery_ready:
        note = (
            "Provisional internal estimate blending broad independent concept evidence with "
            f"{calibration['eligible_mock_count']} eligible completed full mocks. The interval is "
            "conservative and heuristic; this is not an official score, rank prediction, or "
            "population-level psychometric calibration."
        )
    elif mock_ready:
        note = (
            "Provisional internal estimate driven by the recent weighted result from "
            f"{calibration['eligible_mock_count']} eligible completed full mocks. Broad concept "
            "coverage remains limited; this is not an official score, rank prediction, or "
            "population-level psychometric calibration."
        )
    elif mastery_ready:
        note = (
            "Provisional all-items-attempted internal estimate using low-confidence editorial "
            "weightage. Fewer than three eligible full mocks are not blended; this is not an "
            "official score, rank prediction, or calibrated interval."
        )
    else:
        eligible_count = int(calibration["eligible_mock_count"])
        mock_clause = (
            f" {eligible_count} eligible full mock{'s are' if eligible_count != 1 else ' is'} "
            "visible as direct observation only; three are required before mocks can drive a "
            "forecast."
            if eligible_count
            else ""
        )
        note = (
            "Score forecast is locked until broader fresh, unassisted assessment evidence is "
            f"available.{mock_clause}"
        )
    median = None
    lower_50 = upper_50 = lower_80 = upper_80 = None
    if mastery_ready:
        if blueprint is None:
            raise ExamConfigurationUnavailable(
                "Score forecasting requires a current published exam blueprint."
            )
        max_score = float(blueprint.maximum_marks)
        marks_correct = float(blueprint.scoring_policy.marks_correct)
        marks_incorrect = float(blueprint.scoring_policy.marks_incorrect)
        question_count = blueprint.total_questions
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
    if mock_ready:
        if blueprint is None:
            raise ExamConfigurationUnavailable(
                "Score forecasting requires a current published exam blueprint."
            )
        mock_median = float(calibration["recent_weighted_score"])
        mock_lower_80 = float(calibration["lower_80"])
        mock_upper_80 = float(calibration["upper_80"])
        min_score = blueprint.total_questions * min(
            float(blueprint.scoring_policy.marks_correct),
            float(blueprint.scoring_policy.marks_incorrect),
            float(blueprint.scoring_policy.marks_unanswered),
        )
        max_score = float(blueprint.maximum_marks)
        mock_half_80 = max(mock_median - mock_lower_80, mock_upper_80 - mock_median)
        mock_half_50 = mock_half_80 * (0.6745 / 1.2816)
        if mastery_ready and median is not None:
            if lower_50 is None or upper_50 is None or lower_80 is None or upper_80 is None:
                raise ExamConfigurationUnavailable(
                    "Score forecasting could not derive mastery uncertainty bounds."
                )
            blend_weight = float(calibration["blend_weight"])
            mastery_half_50 = max(median - float(lower_50), float(upper_50) - median)
            mastery_half_80 = max(median - float(lower_80), float(upper_80) - median)
            median = (1.0 - blend_weight) * median + blend_weight * mock_median
            half_50 = max(
                max_score * 0.05,
                (1.0 - blend_weight) * mastery_half_50 + blend_weight * mock_half_50,
            )
            half_80 = max(
                max_score * 0.08,
                (1.0 - blend_weight) * mastery_half_80 + blend_weight * mock_half_80,
            )
            calibration["forecast_role"] = "BLENDED_WITH_CONCEPT_ESTIMATE"
        else:
            median = mock_median
            half_50 = mock_half_50
            half_80 = mock_half_80
            calibration["forecast_role"] = "DIRECT_FULL_MOCK_ESTIMATE"
        median = max(min_score, min(max_score, median))
        lower_50 = max(min_score, median - half_50)
        upper_50 = min(max_score, median + half_50)
        lower_80 = max(min_score, median - half_80)
        upper_80 = min(max_score, median + half_80)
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
        calibration=calibration,
        confidence_note=note,
        model_version="forecast-full-mock-v2",
        as_of=timezone.now(),
    )


def preparedness_progress(
    learner: Learner,
    forecast: ForecastSnapshot,
) -> dict[str, Any]:
    """Return one honest learner-facing preparedness signal.

    While a score forecast is locked, the bar reports progress through either of the
    two real forecast gates: broad independent concept evidence or three eligible full
    mocks. The evidence gate fills a reserved first segment of the bar. Once a
    forecast is ready, the completed baseline remains visible and the remaining
    segment reports the lower edge of the internal 80% range against the learner's
    target. The phase is explicit so a client never presents baseline collection as
    score attainment.
    """

    calibration = forecast.calibration if isinstance(forecast.calibration, dict) else {}
    eligible_mocks = max(0, int(calibration.get("eligible_mock_count") or 0))
    target_score = int(learner.target_score) if learner.target_score else None
    answer_progress = min(
        1.0,
        max(0.0, float(forecast.evidence_count)) / FORECAST_MINIMUM_INDEPENDENT_EVIDENCE,
    )
    coverage_progress = min(
        1.0,
        max(0.0, float(forecast.evidence_coverage)) / FORECAST_MINIMUM_CONCEPT_COVERAGE,
    )
    concept_gate_progress = min(answer_progress, coverage_progress)
    mock_gate_progress = min(1.0, eligible_mocks / FULL_MOCK_MINIMUM_FOR_FORECAST)
    evidence_gate_progress = max(concept_gate_progress, mock_gate_progress)
    baseline_path = (
        "FULL_MOCKS" if mock_gate_progress > concept_gate_progress else "CONCEPT_EVIDENCE"
    )
    evidence = {
        "independent_answers": forecast.evidence_count,
        "independent_answers_required": FORECAST_MINIMUM_INDEPENDENT_EVIDENCE,
        "concept_coverage": round(float(forecast.evidence_coverage), 4),
        "concept_coverage_required": FORECAST_MINIMUM_CONCEPT_COVERAGE,
        "eligible_full_mocks": eligible_mocks,
        "eligible_full_mocks_required": FULL_MOCK_MINIMUM_FOR_FORECAST,
        "gate_progress": round(evidence_gate_progress, 4),
        "leading_path": baseline_path,
    }
    estimate = {
        "lower_80": forecast.lower_80,
        "median_score": forecast.median_score,
        "upper_80": forecast.upper_80,
        "interval_label": "80% internal range",
    }
    disclosure = (
        "The first 20% of this bar is reserved for completion of the real evidence gates, "
        "not score attainment. Once unlocked, the remaining 80% scales the lower edge of "
        "the internal 80% range against the target. It is not a probability of admission, "
        "rank, or exam result."
    )

    if target_score is None:
        return {
            "state": "TARGET_REQUIRED",
            "metric": "TARGET_REQUIRED",
            "progress_percent": 0.0,
            "target_score": None,
            "label": "Set a target to measure preparedness",
            "detail": "Choose a target above zero in Settings; current evidence remains saved.",
            "evidence": evidence,
            "estimate": estimate if forecast.is_ready else None,
            "calibration_status": calibration.get("status", "UNKNOWN"),
            "disclosure": disclosure,
        }

    if not forecast.is_ready or forecast.lower_80 is None or forecast.upper_80 is None:
        started = evidence_gate_progress > 0
        state = "EARLY_BASELINE" if started else "BASELINE_LOCKED"
        baseline_percent = evidence_gate_progress * PREPAREDNESS_BASELINE_SHARE * 100
        path_detail = (
            f"{eligible_mocks}/{FULL_MOCK_MINIMUM_FOR_FORECAST} eligible full mocks"
            if baseline_path == "FULL_MOCKS"
            else (
                f"{forecast.evidence_count}/{FORECAST_MINIMUM_INDEPENDENT_EVIDENCE} "
                "independent answers and "
                f"{round(float(forecast.evidence_coverage) * 100)}%/"
                f"{round(FORECAST_MINIMUM_CONCEPT_COVERAGE * 100)}% concept coverage"
            )
        )
        return {
            "state": state,
            "metric": "EVIDENCE_READINESS",
            "progress_percent": round(baseline_percent, 1),
            "target_score": target_score,
            "label": "Building an early baseline" if started else "Preparedness locked",
            "detail": (
                f"Leading unlock path: {path_detail}. This is evidence readiness toward "
                f"a {target_score}-mark target, not a score estimate; baseline evidence fills "
                "only the first 20% of the bar."
            ),
            "evidence": evidence,
            "estimate": None,
            "calibration_status": calibration.get("status", "UNKNOWN"),
            "disclosure": disclosure,
        }

    lower_80 = float(forecast.lower_80)
    upper_80 = float(forecast.upper_80)
    target_fraction = max(0.0, lower_80) / target_score
    progress_percent = min(
        100.0,
        (PREPAREDNESS_BASELINE_SHARE + (1.0 - PREPAREDNESS_BASELINE_SHARE) * target_fraction) * 100,
    )
    if lower_80 >= target_score:
        state = "CONSERVATIVE_TARGET_REACHED"
        label = "Conservative range reaches target"
    elif upper_80 >= target_score:
        state = "TARGET_WITHIN_RANGE"
        label = "Target sits inside the provisional range"
    else:
        state = "PROVISIONAL_BELOW_TARGET"
        label = "Conservative estimate remains below target"
    return {
        "state": state,
        "metric": "EVIDENCE_AND_CONSERVATIVE_SCORE",
        "progress_percent": round(progress_percent, 1),
        "target_score": target_score,
        "label": label,
        "detail": (
            "The first 20% represents the completed evidence baseline; the remaining 80% "
            f"uses the lower edge of the internal range ({round(lower_80)} marks) against "
            f"a {target_score}-mark target. The full range is "
            f"{round(lower_80)} to {round(upper_80)}."
        ),
        "evidence": evidence,
        "estimate": estimate,
        "calibration_status": calibration.get("status", "UNKNOWN"),
        "disclosure": disclosure,
    }
