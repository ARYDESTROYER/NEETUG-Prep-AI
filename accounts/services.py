from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import Learner, LearnerIdentityTransition, LearnerSession
from assessments.models import (
    Attempt,
    ItemReport,
    OutboxEvent,
    QuestionMessage,
    ResponseEvent,
)
from question_bank.models import EditorialQueueEntry


class LearnerDeletionError(ValueError):
    pass


class LearnerDeletionAuthenticationError(LearnerDeletionError):
    pass


class LearnerIdentityTransitionError(ValueError):
    pass


class LearnerIdentityConflict(LearnerIdentityTransitionError):
    """The destination learner already owns evidence that must not be discarded."""


@dataclass(frozen=True)
class LearnerIdentityTransitionResult:
    learner: Learner
    session: LearnerSession
    raw_token: str
    retired_learner_id: str | None


_LEARNER_PREFERENCE_FIELDS = frozenset(
    {
        "timezone",
        "daily_minutes",
        "target_score",
        "onboarding_metadata",
    }
)


def _learner_owns_history(*, learner: Learner) -> bool:
    """Return whether a learner owns anything other than revocable sessions.

    Discovering reverse relations from the model keeps this safety gate closed when
    a new learner-owned table or direct profile field is added. A destination may be
    retired only when its profile has default values, it has never been a canonical
    transition identity, and every related table except sessions is empty. No attempt,
    evidence, preference, consent, plan, forecast, report, or tutor record is ever
    reassigned or deleted by identity continuation.
    """

    ignored_profile_fields = {"id", "user", "created_at", "updated_at"}
    for field in Learner._meta.concrete_fields:
        if field.name in ignored_profile_fields:
            continue
        if getattr(learner, field.attname) != field.get_default():
            return True
    if LearnerIdentityTransition.objects.filter(canonical_learner_id_snapshot=learner.pk).exists():
        return True
    for relation in Learner._meta.related_objects:
        related_model = relation.related_model
        if isinstance(related_model, str):
            # App-ready reverse relations are resolved model classes. Treat an
            # unexpectedly unresolved relation as owned history so retirement
            # remains fail-closed.
            return True
        if related_model is LearnerSession:
            continue
        relation_field_name = relation.field.name
        if related_model._base_manager.filter(**{f"{relation_field_name}_id": learner.pk}).exists():
            return True
    return False


@transaction.atomic
def continue_guest_as_account(
    *,
    guest_learner_id: Any,
    guest_session_id: Any,
    user_id: Any,
    kind: str,
    preference_updates: dict[str, Any] | None = None,
) -> LearnerIdentityTransitionResult:
    """Attach an authenticated account to a guest without rewriting learning evidence.

    A new account, an account with no learner, or an account whose learner owns only
    sessions can safely adopt the guest learner UUID. When both learner records own
    educational history, the transaction fails closed and preserves both graphs for
    a future explicit reconciliation workflow.
    """

    if kind not in LearnerIdentityTransition.Kind.values:
        raise LearnerIdentityTransitionError("Unknown learner identity transition kind.")
    preference_updates = preference_updates or {}
    unknown_fields = preference_updates.keys() - _LEARNER_PREFERENCE_FIELDS
    if unknown_fields:
        raise LearnerIdentityTransitionError("Unsupported learner preference update.")

    try:
        guest = (
            Learner.objects.select_for_update(of=("self",))
            .select_related("user")
            .get(pk=guest_learner_id)
        )
        request_session = LearnerSession.objects.select_for_update().get(pk=guest_session_id)
    except (Learner.DoesNotExist, LearnerSession.DoesNotExist) as exc:
        raise LearnerIdentityTransitionError(
            "The anonymous learner session is no longer available."
        ) from exc

    now = timezone.now()
    if (
        request_session.learner_id != guest.pk
        or request_session.kind != LearnerSession.Kind.ANONYMOUS
        or request_session.revoked_at is not None
        or request_session.is_expired(at=now)
        or guest.user_id is not None
    ):
        raise LearnerIdentityTransitionError(
            "Only a current anonymous learner session can continue into an account."
        )

    User = get_user_model()
    try:
        user = User._default_manager.select_for_update().get(pk=user_id)
    except User.DoesNotExist as exc:
        raise LearnerIdentityTransitionError("The destination account is unavailable.") from exc
    if not user.is_active:
        raise LearnerIdentityTransitionError("The destination account is inactive.")

    destination = Learner.objects.select_for_update(of=("self",)).filter(user_id=user.pk).first()
    retired_learner_id: str | None = None
    if destination is not None:
        if destination.pk == guest.pk:
            raise LearnerIdentityTransitionError(
                "The anonymous learner has already continued into this account."
            )
        if _learner_owns_history(learner=destination):
            raise LearnerIdentityConflict(
                "This account and this guest both have learning history; neither was changed."
            )
        retired_learner_id = str(destination.pk)
        destination.delete()

    for field, value in preference_updates.items():
        setattr(guest, field, value)
    guest.user = user
    guest.save(update_fields=("user", *preference_updates.keys(), "updated_at"))

    LearnerSession.objects.filter(learner=guest, revoked_at__isnull=True).update(
        revoked_at=now,
        updated_at=now,
    )
    replacement, raw_token = LearnerSession.objects.issue(
        learner=guest,
        kind=LearnerSession.Kind.ACCOUNT,
    )
    LearnerIdentityTransition.objects.create(
        kind=kind,
        canonical_learner_id_snapshot=guest.pk,
        retired_learner_id_snapshot=retired_learner_id,
        request_session_id_snapshot=request_session.pk,
    )
    return LearnerIdentityTransitionResult(
        learner=guest,
        session=replacement,
        raw_token=raw_token,
        retired_learner_id=retired_learner_id,
    )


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

    # ResponseEvent is append-only during ordinary product operation, but privacy
    # erasure must remove it before cascading through AttemptSection. Its protected
    # section reference otherwise prevents Django's collector from deleting the
    # learner even though both the event and section belong to that learner.
    ResponseEvent.objects.filter(learner=learner).delete()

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
