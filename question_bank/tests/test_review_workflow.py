from __future__ import annotations

import copy
from decimal import Decimal
from io import StringIO
from typing import Any

import pytest
from django.contrib import admin as django_admin
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db.models.query import QuerySet
from django.utils import timezone

from question_bank.admin import (
    ContentSourceAdmin,
    ItemAdmin,
    ItemConceptAdmin,
    ItemOptionAdmin,
    ItemVersionAdmin,
)
from question_bank.data.sample_catalog import sample_records
from question_bank.models import (
    ContentReviewDecision,
    ContentSource,
    Item,
    ItemConcept,
    ItemOption,
    ItemVersion,
    ReviewStatus,
)
from question_bank.services.importer import import_records
from question_bank.services.review import (
    ContentReviewConflict,
    ContentReviewError,
    review_content_source,
    review_item_version,
)
from question_bank.services.review_fingerprints import (
    content_source_review_fingerprint,
    item_version_review_fingerprint,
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


def _unsafe_queryset(model: Any) -> QuerySet:
    """Simulate privileged SQL tampering while normal ORM paths stay protected."""

    return QuerySet(model=model, using="default")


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


def test_six_gate_decisions_bind_to_the_exact_item_and_source_targets(seeded_curriculum):
    version = _draft()
    _approve_all(version)

    item_targets = set(
        ContentReviewDecision.objects.filter(item_version=version).values_list(
            "target_fingerprint", flat=True
        )
    )
    source_targets = set(
        ContentReviewDecision.objects.filter(source=version.source).values_list(
            "target_fingerprint", flat=True
        )
    )

    assert item_targets == {version.review_target_fingerprint}
    assert source_targets == {version.source.review_target_fingerprint}
    assert version.review_target_fingerprint == item_version_review_fingerprint(version)
    assert version.source.review_target_fingerprint == content_source_review_fingerprint(
        version.source
    )


@pytest.mark.parametrize(
    "mutation",
    ("stem", "item-title", "option-text", "answer-key", "rationale", "concept-weight"),
)
def test_item_review_fingerprint_covers_all_bound_semantics(seeded_curriculum, mutation):
    version = _draft()
    before = item_version_review_fingerprint(version)

    if mutation == "stem":
        version.stem = f"{version.stem} Clinically equivalent wording changed."
        version.save(update_fields=("stem", "stem_fingerprint", "updated_at"))
    elif mutation == "item-title":
        version.item.title = f"{version.item.title} changed"
        version.item.save(update_fields=("title", "updated_at"))
    elif mutation in {"option-text", "answer-key", "rationale"}:
        option = version.options.order_by("position").first()
        assert option is not None
        if mutation == "option-text":
            option.text = f"{option.text} changed"
            update_fields = ("text", "updated_at")
        elif mutation == "answer-key":
            option.is_correct = not option.is_correct
            update_fields = ("is_correct", "updated_at")
        else:
            option.rationale = f"{option.rationale} changed"
            update_fields = ("rationale", "updated_at")
        option.save(update_fields=update_fields)
    else:
        concept_link = version.concept_links.get(role=ItemConcept.Role.PRIMARY)
        concept_link.weight = Decimal("0.999")
        concept_link.save(update_fields=("weight", "updated_at"))

    version.refresh_from_db()
    assert item_version_review_fingerprint(version) != before


def test_source_review_fingerprint_covers_source_identity_and_rights_metadata(
    seeded_curriculum,
):
    version = _draft()
    source = version.source
    before = content_source_review_fingerprint(source)

    source.citation = f"{source.citation} Updated edition."
    source.rights_notes = f"{source.rights_notes} Updated rights basis."
    source.save(update_fields=("citation", "rights_notes", "updated_at"))

    source.refresh_from_db()
    assert content_source_review_fingerprint(source) != before


def test_mutable_review_fields_without_audit_cannot_authorize_promotion(seeded_curriculum):
    version = _draft()
    _unsafe_queryset(ItemVersion).filter(pk=version.pk).update(
        medical_review_status=ReviewStatus.APPROVED,
        medical_reviewer="claimed-medical-reviewer",
        medical_reviewed_at=version.created_at,
        item_writing_review_status=ReviewStatus.APPROVED,
        item_writing_reviewer="claimed-item-writing-reviewer",
        item_writing_reviewed_at=version.created_at,
        source_review_status=ReviewStatus.APPROVED,
        source_reviewer="claimed-source-reviewer",
        source_reviewed_at=version.created_at,
        rights_review_status=ReviewStatus.APPROVED,
        rights_reviewer="claimed-rights-reviewer",
        rights_reviewed_at=version.created_at,
    )
    _unsafe_queryset(ContentSource).filter(pk=version.source_id).update(
        approval_status=ReviewStatus.APPROVED,
        rights_status=ContentSource.RightsStatus.APPROVED,
        reviewed_by="claimed-source-reviewer",
        reviewed_at=version.created_at,
    )
    version = ItemVersion.objects.select_related("source", "item").get(pk=version.pk)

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


def test_direct_orm_cannot_forge_review_projections_or_audit_rows(seeded_curriculum):
    version = _draft()
    version.medical_review_status = ReviewStatus.APPROVED
    version.medical_reviewer = "forged-clinician"
    version.medical_reviewed_at = timezone.now()
    with pytest.raises(ValidationError, match="governed review service"):
        version.save()

    source = version.source
    source.approval_status = ReviewStatus.APPROVED
    source.reviewed_by = "forged-source-reviewer"
    source.reviewed_at = timezone.now()
    with pytest.raises(ValidationError, match="governed review service"):
        source.save()

    forged_source = ContentSource(
        external_id="forged-reviewed-source",
        title="Forged reviewed source",
        source_type=ContentSource.SourceType.INTERNAL,
        provenance=ContentSource.Provenance.ORIGINAL,
        citation="Attempted bulk insertion.",
        approval_status=ReviewStatus.APPROVED,
        reviewed_by="forged-source-reviewer",
        reviewed_at=timezone.now(),
    )
    with pytest.raises(ValidationError, match="governed review service"):
        ContentSource.objects.bulk_create([forged_source])

    forged_version = ItemVersion(
        item=version.item,
        version_number=2,
        stem="Attempted bulk-reviewed version.",
        explanation="Attempted direct insertion.",
        source=version.source,
        source_citation=version.source_citation,
        rights_holder=version.rights_holder,
        license_name=version.license_name,
        medical_review_status=ReviewStatus.APPROVED,
        medical_reviewer="forged-clinician",
        medical_reviewed_at=timezone.now(),
    )
    with pytest.raises(ValidationError, match="governed review service"):
        ItemVersion.objects.bulk_create([forged_version])

    with pytest.raises(ValidationError, match="governed review service"):
        ContentReviewDecision.objects.create(
            item_version=version,
            gate=ContentReviewDecision.Gate.MEDICAL,
            decision=ReviewStatus.APPROVED,
            reviewer="forged-clinician",
            notes="Attempted direct audit insertion.",
            idempotency_key=f"forged:{version.pk}:medical",
            request_fingerprint="0" * 64,
            target_fingerprint=item_version_review_fingerprint(version),
        )

    with pytest.raises(ValidationError, match="override capabilities"):
        source.save(_allow_review_projection_update=True)
    with pytest.raises(ValidationError, match="override capabilities"):
        version.save(_allow_review_projection_update=True)
    with pytest.raises(ValidationError, match="override capabilities"):
        version.save(_allow_operational_transition=True)
    forged_audit = ContentReviewDecision(
        item_version=version,
        gate=ContentReviewDecision.Gate.MEDICAL,
        decision=ReviewStatus.APPROVED,
        reviewer="forged-clinician",
        notes="Attempted capability replay.",
        idempotency_key=f"forged-capability:{version.pk}:medical",
        request_fingerprint="1" * 64,
        target_fingerprint=item_version_review_fingerprint(version),
    )
    with pytest.raises(ValidationError, match="governed review service"):
        forged_audit.save(_allow_governed_create=True)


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


def test_latest_rejection_overrides_an_earlier_approval_and_blocks_promotion(
    seeded_curriculum,
):
    version = _draft()
    _approve_all(version)

    review_item_version(
        item_version_id=version.pk,
        gate="MEDICAL",
        decision="REJECTED",
        reviewer="senior-clinician@example.test",
        notes="A clinically material ambiguity remains after the earlier approval.",
        idempotency_key=f"item:{version.pk}:MEDICAL:rejected",
    )
    version.refresh_from_db()
    report = validate_item_version(version)

    assert version.medical_review_status == ReviewStatus.REJECTED
    assert "MEDICAL_AUDIT_NOT_APPROVED" in {issue.code for issue in report.gate_failures}
    with pytest.raises(ValidationError):
        promote_to_operational(version)


def test_latest_source_rejection_overrides_an_earlier_approval(seeded_curriculum):
    version = _draft()
    _approve_all(version)

    review_content_source(
        source_id=version.source_id,
        gate="SOURCE_RIGHTS",
        decision="REJECTED",
        reviewer="senior-rights-counsel@example.test",
        notes="The licensed scope was withdrawn after the earlier approval.",
        idempotency_key=f"source:{version.source_id}:SOURCE_RIGHTS:rejected",
    )
    version = ItemVersion.objects.select_related("source", "item").get(pk=version.pk)
    report = validate_item_version(version)

    assert version.source.rights_status == ContentSource.RightsStatus.REJECTED
    assert "SOURCE_RIGHTS_AUDIT_NOT_APPROVED" in {issue.code for issue in report.gate_failures}
    with pytest.raises(ValidationError):
        promote_to_operational(version)


@pytest.mark.parametrize(
    ("gate", "projection_field", "audit_code"),
    (
        (
            ContentReviewDecision.Gate.SOURCE_EDITORIAL,
            "approval_status",
            "SOURCE_EDITORIAL_AUDIT_NOT_APPROVED",
        ),
        (
            ContentReviewDecision.Gate.SOURCE_RIGHTS,
            "rights_status",
            "SOURCE_RIGHTS_AUDIT_NOT_APPROVED",
        ),
    ),
)
def test_locked_source_rejection_is_append_only_and_atomically_quarantines_serving_versions(
    seeded_curriculum,
    gate,
    projection_field,
    audit_code,
):
    version = _draft()
    _approve_all(version)
    operational = promote_to_operational(version)
    original_target = operational.source.review_target_fingerprint

    review_content_source(
        source_id=operational.source_id,
        gate=gate,
        decision=ReviewStatus.REJECTED,
        reviewer="revocation-reviewer@example.test",
        notes="Post-publication evidence requires immediate source revocation.",
        idempotency_key=f"source:{operational.source_id}:{gate}:post-publication-revocation",
    )
    operational = ItemVersion.objects.select_related("source", "item").get(pk=operational.pk)
    decisions = list(
        ContentReviewDecision.objects.filter(source=operational.source, gate=gate).order_by(
            "decided_at", "created_at", "pk"
        )
    )
    report = validate_item_version(operational)

    assert operational.status == ItemVersion.Status.QUARANTINED
    assert operational.is_current is False
    assert getattr(operational.source, projection_field) == ReviewStatus.REJECTED
    assert operational.source.review_target_fingerprint == original_target
    assert [decision.decision for decision in decisions] == [
        ReviewStatus.APPROVED,
        ReviewStatus.REJECTED,
    ]
    assert {decision.target_fingerprint for decision in decisions} == {original_target}
    assert audit_code in {issue.code for issue in report.gate_failures}
    assert not ItemVersion.objects.operational().filter(pk=operational.pk).exists()


def test_locked_source_rejection_quarantines_field_test_versions(seeded_curriculum):
    version = _draft()
    _approve_all(version)
    _unsafe_queryset(ItemVersion).filter(pk=version.pk).update(
        status=ItemVersion.Status.FIELD_TEST,
        is_current=False,
    )

    review_content_source(
        source_id=version.source_id,
        gate=ContentReviewDecision.Gate.SOURCE_RIGHTS,
        decision=ReviewStatus.REJECTED,
        reviewer="revocation-reviewer@example.test",
        notes="Field-test use is revoked pending a new rights basis.",
        idempotency_key=f"source:{version.source_id}:field-test-revocation",
    )

    version.refresh_from_db()
    assert version.status == ItemVersion.Status.QUARANTINED
    assert version.is_current is False


def test_locked_source_cannot_be_reapproved_or_mutated_in_place(seeded_curriculum):
    version = _draft()
    _approve_all(version)
    operational = promote_to_operational(version)
    before_count = ContentReviewDecision.objects.filter(
        source=operational.source,
        gate=ContentReviewDecision.Gate.SOURCE_EDITORIAL,
    ).count()

    with pytest.raises(ContentReviewError, match="cannot be approved or reviewed in place"):
        review_content_source(
            source_id=operational.source_id,
            gate=ContentReviewDecision.Gate.SOURCE_EDITORIAL,
            decision=ReviewStatus.APPROVED,
            reviewer="second-editor@example.test",
            notes="Attempted in-place approval after publication.",
            idempotency_key=f"source:{operational.source_id}:locked-reapproval",
        )

    source = ContentSource.objects.get(pk=operational.source_id)
    source.citation = f"{source.citation} Attempted mutation."
    with pytest.raises(ValidationError, match="immutable"):
        source.save()
    assert (
        ContentReviewDecision.objects.filter(
            source=operational.source,
            gate=ContentReviewDecision.Gate.SOURCE_EDITORIAL,
        ).count()
        == before_count
    )
    operational.refresh_from_db()
    assert operational.status == ItemVersion.Status.OPERATIONAL
    assert operational.is_current is True


def test_reviewed_semantics_are_immutable_through_instance_and_bulk_orm_paths(
    seeded_curriculum,
):
    version = _draft()
    _approve_all(version)

    changed_version = ItemVersion.objects.get(pk=version.pk)
    changed_version.stem = f"{changed_version.stem} tampered"
    with pytest.raises(ValidationError, match="immutable"):
        changed_version.save()

    for field_name, changed_value in (
        ("question_style", ItemVersion.QuestionStyle.DATA_INTERPRETATION),
        ("cognitive_level", ItemVersion.CognitiveLevel.REASONING),
    ):
        changed_classification = ItemVersion.objects.get(pk=version.pk)
        setattr(changed_classification, field_name, changed_value)
        with pytest.raises(ValidationError, match="immutable"):
            changed_classification.save(update_fields=(field_name, "updated_at"))

    changed_item = Item.objects.get(pk=version.item_id)
    changed_item.title = "Tampered title"
    with pytest.raises(ValidationError, match="immutable"):
        changed_item.save()

    changed_source = ContentSource.objects.get(pk=version.source_id)
    changed_source.citation = f"{changed_source.citation} tampered"
    with pytest.raises(ValidationError, match="immutable"):
        changed_source.save()

    option = ItemOption.objects.filter(version=version).order_by("position").first()
    assert option is not None
    option.text = f"{option.text} tampered"
    with pytest.raises(ValidationError, match="immutable"):
        option.save()

    concept_link = ItemConcept.objects.get(version=version, role=ItemConcept.Role.PRIMARY)
    concept_link.weight = Decimal("0.999")
    with pytest.raises(ValidationError, match="immutable"):
        concept_link.save()
    with pytest.raises(ValidationError, match="immutable"):
        concept_link.delete()

    with pytest.raises(ValidationError):
        ItemVersion.objects.filter(pk=version.pk).update(stem="Bulk tamper")
    with pytest.raises(ValidationError):
        ItemVersion.objects.bulk_update([changed_version], ("stem",))
    changed_evidence = ItemVersion.objects.get(pk=version.pk)
    changed_evidence.evidence_citations = [
        {
            "title": "Unreviewed replacement evidence",
            "publisher": "Unreviewed publisher",
            "url": "https://example.test/unreviewed",
            "locator": "Unreviewed section",
            "verified_on": "2026-07-14",
        }
    ]
    with pytest.raises(ValidationError):
        ItemVersion.objects.filter(pk=version.pk).update(
            evidence_citations=changed_evidence.evidence_citations
        )
    with pytest.raises(ValidationError):
        ItemVersion.objects.bulk_update([changed_evidence], ("evidence_citations",))
    with pytest.raises(ValidationError):
        ContentSource.objects.filter(pk=version.source_id).update(citation="Bulk tamper")
    with pytest.raises(ValidationError):
        ContentSource.objects.bulk_update([changed_source], ("citation",))
    with pytest.raises(ValidationError, match="bulk upserts"):
        ContentSource.objects.bulk_create(
            [changed_source],
            update_conflicts=True,
            update_fields=("citation",),
            unique_fields=("external_id",),
        )
    with pytest.raises(ValidationError):
        Item.objects.filter(pk=version.item_id).update(title="Bulk tamper")
    with pytest.raises(ValidationError):
        Item.objects.bulk_update([changed_item], ("title",))
    with pytest.raises(ValidationError, match="bulk upserts"):
        Item.objects.bulk_create(
            [changed_item],
            update_conflicts=True,
            update_fields=("title",),
            unique_fields=("external_id",),
        )
    with pytest.raises(ValidationError, match="bulk upserts"):
        ItemVersion.objects.bulk_create(
            [changed_version],
            update_conflicts=True,
            update_fields=("stem",),
            unique_fields=("item", "version_number"),
        )
    with pytest.raises(ValidationError):
        ItemOption.objects.filter(pk=option.pk).update(text="Bulk tamper")
    with pytest.raises(ValidationError):
        ItemOption.objects.bulk_update([option], ("text",))
    with pytest.raises(ValidationError, match="bulk upserts"):
        ItemOption.objects.bulk_create(
            [option],
            update_conflicts=True,
            update_fields=("text",),
            unique_fields=("version", "position"),
        )
    with pytest.raises(ValidationError, match="immutable"):
        ItemOption.objects.filter(pk=option.pk).delete()
    with pytest.raises(ValidationError):
        ItemConcept.objects.filter(pk=concept_link.pk).update(weight=Decimal("0.5"))
    with pytest.raises(ValidationError):
        ItemConcept.objects.bulk_update([concept_link], ("weight",))
    with pytest.raises(ValidationError, match="immutable"):
        ItemOption.objects.bulk_create(
            [
                ItemOption(
                    version=version,
                    position=1,
                    label="A",
                    text="Attempted extra option",
                    is_correct=False,
                )
            ]
        )
    audit = ContentReviewDecision.objects.get(
        item_version=version,
        gate=ContentReviewDecision.Gate.MEDICAL,
    )
    with pytest.raises(ValidationError, match="append-only"):
        ContentReviewDecision.objects.filter(pk=audit.pk).update(notes="Bulk tamper")
    with pytest.raises(ValidationError, match="append-only"):
        ContentReviewDecision.objects.bulk_update([audit], ("notes",))
    with pytest.raises(ValidationError, match="append-only"):
        ContentReviewDecision.objects.filter(pk=audit.pk).delete()


def test_guarded_leaf_and_parent_deletes_cannot_cascade_reviewed_content(
    seeded_curriculum,
):
    version = _draft()
    _approve_all(version)
    option = version.options.first()
    concept_link = version.concept_links.first()
    assert option is not None
    assert concept_link is not None
    before = (
        ContentSource.objects.count(),
        Item.objects.count(),
        ItemVersion.objects.count(),
        ItemOption.objects.count(),
        ItemConcept.objects.count(),
        ContentReviewDecision.objects.count(),
    )

    with pytest.raises(ValidationError, match="explicit service workflow"):
        ItemOption._base_manager.filter(pk=option.pk).delete()
    with pytest.raises(ValidationError, match="explicit service workflow"):
        ItemConcept._base_manager.filter(pk=concept_link.pk).delete()
    with pytest.raises(ValidationError, match="item versions cannot be deleted"):
        version.item.versions.filter(pk=version.pk).delete()
    with pytest.raises(ValidationError, match="item versions cannot be deleted"):
        version.delete()
    with pytest.raises(ValidationError, match="items cannot be deleted"):
        version.item.delete()
    with pytest.raises(ValidationError, match="content sources cannot be deleted"):
        version.source.delete()

    assert (
        ContentSource.objects.count(),
        Item.objects.count(),
        ItemVersion.objects.count(),
        ItemOption.objects.count(),
        ItemConcept.objects.count(),
        ContentReviewDecision.objects.count(),
    ) == before


def test_raw_semantic_tampering_is_detected_even_if_orm_guards_are_bypassed(
    seeded_curriculum,
):
    version = _draft()
    _approve_all(version)
    option = ItemOption.objects.filter(version=version).order_by("position").first()
    assert option is not None

    _unsafe_queryset(ItemOption).filter(pk=option.pk).update(text="Privileged SQL tamper")
    version.refresh_from_db()
    report = validate_item_version(version)

    codes = {issue.code for issue in report.gate_failures}
    assert "ITEM_REVIEW_TARGET_STALE" in codes
    assert {
        "MEDICAL_AUDIT_STALE",
        "ITEM_WRITING_AUDIT_STALE",
        "ITEM_SOURCE_AUDIT_STALE",
        "ITEM_RIGHTS_AUDIT_STALE",
    }.issubset(codes)
    with pytest.raises(ValidationError):
        promote_to_operational(version)


def test_legacy_blank_review_binding_fails_closed(seeded_curriculum):
    version = _draft()
    _approve_all(version)
    medical = ContentReviewDecision.objects.get(
        item_version=version,
        gate=ContentReviewDecision.Gate.MEDICAL,
    )

    _unsafe_queryset(ContentReviewDecision).filter(pk=medical.pk).update(target_fingerprint="")
    version.refresh_from_db()
    report = validate_item_version(version)

    assert "MEDICAL_AUDIT_STALE" in {issue.code for issue in report.gate_failures}
    with pytest.raises(ValidationError):
        promote_to_operational(version)


def test_forged_operational_projections_without_bound_audits_never_serve(
    seeded_curriculum,
):
    version = _draft()
    now = timezone.now()
    item_target = item_version_review_fingerprint(version)
    source_target = content_source_review_fingerprint(version.source)

    _unsafe_queryset(ContentSource).filter(pk=version.source_id).update(
        approval_status=ReviewStatus.APPROVED,
        rights_status=ContentSource.RightsStatus.APPROVED,
        reviewed_by="forged-reviewer",
        reviewed_at=now,
        review_target_fingerprint=source_target,
    )
    _unsafe_queryset(ItemVersion).filter(pk=version.pk).update(
        status=ItemVersion.Status.OPERATIONAL,
        is_current=True,
        medical_review_status=ReviewStatus.APPROVED,
        medical_reviewer="forged-clinician",
        medical_reviewed_at=now,
        item_writing_review_status=ReviewStatus.APPROVED,
        item_writing_reviewer="forged-item-editor",
        item_writing_reviewed_at=now,
        source_review_status=ReviewStatus.APPROVED,
        source_reviewer="forged-source-editor",
        source_reviewed_at=now,
        rights_review_status=ReviewStatus.APPROVED,
        rights_reviewer="forged-rights-reviewer",
        rights_reviewed_at=now,
        review_target_fingerprint=item_target,
    )

    assert not ItemVersion.objects.operational().filter(pk=version.pk).exists()


def test_admin_surfaces_review_bound_content_as_readonly(seeded_curriculum):
    version = _draft()
    _approve_all(version)
    option = ItemOption.objects.filter(version=version).order_by("position").first()
    concept_link = ItemConcept.objects.filter(version=version).first()
    assert option is not None
    assert concept_link is not None

    source_fields = ContentSourceAdmin(ContentSource, django_admin.site).get_readonly_fields(
        None, version.source
    )
    item_fields = ItemAdmin(Item, django_admin.site).get_readonly_fields(None, version.item)
    version_fields = ItemVersionAdmin(ItemVersion, django_admin.site).get_readonly_fields(
        None, version
    )
    option_fields = ItemOptionAdmin(ItemOption, django_admin.site).get_readonly_fields(None, option)
    concept_fields = ItemConceptAdmin(ItemConcept, django_admin.site).get_readonly_fields(
        None, concept_link
    )

    assert {"citation", "rights_notes"}.issubset(source_fields)
    assert {"title", "development_only"}.issubset(item_fields)
    assert {"stem", "source", "review_target_fingerprint"}.issubset(version_fields)
    assert {"text", "is_correct", "rationale"}.issubset(option_fields)
    assert {"concept", "role", "weight"}.issubset(concept_fields)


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
