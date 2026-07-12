from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from assessments.models import ItemReport, OutboxEvent
from question_bank.models import EditorialQueueEntry


@shared_task
def process_editorial_outbox(batch_size: int = 25) -> dict[str, int]:
    batch_size = max(1, min(int(batch_size), 100))
    event_ids = list(
        OutboxEvent.objects.filter(
            topic="assessment.item.reported",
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
                report = ItemReport.objects.get(pk=event.aggregate_id)
                priority = 100 if report.category == ItemReport.Category.INCORRECT_KEY else 90
                EditorialQueueEntry.objects.get_or_create(
                    source_event=event,
                    defaults={
                        "report": report,
                        "item_version_id": report.form_item.item_version_id,
                        "report_category": report.category,
                        "priority": priority,
                    },
                )
                event.processing_attempts += 1
                event.processed_at = timezone.now()
                event.last_error = ""
                event.save()
                processed += 1
        except Exception as exc:
            failed += 1
            attempts = (
                OutboxEvent.objects.filter(pk=event_id)
                .values_list("processing_attempts", flat=True)
                .first()
                or 0
            )
            OutboxEvent.objects.filter(pk=event_id).update(
                processing_attempts=F("processing_attempts") + 1,
                last_error=f"{type(exc).__name__}: {exc}"[:2000],
                available_at=timezone.now() + timedelta(minutes=min(60, 2 ** min(attempts, 5))),
                updated_at=timezone.now(),
            )
    return {"seen": len(event_ids), "processed": processed, "failed": failed}
