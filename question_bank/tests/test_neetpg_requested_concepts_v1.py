from __future__ import annotations

import json
from collections import Counter
from dataclasses import replace
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db.models import Count, Q

from curriculum.models import Concept, Domain, Topic
from question_bank.data.neetpg_requested_concepts_v1 import catalog as requested_catalog
from question_bank.data.neetpg_requested_concepts_v1.catalog import (
    EXPECTED_CATALOG_MANIFEST_SHA256,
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


def test_requested_concept_catalog_has_exact_static_contract():
    summary = catalog_summary()
    expected_slugs = [
        f"requested-v1-{concept_number:03d}-{variant}"
        for concept_number in range(1, 51)
        for variant in "abc"
    ]

    assert len(QUESTIONS) == 150
    assert [question.slug for question in QUESTIONS] == expected_slugs
    assert len({question.slug for question in QUESTIONS}) == 150
    assert len({question.taxonomy.concept_code for question in QUESTIONS}) == 50
    assert set(Counter(question.taxonomy.concept_code for question in QUESTIONS).values()) == {3}
    assert [question.correct_index for question in QUESTIONS] == [index % 4 for index in range(150)]
    assert summary["items"] == 150
    assert summary["concepts"] == 50
    assert summary["evidence_sources"] == 50
    assert summary["variants_per_concept"] == {3: 50}
    assert summary["answer_positions"] == {0: 38, 1: 38, 2: 37, 3: 37}
    assert summary["governance"] == {
        "status": "DRAFT",
        "learner_visible": False,
        "human_reviews": "PENDING",
        "third_party_media_reused": False,
    }
    assert catalog_manifest_digest() == EXPECTED_CATALOG_MANIFEST_SHA256

    for offset in range(0, len(QUESTIONS), 3):
        original, first_companion, second_companion = QUESTIONS[offset : offset + 3]
        assert original.companion_for is None
        assert first_companion.companion_for == original.slug
        assert second_companion.companion_for == original.slug
        assert all(
            variant.subject_code == original.subject_code
            and variant.taxonomy == original.taxonomy
            and variant.evidence_key == original.evidence_key
            for variant in (first_companion, second_companion)
        )

    records = list(question_records())
    assert len(records) == 150
    assert len({str(record["external_id"]) for record in records}) == 150
    assert all(str(record["external_id"]).startswith(EXTERNAL_ID_PREFIX) for record in records)
    assert records[0]["source"] is not records[1]["source"]


def test_requested_catalog_rejects_answer_cycle_drift(monkeypatch):
    first = QUESTIONS[0]
    monkeypatch.setattr(
        requested_catalog,
        "QUESTIONS",
        (replace(first, correct_index=3), *QUESTIONS[1:]),
    )

    with pytest.raises(CatalogValidationError, match="expected rotated correct index 0"):
        requested_catalog.validate_catalog(verify_manifest=False)


def test_requested_catalog_rejects_shared_and_orphaned_evidence(monkeypatch):
    first_evidence_key = QUESTIONS[0].evidence_key
    second_concept_code = QUESTIONS[3].taxonomy.concept_code
    monkeypatch.setattr(
        requested_catalog,
        "QUESTIONS",
        tuple(
            replace(question, evidence_key=first_evidence_key)
            if question.taxonomy.concept_code == second_concept_code
            else question
            for question in QUESTIONS
        ),
    )

    with pytest.raises(CatalogValidationError, match="evidence"):
        requested_catalog.validate_catalog(verify_manifest=False)


def test_requested_catalog_audit_modes_and_dry_run_are_non_mutating(seeded_curriculum):
    static_audit = _command_json("audit_neetpg_requested_concepts_v1")
    assert static_audit["mode"] == "static-only"
    assert static_audit["database_checked"] is False

    with pytest.raises(CommandError, match="database-reconciliation"):
        call_command("audit_neetpg_requested_concepts_v1", database=True, verbosity=0)

    before = (
        Domain.objects.count(),
        Topic.objects.count(),
        Concept.objects.count(),
        ContentSource.objects.count(),
        Item.objects.count(),
        ItemVersion.objects.count(),
    )
    dry_run = _command_json("seed_neetpg_requested_concepts_v1", dry_run=True)

    assert dry_run["dry_run"] is True
    assert dry_run["database_reconciled"] is True
    assert dry_run["created"] == 150
    assert dry_run["failed"] == 0
    assert dry_run["catalog"]["items"] == 150
    assert (
        Domain.objects.count(),
        Topic.objects.count(),
        Concept.objects.count(),
        ContentSource.objects.count(),
        Item.objects.count(),
        ItemVersion.objects.count(),
    ) == before
    assert not ContentSource.objects.filter(external_id=SOURCE_EXTERNAL_ID).exists()
    assert not Item.objects.filter(external_id__startswith=EXTERNAL_ID_PREFIX).exists()


def test_requested_seed_is_idempotent_and_exactly_review_pending(seeded_curriculum):
    first_seed = _command_json("seed_neetpg_requested_concepts_v1")
    assert first_seed["processed"] == 150
    assert first_seed["created"] == 150
    assert first_seed["revised"] == 0
    assert first_seed["skipped"] == 0
    assert first_seed["failed"] == 0

    items = Item.objects.filter(external_id__startswith=EXTERNAL_ID_PREFIX)
    versions = ItemVersion.objects.filter(item__external_id__startswith=EXTERNAL_ID_PREFIX)
    assert items.count() == 150
    assert items.filter(development_only=True).count() == 0
    assert versions.count() == 150
    assert versions.filter(status=ItemVersion.Status.DRAFT, is_current=False).count() == 150
    assert versions.operational().count() == 0
    assert (
        versions.filter(
            medical_review_status=ReviewStatus.PENDING,
            item_writing_review_status=ReviewStatus.PENDING,
            source_review_status=ReviewStatus.PENDING,
            rights_review_status=ReviewStatus.PENDING,
            review_target_fingerprint="",
        ).count()
        == 150
    )
    assert not versions.filter(review_decisions__isnull=False).exists()
    assert versions.exclude(source_citation__contains="https://").count() == 0
    assert versions.filter(evidence_citations=[]).count() == 0
    assert versions.exclude(question_style__in=ItemVersion.QuestionStyle.values).count() == 0
    assert versions.exclude(cognitive_level__in=ItemVersion.CognitiveLevel.values).count() == 0

    source = ContentSource.objects.get(external_id=SOURCE_EXTERNAL_ID)
    assert source.provenance == ContentSource.Provenance.ORIGINAL
    assert source.approval_status == ReviewStatus.PENDING
    assert source.rights_status == ContentSource.RightsStatus.PENDING
    assert source.reviewed_by == ""
    assert source.reviewed_at is None
    assert source.review_target_fingerprint == ""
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
    ) == {1: 38, 2: 38, 3: 37, 4: 37}

    concept_distribution = Counter(question.taxonomy.concept_code for question in QUESTIONS)
    assert set(concept_distribution.values()) == {3}
    for concept_code, expected_count in concept_distribution.items():
        assert versions.filter(concept_links__concept__code=concept_code).count() == expected_count

    second_seed = _command_json("seed_neetpg_requested_concepts_v1")
    assert second_seed["processed"] == 150
    assert second_seed["created"] == 0
    assert second_seed["revised"] == 0
    assert second_seed["skipped"] == 150
    assert second_seed["failed"] == 0
    assert items.count() == 150
    assert versions.count() == 150

    audit = _command_json("audit_neetpg_requested_concepts_v1", database=True)
    assert audit["mode"] == "database-reconciliation"
    assert audit["database_checked"] is True
    assert audit["database"] == {
        "actual_items": 150,
        "actual_versions": 150,
        "expected_items": 150,
        "issue_count": 0,
        "issues": [],
        "issues_truncated": False,
        "ok": True,
        "operational_eligible_rows": 0,
        "operational_status_rows": 0,
    }


def test_requested_database_audit_fails_on_seed_drift(seeded_curriculum):
    call_command("seed_neetpg_requested_concepts_v1", verbosity=0)
    victim = (
        ItemVersion.objects.filter(item__external_id__startswith=EXTERNAL_ID_PREFIX)
        .order_by("item__external_id")
        .first()
    )
    assert victim is not None
    victim.stem_fingerprint = "f" * 64
    victim.save_base(update_fields=("stem_fingerprint", "updated_at"))

    with pytest.raises(CommandError, match="stem_fingerprint"):
        call_command("audit_neetpg_requested_concepts_v1", database=True, verbosity=0)
    with pytest.raises(CommandError, match="stem_fingerprint"):
        call_command("seed_neetpg_requested_concepts_v1", verbosity=0)


def test_requested_database_audit_and_seed_reject_taxonomy_metadata_drift(
    seeded_curriculum,
):
    call_command("seed_neetpg_requested_concepts_v1", verbosity=0)
    domain_code = QUESTIONS[0].taxonomy.domain_code
    assert Domain.objects.filter(code=domain_code).update(source_title="drifted source") == 1

    with pytest.raises(CommandError, match="domain source title"):
        call_command("audit_neetpg_requested_concepts_v1", database=True, verbosity=0)
    with pytest.raises(CommandError, match="source_title"):
        call_command("seed_neetpg_requested_concepts_v1", verbosity=0)


def test_requested_database_audit_rejects_external_lineage_drift(seeded_curriculum):
    call_command("seed_neetpg_requested_concepts_v1", verbosity=0)
    victim = (
        ItemVersion.objects.filter(item__external_id__startswith=EXTERNAL_ID_PREFIX)
        .order_by("item__external_id")
        .first()
    )
    assert victim is not None
    victim.external_rights_notes = "unexpected external lineage"
    victim.save_base(update_fields=("external_rights_notes", "updated_at"))

    with pytest.raises(CommandError, match="external_rights_notes"):
        call_command("audit_neetpg_requested_concepts_v1", database=True, verbosity=0)
