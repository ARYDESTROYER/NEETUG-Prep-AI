from __future__ import annotations

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from assessments.models import Attempt, OutboxEvent
from assessments.outbox import record_outbox_failure
from learning.integration import process_abandoned_attempt, process_completed_attempt


@shared_task
def process_assessment_outbox(batch_size: int = 25) -> dict[str, int]:
    """Drain terminal-attempt events with retryable, transactional processing."""

    batch_size = max(1, min(int(batch_size), 100))
    event_ids = list(
        OutboxEvent.objects.filter(
            topic__in={"assessment.attempt.completed", "assessment.attempt.abandoned"},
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
                attempt = Attempt.objects.get(pk=event.aggregate_id)
                if event.topic == "assessment.attempt.completed":
                    process_completed_attempt(attempt)
                else:
                    process_abandoned_attempt(attempt)
                event.processed_at = timezone.now()
                event.last_error = ""
                event.save(
                    update_fields=(
                        "processing_attempts",
                        "processed_at",
                        "last_error",
                        "updated_at",
                    )
                )
                processed += 1
        except Exception as exc:
            failed += 1
            record_outbox_failure(
                event_id,
                exc,
                attempt_was_committed=False,
            )
    return {"seen": len(event_ids), "processed": processed, "failed": failed}
