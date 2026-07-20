from __future__ import annotations

import math
from datetime import timedelta
from uuid import UUID

from django.conf import settings
from django.db import connection
from django.utils import timezone

from accounts.models import Learner
from assessments.exceptions import AssessmentCreationLimited, IdempotencyConflict
from assessments.models import Attempt, TestForm

DEFAULT_CREATION_COOLDOWN_SECONDS = 15
DEFAULT_GUEST_CREATION_COOLDOWN_SECONDS = 30
DEFAULT_DAILY_CREATION_LIMIT = 12
DEFAULT_GUEST_DAILY_CREATION_LIMIT = 6
DEFAULT_FULL_MOCK_DAILY_LIMIT = 2
DEFAULT_GUEST_FULL_MOCK_DAILY_LIMIT = 1
DEFAULT_RESPONSE_EVENTS_PER_ITEM_LIMIT = 8


def _positive_setting(name: str, default: int) -> int:
    try:
        value = int(getattr(settings, name, default))
    except (TypeError, ValueError):
        return default
    return max(1, value)


def _nonnegative_setting(name: str, default: int) -> int:
    try:
        value = int(getattr(settings, name, default))
    except (TypeError, ValueError):
        return default
    return max(0, value)


def response_event_limit() -> int:
    return _positive_setting(
        "ASSESSMENT_RESPONSE_EVENTS_PER_ITEM_LIMIT",
        DEFAULT_RESPONSE_EVENTS_PER_ITEM_LIMIT,
    )


def lock_and_check_assessment_creation(
    *,
    learner: Learner,
    mode: str,
    idempotency_key: str = "",
    creation_fingerprint: str = "",
    enforce_cooldown: bool = True,
    replace_in_flight_attempt_id: UUID | str | None = None,
    now=None,
) -> tuple[Learner, Attempt | None, Attempt | None]:
    """Serialize learner allocations and enforce a rolling-day storage budget.

    Callers must keep the surrounding transaction open through form assembly and
    attempt creation. Idempotent retries are resolved before any cooldown or quota.
    """

    if not connection.in_atomic_block:
        raise RuntimeError("Assessment creation limits require an atomic transaction.")
    locked_learner = Learner.objects.select_for_update().get(pk=learner.pk)
    if idempotency_key:
        existing = (
            Attempt.objects.filter(
                learner=locked_learner,
                creation_idempotency_key=idempotency_key,
            )
            .select_related("test_form")
            .first()
        )
        if existing is not None:
            if existing.creation_fingerprint != creation_fingerprint:
                raise IdempotencyConflict(
                    "The idempotency key was already used for another assessment."
                )
            return locked_learner, existing, None

    in_flight = (
        Attempt.objects.filter(
            learner=locked_learner,
            status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
        )
        .select_related("test_form")
        .order_by("created_at")
        .first()
    )
    replacing_in_flight = (
        in_flight is not None
        and replace_in_flight_attempt_id is not None
        and str(in_flight.pk) == str(replace_in_flight_attempt_id)
    )
    if in_flight is not None and not replacing_in_flight:
        return locked_learner, None, in_flight

    is_guest = locked_learner.user_id is None
    cooldown_seconds = _nonnegative_setting(
        (
            "ASSESSMENT_GUEST_CREATION_COOLDOWN_SECONDS"
            if is_guest
            else "ASSESSMENT_CREATION_COOLDOWN_SECONDS"
        ),
        (
            DEFAULT_GUEST_CREATION_COOLDOWN_SECONDS
            if is_guest
            else DEFAULT_CREATION_COOLDOWN_SECONDS
        ),
    )
    daily_limit = _positive_setting(
        "ASSESSMENT_GUEST_DAILY_LIMIT" if is_guest else "ASSESSMENT_DAILY_LIMIT",
        DEFAULT_GUEST_DAILY_CREATION_LIMIT if is_guest else DEFAULT_DAILY_CREATION_LIMIT,
    )
    full_mock_limit = _positive_setting(
        (
            "ASSESSMENT_GUEST_FULL_MOCK_DAILY_LIMIT"
            if is_guest
            else "ASSESSMENT_FULL_MOCK_DAILY_LIMIT"
        ),
        (DEFAULT_GUEST_FULL_MOCK_DAILY_LIMIT if is_guest else DEFAULT_FULL_MOCK_DAILY_LIMIT),
    )
    current_time = now or timezone.now()
    rolling_start = current_time - timedelta(hours=24)
    recent_attempts = Attempt.objects.filter(
        learner=locked_learner,
        created_at__gte=rolling_start,
    )
    latest_created_at = (
        recent_attempts.order_by("-created_at").values_list("created_at", flat=True).first()
    )
    if enforce_cooldown and latest_created_at is not None:
        remaining = cooldown_seconds - (current_time - latest_created_at).total_seconds()
        if remaining > 0:
            retry_after = math.ceil(remaining)
            raise AssessmentCreationLimited(
                "Please wait before creating another assessment.",
                code="assessment_creation_cooldown",
                retry_after_seconds=retry_after,
                retry_at=current_time + timedelta(seconds=retry_after),
            )
    recent_attempt_count = recent_attempts.count()
    if recent_attempt_count >= daily_limit:
        oldest = recent_attempts.order_by("created_at").values_list("created_at", flat=True).first()
        retry_at = (
            oldest + timedelta(hours=24)
            if oldest is not None
            else current_time + timedelta(hours=24)
        )
        retry_after = max(1, math.ceil((retry_at - current_time).total_seconds()))
        latest_completed_attempt_id = (
            recent_attempts.filter(
                status=Attempt.Status.COMPLETED,
                result__isnull=False,
            )
            .order_by("-completed_at", "-created_at")
            .values_list("pk", flat=True)
            .first()
        )
        raise AssessmentCreationLimited(
            "The daily assessment creation limit has been reached.",
            code="assessment_daily_limit",
            retry_after_seconds=retry_after,
            retry_at=retry_at,
            limit=daily_limit,
            attempts_used=recent_attempt_count,
            latest_completed_attempt_id=latest_completed_attempt_id,
        )
    if (
        mode == TestForm.Mode.FULL_MOCK
        and recent_attempts.filter(test_form__mode=TestForm.Mode.FULL_MOCK).count()
        >= full_mock_limit
    ):
        oldest_full_mock = (
            recent_attempts.filter(test_form__mode=TestForm.Mode.FULL_MOCK)
            .order_by("created_at")
            .values_list("created_at", flat=True)
            .first()
        )
        retry_after = max(
            1,
            (
                math.ceil((oldest_full_mock + timedelta(hours=24) - current_time).total_seconds())
                if oldest_full_mock is not None
                else 86_400
            ),
        )
        retry_at = current_time + timedelta(seconds=retry_after)
        latest_completed_attempt_id = (
            recent_attempts.filter(
                status=Attempt.Status.COMPLETED,
                result__isnull=False,
            )
            .order_by("-completed_at", "-created_at")
            .values_list("pk", flat=True)
            .first()
        )
        raise AssessmentCreationLimited(
            "The daily full-mock creation limit has been reached.",
            code="full_mock_daily_limit",
            retry_after_seconds=retry_after,
            retry_at=retry_at,
            limit=full_mock_limit,
            attempts_used=recent_attempts.filter(test_form__mode=TestForm.Mode.FULL_MOCK).count(),
            latest_completed_attempt_id=latest_completed_attempt_id,
        )
    return locked_learner, None, None
