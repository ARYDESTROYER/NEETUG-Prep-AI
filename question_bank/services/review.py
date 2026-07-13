from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone

from question_bank.models import (
    ContentReviewDecision,
    ContentSource,
    ItemVersion,
    ReviewStatus,
)


class ContentReviewError(ValueError):
    pass


class ContentReviewConflict(ContentReviewError):
    pass


@dataclass(frozen=True, slots=True)
class ReviewDecisionResult:
    decision_id: str
    target_id: str
    gate: str
    decision: str
    reviewer: str
    decided_at: Any


ITEM_GATE_FIELDS: dict[str, tuple[str, str, str]] = {
    ContentReviewDecision.Gate.MEDICAL: (
        "medical_review_status",
        "medical_reviewer",
        "medical_reviewed_at",
    ),
    ContentReviewDecision.Gate.ITEM_WRITING: (
        "item_writing_review_status",
        "item_writing_reviewer",
        "item_writing_reviewed_at",
    ),
    ContentReviewDecision.Gate.ITEM_SOURCE: (
        "source_review_status",
        "source_reviewer",
        "source_reviewed_at",
    ),
    ContentReviewDecision.Gate.ITEM_RIGHTS: (
        "rights_review_status",
        "rights_reviewer",
        "rights_reviewed_at",
    ),
}


def _fingerprint(payload: dict[str, str]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _validated_inputs(
    *, gate: str, decision: str, reviewer: str, notes: str, idempotency_key: str
) -> tuple[str, str, str, str, str]:
    gate = gate.strip().upper()
    decision = decision.strip().upper()
    reviewer = reviewer.strip()
    notes = notes.strip()
    idempotency_key = idempotency_key.strip()
    if gate not in ContentReviewDecision.Gate.values:
        raise ContentReviewError("Unknown content review gate.")
    if decision not in {ReviewStatus.APPROVED, ReviewStatus.REJECTED}:
        raise ContentReviewError("Review decision must be APPROVED or REJECTED.")
    if not reviewer:
        raise ContentReviewError("A named reviewer identity is required.")
    if not notes:
        raise ContentReviewError("Review notes are required.")
    if not idempotency_key or len(idempotency_key) > 128:
        raise ContentReviewError("A valid idempotency key is required.")
    return gate, decision, reviewer[:255], notes, idempotency_key


def _result(decision: ContentReviewDecision) -> ReviewDecisionResult:
    target_id = decision.item_version_id or decision.source_id
    return ReviewDecisionResult(
        decision_id=str(decision.pk),
        target_id=str(target_id),
        gate=decision.gate,
        decision=decision.decision,
        reviewer=decision.reviewer,
        decided_at=decision.decided_at,
    )


def _existing_decision(*, idempotency_key: str, fingerprint: str) -> ReviewDecisionResult | None:
    existing = ContentReviewDecision.objects.filter(idempotency_key=idempotency_key).first()
    if existing is None:
        return None
    if existing.request_fingerprint != fingerprint:
        raise ContentReviewConflict(
            "The idempotency key was already used for another review decision."
        )
    return _result(existing)


@transaction.atomic
def review_item_version(
    *,
    item_version_id: Any,
    gate: str,
    decision: str,
    reviewer: str,
    notes: str,
    idempotency_key: str,
) -> ReviewDecisionResult:
    gate, decision, reviewer, notes, idempotency_key = _validated_inputs(
        gate=gate,
        decision=decision,
        reviewer=reviewer,
        notes=notes,
        idempotency_key=idempotency_key,
    )
    if gate not in ContentReviewDecision.ITEM_GATES:
        raise ContentReviewError("This gate applies to a content source, not an item version.")
    fingerprint = _fingerprint(
        {
            "target_type": "item_version",
            "target_id": str(item_version_id),
            "gate": gate,
            "decision": decision,
            "reviewer": reviewer,
            "notes": notes,
        }
    )
    existing = _existing_decision(idempotency_key=idempotency_key, fingerprint=fingerprint)
    if existing is not None:
        return existing

    version = ItemVersion.objects.select_for_update().select_related("item").get(pk=item_version_id)
    if version.content_is_locked:
        raise ContentReviewError(
            "Published or quarantined versions cannot be reviewed in place; create a revision."
        )
    if decision == ReviewStatus.APPROVED and gate in {
        ContentReviewDecision.Gate.MEDICAL,
        ContentReviewDecision.Gate.ITEM_WRITING,
    }:
        counterpart = (
            ContentReviewDecision.Gate.ITEM_WRITING
            if gate == ContentReviewDecision.Gate.MEDICAL
            else ContentReviewDecision.Gate.MEDICAL
        )
        if ContentReviewDecision.objects.filter(
            item_version=version,
            gate=counterpart,
            decision=ReviewStatus.APPROVED,
            reviewer__iexact=reviewer,
        ).exists():
            raise ContentReviewError(
                "Clinical and item-writing approval require different named reviewers."
            )

    decided_at = timezone.now()
    status_field, reviewer_field, reviewed_at_field = ITEM_GATE_FIELDS[gate]
    setattr(version, status_field, decision)
    setattr(version, reviewer_field, reviewer)
    setattr(version, reviewed_at_field, decided_at)
    if gate == ContentReviewDecision.Gate.MEDICAL and version.status == ItemVersion.Status.DRAFT:
        version.status = ItemVersion.Status.MEDICAL_REVIEW
        update_fields: tuple[str, ...] = (
            status_field,
            reviewer_field,
            reviewed_at_field,
            "status",
            "updated_at",
        )
    else:
        update_fields = (status_field, reviewer_field, reviewed_at_field, "updated_at")
    version.save(update_fields=update_fields)
    try:
        audit = ContentReviewDecision.objects.create(
            item_version=version,
            gate=gate,
            decision=decision,
            reviewer=reviewer,
            notes=notes,
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
            decided_at=decided_at,
        )
    except IntegrityError as exc:
        raise ContentReviewConflict("The review idempotency key is already in use.") from exc
    return _result(audit)


@transaction.atomic
def review_content_source(
    *,
    source_id: Any,
    gate: str,
    decision: str,
    reviewer: str,
    notes: str,
    idempotency_key: str,
) -> ReviewDecisionResult:
    gate, decision, reviewer, notes, idempotency_key = _validated_inputs(
        gate=gate,
        decision=decision,
        reviewer=reviewer,
        notes=notes,
        idempotency_key=idempotency_key,
    )
    if gate not in ContentReviewDecision.SOURCE_GATES:
        raise ContentReviewError("This gate applies to an item version, not a content source.")
    fingerprint = _fingerprint(
        {
            "target_type": "source",
            "target_id": str(source_id),
            "gate": gate,
            "decision": decision,
            "reviewer": reviewer,
            "notes": notes,
        }
    )
    existing = _existing_decision(idempotency_key=idempotency_key, fingerprint=fingerprint)
    if existing is not None:
        return existing

    source = ContentSource.objects.select_for_update().get(pk=source_id)
    if source.item_versions.filter(status__in=ItemVersion.LOCKED_CONTENT_STATUSES).exists():
        raise ContentReviewError(
            "A source used by published content cannot be reviewed in place; create a new source."
        )
    decided_at = timezone.now()
    if gate == ContentReviewDecision.Gate.SOURCE_EDITORIAL:
        source.approval_status = decision
        update_fields = ("approval_status", "reviewed_by", "reviewed_at", "updated_at")
    else:
        source.rights_status = (
            ContentSource.RightsStatus.APPROVED
            if decision == ReviewStatus.APPROVED
            else ContentSource.RightsStatus.REJECTED
        )
        update_fields = ("rights_status", "reviewed_by", "reviewed_at", "updated_at")
    source.reviewed_by = reviewer
    source.reviewed_at = decided_at
    source.save(update_fields=update_fields)
    try:
        audit = ContentReviewDecision.objects.create(
            source=source,
            gate=gate,
            decision=decision,
            reviewer=reviewer,
            notes=notes,
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
            decided_at=decided_at,
        )
    except IntegrityError as exc:
        raise ContentReviewConflict("The review idempotency key is already in use.") from exc
    return _result(audit)
