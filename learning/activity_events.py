from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from learning.models import (
    ActivityStatus,
    ActivityType,
    PlanActivity,
    PlanActivityEvent,
    StudyPlanStatus,
)
from learning.services import (
    activity_is_due,
    adaptive_target_is_eligible,
    next_pending_activity,
)
from question_bank.services.content_access import (
    LOCAL_DRAFT_LESSON_GROUNDING_METADATA_KEY,
    LocalDraftPreviewUnavailable,
    is_local_draft_preview_lesson_candidate,
    local_draft_preview_lesson_grounding,
)

MAX_ACTIVITY_EVENT_IDEMPOTENCY_KEY_LENGTH = 64
MAX_ACTIVITY_EVENT_PAYLOAD_BYTES = 2_048
MAX_ACTIVITY_EVENT_PAYLOAD_DEPTH = 4

PUBLIC_ACTIVITY_EVENT_TYPES = frozenset({"STARTED", "COMPLETED"})
ASSESSMENT_ACTIVITY_TYPES = frozenset(
    {
        ActivityType.PATHFINDER,
        ActivityType.GUIDED_PRACTICE,
        ActivityType.DUE_REVIEW,
        ActivityType.TARGETED_TEST,
        ActivityType.REMEDIATION_CHECK,
        ActivityType.SENTINEL_TEST,
        ActivityType.MIXED_TEST,
        ActivityType.FULL_MOCK,
    }
)
TERMINAL_ACTIVITY_STATUSES = frozenset(
    {ActivityStatus.COMPLETED, ActivityStatus.SKIPPED, ActivityStatus.EXPIRED}
)


class ActivityEventError(Exception):
    """Base class for safe public activity-event failures."""


class ActivityEventNotFound(ActivityEventError):
    pass


class ActivityEventValidationError(ActivityEventError):
    pass


class ActivityEventConflict(ActivityEventError):
    pass


@dataclass(frozen=True)
class ActivityEventResult:
    activity: PlanActivity
    replayed: bool


def validate_activity_event_idempotency_key(value: str) -> str:
    key = value.strip()
    if not key:
        raise ActivityEventValidationError("An idempotency key is required.")
    if len(key) > MAX_ACTIVITY_EVENT_IDEMPOTENCY_KEY_LENGTH:
        raise ActivityEventValidationError(
            "The idempotency key must be at most "
            f"{MAX_ACTIVITY_EVENT_IDEMPOTENCY_KEY_LENGTH} characters."
        )
    return key


def _json_depth(value: Any) -> int:
    if isinstance(value, dict):
        return 1 + max((_json_depth(item) for item in value.values()), default=0)
    if isinstance(value, list):
        return 1 + max((_json_depth(item) for item in value), default=0)
    return 0


def canonical_activity_event_payload(payload: Any) -> bytes:
    if not isinstance(payload, dict):
        raise ActivityEventValidationError("payload must be a JSON object.")
    try:
        encoded = json.dumps(
            payload,
            allow_nan=False,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    except (RecursionError, TypeError, ValueError) as exc:
        raise ActivityEventValidationError("payload must contain valid JSON values.") from exc
    if len(encoded) > MAX_ACTIVITY_EVENT_PAYLOAD_BYTES:
        raise ActivityEventValidationError(
            f"payload must be at most {MAX_ACTIVITY_EVENT_PAYLOAD_BYTES} UTF-8 bytes."
        )
    try:
        depth = _json_depth(payload)
    except RecursionError as exc:
        raise ActivityEventValidationError(
            f"payload nesting must not exceed {MAX_ACTIVITY_EVENT_PAYLOAD_DEPTH} levels."
        ) from exc
    if depth > MAX_ACTIVITY_EVENT_PAYLOAD_DEPTH:
        raise ActivityEventValidationError(
            f"payload nesting must not exceed {MAX_ACTIVITY_EVENT_PAYLOAD_DEPTH} levels."
        )
    return encoded


def validate_activity_event_payload(payload: Any) -> dict[str, Any]:
    canonical_activity_event_payload(payload)
    return payload


def _assert_resource_less_preview_lesson_transition(
    *,
    activity: PlanActivity,
    learner: Any,
    event_type: str,
) -> None:
    if not is_local_draft_preview_lesson_candidate(activity):
        raise ActivityEventConflict(
            "This lesson requires its governed learning resource before it can be started or "
            "completed."
        )
    if activity.plan.status != StudyPlanStatus.ACTIVE:
        raise ActivityEventConflict(
            "This provisional lesson no longer belongs to the active study plan."
        )
    current_activity = next_pending_activity(activity.plan)
    if current_activity is None or current_activity.pk != activity.pk:
        raise ActivityEventConflict("This provisional lesson is no longer the current next action.")
    try:
        grounding = local_draft_preview_lesson_grounding(concept_id=activity.concept_id)
    except LocalDraftPreviewUnavailable as exc:
        raise ActivityEventConflict(
            "This lesson cannot be started or completed until a reviewed learning resource is "
            "published."
        ) from exc
    if activity.concept_id is None or not adaptive_target_is_eligible(
        learner,
        activity.plan.exam_cycle,
        activity.concept_id,
    ):
        raise ActivityEventConflict(
            "This lesson is no longer a current evidence-backed weak-area priority."
        )
    frozen = (activity.metadata or {}).get(LOCAL_DRAFT_LESSON_GROUNDING_METADATA_KEY)
    if frozen != grounding.snapshot():
        raise ActivityEventConflict(
            "This provisional lesson no longer matches its frozen grounding."
        )
    if event_type != "COMPLETED":
        return

    from tutor.models import TutorRun, TutorRunMode, TutorRunStatus

    terminal_runs = TutorRun.objects.filter(
        learner=learner,
        mode=TutorRunMode.LESSON,
        plan_activity=activity,
        prompt_version__in={
            "tutor-lesson-draft-preview-v1",
            "tutor-lesson-personal-use-source-review-v1",
        },
        requires_editorial_review=True,
    ).exclude(status__in={TutorRunStatus.PENDING, TutorRunStatus.FAILED})
    valid_terminal_run = next(
        (
            run
            for run in terminal_runs.order_by("-created_at")
            if bool(run.output)
            and bool(run.citations)
            and run.output.get("provisional_content") is True
            and run.output.get("human_review_status") == "NOT_COMPLETED"
            and run.output.get("lesson_review_status") == "NOT_INDEPENDENTLY_REVIEWED"
        ),
        None,
    )
    if valid_terminal_run is None:
        raise ActivityEventConflict(
            "Finish generating the grounded provisional lesson before marking it complete."
        )


@transaction.atomic
def record_public_activity_event(
    *,
    activity_id: UUID,
    learner: Any,
    event_type: str,
    payload: dict[str, Any],
    idempotency_key: str,
) -> ActivityEventResult:
    normalized_event_type = event_type.upper()
    if normalized_event_type not in PUBLIC_ACTIVITY_EVENT_TYPES:
        raise ActivityEventValidationError("event_type must be STARTED or COMPLETED.")
    key = validate_activity_event_idempotency_key(idempotency_key)
    canonical_payload = canonical_activity_event_payload(payload)

    try:
        activity = (
            PlanActivity.objects.select_for_update()
            .select_related("plan")
            .get(id=activity_id, plan__learner=learner)
        )
    except PlanActivity.DoesNotExist as exc:
        raise ActivityEventNotFound("Activity not found.") from exc

    existing = PlanActivityEvent.objects.filter(
        activity=activity,
        idempotency_key=key,
    ).first()
    if existing is not None:
        existing_payload = canonical_activity_event_payload(existing.payload)
        if existing.event_type != normalized_event_type or existing_payload != canonical_payload:
            raise ActivityEventConflict(
                "This idempotency key was already used for a different activity event."
            )
        return ActivityEventResult(activity=activity, replayed=True)

    if activity.test_form_id or activity.activity_type in ASSESSMENT_ACTIVITY_TYPES:
        raise ActivityEventConflict(
            "Assessment activities are updated only by the assessment state machine."
        )
    if activity.activity_type == ActivityType.LESSON and activity.resource_id is None:
        _assert_resource_less_preview_lesson_transition(
            activity=activity,
            learner=learner,
            event_type=normalized_event_type,
        )
    if activity.status in TERMINAL_ACTIVITY_STATUSES:
        raise ActivityEventConflict("This activity is already in a terminal state.")
    if activity.status not in {ActivityStatus.PENDING, ActivityStatus.IN_PROGRESS}:
        raise ActivityEventConflict(
            "This activity cannot accept that event from its current state."
        )
    if normalized_event_type == "STARTED" and activity.status != ActivityStatus.PENDING:
        raise ActivityEventConflict("This activity has already started.")
    if activity.status == ActivityStatus.PENDING and not activity_is_due(activity):
        raise ActivityEventConflict("This activity is not scheduled for today yet.")

    occurred_at = timezone.now()
    if normalized_event_type == "STARTED":
        activity.status = ActivityStatus.IN_PROGRESS
        activity.completed_at = None
    else:
        activity.status = ActivityStatus.COMPLETED
        activity.completed_at = occurred_at
    activity.save(update_fields=["status", "completed_at", "updated_at"])
    PlanActivityEvent.objects.create(
        activity=activity,
        event_type=normalized_event_type,
        idempotency_key=key,
        payload=payload,
        occurred_at=occurred_at,
    )
    return ActivityEventResult(activity=activity, replayed=False)
