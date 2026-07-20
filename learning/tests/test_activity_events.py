from __future__ import annotations

from uuid import uuid4

import pytest
from django.conf import settings
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import Learner
from curriculum.models import ExamCycle, ExamFamily
from learning.activity_events import (
    MAX_ACTIVITY_EVENT_IDEMPOTENCY_KEY_LENGTH,
    MAX_ACTIVITY_EVENT_PAYLOAD_BYTES,
    ActivityEventConflict,
    canonical_activity_event_payload,
    record_public_activity_event,
)
from learning.models import (
    ActivityStatus,
    ActivityType,
    PlanActivity,
    PlanActivityEvent,
    StudyPlan,
)
from learning.services import next_pending_activity, next_scheduled_activity
from learning.views import ActivityEventView

pytestmark = pytest.mark.django_db


@pytest.fixture
def lesson_activity() -> tuple[Learner, PlanActivity]:
    suffix = uuid4().hex[:12]
    family = ExamFamily.objects.create(code=f"event-{suffix}", name="Activity event test")
    starts_at = timezone.now() + timezone.timedelta(days=30)
    cycle = ExamCycle.objects.create(
        exam_family=family,
        code=f"event-cycle-{suffix}",
        name="Activity event cycle",
        starts_at=starts_at,
        ends_at=starts_at + timezone.timedelta(hours=4),
        is_published=False,
    )
    cycle.publish()
    learner = Learner.objects.create()
    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=cycle,
        starts_on=timezone.localdate(),
        ends_on=timezone.localdate() + timezone.timedelta(days=7),
        rationale="Activity event test plan.",
    )
    activity = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.STRATEGY_ADVISORY,
        expected_minutes=10,
        rationale="Review a planning advisory.",
    )
    return learner, activity


def _client(learner: Learner) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=learner)
    return client


def _url(activity: PlanActivity) -> str:
    return reverse("activity-event", args=[activity.pk])


def _payload_with_encoded_size(size: int) -> dict[str, str]:
    empty_size = len(canonical_activity_event_payload({"value": ""}))
    return {"value": "x" * (size - empty_size)}


def test_activity_event_service_is_idempotent_and_rejects_key_reuse(lesson_activity):
    learner, activity = lesson_activity

    first = record_public_activity_event(
        activity_id=activity.pk,
        learner=learner,
        event_type="STARTED",
        payload={"surface": "lesson"},
        idempotency_key="service-start",
    )
    replay = record_public_activity_event(
        activity_id=activity.pk,
        learner=learner,
        event_type="STARTED",
        payload={"surface": "lesson"},
        idempotency_key="service-start",
    )

    assert first.replayed is False
    assert replay.replayed is True
    assert replay.activity.status == ActivityStatus.IN_PROGRESS
    assert activity.events.filter(idempotency_key="service-start").count() == 1
    with pytest.raises(ActivityEventConflict, match="different activity event"):
        record_public_activity_event(
            activity_id=activity.pk,
            learner=learner,
            event_type="COMPLETED",
            payload={},
            idempotency_key="service-start",
        )


def test_fresh_started_keys_cannot_grow_an_in_progress_activity(lesson_activity):
    learner, activity = lesson_activity
    client = _client(learner)
    initial = {
        "event_type": "STARTED",
        "idempotency_key": "bounded-start",
        "payload": {"surface": "lesson"},
    }

    first = client.post(_url(activity), initial, format="json")
    exact_replay = client.post(_url(activity), initial, format="json")
    rejected = [
        client.post(
            _url(activity),
            {
                "event_type": "STARTED",
                "idempotency_key": f"fresh-start-{index}",
                "payload": {"surface": "lesson", "index": index},
            },
            format="json",
        )
        for index in range(25)
    ]

    activity.refresh_from_db()
    assert first.status_code == status.HTTP_200_OK
    assert exact_replay.status_code == status.HTTP_200_OK
    assert exact_replay["Idempotent-Replayed"] == "true"
    assert all(response.status_code == status.HTTP_409_CONFLICT for response in rejected)
    assert activity.status == ActivityStatus.IN_PROGRESS
    assert activity.events.count() == 1


def test_activity_event_api_requires_bounded_idempotency_key(lesson_activity):
    learner, activity = lesson_activity
    client = _client(learner)

    missing = client.post(_url(activity), {"event_type": "STARTED"}, format="json")
    oversized = client.post(
        _url(activity),
        {"event_type": "STARTED"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="x" * (MAX_ACTIVITY_EVENT_IDEMPOTENCY_KEY_LENGTH + 1),
    )
    accepted = client.post(
        _url(activity),
        {"event_type": "STARTED"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="x" * MAX_ACTIVITY_EVENT_IDEMPOTENCY_KEY_LENGTH,
    )

    assert missing.status_code == status.HTTP_400_BAD_REQUEST
    assert oversized.status_code == status.HTTP_400_BAD_REQUEST
    assert accepted.status_code == status.HTTP_200_OK
    assert activity.events.count() == 1


def test_activity_event_payload_byte_boundary_is_enforced_before_mutation(lesson_activity):
    learner, activity = lesson_activity
    client = _client(learner)

    rejected = client.post(
        _url(activity),
        {
            "event_type": "COMPLETED",
            "idempotency_key": "payload-too-large",
            "payload": _payload_with_encoded_size(MAX_ACTIVITY_EVENT_PAYLOAD_BYTES + 1),
        },
        format="json",
    )
    activity.refresh_from_db()
    assert rejected.status_code == status.HTTP_400_BAD_REQUEST
    assert activity.status == ActivityStatus.PENDING
    assert activity.events.count() == 0

    accepted = client.post(
        _url(activity),
        {
            "event_type": "COMPLETED",
            "idempotency_key": "payload-exact-boundary",
            "payload": _payload_with_encoded_size(MAX_ACTIVITY_EVENT_PAYLOAD_BYTES),
        },
        format="json",
    )
    assert accepted.status_code == status.HTTP_200_OK
    assert activity.events.get().payload == _payload_with_encoded_size(
        MAX_ACTIVITY_EVENT_PAYLOAD_BYTES
    )


def test_activity_event_payload_depth_and_object_shape_are_bounded(lesson_activity):
    learner, activity = lesson_activity
    client = _client(learner)
    too_deep = {"one": {"two": {"three": {"four": {"five": "x"}}}}}

    scalar = client.post(
        _url(activity),
        {
            "event_type": "STARTED",
            "idempotency_key": "payload-scalar",
            "payload": ["not", "an", "object"],
        },
        format="json",
    )
    nested = client.post(
        _url(activity),
        {
            "event_type": "STARTED",
            "idempotency_key": "payload-too-deep",
            "payload": too_deep,
        },
        format="json",
    )

    activity.refresh_from_db()
    assert scalar.status_code == status.HTTP_400_BAD_REQUEST
    assert nested.status_code == status.HTTP_400_BAD_REQUEST
    assert activity.status == ActivityStatus.PENDING
    assert activity.events.count() == 0


def test_completed_is_terminal_but_an_exact_request_replay_is_safe(lesson_activity):
    learner, activity = lesson_activity
    client = _client(learner)
    started = client.post(
        _url(activity),
        {
            "event_type": "STARTED",
            "idempotency_key": "lesson-started-once",
            "payload": {"surface": "lesson"},
        },
        format="json",
    )
    request = {
        "event_type": "COMPLETED",
        "idempotency_key": "lesson-finished-once",
        "payload": {"surface": "lesson"},
    }

    completed = client.post(_url(activity), request, format="json")
    activity.refresh_from_db()
    completed_at = activity.completed_at
    replay = client.post(_url(activity), request, format="json")
    restart = client.post(
        _url(activity),
        {"event_type": "STARTED", "idempotency_key": "late-restart"},
        format="json",
    )
    second_completion = client.post(
        _url(activity),
        {"event_type": "COMPLETED", "idempotency_key": "second-completion"},
        format="json",
    )

    activity.refresh_from_db()
    assert started.status_code == status.HTTP_200_OK
    assert completed.status_code == status.HTTP_200_OK
    assert replay.status_code == status.HTTP_200_OK
    assert replay["Idempotent-Replayed"] == "true"
    assert restart.status_code == status.HTTP_409_CONFLICT
    assert second_completion.status_code == status.HTTP_409_CONFLICT
    assert activity.status == ActivityStatus.COMPLETED
    assert activity.completed_at == completed_at
    assert activity.events.count() == 2


def test_started_clears_stale_completion_timestamp_without_regressing_completed(
    lesson_activity,
):
    learner, activity = lesson_activity
    activity.completed_at = timezone.now()
    activity.save(update_fields=["completed_at", "updated_at"])

    response = _client(learner).post(
        _url(activity),
        {"event_type": "STARTED", "idempotency_key": "clear-stale-completion"},
        format="json",
    )

    activity.refresh_from_db()
    assert response.status_code == status.HTTP_200_OK
    assert activity.status == ActivityStatus.IN_PROGRESS
    assert activity.completed_at is None


def test_public_event_cannot_bypass_an_unprovisioned_assessment_activity(lesson_activity):
    learner, activity = lesson_activity
    activity.activity_type = ActivityType.PATHFINDER
    activity.save(update_fields=["activity_type", "updated_at"])

    response = _client(learner).post(
        _url(activity),
        {"event_type": "COMPLETED", "idempotency_key": "bypass-pathfinder"},
        format="json",
    )

    activity.refresh_from_db()
    assert response.status_code == status.HTTP_409_CONFLICT
    assert activity.status == ActivityStatus.PENDING
    assert activity.completed_at is None
    assert activity.events.count() == 0


def test_resource_less_lesson_cannot_be_started_or_completed(lesson_activity):
    learner, activity = lesson_activity
    activity.activity_type = ActivityType.LESSON
    activity.save(update_fields=["activity_type", "updated_at"])
    client = _client(learner)

    started = client.post(
        _url(activity),
        {"event_type": "STARTED", "idempotency_key": "blocked-lesson-start"},
        format="json",
    )
    completed = client.post(
        _url(activity),
        {"event_type": "COMPLETED", "idempotency_key": "blocked-lesson-complete"},
        format="json",
    )

    activity.refresh_from_db()
    assert started.status_code == status.HTTP_409_CONFLICT
    assert completed.status_code == status.HTTP_409_CONFLICT
    assert activity.status == ActivityStatus.PENDING
    assert activity.completed_at is None
    assert activity.events.count() == 0


def test_future_activity_cannot_be_started_before_its_learning_day(lesson_activity):
    learner, activity = lesson_activity
    activity.scheduled_for = timezone.now() + timezone.timedelta(days=1)
    activity.save(update_fields=["scheduled_for", "updated_at"])

    response = _client(learner).post(
        _url(activity),
        {"event_type": "STARTED", "idempotency_key": "future-start"},
        format="json",
    )

    activity.refresh_from_db()
    assert response.status_code == status.HTTP_409_CONFLICT
    assert activity.status == ActivityStatus.PENDING
    assert activity.events.count() == 0


def test_next_pending_excludes_future_work_but_recovers_in_progress_work(lesson_activity):
    _learner, activity = lesson_activity
    activity.scheduled_for = timezone.now() + timezone.timedelta(days=1)
    activity.save(update_fields=["scheduled_for", "updated_at"])

    assert next_pending_activity(activity.plan) is None
    assert next_scheduled_activity(activity.plan) == activity

    activity.status = ActivityStatus.IN_PROGRESS
    activity.save(update_fields=["status", "updated_at"])

    assert next_pending_activity(activity.plan) == activity


@pytest.mark.parametrize("terminal_status", [ActivityStatus.SKIPPED, ActivityStatus.EXPIRED])
def test_other_terminal_states_reject_public_events(lesson_activity, terminal_status):
    learner, activity = lesson_activity
    activity.status = terminal_status
    activity.save(update_fields=["status", "updated_at"])

    response = _client(learner).post(
        _url(activity),
        {"event_type": "STARTED", "idempotency_key": f"terminal-{terminal_status}"},
        format="json",
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert activity.events.count() == 0


def test_database_uniqueness_is_the_final_idempotency_race_guard(lesson_activity):
    _learner, activity = lesson_activity
    occurred_at = timezone.now()
    PlanActivityEvent.objects.create(
        activity=activity,
        event_type="STARTED",
        idempotency_key="database-race-guard",
        payload={},
        occurred_at=occurred_at,
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        PlanActivityEvent.objects.create(
            activity=activity,
            event_type="STARTED",
            idempotency_key="database-race-guard",
            payload={},
            occurred_at=occurred_at,
        )

    assert activity.events.filter(idempotency_key="database-race-guard").count() == 1


def test_activity_events_use_a_dedicated_throttle_scope():
    assert ActivityEventView.throttle_classes == (ScopedRateThrottle,)
    assert ActivityEventView.throttle_scope == "activity_event"
    assert settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["activity_event"] == "120/hour"
