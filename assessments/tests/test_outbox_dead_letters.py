from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

import pytest
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from assessments.models import OutboxEvent
from assessments.outbox import record_outbox_failure
from learning.tasks import process_assessment_outbox

pytestmark = pytest.mark.django_db


@override_settings(OUTBOX_MAX_PROCESSING_ATTEMPTS=2)
def test_failure_budget_dead_letters_poison_event_and_stops_worker_retries():
    event = OutboxEvent.objects.create(
        topic="assessment.attempt.completed",
        aggregate_type="attempt",
        aggregate_id=uuid4(),
        deduplication_key=f"poison-attempt:{uuid4()}",
    )

    first = process_assessment_outbox()
    event.refresh_from_db()

    assert first == {"seen": 1, "processed": 0, "failed": 1}
    assert event.processing_attempts == 1
    assert event.dead_lettered_at is None
    assert "DoesNotExist" in event.last_error

    OutboxEvent.objects.filter(pk=event.pk).update(available_at=timezone.now())
    second = process_assessment_outbox()
    event.refresh_from_db()

    assert second == {"seen": 1, "processed": 0, "failed": 1}
    assert event.processing_attempts == 2
    assert event.dead_lettered_at is not None
    assert process_assessment_outbox() == {"seen": 0, "processed": 0, "failed": 0}


@override_settings(OUTBOX_MAX_PROCESSING_ATTEMPTS=1)
def test_committed_claim_is_not_double_counted_when_dead_lettered():
    event = OutboxEvent.objects.create(
        topic="assessment.question_message.created",
        aggregate_type="question_message",
        aggregate_id=uuid4(),
        deduplication_key=f"claimed-poison:{uuid4()}",
        processing_attempts=1,
    )

    dead_lettered = record_outbox_failure(
        event.pk,
        RuntimeError("provider unavailable"),
        attempt_was_committed=True,
    )
    event.refresh_from_db()

    assert dead_lettered is True
    assert event.processing_attempts == 1
    assert event.dead_lettered_at is not None


@override_settings(OUTBOX_MAX_PROCESSING_ATTEMPTS=2)
def test_committed_failure_repairs_a_missing_claim_count_before_backoff():
    event = OutboxEvent.objects.create(
        topic="assessment.question_message.created",
        aggregate_type="question_message",
        aggregate_id=uuid4(),
        deduplication_key=f"unrecorded-claim:{uuid4()}",
        processing_attempts=0,
    )
    before = timezone.now()

    dead_lettered = record_outbox_failure(
        event.pk,
        RuntimeError("provider unavailable"),
        attempt_was_committed=True,
    )
    event.refresh_from_db()

    assert dead_lettered is False
    assert event.processing_attempts == 1
    assert event.dead_lettered_at is None
    assert event.available_at >= before + timedelta(minutes=2)


def test_failure_recorder_is_a_noop_for_unknown_or_terminal_events():
    assert (
        record_outbox_failure(
            uuid4(),
            RuntimeError("unknown event"),
            attempt_was_committed=False,
        )
        is False
    )

    processed = OutboxEvent.objects.create(
        topic="assessment.attempt.completed",
        aggregate_type="attempt",
        aggregate_id=uuid4(),
        deduplication_key=f"processed-event:{uuid4()}",
        processed_at=timezone.now(),
    )
    assert (
        record_outbox_failure(
            processed.pk,
            RuntimeError("late duplicate"),
            attempt_was_committed=False,
        )
        is False
    )
    processed.refresh_from_db()
    assert processed.processing_attempts == 0
    assert processed.last_error == ""


def test_dead_letter_is_auditable_without_poisoning_global_readiness(client):
    event = OutboxEvent.objects.create(
        topic="assessment.attempt.completed",
        aggregate_type="attempt",
        aggregate_id=uuid4(),
        deduplication_key=f"old-dead-letter:{uuid4()}",
        processing_attempts=8,
        dead_lettered_at=timezone.now() - timedelta(minutes=10),
        last_error="RuntimeError: irrecoverable fixture",
    )
    OutboxEvent.objects.filter(pk=event.pk).update(
        created_at=timezone.now() - timedelta(minutes=10)
    )

    response = client.get(reverse("readiness"))

    assert response.status_code == 503  # No exam configuration exists in this isolated test.
    assert response.json()["outbox_backlog_healthy"] is True
