from __future__ import annotations

import copy
from io import StringIO

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError

from question_bank.data.sample_catalog import sample_records
from question_bank.models import ContentReviewDecision, ItemVersion, ReviewStatus
from question_bank.services.importer import import_records
from question_bank.services.review import (
    ContentReviewConflict,
    ContentReviewError,
    review_content_source,
    review_item_version,
)
from question_bank.services.validation import promote_to_operational, validate_item_version

pytestmark = pytest.mark.django_db


def _draft() -> ItemVersion:
    assert import_records([copy.deepcopy(next(sample_records()))]).created == 1
    return ItemVersion.objects.select_related("source", "item").get()


def _approve_all(version: ItemVersion) -> None:
    for gate, reviewer in (
        ("SOURCE_EDITORIAL", "source-editor@example.test"),
        ("SOURCE_RIGHTS", "rights-counsel@example.test"),
    ):
        review_content_source(
            source_id=version.source_id,
            gate=gate,
            decision="APPROVED",
            reviewer=reviewer,
            notes=f"Evidence for {gate} checked against the source record.",
            idempotency_key=f"source:{version.source_id}:{gate}",
        )
    for gate, reviewer in (
        ("MEDICAL", "clinician@example.test"),
        ("ITEM_WRITING", "item-editor@example.test"),
        ("ITEM_SOURCE", "citation-editor@example.test"),
        ("ITEM_RIGHTS", "rights-counsel@example.test"),
    ):
        review_item_version(
            item_version_id=version.pk,
            gate=gate,
            decision="APPROVED",
            reviewer=reviewer,
            notes=f"Evidence for {gate} checked against the item revision.",
            idempotency_key=f"item:{version.pk}:{gate}",
        )
    version.refresh_from_db()


def test_explicit_six_gate_review_is_auditable_and_required_for_promotion(
    seeded_curriculum,
):
    version = _draft()
    _approve_all(version)

    report = validate_item_version(version)
    promoted = promote_to_operational(version)

    assert report.is_publishable
    assert promoted.status == ItemVersion.Status.OPERATIONAL
    assert promoted.is_current is True
    assert ContentReviewDecision.objects.filter(item_version=version).count() == 4
    assert ContentReviewDecision.objects.filter(source=version.source).count() == 2


def test_mutable_review_fields_without_audit_cannot_authorize_promotion(seeded_curriculum):
    version = _draft()
    for prefix in ("medical", "item_writing", "source", "rights"):
        setattr(version, f"{prefix}_review_status", ReviewStatus.APPROVED)
        setattr(version, f"{prefix}_reviewer", f"claimed-{prefix}-reviewer")
        setattr(version, f"{prefix}_reviewed_at", version.created_at)
    version.source.approval_status = ReviewStatus.APPROVED
    version.source.rights_status = "APPROVED"
    version.source.reviewed_by = "claimed-source-reviewer"
    version.source.reviewed_at = version.created_at
    version.source.save()
    version.save()

    report = validate_item_version(version)

    assert not report.is_publishable
    assert {
        "MEDICAL_AUDIT_MISSING",
        "ITEM_WRITING_AUDIT_MISSING",
        "ITEM_SOURCE_AUDIT_MISSING",
        "ITEM_RIGHTS_AUDIT_MISSING",
        "SOURCE_EDITORIAL_AUDIT_MISSING",
        "SOURCE_RIGHTS_AUDIT_MISSING",
    }.issubset({issue.code for issue in report.gate_failures})
    with pytest.raises(ValidationError):
        promote_to_operational(version)


def test_review_decisions_are_idempotent_append_only_and_conflicts_are_rejected(
    seeded_curriculum,
):
    version = _draft()
    kwargs = {
        "item_version_id": version.pk,
        "gate": "MEDICAL",
        "decision": "APPROVED",
        "reviewer": "clinician@example.test",
        "notes": "Clinical correctness verified.",
        "idempotency_key": "stable-medical-review-key",
    }

    first = review_item_version(**kwargs)
    retry = review_item_version(**kwargs)

    assert retry.decision_id == first.decision_id
    assert ContentReviewDecision.objects.count() == 1
    with pytest.raises(ContentReviewConflict):
        review_item_version(**{**kwargs, "notes": "Different payload."})
    audit = ContentReviewDecision.objects.get()
    audit.notes = "Attempted rewrite"
    with pytest.raises(ValidationError, match="append-only"):
        audit.save()
    with pytest.raises(ValidationError, match="append-only"):
        audit.delete()


def test_clinical_and_item_writing_approvals_require_distinct_reviewers(seeded_curriculum):
    version = _draft()
    review_item_version(
        item_version_id=version.pk,
        gate="MEDICAL",
        decision="APPROVED",
        reviewer="same-person@example.test",
        notes="Clinical check.",
        idempotency_key="clinical-by-same-person",
    )

    with pytest.raises(ContentReviewError, match="different named reviewers"):
        review_item_version(
            item_version_id=version.pk,
            gate="ITEM_WRITING",
            decision="APPROVED",
            reviewer="SAME-PERSON@example.test",
            notes="Item-writing check.",
            idempotency_key="item-writing-by-same-person",
        )


def test_review_command_records_decision_and_promotion_command_enforces_gates(
    seeded_curriculum,
):
    version = _draft()
    output = StringIO()

    call_command(
        "review_question_content",
        item_version_id=str(version.pk),
        gate="MEDICAL",
        decision="APPROVED",
        reviewer="clinician@example.test",
        notes="Clinical correctness verified.",
        idempotency_key="command-medical-review",
        stdout=output,
    )

    assert '"gate": "MEDICAL"' in output.getvalue()
    assert ContentReviewDecision.objects.filter(item_version=version).count() == 1
    with pytest.raises(CommandError):
        call_command("promote_question_version", str(version.pk))


def test_review_command_returns_domain_error_for_missing_target():
    with pytest.raises(CommandError):
        call_command(
            "review_question_content",
            item_version_id="00000000-0000-0000-0000-000000000001",
            gate="MEDICAL",
            decision="APPROVED",
            reviewer="clinician@example.test",
            notes="Clinical correctness verified.",
            idempotency_key="missing-target-review",
        )
