from typing import Any

from django.db import models

from common.models import UUIDTimeStampedModel


class TutorRunMode(models.TextChoices):
    QUESTION = "QUESTION", "Question follow-up"
    LESSON = "LESSON", "Adapted lesson"


class TutorRunStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    COMPLETED = "COMPLETED", "Completed"
    FALLBACK = "FALLBACK", "Deterministic fallback"
    FAILED = "FAILED", "Failed"
    REVIEW_REQUIRED = "REVIEW_REQUIRED", "Editorial review required"
    SAFETY_REDIRECT = "SAFETY_REDIRECT", "Safety redirect"


class TutorRun(UUIDTimeStampedModel):
    learner: Any = models.ForeignKey(
        "accounts.Learner", on_delete=models.CASCADE, related_name="tutor_runs"
    )
    mode: Any = models.CharField(max_length=16, choices=TutorRunMode.choices)
    question_thread: Any = models.ForeignKey(
        "assessments.QuestionThread",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tutor_runs",
    )
    source_message: Any = models.OneToOneField(
        "assessments.QuestionMessage",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tutor_run",
    )
    plan_activity: Any = models.ForeignKey(
        "learning.PlanActivity",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tutor_runs",
    )
    status: Any = models.CharField(
        max_length=24, choices=TutorRunStatus.choices, default=TutorRunStatus.PENDING
    )
    provider: Any = models.CharField(max_length=32, default="openai")
    model: Any = models.CharField(max_length=128, blank=True)
    prompt_version: Any = models.CharField(max_length=64, default="tutor-v1")
    input_hash: Any = models.CharField(max_length=64)
    request_fingerprint: Any = models.CharField(max_length=64, blank=True, default="")
    output = models.JSONField(default=dict, blank=True)
    citations = models.JSONField(default=list, blank=True)
    source_ids = models.JSONField(default=list, blank=True)
    requires_editorial_review: Any = models.BooleanField(default=False)
    error_code: Any = models.CharField(max_length=64, blank=True)
    latency_ms: Any = models.PositiveIntegerField(null=True, blank=True)
    input_tokens: Any = models.PositiveIntegerField(null=True, blank=True)
    output_tokens: Any = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["learner", "created_at"]),
            models.Index(fields=["input_hash", "prompt_version"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["request_fingerprint"],
                condition=models.Q(mode=TutorRunMode.LESSON) & ~models.Q(request_fingerprint=""),
                name="uniq_tutor_lesson_request_fp",
            )
        ]
        ordering = ["-created_at"]


class TutorFeedback(UUIDTimeStampedModel):
    run: Any = models.OneToOneField(TutorRun, on_delete=models.CASCADE, related_name="feedback")
    learner: Any = models.ForeignKey(
        "accounts.Learner", on_delete=models.CASCADE, related_name="tutor_feedback"
    )
    helpful: Any = models.BooleanField(null=True, blank=True)
    issue_code: Any = models.CharField(max_length=32, blank=True)
    comment: Any = models.TextField(blank=True)
