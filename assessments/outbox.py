from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from assessments.models import OutboxEvent


@transaction.atomic
def record_outbox_failure(
    event_id: Any,
    exc: Exception,
    *,
    attempt_was_committed: bool,
) -> bool:
    """Record a retryable failure and terminalize poison events after a bounded budget.

    Some workers claim an event in a committed transaction before doing remote work, while
    others process the event and its projection in one transaction. The explicit flag keeps the
    attempt counter exact for both patterns. Returns true when this failure dead-lettered the
    event.
    """

    event = OutboxEvent.objects.select_for_update().filter(pk=event_id).first()
    if event is None or event.processed_at is not None or event.dead_lettered_at is not None:
        return False

    if not attempt_was_committed:
        event.processing_attempts += 1
    elif event.processing_attempts < 1:
        # Defensive coverage for a worker failure before its normal claim write completed.
        event.processing_attempts = 1

    now = timezone.now()
    event.last_error = f"{type(exc).__name__}: {exc}"[:2000]
    maximum_attempts = max(
        1,
        int(getattr(settings, "OUTBOX_MAX_PROCESSING_ATTEMPTS", 8)),
    )
    dead_lettered = event.processing_attempts >= maximum_attempts
    if dead_lettered:
        event.dead_lettered_at = now
        event.available_at = now
    else:
        delay_minutes = min(60, 2 ** min(event.processing_attempts, 5))
        event.available_at = now + timedelta(minutes=delay_minutes)
    event.save(
        update_fields=(
            "processing_attempts",
            "last_error",
            "available_at",
            "dead_lettered_at",
            "updated_at",
        )
    )
    return dead_lettered
