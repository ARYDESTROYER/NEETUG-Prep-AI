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
    Item,
    ItemConcept,
    ItemOption,
    ItemVersion,
    ReviewStatus,
)
from question_bank.services.review_fingerprints import (
    content_source_review_fingerprint,
    item_version_review_fingerprint,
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


def _fingerprint(payload: dict[str, Any]) -> str:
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
    version = ItemVersion.objects.select_for_update().get(pk=item_version_id)
    item = Item.objects.select_for_update().get(pk=version.item_id)
    version.item = item
    list(
        ItemOption.objects.select_for_update()
        .filter(version=version)
        .order_by("pk")
        .values_list("pk", flat=True)
    )
    list(
        ItemConcept.objects.select_for_update()
        .filter(version=version)
        .order_by("pk")
        .values_list("pk", flat=True)
    )
    target_fingerprint = item_version_review_fingerprint(version)
    if (
        version.review_target_fingerprint
        and version.review_target_fingerprint != target_fingerprint
    ):
        raise ContentReviewConflict(
            "The item content no longer matches the fingerprint bound to its review history."
        )
    fingerprint = _fingerprint(
        {
            "target_type": "item_version",
            "target_id": str(item_version_id),
            "target_fingerprint": target_fingerprint,
            "gate": gate,
            "decision": decision,
            "reviewer": reviewer,
            "notes": notes,
        }
    )
    existing = _existing_decision(idempotency_key=idempotency_key, fingerprint=fingerprint)
    if existing is not None:
        return existing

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
        latest_counterpart = (
            ContentReviewDecision.objects.filter(
                item_version=version,
                gate=counterpart,
            )
            .order_by("-decided_at", "-created_at", "-pk")
            .first()
        )
        if (
            latest_counterpart is not None
            and latest_counterpart.decision == ReviewStatus.APPROVED
            and latest_counterpart.reviewer.casefold() == reviewer.casefold()
        ):
            raise ContentReviewError(
                "Clinical and item-writing approval require different named reviewers."
            )

    decided_at = timezone.now()
    status_field, reviewer_field, reviewed_at_field = ITEM_GATE_FIELDS[gate]
    setattr(version, status_field, decision)
    setattr(version, reviewer_field, reviewer)
    setattr(version, reviewed_at_field, decided_at)
    version.review_target_fingerprint = target_fingerprint
    if gate == ContentReviewDecision.Gate.MEDICAL and version.status == ItemVersion.Status.DRAFT:
        version.status = ItemVersion.Status.MEDICAL_REVIEW
        update_fields: tuple[str, ...] = (
            status_field,
            reviewer_field,
            reviewed_at_field,
            "status",
            "review_target_fingerprint",
            "updated_at",
        )
    else:
        update_fields = (
            status_field,
            reviewer_field,
            reviewed_at_field,
            "review_target_fingerprint",
            "updated_at",
        )
    version.save_base(update_fields=update_fields)
    try:
        audit = ContentReviewDecision(
            item_version=version,
            gate=gate,
            decision=decision,
            reviewer=reviewer,
            notes=notes,
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
            target_fingerprint=target_fingerprint,
            decided_at=decided_at,
        )
        audit.save_base(force_insert=True)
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
    linked_versions = list(
        ItemVersion.objects.select_for_update().filter(source_id=source_id).order_by("pk")
    )
    source = ContentSource.objects.select_for_update().get(pk=source_id)
    target_fingerprint = content_source_review_fingerprint(source)
    if source.review_target_fingerprint and source.review_target_fingerprint != target_fingerprint:
        raise ContentReviewConflict(
            "The source no longer matches the fingerprint bound to its review history."
        )
    fingerprint = _fingerprint(
        {
            "target_type": "source",
            "target_id": str(source_id),
            "target_fingerprint": target_fingerprint,
            "gate": gate,
            "decision": decision,
            "reviewer": reviewer,
            "notes": notes,
        }
    )
    existing = _existing_decision(idempotency_key=idempotency_key, fingerprint=fingerprint)
    if existing is not None:
        return existing

    locked_versions = [
        version
        for version in linked_versions
        if version.status in ItemVersion.LOCKED_CONTENT_STATUSES
    ]
    if locked_versions and decision != ReviewStatus.REJECTED:
        raise ContentReviewError(
            "A source used by locked content cannot be approved or reviewed in place; create a "
            "new source and item revision. A rejection may still revoke serving content."
        )
    decided_at = timezone.now()
    update_fields: tuple[str, ...]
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
    source.review_target_fingerprint = target_fingerprint
    update_fields = (*update_fields[:-1], "review_target_fingerprint", "updated_at")
    source.save_base(update_fields=update_fields)
    try:
        audit = ContentReviewDecision(
            source=source,
            gate=gate,
            decision=decision,
            reviewer=reviewer,
            notes=notes,
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
            target_fingerprint=target_fingerprint,
            decided_at=decided_at,
        )
        audit.save_base(force_insert=True)
    except IntegrityError as exc:
        raise ContentReviewConflict("The review idempotency key is already in use.") from exc
    active_version_ids = [
        version.pk
        for version in linked_versions
        if version.status in {ItemVersion.Status.FIELD_TEST, ItemVersion.Status.OPERATIONAL}
    ]
    if decision == ReviewStatus.REJECTED and active_version_ids:
        ItemVersion.objects.filter(pk__in=active_version_ids).update(
            status=ItemVersion.Status.QUARANTINED,
            is_current=False,
            updated_at=decided_at,
        )
    return _result(audit)
