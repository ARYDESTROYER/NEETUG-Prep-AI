from uuid import uuid4

import pytest

from assessments.models import OutboxEvent
from question_bank.tasks import process_editorial_outbox

pytestmark = pytest.mark.django_db


def test_editorial_worker_backoffs_an_event_whose_report_was_removed():
    event = OutboxEvent.objects.create(
        topic="assessment.item.reported",
        aggregate_type="item_report",
        aggregate_id=uuid4(),
        deduplication_key=f"missing-item-report:{uuid4()}",
    )

    result = process_editorial_outbox()
    event.refresh_from_db()

    assert result == {"seen": 1, "processed": 0, "failed": 1}
    assert event.processing_attempts == 1
    assert event.processed_at is None
    assert event.dead_lettered_at is None
    assert "DoesNotExist" in event.last_error
