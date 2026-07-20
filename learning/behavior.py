from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, cast

from django.utils import timezone

from assessments.models import Attempt
from learning.models import (
    ActivityStatus,
    ActivityType,
    LearningEvidence,
    PlanActivity,
    StudyPlan,
)

BEHAVIOR_POLICY_VERSION = "pilot-behavior-v1"
PLAN_BEHAVIOR_SNAPSHOT_METADATA_KEY = "pilot_behavior_snapshot"
BEHAVIOR_LOOKBACK_DAYS = 28
BEHAVIOR_ANSWER_SAMPLE_LIMIT = 500
MIN_TERMINAL_ACTIVITIES = 4
MIN_ANSWER_SAMPLE = 8
MIN_CONFIDENCE_SAMPLE = 6
MIN_POST_LESSON_ANSWERS = 3
MIN_POST_LESSON_ATTEMPTS = 2


_ASSESSMENT_ACTIVITY_TYPES = {
    ActivityType.PATHFINDER,
    ActivityType.GUIDED_PRACTICE,
    ActivityType.DUE_REVIEW,
    ActivityType.TARGETED_TEST,
    ActivityType.REMEDIATION_CHECK,
    ActivityType.SENTINEL_TEST,
    ActivityType.MIXED_TEST,
    ActivityType.FULL_MOCK,
}


def _rate(numerator: int, denominator: int) -> float | None:
    if denominator <= 0:
        return None
    return round(numerator / denominator, 4)


@dataclass(frozen=True)
class LessonTransferSignal:
    status: str
    post_answers: int
    post_attempts: int
    post_accuracy: float
    pre_answers: int
    pre_accuracy: float | None


@dataclass(frozen=True)
class LearnerBehaviorSnapshot:
    as_of: datetime
    configured_daily_minutes: int
    effective_daily_minutes: int
    terminal_activities: int
    completed_activities: int
    skipped_activities: int
    expired_activities: int
    completed_assessments: int
    abandoned_assessments: int
    recent_answers: int
    wrong_answers: int
    omitted_answers: int
    confidence_answers: int
    low_confidence_answers: int
    pace_pressure_answers: int
    completed_lessons: int
    post_lesson_retest_answers: int
    workload_reduced: bool
    pacing_support: bool
    confidence_support: bool
    feedback_first: bool
    lesson_transfer_observed: bool
    concept_transfer: dict[Any, LessonTransferSignal] = field(default_factory=dict)

    @property
    def adherence_rate(self) -> float | None:
        return _rate(self.completed_activities, self.terminal_activities)

    @property
    def wrong_or_omitted_rate(self) -> float | None:
        return _rate(self.wrong_answers + self.omitted_answers, self.recent_answers)

    @property
    def omitted_rate(self) -> float | None:
        return _rate(self.omitted_answers, self.recent_answers)

    @property
    def low_confidence_rate(self) -> float | None:
        return _rate(self.low_confidence_answers, self.confidence_answers)

    @property
    def pace_pressure_rate(self) -> float | None:
        return _rate(self.pace_pressure_answers, self.recent_answers)

    def priority_multiplier(self, concept_id: Any) -> float:
        """Adjust ordering only; the planner still enforces its weak-evidence gates."""

        signal = self.concept_transfer.get(concept_id)
        if signal is None:
            return 1.0
        if signal.status == "NEEDS_REINFORCEMENT":
            return 1.15
        if signal.status in {"IMPROVING", "POSITIVE_RETEST"}:
            return 0.75
        return 1.0

    def applied_adjustments(self) -> list[str]:
        adjustments: list[str] = []
        if self.workload_reduced:
            adjustments.append(
                f"Recent plan skips or abandoned assessments reduced auto-scheduled work "
                f"from {self.configured_daily_minutes} to {self.effective_daily_minutes} "
                "minutes per day."
            )
        if self.pacing_support:
            adjustments.append(
                "Recent omissions, rushed responses, or unusually slow responses crossed the "
                "pilot pacing threshold, so upcoming tests explicitly monitor pacing."
            )
        if self.confidence_support:
            adjustments.append(
                "Recent low-confidence ratings crossed the pilot threshold, so explanation and "
                "guided practice stay ahead of independent measurement."
            )
        if self.feedback_first:
            adjustments.append(
                "The recent wrong-or-omitted rate crossed the pilot threshold, so feedback-led "
                "work remains ahead of broader testing."
            )
        if self.lesson_transfer_observed:
            adjustments.append(
                "Fresh independent responses after completed lessons now influence the ordering "
                "of already evidence-qualified concept work."
            )
        return adjustments

    def public_snapshot(self) -> dict[str, Any]:
        transfer_status_counts: dict[str, int] = {}
        for signal in self.concept_transfer.values():
            transfer_status_counts[signal.status] = transfer_status_counts.get(signal.status, 0) + 1
        return {
            "policy_version": BEHAVIOR_POLICY_VERSION,
            "as_of": self.as_of.isoformat(),
            "lookback_days": BEHAVIOR_LOOKBACK_DAYS,
            "configured_daily_minutes": self.configured_daily_minutes,
            "effective_daily_minutes": self.effective_daily_minutes,
            "sample": {
                "terminal_activities": self.terminal_activities,
                "completed_activities": self.completed_activities,
                "skipped_activities": self.skipped_activities,
                "expired_activities": self.expired_activities,
                "completed_assessments": self.completed_assessments,
                "abandoned_assessments": self.abandoned_assessments,
                "recent_answers": self.recent_answers,
                "confidence_answers": self.confidence_answers,
                "completed_lessons": self.completed_lessons,
                "post_lesson_retest_answers": self.post_lesson_retest_answers,
            },
            "rates": {
                "adherence": self.adherence_rate,
                "wrong_or_omitted": self.wrong_or_omitted_rate,
                "omitted": self.omitted_rate,
                "low_confidence": self.low_confidence_rate,
                "pace_pressure": self.pace_pressure_rate,
            },
            "signals": {
                "workload_reduced": self.workload_reduced,
                "pacing_support": self.pacing_support,
                "confidence_support": self.confidence_support,
                "feedback_first": self.feedback_first,
                "lesson_transfer_observed": self.lesson_transfer_observed,
            },
            "lesson_transfer_status_counts": transfer_status_counts,
            "applied_adjustments": self.applied_adjustments(),
            "thresholds": {
                "minimum_terminal_activities": MIN_TERMINAL_ACTIVITIES,
                "minimum_recent_answers": MIN_ANSWER_SAMPLE,
                "minimum_confidence_answers": MIN_CONFIDENCE_SAMPLE,
                "minimum_post_lesson_answers": MIN_POST_LESSON_ANSWERS,
                "minimum_post_lesson_attempts": MIN_POST_LESSON_ATTEMPTS,
            },
            "disclosure": (
                "Behavior changes workload or ordering only after the stated sample floors. It "
                "does not create a weak-topic claim; concept targeting still requires repeated "
                "fresh, unassisted evidence across assessments."
            ),
        }

    def activity_adjustments(
        self,
        *,
        activity_type: str,
        concept_id: Any | None,
        concept_is_evidence_qualified: bool,
    ) -> list[dict[str, str]]:
        changes: list[dict[str, str]] = []
        if self.workload_reduced:
            changes.append(
                {
                    "code": "WORKLOAD_REDUCED",
                    "reason": (
                        f"Recent skips or abandonments reduced this plan's daily auto-scheduled "
                        f"load from {self.configured_daily_minutes} to "
                        f"{self.effective_daily_minutes} minutes."
                    ),
                }
            )
        if self.pacing_support and activity_type in _ASSESSMENT_ACTIVITY_TYPES:
            changes.append(
                {
                    "code": "PACE_CHECK",
                    "reason": (
                        "Recent omissions, rushed responses, or unusually slow responses crossed "
                        "the pacing threshold, so this test is also a pacing check."
                    ),
                }
            )
        if self.confidence_support and activity_type in {
            ActivityType.LESSON,
            ActivityType.GUIDED_PRACTICE,
        }:
            changes.append(
                {
                    "code": "CONFIDENCE_SCAFFOLD",
                    "reason": (
                        "Recent low-confidence ratings keep explanation and guided practice "
                        "ahead of independent measurement."
                    ),
                }
            )
        if self.feedback_first and activity_type in {
            ActivityType.LESSON,
            ActivityType.GUIDED_PRACTICE,
        }:
            changes.append(
                {
                    "code": "FEEDBACK_FIRST",
                    "reason": (
                        "The recent wrong-or-omitted rate keeps a feedback-led step before broader "
                        "testing."
                    ),
                }
            )
        if concept_id is not None and concept_is_evidence_qualified:
            transfer = self.concept_transfer.get(concept_id)
            if transfer is not None and transfer.status == "NEEDS_REINFORCEMENT":
                changes.append(
                    {
                        "code": "POST_LESSON_REINFORCEMENT",
                        "reason": (
                            f"Only {transfer.post_accuracy:.0%} of "
                            f"{transfer.post_answers} fresh independent post-lesson answers were "
                            "correct, so this already evidence-qualified concept stays in "
                            "reinforcement."
                        ),
                    }
                )
            elif transfer is not None and transfer.status in {
                "IMPROVING",
                "POSITIVE_RETEST",
            }:
                changes.append(
                    {
                        "code": "POST_LESSON_TRANSFER",
                        "reason": (
                            f"{transfer.post_accuracy:.0%} of {transfer.post_answers} fresh "
                            "independent post-lesson answers were correct, so the plan advances "
                            "toward transfer and broader checks."
                        ),
                    }
                )
        return changes


def _effective_daily_minutes(configured: int, *, reduce_workload: bool) -> int:
    configured = max(5, int(configured))
    if not reduce_workload or configured <= 5:
        return configured
    reduced = int((configured * 0.8) // 5) * 5
    return max(5, min(configured - 5, reduced))


def _lesson_transfer_signals(
    *,
    lessons: Sequence[Mapping[str, Any]],
    evidence_rows: Sequence[Mapping[str, Any]],
) -> dict[Any, LessonTransferSignal]:
    latest_lesson_by_concept: dict[Any, datetime] = {}
    for lesson in lessons:
        concept_id = lesson["concept_id"]
        completed_at = lesson["completed_at"]
        if concept_id is None or completed_at is None:
            continue
        previous = latest_lesson_by_concept.get(concept_id)
        if previous is None or completed_at > previous:
            latest_lesson_by_concept[concept_id] = completed_at

    signals: dict[Any, LessonTransferSignal] = {}
    for concept_id, completed_at in latest_lesson_by_concept.items():
        eligible = [row for row in evidence_rows if row["concept_id"] == concept_id]
        before = [row for row in eligible if row["occurred_at"] < completed_at]
        after = [row for row in eligible if row["occurred_at"] >= completed_at]
        post_attempts = len(
            {row["attempt_id_snapshot"] for row in after if row["attempt_id_snapshot"] is not None}
        )
        if len(after) < MIN_POST_LESSON_ANSWERS or post_attempts < MIN_POST_LESSON_ATTEMPTS:
            continue
        post_accuracy = sum(bool(row["is_correct"]) for row in after) / len(after)
        pre_accuracy = (
            sum(bool(row["is_correct"]) for row in before) / len(before) if before else None
        )
        pre_attempts = len(
            {row["attempt_id_snapshot"] for row in before if row["attempt_id_snapshot"] is not None}
        )
        if (
            len(before) >= MIN_POST_LESSON_ANSWERS
            and pre_attempts >= MIN_POST_LESSON_ATTEMPTS
            and pre_accuracy is not None
            and post_accuracy - pre_accuracy >= 0.25
        ):
            status = "IMPROVING"
        elif post_accuracy >= 0.75:
            status = "POSITIVE_RETEST"
        elif post_accuracy <= 0.50:
            status = "NEEDS_REINFORCEMENT"
        else:
            status = "MIXED"
        signals[concept_id] = LessonTransferSignal(
            status=status,
            post_answers=len(after),
            post_attempts=post_attempts,
            post_accuracy=round(post_accuracy, 4),
            pre_answers=len(before),
            pre_accuracy=round(pre_accuracy, 4) if pre_accuracy is not None else None,
        )
    return signals


def aggregate_learner_behavior(
    learner: Any,
    exam_cycle: Any,
    *,
    now: datetime | None = None,
) -> LearnerBehaviorSnapshot:
    """Build a bounded, auditable pilot-behavior snapshot from existing durable events."""

    now = now or timezone.now()
    window_start = now - timedelta(days=BEHAVIOR_LOOKBACK_DAYS)
    terminal_rows = list(
        PlanActivity.objects.filter(
            plan__learner=learner,
            plan__exam_cycle=exam_cycle,
            status__in={
                ActivityStatus.COMPLETED,
                ActivityStatus.SKIPPED,
                ActivityStatus.EXPIRED,
            },
            updated_at__gte=window_start,
            updated_at__lte=now,
        )
        .exclude(activity_type__in={ActivityType.STRATEGY_ADVISORY, ActivityType.REST})
        .values("status")
    )
    completed_activities = sum(row["status"] == ActivityStatus.COMPLETED for row in terminal_rows)
    skipped_activities = sum(row["status"] == ActivityStatus.SKIPPED for row in terminal_rows)
    expired_activities = sum(row["status"] == ActivityStatus.EXPIRED for row in terminal_rows)
    terminal_activities = len(terminal_rows)

    attempts = Attempt.objects.filter(
        learner=learner,
        test_form__exam_cycle=exam_cycle,
        created_at__gte=window_start,
        created_at__lte=now,
    )
    completed_assessments = attempts.filter(status=Attempt.Status.COMPLETED).count()
    abandoned_assessments = attempts.filter(status=Attempt.Status.ABANDONED).count()

    evidence_rows = list(
        LearningEvidence.objects.filter(
            learner=learner,
            concept__topic__subject__exam_family=exam_cycle.exam_family,
            occurred_at__gte=window_start,
            occurred_at__lte=now,
            counts_for_mastery=True,
            is_valid=True,
            is_assisted=False,
        )
        .order_by("-occurred_at", "-created_at")
        .values(
            "concept_id",
            "attempt_id_snapshot",
            "is_correct",
            "is_omitted",
            "confidence",
            "response_seconds",
            "error_pattern",
            "occurred_at",
            "attempt_answer__form_item__item_version__estimated_seconds",
        )[:BEHAVIOR_ANSWER_SAMPLE_LIMIT]
    )
    recent_answers = len(evidence_rows)
    wrong_answers = sum(not row["is_correct"] and not row["is_omitted"] for row in evidence_rows)
    omitted_answers = sum(bool(row["is_omitted"]) for row in evidence_rows)
    confidence_rows = [row for row in evidence_rows if row["confidence"] is not None]
    low_confidence_answers = sum(cast(int, row["confidence"]) <= 2 for row in confidence_rows)
    pace_pressure_answers = 0
    for row in evidence_rows:
        expected_seconds = row["attempt_answer__form_item__item_version__estimated_seconds"]
        response_seconds = row["response_seconds"]
        unusually_slow = bool(
            expected_seconds
            and response_seconds is not None
            and response_seconds > float(expected_seconds) * 1.25
        )
        if row["error_pattern"] in {"PACING", "RUSHED"} or unusually_slow:
            pace_pressure_answers += 1

    lesson_rows = list(
        PlanActivity.objects.filter(
            plan__learner=learner,
            plan__exam_cycle=exam_cycle,
            activity_type=ActivityType.LESSON,
            status=ActivityStatus.COMPLETED,
            completed_at__gte=window_start,
            completed_at__lte=now,
            concept_id__isnull=False,
        ).values("concept_id", "completed_at")
    )
    transfer = _lesson_transfer_signals(lessons=lesson_rows, evidence_rows=evidence_rows)
    post_lesson_retest_answers = sum(signal.post_answers for signal in transfer.values())

    workload_reduced = (
        terminal_activities >= MIN_TERMINAL_ACTIVITIES
        and skipped_activities / terminal_activities >= 0.34
    ) or abandoned_assessments >= 2
    pacing_rate = _rate(pace_pressure_answers, recent_answers)
    confidence_rate = _rate(low_confidence_answers, len(confidence_rows))
    wrong_or_omitted_rate = _rate(wrong_answers + omitted_answers, recent_answers)
    pacing_support = (
        recent_answers >= MIN_ANSWER_SAMPLE and pacing_rate is not None and pacing_rate >= 0.25
    )
    confidence_support = (
        len(confidence_rows) >= MIN_CONFIDENCE_SAMPLE
        and confidence_rate is not None
        and confidence_rate >= 0.34
    )
    feedback_first = (
        recent_answers >= MIN_ANSWER_SAMPLE
        and wrong_or_omitted_rate is not None
        and wrong_or_omitted_rate >= 0.40
    )
    configured_daily_minutes = int(getattr(learner, "daily_minutes", 60) or 60)
    return LearnerBehaviorSnapshot(
        as_of=now,
        configured_daily_minutes=configured_daily_minutes,
        effective_daily_minutes=_effective_daily_minutes(
            configured_daily_minutes,
            reduce_workload=workload_reduced,
        ),
        terminal_activities=terminal_activities,
        completed_activities=completed_activities,
        skipped_activities=skipped_activities,
        expired_activities=expired_activities,
        completed_assessments=completed_assessments,
        abandoned_assessments=abandoned_assessments,
        recent_answers=recent_answers,
        wrong_answers=wrong_answers,
        omitted_answers=omitted_answers,
        confidence_answers=len(confidence_rows),
        low_confidence_answers=low_confidence_answers,
        pace_pressure_answers=pace_pressure_answers,
        completed_lessons=len(lesson_rows),
        post_lesson_retest_answers=post_lesson_retest_answers,
        workload_reduced=workload_reduced,
        pacing_support=pacing_support,
        confidence_support=confidence_support,
        feedback_first=feedback_first,
        lesson_transfer_observed=bool(transfer),
        concept_transfer=transfer,
    )


def plan_behavior_snapshot(plan: StudyPlan) -> dict[str, Any]:
    """Return the frozen behavior snapshot used when the plan was generated."""

    first = plan.activities.order_by("sequence").values_list("metadata", flat=True).first()
    if not isinstance(first, dict):
        return {}
    snapshot = first.get(PLAN_BEHAVIOR_SNAPSHOT_METADATA_KEY)
    return snapshot if isinstance(snapshot, dict) else {}
