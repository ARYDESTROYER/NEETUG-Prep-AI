from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import replace
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db.models import Count, Q
from django.test import override_settings

from accounts.models import Learner
from assessments.exceptions import AssessmentContentUnavailable, FormAssemblyError
from assessments.models import TestForm as AssessmentForm
from assessments.serializers import AttemptSerializer, CurrentItemSerializer
from assessments.services.assembly import assemble_test_form, create_attempt
from assessments.services.delivery import get_current_item, start_attempt
from common.content_access import LOCAL_DRAFT_PREVIEW_NOTICE
from curriculum.models import Concept, Domain, ExamBlueprint, Topic
from question_bank.data.neetpg_mock_v1 import catalog as mock_catalog
from question_bank.data.neetpg_mock_v1.catalog import (
    EXPECTED_CATALOG_MANIFEST_SHA256,
    EXPECTED_SUBJECT_COUNTS,
    EXTERNAL_ID_PREFIX,
    MOCK_FORMS,
    MOCK_V1_QUESTIONS,
    MOCK_V2_QUESTIONS,
    QUESTIONS,
    SOURCE_EXTERNAL_ID,
    CatalogValidationError,
    catalog_manifest_digest,
    catalog_summary,
    mock_sections,
    question_records,
)
from question_bank.models import ContentSource, Item, ItemVersion, ReviewStatus
from question_bank.services.content_access import assessment_item_versions

pytestmark = pytest.mark.django_db


def test_original_mock_catalog_has_exact_blueprint_and_balanced_sections():
    summary = catalog_summary()
    sections_by_form = [mock_sections(form_number) for form_number in (1, 2)]

    assert len(MOCK_FORMS) == 2
    assert summary["items"] == 360
    assert summary["mock_forms"] == 2
    assert summary["subject_allocation_per_form"] == EXPECTED_SUBJECT_COUNTS
    assert summary["subjects"] == {
        subject: count * 2 for subject, count in EXPECTED_SUBJECT_COUNTS.items()
    }
    assert summary["answer_positions"] == {0: 90, 1: 90, 2: 90, 3: 90}
    assert [question.correct_index for question in MOCK_V1_QUESTIONS] == [
        (index - 1) % 4 for index in range(1, 181)
    ]
    assert [question.correct_index for question in MOCK_V2_QUESTIONS] == [
        index % 4 for index in range(1, 181)
    ]
    assert catalog_manifest_digest() == EXPECTED_CATALOG_MANIFEST_SHA256
    assert all(len(sections) == 5 for sections in sections_by_form)
    for form_number, sections in enumerate(sections_by_form, start=1):
        assert [section.form_number for section in sections] == [form_number] * 5
        assert [len(section.questions) for section in sections] == [36] * 5
        assert len({question.slug for section in sections for question in section.questions}) == 180
        assert all(
            Counter(question.correct_index for question in section.questions)
            == Counter({0: 9, 1: 9, 2: 9, 3: 9})
            for section in sections
        )

        section_subject_counts: defaultdict[str, list[int]] = defaultdict(list)
        for subject_code in EXPECTED_SUBJECT_COUNTS:
            for section in sections:
                section_subject_counts[subject_code].append(
                    sum(question.subject_code == subject_code for question in section.questions)
                )
        assert all(max(counts) - min(counts) <= 1 for counts in section_subject_counts.values())

    assert [question.companion_for for question in MOCK_V2_QUESTIONS] == [
        question.slug for question in MOCK_V1_QUESTIONS
    ]
    assert all(
        companion.taxonomy == original.taxonomy
        and companion.subject_code == original.subject_code
        and companion.evidence_key == original.evidence_key
        for original, companion in zip(
            MOCK_V1_QUESTIONS,
            MOCK_V2_QUESTIONS,
            strict=True,
        )
    )


def test_catalog_scans_all_authored_fields_and_record_sources_are_independent(monkeypatch):
    records = list(question_records())
    first_source = records[0]["source"]
    second_source = records[1]["source"]
    assert isinstance(first_source, dict)
    assert isinstance(second_source, dict)
    assert first_source is not second_source
    first_source["title"] = "Locally mutated title"
    assert second_source["title"] != first_source["title"]

    question = QUESTIONS[0]
    rationales = list(question.rationales)
    rationales[0] = f"{rationales[0]} This is presented as a recalled question."
    monkeypatch.setattr(
        mock_catalog,
        "QUESTIONS",
        (replace(question, rationales=tuple(rationales)), *QUESTIONS[1:]),
    )
    with pytest.raises(CatalogValidationError, match="prohibited exam-origin wording"):
        mock_catalog.validate_catalog()


def test_catalog_release_id_derives_every_persistent_identity(monkeypatch):
    monkeypatch.setattr(mock_catalog, "CATALOG_VERSION", "neetpg-original-mock-2026-v3")
    monkeypatch.setattr(
        mock_catalog,
        "EXPECTED_CATALOG_MANIFEST_SHA256",
        mock_catalog._catalog_manifest_digest_unvalidated(),
    )

    with pytest.raises(CatalogValidationError, match="does not match catalog release"):
        mock_catalog.validate_catalog()


def test_mock_audit_labels_static_only_and_database_missing_modes(seeded_curriculum):
    output = StringIO()
    call_command("audit_neetpg_mock_v1", stdout=output, verbosity=0)
    payload = json.loads(output.getvalue())
    assert payload["mode"] == "static-only"
    assert payload["database_checked"] is False

    with pytest.raises(CommandError, match="database-reconciliation"):
        call_command("audit_neetpg_mock_v1", database=True, verbosity=0)


def test_mock_seed_dry_run_rolls_back_taxonomy_and_items(seeded_curriculum):
    before = (Domain.objects.count(), Topic.objects.count(), Concept.objects.count())

    call_command("seed_neetpg_mock_v1", dry_run=True, verbosity=0)

    assert (Domain.objects.count(), Topic.objects.count(), Concept.objects.count()) == before
    assert not Item.objects.filter(external_id__startswith=EXTERNAL_ID_PREFIX).exists()


def test_mock_seed_imports_governed_review_pending_bank_idempotently(seeded_curriculum):
    call_command("seed_neetpg_mock_v1", verbosity=0)

    items = Item.objects.filter(external_id__startswith=EXTERNAL_ID_PREFIX)
    versions = ItemVersion.objects.filter(item__external_id__startswith=EXTERNAL_ID_PREFIX)
    assert items.count() == 360
    assert items.filter(development_only=True).count() == 0
    assert versions.count() == 360
    assert versions.filter(status=ItemVersion.Status.DRAFT, is_current=False).count() == 360
    assert versions.operational().count() == 0
    assert (
        versions.filter(
            medical_review_status=ReviewStatus.PENDING,
            item_writing_review_status=ReviewStatus.PENDING,
            source_review_status=ReviewStatus.PENDING,
            rights_review_status=ReviewStatus.PENDING,
        ).count()
        == 360
    )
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

    distribution = {
        row["concept_links__concept__topic__subject__code"]: row["count"]
        for row in versions.values("concept_links__concept__topic__subject__code")
        .annotate(count=Count("id", distinct=True))
        .order_by("concept_links__concept__topic__subject__code")
    }
    assert distribution == {
        subject: count * 2 for subject, count in EXPECTED_SUBJECT_COUNTS.items()
    }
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
    ) == {1: 90, 2: 90, 3: 90, 4: 90}

    concept_distribution = Counter(question.taxonomy.concept_code for question in QUESTIONS)
    assert set(concept_distribution.values()) == {2}
    for concept_code, expected in concept_distribution.items():
        assert versions.filter(concept_links__concept__code=concept_code).count() == expected

    call_command("seed_neetpg_mock_v1", verbosity=0)
    assert items.count() == 360
    assert versions.count() == 360

    audit_output = StringIO()
    call_command(
        "audit_neetpg_mock_v1",
        database=True,
        stdout=audit_output,
        verbosity=0,
    )
    audit = json.loads(audit_output.getvalue())
    assert audit["mode"] == "database-reconciliation"
    assert audit["database"] == {
        "actual_items": 360,
        "actual_versions": 360,
        "expected_items": 360,
        "issue_count": 0,
        "issues": [],
        "issues_truncated": False,
        "ok": True,
        "operational_eligible_rows": 0,
        "operational_status_rows": 0,
    }

    unsafe_operational = versions.order_by("item__external_id").first()
    assert unsafe_operational is not None
    expected_stem_fingerprint = unsafe_operational.stem_fingerprint
    unsafe_operational.stem_fingerprint = "f" * 64
    unsafe_operational.save_base(update_fields=("stem_fingerprint", "updated_at"))
    with pytest.raises(CommandError, match="stem_fingerprint"):
        call_command("audit_neetpg_mock_v1", database=True, verbosity=0)
    unsafe_operational.stem_fingerprint = expected_stem_fingerprint
    unsafe_operational.save_base(update_fields=("stem_fingerprint", "updated_at"))

    unsafe_operational.status = ItemVersion.Status.OPERATIONAL
    unsafe_operational.is_current = True
    unsafe_operational.save_base(update_fields=("status", "is_current", "updated_at"))
    with pytest.raises(CommandError, match="OPERATIONAL lifecycle status"):
        call_command("seed_neetpg_mock_v1", verbosity=0)
    with pytest.raises(CommandError, match="OPERATIONAL lifecycle status"):
        call_command("audit_neetpg_mock_v1", database=True, verbosity=0)


@override_settings(DEBUG=True, LOCAL_DRAFT_PREVIEW_RELEASE=mock_catalog.CATALOG_RELEASE_ID)
def test_local_preview_assembles_exact_release_without_promoting_it(seeded_curriculum):
    call_command("seed_neetpg_mock_v1", verbosity=0)
    blueprint = ExamBlueprint.objects.select_related("exam_cycle").get(code="neet-pg-2026-official")
    profile = blueprint.weightage_profiles.get(is_current=True, is_published=True)
    learner = Learner.objects.create()

    assert ItemVersion.objects.operational().count() == 0
    assert assessment_item_versions().count() == 360

    pathfinder = assemble_test_form(
        exam_cycle=blueprint.exam_cycle,
        blueprint=blueprint,
        weightage_profile=profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=learner,
        question_count=8,
    )
    full_mock = assemble_test_form(
        exam_cycle=blueprint.exam_cycle,
        blueprint=blueprint,
        weightage_profile=profile,
        mode=AssessmentForm.Mode.FULL_MOCK,
        learner=learner,
    )

    assert pathfinder.total_items == 8
    assert full_mock.total_items == 180
    assert [section.item_count for section in full_mock.sections.order_by("position")] == [36] * 5
    assert set(
        full_mock.form_items.values_list(
            "item_version__item__external_id",
            flat=True,
        )
    ).issubset(
        set(
            Item.objects.filter(external_id__startswith=EXTERNAL_ID_PREFIX).values_list(
                "external_id", flat=True
            )
        )
    )
    assert Counter(
        full_mock.form_items.filter(
            item_version__concept_links__role="PRIMARY",
        ).values_list(
            "item_version__concept_links__concept__topic__subject__code",
            flat=True,
        )
    ) == Counter(EXPECTED_SUBJECT_COUNTS)
    assert pathfinder.assembly_policy["content_access"]["mode"] == "LOCAL_DRAFT_PREVIEW"
    assert full_mock.assembly_policy["content_access"] == {
        "mode": "LOCAL_DRAFT_PREVIEW",
        "label": "Local draft preview",
        "unreviewed_content": True,
        "notice": LOCAL_DRAFT_PREVIEW_NOTICE,
        "release": mock_catalog.CATALOG_RELEASE_ID,
        "human_review_status": "NOT_COMPLETED",
        "catalog_version": mock_catalog.CATALOG_VERSION,
        "manifest_sha256": EXPECTED_CATALOG_MANIFEST_SHA256,
    }
    assert ItemVersion.objects.operational().count() == 0

    attempt = create_attempt(learner=learner, test_form=pathfinder)
    started = start_attempt(attempt_id=attempt.pk, learner=learner)
    current = get_current_item(attempt_id=attempt.pk, learner=learner)
    assert AttemptSerializer(started).data["content_access"]["unreviewed_content"] is True
    assert CurrentItemSerializer(current).data["content_access"]["mode"] == ("LOCAL_DRAFT_PREVIEW")
    assert current.form_item is not None
    with override_settings(LOCAL_DRAFT_PREVIEW_RELEASE=""):
        assert assessment_item_versions().count() == 0
        assert AttemptSerializer(started).data["content_access"]["unreviewed_content"] is True
        with pytest.raises(AssessmentContentUnavailable):
            get_current_item(attempt_id=attempt.pk, learner=learner)


@override_settings(DEBUG=True, LOCAL_DRAFT_PREVIEW_RELEASE=mock_catalog.CATALOG_RELEASE_ID)
def test_any_catalog_integrity_drift_blocks_new_preview_forms(seeded_curriculum):
    call_command("seed_neetpg_mock_v1", verbosity=0)
    blueprint = ExamBlueprint.objects.select_related("exam_cycle").get(code="neet-pg-2026-official")
    victim = ItemVersion.objects.filter(item__external_id__startswith=EXTERNAL_ID_PREFIX).first()
    assert victim is not None
    victim.stem_fingerprint = "f" * 64
    victim.save_base(update_fields=("stem_fingerprint", "updated_at"))

    with pytest.raises(FormAssemblyError, match="exact release integrity check failed"):
        assemble_test_form(
            exam_cycle=blueprint.exam_cycle,
            blueprint=blueprint,
            weightage_profile=blueprint.weightage_profiles.get(),
            mode=AssessmentForm.Mode.PATHFINDER,
            learner=Learner.objects.create(),
            question_count=8,
        )

    assert AssessmentForm.objects.count() == 0
