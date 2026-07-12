from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone

from assessments.models import ItemReport
from learning.integration import invalidate_item_learning_evidence
from question_bank.models import EditorialQueueEntry, ItemVersion


class EditorialAdjudicationError(ValueError):
    pass


class EditorialAdjudicationConflict(EditorialAdjudicationError):
    pass


class EditorialAdjudicationNotFound(EditorialAdjudicationError):
    pass


@dataclass(frozen=True)
class EditorialAdjudicationResult:
    entry_id: str
    decision: str
    status: str
    item_version_id: str
    item_status: str
    invalidated_evidence_count: int
    adjudicated_by: str
    adjudicated_at: Any


def _result(entry: EditorialQueueEntry) -> EditorialAdjudicationResult:
    return EditorialAdjudicationResult(
        entry_id=str(entry.id),
        decision=entry.adjudication_decision,
        status=entry.status,
        item_version_id=str(entry.item_version_id),
        item_status=entry.item_version.status,
        invalidated_evidence_count=entry.invalidated_evidence_count,
        adjudicated_by=entry.adjudicated_by,
        adjudicated_at=entry.adjudicated_at,
    )


def adjudicate_answer_key_dispute(
    *,
    entry_id: Any,
    decision: str,
    reviewer: str,
    resolution_notes: str,
    idempotency_key: str,
) -> EditorialAdjudicationResult:
    """Atomically close a key dispute and mutate evidence only after an uphold decision."""

    decision = decision.strip().upper()
    reviewer = reviewer.strip()
    resolution_notes = resolution_notes.strip()
    idempotency_key = idempotency_key.strip()
    if decision not in {
        EditorialQueueEntry.AdjudicationDecision.UPHOLD,
        EditorialQueueEntry.AdjudicationDecision.REJECT,
    }:
        raise EditorialAdjudicationError("Decision must be UPHOLD or REJECT.")
    if not reviewer:
        raise EditorialAdjudicationError("A staff reviewer identity is required.")
    if not resolution_notes:
        raise EditorialAdjudicationError("Resolution notes are required.")
    if not idempotency_key or len(idempotency_key) > 128:
        raise EditorialAdjudicationError("A valid idempotency key is required.")

    try:
        with transaction.atomic():
            entry = (
                EditorialQueueEntry.objects.select_for_update(of=("self",))
                .select_related("report", "item_version")
                .get(pk=entry_id)
            )
            duplicate_key = (
                EditorialQueueEntry.objects.filter(adjudication_key=idempotency_key)
                .exclude(pk=entry.pk)
                .exists()
            )
            if duplicate_key:
                raise EditorialAdjudicationConflict(
                    "The idempotency key was already used for another editorial decision."
                )
            if entry.adjudication_decision != EditorialQueueEntry.AdjudicationDecision.PENDING:
                if (
                    entry.adjudication_decision == decision
                    and entry.adjudication_key == idempotency_key
                ):
                    return _result(entry)
                raise EditorialAdjudicationConflict(
                    "This editorial report has already received a different adjudication."
                )
            if entry.report_category != ItemReport.Category.INCORRECT_KEY:
                raise EditorialAdjudicationError(
                    "Only potential answer-key reports use this adjudication workflow."
                )

            item_version = ItemVersion.objects.select_for_update().get(pk=entry.item_version_id)
            invalidated_count = 0
            adjudicated_at = timezone.now()
            if decision == EditorialQueueEntry.AdjudicationDecision.UPHOLD:
                ItemVersion.objects.filter(pk=item_version.pk).update(
                    status=ItemVersion.Status.QUARANTINED,
                    is_current=False,
                    updated_at=adjudicated_at,
                )
                item_version.status = ItemVersion.Status.QUARANTINED
                item_version.is_current = False
                invalidated_count = invalidate_item_learning_evidence(
                    item_version,
                    reason="EDITORIAL_KEY_DISPUTE_UPHELD",
                )
                entry.status = EditorialQueueEntry.Status.RESOLVED
                report_status = ItemReport.Status.RESOLVED
            else:
                entry.status = EditorialQueueEntry.Status.DISMISSED
                report_status = ItemReport.Status.DISMISSED

            if entry.report_id:
                ItemReport.objects.filter(pk=entry.report_id).update(
                    status=report_status,
                    resolution_notes=resolution_notes,
                    updated_at=adjudicated_at,
                )
            entry.adjudication_decision = decision
            entry.adjudication_key = idempotency_key
            entry.adjudicated_by = reviewer[:255]
            entry.adjudicated_at = adjudicated_at
            entry.assigned_to = reviewer[:255]
            entry.resolution_notes = resolution_notes
            entry.invalidated_evidence_count = invalidated_count
            entry.save(
                update_fields=(
                    "status",
                    "adjudication_decision",
                    "adjudication_key",
                    "adjudicated_by",
                    "adjudicated_at",
                    "assigned_to",
                    "resolution_notes",
                    "invalidated_evidence_count",
                    "updated_at",
                )
            )
            entry.item_version = item_version
            return _result(entry)
    except EditorialQueueEntry.DoesNotExist as exc:
        raise EditorialAdjudicationNotFound("Editorial queue entry not found.") from exc
    except IntegrityError as exc:
        raise EditorialAdjudicationConflict(
            "The adjudication could not be committed because its idempotency key is in use."
        ) from exc
