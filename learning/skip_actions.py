from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone

from accounts.models import Learner
from assessments.models import Attempt
from learning.activity_events import (
    ActivityEventValidationError,
    validate_activity_event_idempotency_key,
)
from learning.models import (
    ActivityStatus,
    NextActionSkipRequest,
    PlanActivity,
    PlanActivityEvent,
    StudyPlan,
    StudyPlanStatus,
)
from learning.services import next_pending_activity, next_scheduled_activity

MAX_SKIP_REASON_LENGTH = 500


class NextActionSkipError(Exception):
    """Base class for safe next-action skip failures."""


class NextActionSkipValidationError(NextActionSkipError):
    pass


class NextActionSkipConflict(NextActionSkipError):
    pass


class NextActionSkipNoActivePlan(NextActionSkipError):
    pass


class NextActionSkipNoDueActivity(NextActionSkipError):
    def __init__(self, plan: StudyPlan):
        super().__init__("No plan activity is due.")
        self.plan = plan


@dataclass(frozen=True)
class NextActionSkipResult:
    skipped_activity: PlanActivity
    next_activity: PlanActivity | None
    next_scheduled_activity: PlanActivity | None
    plan_complete: bool
    replayed: bool


def _normalize_reason(reason: str) -> str:
    normalized = reason.strip() or "Not now"
    if len(normalized) > MAX_SKIP_REASON_LENGTH:
        raise NextActionSkipValidationError(
            f"The skip reason must be at most {MAX_SKIP_REASON_LENGTH} characters."
        )
    return normalized


def _request_fingerprint(reason: str) -> str:
    canonical = json.dumps(
        {"reason": reason},
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _existing_request(
    *,
    learner: Learner,
    idempotency_key: str,
) -> NextActionSkipRequest | None:
    return (
        NextActionSkipRequest.objects.select_related("activity__plan")
        .filter(learner=learner, idempotency_key=idempotency_key)
        .first()
    )


def _assert_same_request(
    request_record: NextActionSkipRequest,
    *,
    request_fingerprint: str,
) -> None:
    if request_record.request_fingerprint != request_fingerprint:
        raise NextActionSkipConflict(
            "This idempotency key was already used for a different skip request."
        )


def _activity_from_snapshot(
    request_record: NextActionSkipRequest,
    field: str,
) -> PlanActivity | None:
    activity_id = request_record.response_snapshot.get(field)
    if not activity_id:
        return None
    return PlanActivity.objects.filter(
        pk=activity_id,
        plan_id=request_record.activity.plan_id,
    ).first()


def _replay_result(request_record: NextActionSkipRequest) -> NextActionSkipResult:
    return NextActionSkipResult(
        skipped_activity=request_record.activity,
        next_activity=_activity_from_snapshot(request_record, "next_activity_id"),
        next_scheduled_activity=_activity_from_snapshot(
            request_record,
            "next_scheduled_activity_id",
        ),
        plan_complete=bool(request_record.response_snapshot.get("plan_complete", False)),
        replayed=True,
    )


@transaction.atomic
def skip_next_action(
    *,
    learner: Learner,
    reason: str,
    idempotency_key: str,
) -> NextActionSkipResult:
    """Skip exactly one next activity with durable, race-safe retry semantics.

    Lock order intentionally matches provisioning: active plan first, then the selected
    activity. Any linked in-flight attempt is locked before it can be abandoned or
    rejected, which also serializes this transition with assessment start.
    """

    try:
        key = validate_activity_event_idempotency_key(idempotency_key)
    except ActivityEventValidationError as exc:
        raise NextActionSkipValidationError(str(exc)) from exc
    normalized_reason = _normalize_reason(reason)
    fingerprint = _request_fingerprint(normalized_reason)

    existing = _existing_request(learner=learner, idempotency_key=key)
    if existing is not None:
        _assert_same_request(existing, request_fingerprint=fingerprint)
        return _replay_result(existing)

    plan = (
        StudyPlan.objects.select_for_update(of=("self",))
        .filter(learner=learner, status=StudyPlanStatus.ACTIVE)
        .first()
    )
    if plan is None:
        raise NextActionSkipNoActivePlan("No active plan exists.")

    # A concurrent duplicate may have been invisible before it committed and released
    # the plan lock. Recheck after acquiring the shared provisioning/skip mutex.
    existing = _existing_request(learner=learner, idempotency_key=key)
    if existing is not None:
        _assert_same_request(existing, request_fingerprint=fingerprint)
        return _replay_result(existing)

    activity = next_pending_activity(plan, for_update=True)
    if activity is None:
        raise NextActionSkipNoDueActivity(plan)

    occurred_at = timezone.now()
    if activity.test_form_id:
        attempts = list(
            Attempt.objects.select_for_update(of=("self",))
            .filter(
                learner=learner,
                test_form_id=activity.test_form_id,
                status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
            )
            .order_by("pk")
        )
        if any(attempt.status == Attempt.Status.ACTIVE for attempt in attempts):
            raise NextActionSkipConflict(
                "An active assessment must be completed or explicitly abandoned before skipping."
            )
        for attempt in attempts:
            attempt.status = Attempt.Status.ABANDONED
            attempt.abandoned_at = occurred_at
            attempt.current_section = None
            attempt.save(update_fields=("status", "abandoned_at", "current_section", "updated_at"))

    if PlanActivityEvent.objects.filter(
        activity=activity,
        idempotency_key=key,
    ).exists():
        raise NextActionSkipConflict(
            "This idempotency key was already used for a different activity event."
        )

    activity.status = ActivityStatus.SKIPPED
    activity.completed_at = None
    activity.save(update_fields=("status", "completed_at", "updated_at"))
    PlanActivityEvent.objects.create(
        activity=activity,
        event_type="SKIPPED",
        idempotency_key=key,
        payload={"reason": normalized_reason},
        occurred_at=occurred_at,
    )

    following = next_pending_activity(plan)
    future = next_scheduled_activity(plan) if following is None else None
    plan_complete = following is None and future is None
    response_snapshot = {
        "next_activity_id": str(following.pk) if following is not None else None,
        "next_scheduled_activity_id": str(future.pk) if future is not None else None,
        "plan_complete": plan_complete,
    }
    NextActionSkipRequest.objects.create(
        learner=learner,
        activity=activity,
        idempotency_key=key,
        request_fingerprint=fingerprint,
        response_snapshot=response_snapshot,
    )
    return NextActionSkipResult(
        skipped_activity=activity,
        next_activity=following,
        next_scheduled_activity=future,
        plan_complete=plan_complete,
        replayed=False,
    )
