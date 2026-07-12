from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import Learner, LearnerSession
from assessments.models import Attempt, ItemReport, OutboxEvent, QuestionMessage
from question_bank.models import EditorialQueueEntry


class LearnerDeletionError(ValueError):
    pass


class LearnerDeletionAuthenticationError(LearnerDeletionError):
    pass


@dataclass(frozen=True)
class LearnerDeletionResult:
    learner_id: str
    user_deleted: bool
    preserved_editorial_entries: int
    outbox_events_deleted: int


@transaction.atomic
def delete_learner_data(
    *,
    learner_id: Any,
    current_password: str | None = None,
) -> LearnerDeletionResult:
    """Erase a learner and login while retaining only de-identified editorial safety work."""

    try:
        learner = (
            Learner.objects.select_for_update(of=("self",))
            .select_related("user")
            .get(pk=learner_id)
        )
    except Learner.DoesNotExist as exc:
        raise LearnerDeletionError("Learner account not found.") from exc
    user = learner.user
    if user is not None and (not current_password or not user.check_password(current_password)):
        raise LearnerDeletionAuthenticationError(
            "The current password is required to delete a registered account."
        )

    report_ids = list(
        ItemReport.objects.select_for_update().filter(learner=learner).values_list("id", flat=True)
    )
    attempt_ids = list(Attempt.objects.filter(learner=learner).values_list("id", flat=True))
    message_ids = list(
        QuestionMessage.objects.filter(thread__learner=learner).values_list("id", flat=True)
    )
    owned_aggregate_ids = [*attempt_ids, *report_ids, *message_ids]
    outbox_filter = Q(payload__learner_id=str(learner.id)) | Q(aggregate_id__in=owned_aggregate_ids)
    outbox_events = OutboxEvent.objects.select_for_update().filter(outbox_filter)
    outbox_event_ids = list(outbox_events.values_list("id", flat=True))

    editorial_entries = EditorialQueueEntry.objects.select_for_update().filter(
        Q(report_id__in=report_ids) | Q(source_event_id__in=outbox_event_ids)
    )
    preserved_editorial_entries = editorial_entries.count()
    editorial_entries.update(
        report=None,
        source_event=None,
        updated_at=timezone.now(),
    )
    outbox_events_deleted, _ = outbox_events.delete()

    learner_id_text = str(learner.id)
    learner.delete()
    if user is not None:
        user.delete()
    return LearnerDeletionResult(
        learner_id=learner_id_text,
        user_deleted=user is not None,
        preserved_editorial_entries=preserved_editorial_entries,
        outbox_events_deleted=outbox_events_deleted,
    )


def purge_expired_guest_learners(
    *,
    grace_days: int = 7,
    batch_size: int = 100,
    now=None,
) -> dict[str, int]:
    """Delete expired guest identities after a grace period, never registered learners."""

    grace_days = max(1, min(int(grace_days), 365))
    batch_size = max(1, min(int(batch_size), 1000))
    now = now or timezone.now()
    cutoff = now - timedelta(days=grace_days)
    candidate_ids = []
    candidate_pool = (
        Learner.objects.filter(user__isnull=True)
        .order_by("created_at")
        .values_list("id", "created_at")[: batch_size * 3]
    )
    for learner_id, created_at in candidate_pool:
        sessions = LearnerSession.objects.filter(learner_id=learner_id)
        if sessions.filter(revoked_at__isnull=True, expires_at__gt=now).exists():
            continue
        last_expiry = sessions.order_by("-expires_at").values_list("expires_at", flat=True).first()
        if (last_expiry is None and created_at <= cutoff) or (
            last_expiry is not None and last_expiry <= cutoff
        ):
            candidate_ids.append(learner_id)
        if len(candidate_ids) >= batch_size:
            break
    deleted = 0
    skipped = 0
    for learner_id in candidate_ids:
        if LearnerSession.objects.filter(
            learner_id=learner_id,
            revoked_at__isnull=True,
            expires_at__gt=now,
        ).exists():
            skipped += 1
            continue
        try:
            delete_learner_data(learner_id=learner_id)
        except (LearnerDeletionAuthenticationError, LearnerDeletionError):
            skipped += 1
        else:
            deleted += 1
    return {"seen": len(candidate_ids), "deleted": deleted, "skipped": skipped}
