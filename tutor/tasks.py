from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from accounts.consent import ai_consent_matches_snapshot
from assessments.exceptions import (
    ASSESSMENT_REVIEW_UNAVAILABLE_MESSAGE,
    AssessmentReviewUnavailable,
)
from assessments.models import Attempt, OutboxEvent, QuestionMessage, QuestionThread
from assessments.outbox import record_outbox_failure
from tutor.models import TutorRun, TutorRunStatus
from tutor.services import answer_question


def _event_matches_consent_snapshot(event: OutboxEvent, message: QuestionMessage) -> bool:
    consent = event.payload.get("ai_consent") if isinstance(event.payload, dict) else None
    if not isinstance(consent, dict):
        return False
    granted_at = message.ai_consent_granted_at_snapshot
    return bool(
        consent.get("eligible") is True
        and granted_at is not None
        and consent.get("version") == message.ai_consent_version_snapshot
        and consent.get("granted_at") == granted_at.isoformat()
    )


def _terminalize_withdrawn_question(*, event_id, message_id) -> None:
    """Stop a withdrawn question permanently without retaining generated content."""

    now = timezone.now()
    with transaction.atomic():
        event = OutboxEvent.objects.select_for_update().get(pk=event_id)
        message = (
            QuestionMessage.objects.select_for_update().select_related("thread").get(pk=message_id)
        )
        TutorRun.objects.filter(source_message_id=message_id).update(
            status=TutorRunStatus.FAILED,
            output={},
            citations=[],
            source_ids=[],
            requires_editorial_review=False,
            error_code="content_unavailable",
            input_tokens=None,
            output_tokens=None,
            updated_at=now,
        )
        QuestionMessage.objects.filter(
            reply_to_id=message_id,
            role=QuestionMessage.Role.ASSISTANT,
        ).update(
            content=ASSESSMENT_REVIEW_UNAVAILABLE_MESSAGE,
            status=QuestionMessage.Status.FAILED,
            citations=[],
            model_metadata={"status": "FAILED", "error_code": "content_unavailable"},
            updated_at=now,
        )
        message.status = QuestionMessage.Status.FAILED
        message.save(update_fields=("status", "updated_at"))
        QuestionThread.objects.filter(pk=message.thread_id).update(
            status=QuestionThread.Status.CLOSED,
            updated_at=now,
        )
        event.processed_at = now
        event.available_at = now
        event.last_error = "assessment_review_unavailable"
        event.save(
            update_fields=(
                "processed_at",
                "available_at",
                "last_error",
                "updated_at",
            )
        )


def _terminalize_dead_lettered_question(*, message_id) -> None:
    """Expose retry exhaustion to the learner without leaking worker diagnostics."""

    now = timezone.now()
    with transaction.atomic():
        message = QuestionMessage.objects.select_for_update().filter(pk=message_id).first()
        if message is None:
            return
        if QuestionMessage.objects.filter(
            reply_to=message,
            role=QuestionMessage.Role.ASSISTANT,
        ).exists():
            return
        TutorRun.objects.filter(
            source_message=message,
            status=TutorRunStatus.PENDING,
        ).update(
            status=TutorRunStatus.FAILED,
            output={},
            citations=[],
            source_ids=[],
            requires_editorial_review=False,
            error_code="outbox_retry_exhausted",
            input_tokens=None,
            output_tokens=None,
            updated_at=now,
        )
        message.status = QuestionMessage.Status.FAILED
        message.model_metadata = {
            "status": "FAILED",
            "error_code": "reply_unavailable",
        }
        message.save(update_fields=("status", "model_metadata", "updated_at"))


@shared_task
def process_tutor_outbox(batch_size: int = 25) -> dict[str, int]:
    """Answer queued post-assessment question messages without blocking exam APIs."""

    batch_size = max(1, min(int(batch_size), 100))
    event_ids = list(
        OutboxEvent.objects.filter(
            topic="assessment.question_message.created",
            processed_at__isnull=True,
            dead_lettered_at__isnull=True,
            available_at__lte=timezone.now(),
        )
        .order_by("available_at", "created_at")
        .values_list("id", flat=True)[:batch_size]
    )
    processed = 0
    failed = 0
    for event_id in event_ids:
        message_id = None
        try:
            with transaction.atomic():
                event = OutboxEvent.objects.select_for_update().get(pk=event_id)
                if (
                    event.processed_at is not None
                    or event.dead_lettered_at is not None
                    or event.available_at > timezone.now()
                ):
                    continue
                event.processing_attempts += 1
                event.available_at = timezone.now() + timedelta(minutes=5)
                event.save(
                    update_fields=(
                        "processing_attempts",
                        "available_at",
                        "updated_at",
                    )
                )
                message_id = event.aggregate_id

            message = QuestionMessage.objects.select_related(
                "thread__learner",
                "thread__attempt",
                "thread__form_item__item_version__source",
            ).get(pk=message_id)
            if message.role != QuestionMessage.Role.LEARNER:
                raise ValueError("Only learner messages may request a tutor response.")
            if message.thread.attempt.status != Attempt.Status.COMPLETED:
                raise ValueError("Tutor messages require a completed assessment.")
            provider_consent_allowed = _event_matches_consent_snapshot(
                event, message
            ) and ai_consent_matches_snapshot(
                message.thread.learner,
                version=message.ai_consent_version_snapshot,
                granted_at=message.ai_consent_granted_at_snapshot,
            )
            answer_question(
                learner=message.thread.learner,
                thread=message.thread,
                learner_question=message.content,
                source_message=message,
                provider_consent_allowed=provider_consent_allowed,
            )
            OutboxEvent.objects.filter(pk=event_id, processed_at__isnull=True).update(
                processed_at=timezone.now(),
                last_error="",
                updated_at=timezone.now(),
            )
            processed += 1
        except AssessmentReviewUnavailable:
            if message_id is None:
                raise
            _terminalize_withdrawn_question(event_id=event_id, message_id=message_id)
            processed += 1
        except Exception as exc:
            failed += 1
            dead_lettered = record_outbox_failure(
                event_id,
                exc,
                attempt_was_committed=True,
            )
            if dead_lettered and message_id is not None:
                _terminalize_dead_lettered_question(message_id=message_id)
    return {"seen": len(event_ids), "processed": processed, "failed": failed}


@shared_task
def purge_expired_tutor_data() -> dict[str, int]:
    """Apply the configured minimization window to tutor messages and generated output."""

    cutoff = timezone.now() - timedelta(
        days=int(getattr(settings, "TUTOR_MESSAGE_RETENTION_DAYS", 90))
    )
    runs_deleted, _ = TutorRun.objects.filter(created_at__lt=cutoff).delete()
    messages_deleted, _ = QuestionMessage.objects.filter(created_at__lt=cutoff).delete()
    threads_deleted, _ = QuestionThread.objects.filter(
        created_at__lt=cutoff,
        messages__isnull=True,
    ).delete()
    return {
        "runs_deleted": runs_deleted,
        "messages_deleted": messages_deleted,
        "threads_deleted": threads_deleted,
    }
