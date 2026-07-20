from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import replace
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db.models import Count, Q

from config.content_preview import SUPPORTED_LOCAL_DRAFT_PREVIEW_RELEASES
from curriculum.models import Concept, Domain, Topic
from question_bank.data.neetpg_mock_v1.catalog import EXPECTED_SUBJECT_COUNTS
from question_bank.data.neetpg_original_drills_v1 import catalog as original_catalog
from question_bank.data.neetpg_original_drills_v1.catalog import (
    CATALOG_RELEASE_ID,
    EXPECTED_CATALOG_MANIFEST_SHA256,
    EXPECTED_ITEMS,
    EXTERNAL_ID_PREFIX,
    QUESTIONS,
    SOURCE_EXTERNAL_ID,
    CatalogValidationError,
    catalog_manifest_digest,
    catalog_summary,
    question_records,
)
from question_bank.models import ContentSource, Item, ItemVersion, ReviewStatus

pytestmark = pytest.mark.django_db


def _command_json(command: str, **options: object) -> dict[str, object]:
    output = StringIO()
    call_command(command, stdout=output, verbosity=0, **options)
    payload = json.loads(output.getvalue())
    assert isinstance(payload, dict)
    return payload


def _record_hash(record: dict[str, object]) -> str:
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def test_o1_catalog_is_complete_original_pinned_and_non_serving() -> None:
    summary = catalog_summary()
    records = list(question_records())

    assert len(QUESTIONS) == len(records) == EXPECTED_ITEMS == 180
    assert len({question.slug for question in QUESTIONS}) == EXPECTED_ITEMS
    assert len({question.stem.casefold() for question in QUESTIONS}) == EXPECTED_ITEMS
    assert len({question.taxonomy.concept_code for question in QUESTIONS}) == EXPECTED_ITEMS
    assert Counter(question.subject_code for question in QUESTIONS) == Counter(
        EXPECTED_SUBJECT_COUNTS
    )
    assert Counter(question.correct_index for question in QUESTIONS) == Counter(
        {0: 45, 1: 45, 2: 45, 3: 45}
    )
    assert catalog_manifest_digest() == EXPECTED_CATALOG_MANIFEST_SHA256
    assert summary["governance"] == {
        "status": "DRAFT",
        "human_reviews": "PENDING",
        "learner_serving": False,
        "derived_from_supplied_memory_based_paper": False,
    }
    assert set(summary["content_quality"].values()) == {EXPECTED_ITEMS}
    assert summary["calibration"] == {
        "pilot_item_statistics": "NOT_AVAILABLE",
        "score_prediction_validation": "NOT_ESTABLISHED",
        "preparation_quality_guarantee": False,
    }
    assert CATALOG_RELEASE_ID not in SUPPORTED_LOCAL_DRAFT_PREVIEW_RELEASES

    prohibited = ("prepp", "memory-based question", "recalled question", "actual neet")
    for record in records:
        assert str(record["external_id"]).startswith(EXTERNAL_ID_PREFIX)
        assert record["status"] == "DRAFT"
        assert record["development_only"] is False
        assert record["source"]["external_id"] == SOURCE_EXTERNAL_ID
        assert record["source"]["provenance"] == "ORIGINAL"
        assert len(str(record["explanation"]).strip()) >= 120
        assert len(record["options"]) == 4
        assert sum(bool(option["is_correct"]) for option in record["options"]) == 1
        assert all(len(str(option["rationale"]).strip()) >= 32 for option in record["options"])
        assert len(record["evidence_citations"]) == 1
        combined = json.dumps(record, sort_keys=True).casefold()
        assert all(term not in combined for term in prohibited)


def test_o1_manifest_and_originality_guards_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(original_catalog, "EXPECTED_CATALOG_MANIFEST_SHA256", "0" * 64)
    with pytest.raises(CatalogValidationError, match="manifest changed"):
        original_catalog.validate_catalog()

    monkeypatch.setattr(
        original_catalog,
        "EXPECTED_CATALOG_MANIFEST_SHA256",
        EXPECTED_CATALOG_MANIFEST_SHA256,
    )
    first = QUESTIONS[0]
    monkeypatch.setattr(
        original_catalog,
        "QUESTIONS",
        (replace(first, stem=QUESTIONS[1].stem), *QUESTIONS[1:]),
    )
    with pytest.raises(CatalogValidationError, match="duplicate normalized stem"):
        original_catalog.validate_catalog(verify_manifest=False)


def test_o1_audit_and_seed_dry_run_are_non_mutating(seeded_curriculum: None) -> None:
    static = _command_json("audit_neetpg_original_drills_v1")
    assert static["mode"] == "static-only"
    assert static["database_checked"] is False
    with pytest.raises(CommandError, match="database-reconciliation"):
        call_command("audit_neetpg_original_drills_v1", database=True, verbosity=0)

    before = (
        Domain.objects.count(),
        Topic.objects.count(),
        Concept.objects.count(),
        ContentSource.objects.count(),
        Item.objects.count(),
        ItemVersion.objects.count(),
    )
    dry_run = _command_json("seed_neetpg_original_drills_v1", dry_run=True)
    assert dry_run["dry_run"] is True
    assert dry_run["processed"] == EXPECTED_ITEMS
    assert dry_run["created"] == EXPECTED_ITEMS
    assert dry_run["failed"] == 0
    assert (
        Domain.objects.count(),
        Topic.objects.count(),
        Concept.objects.count(),
        ContentSource.objects.count(),
        Item.objects.count(),
        ItemVersion.objects.count(),
    ) == before
    assert not Item.objects.filter(external_id__startswith=EXTERNAL_ID_PREFIX).exists()


def test_o1_seed_is_idempotent_exact_and_review_pending(seeded_curriculum: None) -> None:
    first_seed = _command_json("seed_neetpg_original_drills_v1")
    assert first_seed["processed"] == EXPECTED_ITEMS
    assert first_seed["created"] == EXPECTED_ITEMS
    assert first_seed["revised"] == 0
    assert first_seed["failed"] == 0

    items = Item.objects.filter(external_id__startswith=EXTERNAL_ID_PREFIX)
    versions = ItemVersion.objects.filter(item__external_id__startswith=EXTERNAL_ID_PREFIX)
    assert items.count() == EXPECTED_ITEMS
    assert versions.count() == EXPECTED_ITEMS
    assert versions.filter(status=ItemVersion.Status.DRAFT, is_current=False).count() == 180
    assert versions.operational().count() == 0
    assert (
        versions.filter(
            medical_review_status=ReviewStatus.PENDING,
            item_writing_review_status=ReviewStatus.PENDING,
            source_review_status=ReviewStatus.PENDING,
            rights_review_status=ReviewStatus.PENDING,
            review_target_fingerprint="",
        ).count()
        == EXPECTED_ITEMS
    )
    assert not versions.filter(review_decisions__isnull=False).exists()

    malformed = versions.annotate(
        option_count=Count("options", distinct=True),
        correct_count=Count("options", filter=Q(options__is_correct=True), distinct=True),
        rationale_count=Count("options", filter=~Q(options__rationale=""), distinct=True),
        primary_count=Count(
            "concept_links",
            filter=Q(concept_links__role="PRIMARY"),
            distinct=True,
        ),
    ).exclude(option_count=4, correct_count=1, rationale_count=4, primary_count=1)
    assert malformed.count() == 0

    first_record = next(iter(question_records()))
    first_version = versions.order_by("item__external_id").first()
    assert first_version is not None
    assert first_version.content_hash == _record_hash(first_record)
    source = ContentSource.objects.get(external_id=SOURCE_EXTERNAL_ID)
    assert source.provenance == ContentSource.Provenance.ORIGINAL
    assert source.approval_status == ReviewStatus.PENDING
    assert source.rights_status == ContentSource.RightsStatus.PENDING

    second_seed = _command_json("seed_neetpg_original_drills_v1")
    assert second_seed["created"] == 0
    assert second_seed["revised"] == 0
    assert second_seed["skipped"] == EXPECTED_ITEMS

    audit = _command_json("audit_neetpg_original_drills_v1", database=True)
    database = audit["database"]
    assert database["ok"] is True
    assert database["expected_items"] == EXPECTED_ITEMS
    assert database["actual_items"] == EXPECTED_ITEMS
    assert database["actual_versions"] == EXPECTED_ITEMS
    assert database["operational_status_rows"] == 0
    assert database["operational_eligible_rows"] == 0
    assert database["issue_count"] == 0
    assert set(database["content_quality"].values()) == {EXPECTED_ITEMS}


def test_o1_database_audit_rejects_exact_taxonomy_drift(seeded_curriculum: None) -> None:
    call_command("seed_neetpg_original_drills_v1", verbosity=0)
    victim = (
        ItemVersion.objects.filter(item__external_id__startswith=EXTERNAL_ID_PREFIX)
        .order_by("item__external_id")
        .first()
    )
    assert victim is not None
    concept = victim.concept_links.get(role="PRIMARY").concept
    topic = concept.topic
    domain = topic.domain
    assert domain is not None

    assert (
        Concept.objects.filter(pk=concept.pk).update(learning_objectives=["Drifted objective"]) == 1
    )
    assert Topic.objects.filter(pk=topic.pk).update(display_order=99) == 1
    assert Domain.objects.filter(pk=domain.pk).update(source_title="Drifted source") == 1

    with pytest.raises(CommandError) as exc_info:
        call_command("audit_neetpg_original_drills_v1", database=True, verbosity=0)
    message = str(exc_info.value)
    assert "taxonomy drift: learning objective" in message
    assert "taxonomy drift: topic display order" in message
    assert "taxonomy drift: domain source title" in message


def test_o1_seed_rejects_taxonomy_source_drift(seeded_curriculum: None) -> None:
    call_command("seed_neetpg_original_drills_v1", verbosity=0)
    victim = (
        ItemVersion.objects.filter(item__external_id__startswith=EXTERNAL_ID_PREFIX)
        .order_by("item__external_id")
        .first()
    )
    assert victim is not None
    domain = victim.concept_links.get(role="PRIMARY").concept.topic.domain
    assert domain is not None
    assert Domain.objects.filter(pk=domain.pk).update(source_title="Drifted source") == 1

    with pytest.raises(CommandError, match="domain source title"):
        call_command("seed_neetpg_original_drills_v1", verbosity=0)
