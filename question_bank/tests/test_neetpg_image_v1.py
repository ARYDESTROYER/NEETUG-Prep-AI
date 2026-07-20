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

from curriculum.models import Concept, Domain, Topic
from question_bank.data.neetpg_image_v1 import catalog as image_catalog
from question_bank.data.neetpg_image_v1.catalog import (
    ASSETS,
    EXPECTED_CATALOG_MANIFEST_SHA256,
    EXPECTED_ITEMS,
    EXTERNAL_ID_PREFIX,
    ITEMS_PER_ASSET,
    MEDIA_ROOT,
    QUESTIONS,
    SOURCE_EXTERNAL_ID,
    CatalogValidationError,
    catalog_manifest_digest,
    catalog_summary,
    question_records,
    with_replaced_question,
)
from question_bank.models import ContentSource, Item, ItemVersion, ReviewStatus
from question_bank.services.importer import import_records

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


def test_image_catalog_has_exact_static_asset_and_governance_contract() -> None:
    summary = catalog_summary()
    records = list(question_records())

    assert len(ASSETS) == 8
    assert len(QUESTIONS) == EXPECTED_ITEMS == 24
    assert len({candidate.question.slug for candidate in QUESTIONS}) == EXPECTED_ITEMS
    assert len({candidate.question.stem.casefold() for candidate in QUESTIONS}) == EXPECTED_ITEMS
    assert len({candidate.question.taxonomy.concept_code for candidate in QUESTIONS}) == 8
    assert Counter(candidate.asset.asset_key for candidate in QUESTIONS) == Counter(
        {asset.asset_key: ITEMS_PER_ASSET for asset in ASSETS}
    )
    assert summary["subjects"] == {
        "radiodiagnosis": 6,
        "pathology": 6,
        "dermatology": 6,
        "anaesthesiology": 3,
        "ophthalmology": 3,
    }
    assert summary["answer_positions"] == {0: 6, 1: 6, 2: 6, 3: 6}
    assert summary["content_quality"] == {
        "total_items": EXPECTED_ITEMS,
        "items_with_exactly_one_keyed_answer": EXPECTED_ITEMS,
        "items_with_complete_learner_explanation": EXPECTED_ITEMS,
        "items_with_four_option_specific_rationales": EXPECTED_ITEMS,
        "items_with_evidence_citations": EXPECTED_ITEMS,
        "items_with_complete_taxonomy": EXPECTED_ITEMS,
        "items_with_complete_why_asked_metadata": EXPECTED_ITEMS,
        "items_without_placeholder_or_authoring_leakage": EXPECTED_ITEMS,
    }
    assert summary["governance"] == {
        "status": "DRAFT",
        "learner_visible": False,
        "human_reviews": "PENDING",
        "media_reviews": "PENDING",
        "included_in_personal_510": False,
        "asset_provenance": "ORIGINAL_SYNTHETIC",
        "generation_mode": "BUILT_IN_IMAGEGEN",
        "weightage_basis": "LOW-confidence editorial estimate; not an official NBEMS allocation",
    }
    assert catalog_manifest_digest() == EXPECTED_CATALOG_MANIFEST_SHA256

    for asset in ASSETS:
        assert (MEDIA_ROOT / asset.asset_key).is_file()
        assert asset.review_status == "PENDING"
        assert asset.provenance == "ORIGINAL_SYNTHETIC"
        assert asset.generation_mode == "BUILT_IN_IMAGEGEN"

    assert len(records) == EXPECTED_ITEMS
    assert len({str(record["external_id"]) for record in records}) == EXPECTED_ITEMS
    assert all(str(record["external_id"]).startswith(EXTERNAL_ID_PREFIX) for record in records)
    assert all(record["status"] == "DRAFT" for record in records)
    assert all(record["development_only"] is False for record in records)
    assert records[0]["source"] is not records[1]["source"]
    for record in records:
        media_assets = record["media_assets"]
        assert isinstance(media_assets, list) and len(media_assets) == 1
        media = media_assets[0]
        assert isinstance(media, dict)
        assert set(media) == {
            "asset_key",
            "kind",
            "alt_text",
            "caption",
            "width",
            "height",
            "mime_type",
            "sha256",
            "provenance",
            "generation_mode",
            "review_status",
        }
        assert media["kind"] == "IMAGE"
        assert media["mime_type"] == "image/png"
        assert media["provenance"] == "ORIGINAL_SYNTHETIC"
        assert media["generation_mode"] == "BUILT_IN_IMAGEGEN"
        assert media["review_status"] == "PENDING"
        metadata = record["catalog_metadata"]
        assert isinstance(metadata, dict)
        why_asked = metadata["why_asked"]
        assert isinstance(why_asked, dict)
        weightage = why_asked["weightage"]
        assert isinstance(weightage, dict)
        assert weightage["is_official"] is False
        assert weightage["confidence"] == "LOW"


def test_image_catalog_validator_catches_asset_stem_key_and_review_drift(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first_asset = ASSETS[0]
    monkeypatch.setattr(
        image_catalog,
        "ASSETS",
        (replace(first_asset, sha256="0" * 64), *ASSETS[1:]),
    )
    with pytest.raises(CatalogValidationError, match="file sha256"):
        image_catalog.validate_catalog(verify_manifest=False)

    monkeypatch.setattr(image_catalog, "ASSETS", ASSETS)
    first = QUESTIONS[0]
    duplicate_question = replace(first.question, stem=QUESTIONS[1].question.stem)
    monkeypatch.setattr(
        image_catalog,
        "QUESTIONS",
        (with_replaced_question(first, duplicate_question), *QUESTIONS[1:]),
    )
    with pytest.raises(CatalogValidationError, match="stem is too short or duplicated"):
        image_catalog.validate_catalog(verify_manifest=False)

    monkeypatch.setattr(image_catalog, "QUESTIONS", QUESTIONS)
    wrong_key = replace(first.question, correct_index=3)
    monkeypatch.setattr(
        image_catalog,
        "QUESTIONS",
        (with_replaced_question(first, wrong_key), *QUESTIONS[1:]),
    )
    with pytest.raises(CatalogValidationError, match="expected balanced correct index 0"):
        image_catalog.validate_catalog(verify_manifest=False)

    monkeypatch.setattr(image_catalog, "QUESTIONS", QUESTIONS)
    pending_asset = replace(first_asset, review_status="APPROVED")
    monkeypatch.setattr(
        image_catalog,
        "ASSETS",
        (pending_asset, *ASSETS[1:]),
    )
    with pytest.raises(CatalogValidationError, match="review status must remain PENDING"):
        image_catalog.validate_catalog(verify_manifest=False)


def test_image_catalog_manifest_is_release_pinned(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(image_catalog, "EXPECTED_CATALOG_MANIFEST_SHA256", "0" * 64)
    with pytest.raises(CatalogValidationError, match="manifest changed"):
        image_catalog.validate_catalog()


def test_image_validator_rejects_incomplete_reasoning_metadata_and_authoring_leakage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = QUESTIONS[0]
    broken_question = replace(
        first.question,
        explanation=f"{first.question.explanation} Placeholder for internal authoring.",
        rationales=(
            first.question.rationales[0],
            first.question.rationales[0],
            first.question.rationales[2],
            first.question.rationales[3],
        ),
        taxonomy=replace(first.question.taxonomy, concept_name=""),
    )
    broken_candidate = replace(
        first,
        question=broken_question,
        why_detail="",
    )
    monkeypatch.setattr(
        image_catalog,
        "QUESTIONS",
        (broken_candidate, *QUESTIONS[1:]),
    )

    with pytest.raises(CatalogValidationError) as exc_info:
        image_catalog.validate_catalog(verify_manifest=False)

    error = str(exc_info.value)
    assert "complete subject/domain/topic/concept taxonomy" in error
    assert "option rationales must be distinct and option-specific" in error
    assert "complete learner-facing why-asked metadata" in error
    assert "placeholder or internal-authoring wording leaked" in error


def test_image_catalog_audit_modes_and_dry_run_are_non_mutating(
    seeded_curriculum: None,
) -> None:
    static_audit = _command_json("audit_neetpg_image_v1")
    assert static_audit["mode"] == "static-only"
    assert static_audit["database_checked"] is False

    with pytest.raises(CommandError, match="database-reconciliation"):
        call_command("audit_neetpg_image_v1", database=True, verbosity=0)

    before = (
        Domain.objects.count(),
        Topic.objects.count(),
        Concept.objects.count(),
        ContentSource.objects.count(),
        Item.objects.count(),
        ItemVersion.objects.count(),
    )
    dry_run = _command_json("seed_neetpg_image_v1", dry_run=True)
    assert dry_run["dry_run"] is True
    assert dry_run["database_reconciled"] is True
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


def test_image_catalog_seed_is_idempotent_exact_media_bound_and_review_pending(
    seeded_curriculum: None,
) -> None:
    first_seed = _command_json("seed_neetpg_image_v1")
    assert first_seed["processed"] == EXPECTED_ITEMS
    assert first_seed["created"] == EXPECTED_ITEMS
    assert first_seed["revised"] == 0
    assert first_seed["failed"] == 0

    items = Item.objects.filter(external_id__startswith=EXTERNAL_ID_PREFIX)
    versions = ItemVersion.objects.filter(item__external_id__startswith=EXTERNAL_ID_PREFIX)
    assert items.count() == EXPECTED_ITEMS
    assert items.filter(development_only=True).count() == 0
    assert versions.count() == EXPECTED_ITEMS
    assert (
        versions.filter(status=ItemVersion.Status.DRAFT, is_current=False).count() == EXPECTED_ITEMS
    )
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
    assert all(
        len(version.media_assets) == 1
        and version.media_assets[0]["asset_key"].startswith("neetpg-image-v1/")
        and version.media_assets[0]["review_status"] == "PENDING"
        and version.media_assets[0]["provenance"] == "ORIGINAL_SYNTHETIC"
        for version in versions
    )

    source = ContentSource.objects.get(external_id=SOURCE_EXTERNAL_ID)
    assert source.provenance == ContentSource.Provenance.ORIGINAL
    assert source.approval_status == ReviewStatus.PENDING
    assert source.rights_status == ContentSource.RightsStatus.PENDING
    assert source.reviewed_by == ""
    assert source.reviewed_at is None
    assert not source.review_decisions.exists()

    malformed = versions.annotate(
        option_count=Count("options", distinct=True),
        correct_count=Count(
            "options",
            filter=Q(options__is_correct=True),
            distinct=True,
        ),
        rationale_count=Count(
            "options",
            filter=~Q(options__rationale=""),
            distinct=True,
        ),
        primary_count=Count(
            "concept_links",
            filter=Q(concept_links__role="PRIMARY"),
            distinct=True,
        ),
    ).exclude(option_count=4, correct_count=1, rationale_count=4, primary_count=1)
    assert malformed.count() == 0
    assert dict(
        versions.values_list("options__position")
        .annotate(count=Count("id", distinct=True, filter=Q(options__is_correct=True)))
        .order_by("options__position")
    ) == {1: 6, 2: 6, 3: 6, 4: 6}

    first_record = next(iter(question_records()))
    first_version = versions.order_by("item__external_id").first()
    assert first_version is not None
    assert first_version.content_hash == _record_hash(first_record)

    second_seed = _command_json("seed_neetpg_image_v1")
    assert second_seed["created"] == 0
    assert second_seed["revised"] == 0
    assert second_seed["skipped"] == EXPECTED_ITEMS

    audit = _command_json("audit_neetpg_image_v1", database=True)
    assert audit["database"] == {
        "actual_items": EXPECTED_ITEMS,
        "actual_versions": EXPECTED_ITEMS,
        "content_quality": {
            "versions_with_complete_learner_explanation": EXPECTED_ITEMS,
            "versions_with_evidence_citations": EXPECTED_ITEMS,
            "versions_with_exactly_one_keyed_answer": EXPECTED_ITEMS,
            "versions_with_four_option_specific_rationales": EXPECTED_ITEMS,
            "versions_with_primary_taxonomy": EXPECTED_ITEMS,
            "versions_matching_pinned_payload": EXPECTED_ITEMS,
        },
        "expected_items": EXPECTED_ITEMS,
        "issue_count": 0,
        "issues": [],
        "issues_truncated": False,
        "ok": True,
        "operational_eligible_rows": 0,
        "operational_status_rows": 0,
    }

    stale_record = {
        **first_record,
        "explanation": f"{first_record['explanation']} Archived pre-pin learner copy.",
    }
    first_version.explanation = stale_record["explanation"]
    first_version.content_hash = _record_hash(stale_record)
    first_version.save_base(update_fields=("explanation", "content_hash", "updated_at"))

    revision_result = import_records([first_record], stop_on_error=True)
    assert revision_result.revised == 1
    history_audit = _command_json("audit_neetpg_image_v1", database=True)
    assert history_audit["database"]["actual_versions"] == EXPECTED_ITEMS + 1
    assert history_audit["database"]["content_quality"] == audit["database"]["content_quality"]

    first_version.status = ItemVersion.Status.MEDICAL_REVIEW
    first_version.save_base(update_fields=("status", "updated_at"))
    with pytest.raises(CommandError, match="unsafe field drift: status"):
        call_command("audit_neetpg_image_v1", database=True, verbosity=0)
    first_version.status = ItemVersion.Status.DRAFT
    first_version.save_base(update_fields=("status", "updated_at"))

    first_version.explanation = first_record["explanation"]
    first_version.content_hash = _record_hash(first_record)
    first_version.save_base(update_fields=("explanation", "content_hash", "updated_at"))
    with pytest.raises(CommandError, match="found 2"):
        call_command("audit_neetpg_image_v1", database=True, verbosity=0)
    first_version.explanation = stale_record["explanation"]
    first_version.content_hash = _record_hash(stale_record)
    first_version.save_base(update_fields=("explanation", "content_hash", "updated_at"))

    latest_version = versions.get(item=first_version.item, version_number=2)
    pinned_media_assets = latest_version.media_assets
    latest_version.media_assets = []
    latest_version.save_base(update_fields=("media_assets", "updated_at"))
    with pytest.raises(CommandError, match="media_assets"):
        call_command("audit_neetpg_image_v1", database=True, verbosity=0)
    latest_version.media_assets = pinned_media_assets
    latest_version.save_base(update_fields=("media_assets", "updated_at"))

    pinned_fingerprint = latest_version.stem_fingerprint
    latest_version.stem_fingerprint = "f" * 64
    latest_version.save_base(update_fields=("stem_fingerprint", "updated_at"))
    with pytest.raises(CommandError, match="stem_fingerprint"):
        call_command("audit_neetpg_image_v1", database=True, verbosity=0)
    latest_version.stem_fingerprint = pinned_fingerprint
    latest_version.save_base(update_fields=("stem_fingerprint", "updated_at"))

    newer_stale_record = {
        **first_record,
        "explanation": f"{first_record['explanation']} Later superseded draft copy.",
    }
    newer_revision = import_records([newer_stale_record], stop_on_error=True)
    assert newer_revision.revised == 1
    with pytest.raises(CommandError, match="is not latest revision 3"):
        call_command("audit_neetpg_image_v1", database=True, verbosity=0)
