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
from question_bank.data.neetpg_high_weightage_v1 import catalog as high_weight_catalog
from question_bank.data.neetpg_high_weightage_v1.catalog import (
    EXPECTED_CATALOG_MANIFEST_SHA256,
    EXPECTED_ITEMS,
    EXPECTED_SUBJECT_COUNTS,
    EXTERNAL_ID_PREFIX,
    ITEMS_PER_CONCEPT,
    QUESTIONS,
    SOURCE_EXTERNAL_ID,
    CatalogValidationError,
    catalog_manifest_digest,
    catalog_summary,
    question_records,
    with_replaced_question,
)
from question_bank.management.commands import seed_neetpg_high_weightage_v1 as seed_command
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


def test_high_weightage_catalog_has_exact_static_contract() -> None:
    summary = catalog_summary()
    records = list(question_records())

    assert len(QUESTIONS) == EXPECTED_ITEMS == 2700
    assert len({candidate.question.slug for candidate in QUESTIONS}) == EXPECTED_ITEMS
    assert len({candidate.question.stem.casefold() for candidate in QUESTIONS}) == EXPECTED_ITEMS
    assert len({candidate.question.taxonomy.concept_code for candidate in QUESTIONS}) == 180
    assert set(
        Counter(candidate.question.taxonomy.concept_code for candidate in QUESTIONS).values()
    ) == {ITEMS_PER_CONCEPT}
    assert summary["subjects"] == EXPECTED_SUBJECT_COUNTS
    assert summary["answer_positions"] == {0: 675, 1: 675, 2: 675, 3: 675}
    assert summary["styles"] == {
        "CALCULATION": 180,
        "CLINICAL_VIGNETTE": 1833,
        "DATA_INTERPRETATION": 184,
        "DIRECT": 143,
        "SEQUENTIAL_REASONING": 360,
    }
    assert summary["why_asked"] == {
        "HIGH_WEIGHTAGE_SUBJECT_REINFORCEMENT": 1710,
        "ROUTINE_SUBJECT_COVERAGE": 990,
    }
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
        "included_in_personal_510": False,
        "weightage_basis": ("LOW-confidence editorial estimate; not an official NBEMS allocation"),
    }
    assert catalog_manifest_digest() == EXPECTED_CATALOG_MANIFEST_SHA256

    assert len(records) == EXPECTED_ITEMS
    assert len({str(record["external_id"]) for record in records}) == EXPECTED_ITEMS
    assert all(str(record["external_id"]).startswith(EXTERNAL_ID_PREFIX) for record in records)
    assert all(record["status"] == "DRAFT" for record in records)
    assert all(record["development_only"] is False for record in records)
    assert records[0]["source"] is not records[1]["source"]
    for record in records:
        metadata = record["catalog_metadata"]
        assert isinstance(metadata, dict)
        why_asked = metadata["why_asked"]
        assert isinstance(why_asked, dict)
        weightage = why_asked["weightage"]
        assert isinstance(weightage, dict)
        assert weightage["is_official"] is False
        assert weightage["confidence"] == "LOW"


def test_high_weightage_validator_catches_duplicate_key_style_and_origin_drift(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = QUESTIONS[0]
    duplicate_question = replace(first.question, stem=QUESTIONS[1].question.stem)
    monkeypatch.setattr(
        high_weight_catalog,
        "QUESTIONS",
        (with_replaced_question(first, duplicate_question), *QUESTIONS[1:]),
    )
    with pytest.raises(CatalogValidationError, match="stem is too short or duplicated"):
        high_weight_catalog.validate_catalog(verify_manifest=False)

    monkeypatch.setattr(high_weight_catalog, "QUESTIONS", QUESTIONS)
    wrong_key = replace(first.question, correct_index=3)
    monkeypatch.setattr(
        high_weight_catalog,
        "QUESTIONS",
        (with_replaced_question(first, wrong_key), *QUESTIONS[1:]),
    )
    with pytest.raises(CatalogValidationError, match="expected rotated correct index 0"):
        high_weight_catalog.validate_catalog(verify_manifest=False)

    monkeypatch.setattr(high_weight_catalog, "QUESTIONS", QUESTIONS)
    wrong_style = replace(first.question, style="UNSUPPORTED")  # type: ignore[arg-type]
    monkeypatch.setattr(
        high_weight_catalog,
        "QUESTIONS",
        (with_replaced_question(first, wrong_style), *QUESTIONS[1:]),
    )
    with pytest.raises(CatalogValidationError, match="unsupported question style"):
        high_weight_catalog.validate_catalog(verify_manifest=False)

    monkeypatch.setattr(high_weight_catalog, "QUESTIONS", QUESTIONS)
    prohibited = replace(
        first.question,
        explanation=f"{first.question.explanation} This is a purported previous year question.",
    )
    monkeypatch.setattr(
        high_weight_catalog,
        "QUESTIONS",
        (with_replaced_question(first, prohibited), *QUESTIONS[1:]),
    )
    with pytest.raises(CatalogValidationError, match="prohibited examination-origin wording"):
        high_weight_catalog.validate_catalog(verify_manifest=False)


def test_high_weightage_manifest_is_release_pinned(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        high_weight_catalog,
        "EXPECTED_CATALOG_MANIFEST_SHA256",
        "0" * 64,
    )
    with pytest.raises(CatalogValidationError, match="manifest changed"):
        high_weight_catalog.validate_catalog()


def test_high_weightage_validator_rejects_incomplete_reasoning_metadata_and_authoring_leakage(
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
        taxonomy=replace(first.question.taxonomy, topic_name=""),
    )
    broken_candidate = replace(
        first,
        question=broken_question,
        why_asked=replace(first.why_asked, label=""),
    )
    monkeypatch.setattr(
        high_weight_catalog,
        "QUESTIONS",
        (broken_candidate, *QUESTIONS[1:]),
    )

    with pytest.raises(CatalogValidationError) as exc_info:
        high_weight_catalog.validate_catalog(verify_manifest=False)

    error = str(exc_info.value)
    assert "complete subject/domain/topic/concept taxonomy" in error
    assert "option rationales must be distinct and option-specific" in error
    assert "complete learner-facing why-asked metadata" in error
    assert "placeholder or internal-authoring wording leaked" in error


def test_high_weightage_audit_modes_and_dry_run_are_non_mutating(
    seeded_curriculum: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    static_audit = _command_json("audit_neetpg_high_weightage_v1")
    assert static_audit["mode"] == "static-only"
    assert static_audit["database_checked"] is False

    with pytest.raises(CommandError, match="database-reconciliation"):
        call_command("audit_neetpg_high_weightage_v1", database=True, verbosity=0)

    before = (
        Domain.objects.count(),
        Topic.objects.count(),
        Concept.objects.count(),
        ContentSource.objects.count(),
        Item.objects.count(),
        ItemVersion.objects.count(),
    )
    sample_records = list(question_records())[:4]
    original_call_command = seed_command.call_command

    def bounded_call_command(name: str, *args: object, **kwargs: object) -> object:
        if name == "audit_neetpg_high_weightage_v1":
            return None
        return original_call_command(name, *args, **kwargs)

    monkeypatch.setattr(seed_command, "question_records", lambda: iter(sample_records))
    monkeypatch.setattr(seed_command, "call_command", bounded_call_command)
    dry_run = _command_json("seed_neetpg_high_weightage_v1", dry_run=True)
    assert dry_run["dry_run"] is True
    assert dry_run["database_reconciled"] is True
    assert dry_run["processed"] == len(sample_records)
    assert dry_run["created"] == len(sample_records)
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


def test_high_weightage_seed_is_idempotent_exact_and_review_pending(
    seeded_curriculum: None,
) -> None:
    first_seed = _command_json("seed_neetpg_high_weightage_v1")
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
    ) == {1: 675, 2: 675, 3: 675, 4: 675}

    first_record = next(iter(question_records()))
    first_version = versions.order_by("item__external_id").first()
    assert first_version is not None
    assert first_version.content_hash == _record_hash(first_record)

    second_seed = _command_json("seed_neetpg_high_weightage_v1")
    assert second_seed["created"] == 0
    assert second_seed["revised"] == 0
    assert second_seed["skipped"] == EXPECTED_ITEMS

    audit = _command_json("audit_neetpg_high_weightage_v1", database=True)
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
    history_audit = _command_json("audit_neetpg_high_weightage_v1", database=True)
    assert history_audit["database"]["actual_versions"] == EXPECTED_ITEMS + 1
    assert history_audit["database"]["content_quality"] == audit["database"]["content_quality"]

    latest_version = versions.get(item=first_version.item, version_number=2)
    latest_version.stem_fingerprint = "f" * 64
    latest_version.save_base(update_fields=("stem_fingerprint", "updated_at"))
    with pytest.raises(CommandError, match="stem_fingerprint"):
        call_command("audit_neetpg_high_weightage_v1", database=True, verbosity=0)
