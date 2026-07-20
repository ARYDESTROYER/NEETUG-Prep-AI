from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

if TYPE_CHECKING:
    from django.db.models import Model as UUIDTimeStampedModel
else:
    from common.models import UUIDTimeStampedModel


class MasteryStatus(models.TextChoices):
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE", "Insufficient evidence"
    PROVISIONAL_PRIORITY = "PROVISIONAL_PRIORITY", "Provisional priority"
    ACTIVE_REMEDIATION = "ACTIVE_REMEDIATION", "Active remediation"
    VERIFICATION = "VERIFICATION", "Verification"
    STABLE = "STABLE", "Stable"
    MAINTENANCE = "MAINTENANCE", "Maintenance"
    DEPRIORITIZED = "DEPRIORITIZED", "Deprioritized"


class LearnerConceptState(UUIDTimeStampedModel):
    learner = models.ForeignKey(
        "accounts.Learner", on_delete=models.CASCADE, related_name="concept_states"
    )
    concept = models.ForeignKey(
        "curriculum.Concept", on_delete=models.PROTECT, related_name="learner_states"
    )
    beta_alpha = models.FloatField(default=1.0, validators=[MinValueValidator(0.001)])
    beta_beta = models.FloatField(default=1.0, validators=[MinValueValidator(0.001)])
    evidence_count = models.PositiveIntegerField(default=0)
    unassisted_evidence_count = models.PositiveIntegerField(default=0)
    distinct_attempt_count = models.PositiveIntegerField(default=0)
    baseline_mastery = models.FloatField(
        default=0.5, validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )
    priority_started_at = models.DateTimeField(null=True, blank=True)
    last_evidence_at = models.DateTimeField(null=True, blank=True)
    last_improvement_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=32,
        choices=MasteryStatus.choices,
        default=MasteryStatus.INSUFFICIENT_EVIDENCE,
    )
    model_version = models.CharField(max_length=64, default="beta-evidence-v1")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["learner", "concept"], name="uniq_learner_concept_state"
            ),
            models.CheckConstraint(
                condition=models.Q(beta_alpha__gt=0), name="learning_alpha_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(beta_beta__gt=0), name="learning_beta_positive"
            ),
        ]
        ordering = ["concept_id"]

    @property
    def mastery_mean(self) -> float:
        return self.beta_alpha / (self.beta_alpha + self.beta_beta)

    @property
    def mastery_variance(self) -> float:
        total = self.beta_alpha + self.beta_beta
        return (self.beta_alpha * self.beta_beta) / (total * total * (total + 1.0))

    @property
    def mastery_gain(self) -> float:
        return self.mastery_mean - self.baseline_mastery


class LearningEvidence(UUIDTimeStampedModel):
    learner = models.ForeignKey(
        "accounts.Learner", on_delete=models.CASCADE, related_name="learning_evidence"
    )
    concept = models.ForeignKey(
        "curriculum.Concept", on_delete=models.PROTECT, related_name="learning_evidence"
    )
    response_event = models.OneToOneField(
        "assessments.ResponseEvent",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="learning_evidence",
    )
    attempt_answer = models.OneToOneField(
        "assessments.AttemptAnswer",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="learning_evidence",
    )
    attempt_id_snapshot = models.UUIDField(null=True, blank=True)
    is_correct = models.BooleanField()
    is_omitted = models.BooleanField(default=False)
    is_assisted = models.BooleanField(default=False)
    confidence = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    response_seconds = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0)])
    evidence_weight = models.FloatField(
        default=1.0, validators=[MinValueValidator(0.0), MaxValueValidator(2.0)]
    )
    counts_for_mastery = models.BooleanField(
        default=True,
        help_text="False for pacing/accounting evidence such as items never shown before timeout.",
    )
    is_valid = models.BooleanField(default=True)
    invalidated_at = models.DateTimeField(null=True, blank=True)
    invalidation_reason = models.CharField(max_length=128, blank=True)
    error_pattern = models.CharField(max_length=32, blank=True)
    occurred_at = models.DateTimeField()
    policy_version = models.CharField(max_length=64, default="evidence-v1")

    class Meta:
        indexes = [
            models.Index(fields=["learner", "concept", "occurred_at"]),
            models.Index(fields=["attempt_id_snapshot"]),
        ]
        ordering = ["occurred_at", "created_at"]


class StudyPlanStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Active"
    SUPERSEDED = "SUPERSEDED", "Superseded"
    COMPLETED = "COMPLETED", "Completed"


class StudyPlan(UUIDTimeStampedModel):
    learner = models.ForeignKey(
        "accounts.Learner", on_delete=models.CASCADE, related_name="study_plans"
    )
    exam_cycle = models.ForeignKey(
        "curriculum.ExamCycle", on_delete=models.PROTECT, related_name="study_plans"
    )
    starts_on = models.DateField()
    ends_on = models.DateField()
    status = models.CharField(
        max_length=16, choices=StudyPlanStatus.choices, default=StudyPlanStatus.ACTIVE
    )
    target_minutes_per_day = models.PositiveSmallIntegerField(default=60)
    weakness_snapshot = models.JSONField(default=list)
    rationale = models.TextField(blank=True)
    policy_version = models.CharField(max_length=64, default="planner-v1")
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ends_on__gte=models.F("starts_on")), name="plan_dates_valid"
            ),
            models.UniqueConstraint(
                fields=["learner"],
                condition=models.Q(status=StudyPlanStatus.ACTIVE),
                name="uniq_active_plan_per_learner",
            ),
        ]
        indexes = [models.Index(fields=["learner", "status", "starts_on"])]
        ordering = ["-generated_at"]


class ActivityType(models.TextChoices):
    PATHFINDER = "PATHFINDER", "Pathfinder"
    LESSON = "LESSON", "Lesson"
    GUIDED_PRACTICE = "GUIDED_PRACTICE", "Guided practice"
    DUE_REVIEW = "DUE_REVIEW", "Due review"
    TARGETED_TEST = "TARGETED_TEST", "Targeted test"
    REMEDIATION_CHECK = "REMEDIATION_CHECK", "Remediation check"
    SENTINEL_TEST = "SENTINEL_TEST", "Sentinel test"
    MIXED_TEST = "MIXED_TEST", "Mixed test"
    FULL_MOCK = "FULL_MOCK", "Full mock"
    STRATEGY_ADVISORY = "STRATEGY_ADVISORY", "Strategy advisory"
    REST = "REST", "Rest"


class ActivityStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    IN_PROGRESS = "IN_PROGRESS", "In progress"
    COMPLETED = "COMPLETED", "Completed"
    SKIPPED = "SKIPPED", "Skipped"
    EXPIRED = "EXPIRED", "Expired"


class PlanActivity(UUIDTimeStampedModel):
    plan = models.ForeignKey(StudyPlan, on_delete=models.CASCADE, related_name="activities")
    sequence = models.PositiveIntegerField()
    scheduled_for = models.DateTimeField()
    activity_type = models.CharField(max_length=32, choices=ActivityType.choices)
    status = models.CharField(
        max_length=16, choices=ActivityStatus.choices, default=ActivityStatus.PENDING
    )
    subject = models.ForeignKey(
        "curriculum.Subject", on_delete=models.PROTECT, null=True, blank=True
    )
    concept = models.ForeignKey(
        "curriculum.Concept", on_delete=models.PROTECT, null=True, blank=True
    )
    resource = models.ForeignKey(
        "question_bank.LearningResource",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    test_form = models.ForeignKey(
        "assessments.TestForm", on_delete=models.SET_NULL, null=True, blank=True
    )
    expected_minutes = models.PositiveSmallIntegerField(default=10)
    rationale = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["plan", "sequence"], name="uniq_plan_sequence")
        ]
        ordering = ["sequence"]


def generate_plan_activity_event_idempotency_key() -> str:
    return f"server:{uuid.uuid4().hex}"


class PlanActivityEvent(UUIDTimeStampedModel):
    activity = models.ForeignKey(PlanActivity, on_delete=models.CASCADE, related_name="events")
    event_type = models.CharField(max_length=32)
    idempotency_key = models.CharField(
        max_length=64,
        default=generate_plan_activity_event_idempotency_key,
        editable=False,
    )
    payload = models.JSONField(default=dict, blank=True)
    occurred_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["activity", "idempotency_key"],
                name="uniq_activity_event_idempotency",
            )
        ]
        ordering = ["occurred_at", "created_at"]


class NextActionSkipRequest(UUIDTimeStampedModel):
    """Durable record of one learner-requested next-action skip.

    The learner-scoped key prevents a retry from skipping whatever activity happens
    to be next after the original request has already committed.
    """

    learner = models.ForeignKey(
        "accounts.Learner",
        on_delete=models.CASCADE,
        related_name="next_action_skip_requests",
    )
    activity = models.ForeignKey(
        PlanActivity,
        on_delete=models.CASCADE,
        related_name="skip_requests",
    )
    idempotency_key = models.CharField(max_length=64)
    request_fingerprint = models.CharField(max_length=64, editable=False)
    response_snapshot = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["learner", "idempotency_key"],
                name="uniq_learner_next_skip_key",
            )
        ]
        ordering = ["created_at"]


class StagnationAction(models.TextChoices):
    CONTINUE = "CONTINUE", "Continue intensive study"
    DEPRIORITIZE = "DEPRIORITIZE", "Deprioritize intensive study"
    RESTORE = "RESTORE", "Restore intensive study"


class StagnationDecision(UUIDTimeStampedModel):
    learner = models.ForeignKey(
        "accounts.Learner", on_delete=models.CASCADE, related_name="stagnation_decisions"
    )
    exam_cycle = models.ForeignKey(
        "curriculum.ExamCycle", on_delete=models.PROTECT, related_name="stagnation_decisions"
    )
    subject = models.ForeignKey(
        "curriculum.Subject", on_delete=models.PROTECT, related_name="stagnation_decisions"
    )
    concept = models.ForeignKey(
        "curriculum.Concept", on_delete=models.PROTECT, null=True, blank=True
    )
    action = models.CharField(max_length=16, choices=StagnationAction.choices)
    days_observed = models.PositiveSmallIntegerField()
    evidence_count = models.PositiveIntegerField()
    distinct_attempt_count = models.PositiveIntegerField()
    baseline_mastery = models.FloatField()
    current_mastery = models.FloatField()
    mastery_gain = models.FloatField()
    expected_questions = models.FloatField()
    expected_marks = models.FloatField()
    rationale = models.TextField()
    sentinel_interval_days = models.PositiveSmallIntegerField(default=7)
    user_overridden = models.BooleanField(default=False)
    override_reason = models.TextField(blank=True)
    active = models.BooleanField(default=True)
    policy_version = models.CharField(max_length=64, default="stagnation-v1")

    class Meta:
        indexes = [models.Index(fields=["learner", "subject", "active"])]
        constraints = [
            models.UniqueConstraint(
                fields=["learner", "exam_cycle", "concept", "action"],
                condition=models.Q(
                    active=True,
                    concept__isnull=False,
                    action=StagnationAction.DEPRIORITIZE,
                ),
                name="uniq_active_deprioritization",
            )
        ]
        ordering = ["-created_at"]


class MistakeStatus(models.TextChoices):
    OPEN = "OPEN", "Open"
    RETEST_DUE = "RETEST_DUE", "Retest due"
    RESOLVED = "RESOLVED", "Resolved"


class MistakeEntry(UUIDTimeStampedModel):
    learner = models.ForeignKey(
        "accounts.Learner", on_delete=models.CASCADE, related_name="mistake_entries"
    )
    item_version = models.ForeignKey(
        "question_bank.ItemVersion", on_delete=models.PROTECT, related_name="mistake_entries"
    )
    concept = models.ForeignKey(
        "curriculum.Concept", on_delete=models.PROTECT, null=True, blank=True
    )
    source_attempt_id = models.UUIDField()
    error_pattern = models.CharField(max_length=32)
    status = models.CharField(
        max_length=16, choices=MistakeStatus.choices, default=MistakeStatus.OPEN
    )
    occurrence_count = models.PositiveIntegerField(default=1)
    due_at = models.DateTimeField()
    last_seen_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["learner", "item_version"], name="uniq_learner_mistake_item"
            )
        ]
        ordering = ["due_at", "-last_seen_at"]


class ForecastSnapshot(UUIDTimeStampedModel):
    learner = models.ForeignKey(
        "accounts.Learner", on_delete=models.CASCADE, related_name="forecast_snapshots"
    )
    exam_cycle = models.ForeignKey(
        "curriculum.ExamCycle", on_delete=models.PROTECT, related_name="forecast_snapshots"
    )
    is_ready = models.BooleanField(default=False)
    median_score = models.FloatField(null=True, blank=True)
    lower_50 = models.FloatField(null=True, blank=True)
    upper_50 = models.FloatField(null=True, blank=True)
    lower_80 = models.FloatField(null=True, blank=True)
    upper_80 = models.FloatField(null=True, blank=True)
    evidence_coverage = models.FloatField(
        default=0.0, validators=[MinValueValidator(0.0), MaxValueValidator(1.0)]
    )
    evidence_count = models.PositiveIntegerField(default=0)
    out_of_distribution = models.BooleanField(default=False)
    calibration = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            "Eligibility, sample-size, recent-weighted estimate, and uncertainty metadata "
            "from completed 180-question full mocks."
        ),
    )
    confidence_note = models.TextField()
    model_version = models.CharField(max_length=64, default="forecast-full-mock-v2")
    as_of = models.DateTimeField()

    class Meta:
        ordering = ["-as_of"]
