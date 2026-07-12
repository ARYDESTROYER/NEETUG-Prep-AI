from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from assessments.models import Attempt, OutboxEvent, QuestionMessage, QuestionThread
from tutor.models import TutorRun
from tutor.services import answer_question


@shared_task
def process_tutor_outbox(batch_size: int = 25) -> dict[str, int]:
    """Answer queued post-assessment question messages without blocking exam APIs."""

    batch_size = max(1, min(int(batch_size), 100))
    event_ids = list(
        OutboxEvent.objects.filter(
            topic="assessment.question_message.created",
            processed_at__isnull=True,
            available_at__lte=timezone.now(),
        )
        .order_by("available_at", "created_at")
        .values_list("id", flat=True)[:batch_size]
    )
    processed = 0
    failed = 0
    for event_id in event_ids:
        try:
            with transaction.atomic():
                event = OutboxEvent.objects.select_for_update().get(pk=event_id)
                if event.processed_at is not None or event.available_at > timezone.now():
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
            answer_question(
                learner=message.thread.learner,
                thread=message.thread,
                learner_question=message.content,
                source_message=message,
            )
            OutboxEvent.objects.filter(pk=event_id, processed_at__isnull=True).update(
                processed_at=timezone.now(),
                last_error="",
                updated_at=timezone.now(),
            )
            processed += 1
        except Exception as exc:
            failed += 1
            current_attempts = (
                OutboxEvent.objects.filter(pk=event_id)
                .values_list("processing_attempts", flat=True)
                .first()
                or 0
            )
            delay_minutes = min(60, 2 ** min(current_attempts, 5))
            OutboxEvent.objects.filter(pk=event_id).update(
                last_error=f"{type(exc).__name__}: {exc}"[:2000],
                available_at=timezone.now() + timedelta(minutes=delay_minutes),
                updated_at=timezone.now(),
            )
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
