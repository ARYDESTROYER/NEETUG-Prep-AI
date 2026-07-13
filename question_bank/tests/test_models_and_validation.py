from __future__ import annotations

import copy

import pytest
from django.core.exceptions import ValidationError

from question_bank.data.sample_catalog import sample_records
from question_bank.models import ItemVersion
from question_bank.services.importer import import_records
from question_bank.services.review import review_content_source, review_item_version
from question_bank.services.validation import (
    create_revision,
    promote_to_operational,
    validate_item_version,
)

pytestmark = pytest.mark.django_db


def _approved_version():
    record = copy.deepcopy(next(sample_records()))
    assert import_records([record]).created == 1
    version = ItemVersion.objects.select_related("source", "item").get()
    for gate, reviewer in (
        ("SOURCE_EDITORIAL", "Source editor"),
        ("SOURCE_RIGHTS", "Rights reviewer"),
    ):
        review_content_source(
            source_id=version.source_id,
            gate=gate,
            decision="APPROVED",
            reviewer=reviewer,
            notes=f"Verified {gate.lower()} evidence.",
            idempotency_key=f"test-source-{version.pk}-{gate}",
        )
    for gate, reviewer in (
        ("MEDICAL", "Clinical reviewer"),
        ("ITEM_WRITING", "Item-writing reviewer"),
        ("ITEM_SOURCE", "Citation reviewer"),
        ("ITEM_RIGHTS", "Item rights reviewer"),
    ):
        review_item_version(
            item_version_id=version.pk,
            gate=gate,
            decision="APPROVED",
            reviewer=reviewer,
            notes=f"Verified {gate.lower()} evidence.",
            idempotency_key=f"test-item-{version.pk}-{gate}",
        )
    version.refresh_from_db()
    return version


def test_drafts_never_leak_through_operational_manager(seeded_curriculum):
    record = copy.deepcopy(next(sample_records()))
    assert import_records([record]).created == 1

    assert ItemVersion.objects.count() == 1
    assert ItemVersion.objects.operational().count() == 0


def test_promotion_requires_all_gates_and_sets_current(seeded_curriculum):
    version = _approved_version()
    assert validate_item_version(version).is_publishable

    promoted = promote_to_operational(version)

    assert promoted.status == ItemVersion.Status.OPERATIONAL
    assert promoted.is_current is True
    assert list(ItemVersion.objects.operational()) == [promoted]


def test_direct_operational_transition_is_rejected(seeded_curriculum):
    version = _approved_version()
    version.status = ItemVersion.Status.OPERATIONAL
    version.is_current = True

    with pytest.raises(ValidationError, match="promote_to_operational"):
        version.save()


def test_operational_content_is_immutable_and_edit_creates_revision(seeded_curriculum):
    operational = promote_to_operational(_approved_version())
    original_stem = operational.stem
    operational.stem = "A mutated serving stem"
    with pytest.raises(ValidationError, match="create a new version"):
        operational.save()
    operational.refresh_from_db()
    assert operational.stem == original_stem

    revision = create_revision(operational, stem="A new editorial revision stem")

    assert revision.version_number == 2
    assert revision.status == ItemVersion.Status.DRAFT
    assert revision.is_current is False
    assert revision.options.count() == 4
    assert revision.concept_links.count() == 1
    assert ItemVersion.objects.operational().get() == operational


def test_operational_children_and_source_content_are_immutable(seeded_curriculum):
    version = _approved_version()
    option = version.options.first()
    source = version.source
    promote_to_operational(version)

    option.text = "Mutated answer option"
    with pytest.raises(ValidationError, match="Options"):
        option.save()

    source.citation = "Mutated source citation"
    with pytest.raises(ValidationError, match="new source"):
        source.save()


def test_development_only_item_cannot_be_promoted(seeded_curriculum):
    record = copy.deepcopy(next(sample_records()))
    record["development_only"] = True
    record["development_label"] = "AI/SYNTHETIC DEVELOPMENT DRAFT"
    assert import_records([record]).created == 1
    version = ItemVersion.objects.get()

    report = validate_item_version(version)

    assert not report.is_publishable
    assert "DEVELOPMENT_ONLY" in {issue.code for issue in report.gate_failures}
    with pytest.raises(ValidationError):
        promote_to_operational(version)
