from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.db import IntegrityError, models, transaction
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from curriculum.models import (
    BlueprintSection,
    Concept,
    Domain,
    ExamBlueprint,
    ExamCycle,
    Subject,
    Topic,
    WeightageEntry,
    WeightageProfile,
)
from question_bank.data.neetpg_mock_v1.catalog import CATALOG_RELEASE_ID

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded_curriculum():
    call_command("seed_neetpg_curriculum", verbosity=0)
    return ExamBlueprint.objects.select_related("scoring_policy", "exam_cycle").get(
        code="neet-pg-2026-official"
    )


def test_seed_creates_official_format_and_exact_editorial_totals(seeded_curriculum):
    blueprint = seeded_curriculum
    assert blueprint.total_questions == 180
    assert blueprint.duration_minutes == 210
    assert blueprint.delivery_language == "English"
    assert blueprint.options_per_question == 4
    assert blueprint.section_count_may_vary is True
    assert "clause 5.6" in blueprint.format_caveat
    assert "graduate medical education curriculum" in blueprint.syllabus_basis
    assert blueprint.exam_cycle.is_single_shift is True
    assert blueprint.exam_cycle.internship_completion_cutoff.isoformat() == "2026-09-30"
    assert "recognized MBBS" in blueprint.exam_cycle.eligibility_summary
    assert blueprint.maximum_marks == Decimal("720.00")
    assert blueprint.scoring_policy.score(correct=100, incorrect=20, unanswered=60) == Decimal(
        "380.00"
    )

    sections = list(blueprint.sections.order_by("position"))
    assert len(sections) == 5
    assert [section.question_count for section in sections] == [36] * 5
    assert [section.duration_minutes for section in sections] == [42] * 5
    assert blueprint.section_question_total == 180
    assert blueprint.section_duration_total == 210
    assert blueprint.sections_match_blueprint is True
    blueprint.validate_sections()

    profile = blueprint.weightage_profiles.get()
    assert profile.provenance == WeightageProfile.Provenance.EDITORIAL
    assert profile.confidence == WeightageProfile.Confidence.LOW
    assert profile.is_official is False
    assert "NOT OFFICIAL" in profile.disclaimer
    assert "LOW-CONFIDENCE EDITORIAL" in profile.name
    assert profile.total_expected_questions == 180
    assert profile.total_expected_marks == Decimal("720.00")
    assert profile.matches_blueprint_total is True
    profile.validate_entries()
    assert sum(entry.expected_questions for entry in profile.entries.all()) == 180
    assert all(
        entry.expected_marks == entry.derived_expected_marks for entry in profile.entries.all()
    )
    assert {
        entry.subject.code: entry.expected_questions
        for entry in profile.entries.select_related("subject")
    } == {
        "anatomy": 7,
        "physiology": 7,
        "biochemistry": 7,
        "pharmacology": 12,
        "pathology": 13,
        "microbiology": 12,
        "forensic-medicine": 5,
        "community-medicine": 14,
        "general-medicine": 25,
        "pediatrics": 6,
        "psychiatry": 4,
        "dermatology": 4,
        "general-surgery": 20,
        "ophthalmology": 6,
        "ent": 6,
        "obstetrics-gynaecology": 18,
        "orthopedics": 6,
        "anaesthesiology": 4,
        "radiodiagnosis": 4,
    }


def test_seed_has_19_disciplines_and_initial_taxonomy_and_is_idempotent(seeded_curriculum):
    assert Subject.objects.count() == 19
    assert Domain.objects.count() > 19
    assert Topic.objects.count() == Domain.objects.count()
    assert Concept.objects.count() == Domain.objects.count()
    assert WeightageEntry.objects.count() == 19
    assert (
        Subject.objects.get(code="general-medicine").weightage_entries.get().expected_questions
        == 25
    )
    assert Subject.objects.get(code="forensic-medicine").name == (
        "Forensic Medicine and Toxicology"
    )

    call_command("seed_neetpg_curriculum", verbosity=0)
    assert ExamCycle.objects.count() == 1
    assert ExamBlueprint.objects.count() == 1
    assert BlueprintSection.objects.count() == 5
    assert Subject.objects.count() == 19
    assert Domain.objects.filter(is_current=True).count() > 19
    assert Topic.objects.count() == Concept.objects.count() == Domain.objects.count()
    assert WeightageEntry.objects.count() == 19


def test_topic_domain_must_belong_to_same_subject(seeded_curriculum):
    anatomy = Subject.objects.get(code="anatomy")
    physiology_domain = Domain.objects.get(
        subject__code="physiology", code="physiology-foundations"
    )
    topic = Topic(
        subject=anatomy,
        domain=physiology_domain,
        code="invalid-cross-subject-domain",
        name="Invalid cross-subject domain",
    )

    with pytest.raises(ValidationError) as exc_info:
        topic.full_clean()

    assert "domain" in exc_info.value.message_dict


@pytest.mark.postgresql
def test_weightage_provenance_and_entry_validation_constraints(seeded_curriculum):
    blueprint = seeded_curriculum
    invalid_profile = WeightageProfile(
        blueprint=blueprint,
        code="mislabelled",
        name="Mislabelled editorial profile",
        provenance=WeightageProfile.Provenance.EDITORIAL,
        is_official=True,
        confidence=WeightageProfile.Confidence.LOW,
        disclaimer="Estimate",
    )
    with pytest.raises(ValidationError):
        invalid_profile.full_clean()
    with transaction.atomic(), pytest.raises(IntegrityError):
        WeightageProfile.objects.create(
            blueprint=blueprint,
            code="mislabelled-db",
            name="Mislabelled editorial profile",
            provenance=WeightageProfile.Provenance.EDITORIAL,
            is_official=True,
            confidence=WeightageProfile.Confidence.LOW,
            disclaimer="Estimate",
        )

    profile = blueprint.weightage_profiles.get()
    subject = Subject.objects.get(code="anatomy")
    invalid_entry = WeightageEntry(
        profile=profile,
        subject=subject,
        expected_questions=2,
        expected_marks=Decimal("99.00"),
        confidence=Decimal("0.25"),
        minimum_coverage_questions=3,
        version=2,
        is_current=False,
    )
    with pytest.raises(ValidationError) as exc_info:
        invalid_entry.full_clean()
    assert "minimum_coverage_questions" in exc_info.value.message_dict
    assert "expected_marks" in exc_info.value.message_dict


def test_published_weightage_is_immutable_and_draft_marks_remain_derived(
    seeded_curriculum,
):
    entry = seeded_curriculum.weightage_profiles.get().entries.get(subject__code="anatomy")
    entry.expected_questions = 8
    entry.expected_marks = Decimal("1.00")
    with pytest.raises(ValidationError, match="Published curriculum configuration is immutable"):
        entry.save()
    entry.refresh_from_db()
    assert entry.expected_questions == 7
    assert entry.expected_marks == Decimal("28.00")

    draft_profile = WeightageProfile.objects.create(
        blueprint=seeded_curriculum,
        code="draft-derived-marks",
        name="Draft derived marks",
        provenance=WeightageProfile.Provenance.EDITORIAL,
        confidence=WeightageProfile.Confidence.LOW,
        disclaimer="Draft editorial estimate.",
        version=1,
        is_current=False,
    )
    draft_entry = WeightageEntry.objects.create(
        profile=draft_profile,
        subject=Subject.objects.get(code="anatomy"),
        expected_questions=7,
        minimum_coverage_questions=1,
        is_current=False,
    )
    draft_entry.expected_questions = 8
    draft_entry.expected_marks = Decimal("1.00")
    draft_entry.save()
    draft_entry.refresh_from_db()
    assert draft_entry.expected_marks == Decimal("32.00")


@pytest.mark.parametrize(
    "resolver",
    [
        lambda blueprint: blueprint.scoring_policy,
        lambda blueprint: blueprint.exam_cycle,
        lambda blueprint: blueprint,
        lambda blueprint: blueprint.sections.order_by("position").first(),
        lambda blueprint: blueprint.weightage_profiles.get(),
        lambda blueprint: blueprint.weightage_profiles.get()
        .entries.order_by("subject__display_order")
        .first(),
    ],
)
def test_all_published_configuration_blocks_instance_bulk_and_delete_paths(
    seeded_curriculum,
    resolver,
):
    obj = resolver(seeded_curriculum)
    model = type(obj)
    original_notes = obj.source_notes
    obj.source_notes = f"{original_notes} forbidden mutation"

    with pytest.raises(ValidationError, match="Published curriculum configuration is immutable"):
        obj.save(update_fields=("source_notes", "updated_at"))
    with pytest.raises(ValidationError, match="Published curriculum configuration is immutable"):
        model.objects.filter(pk=obj.pk).update(source_notes="forbidden bulk update")
    with pytest.raises(ValidationError, match="Published curriculum configuration is immutable"):
        model.objects.bulk_update([obj], ("source_notes",))
    with pytest.raises(ValidationError, match="Published curriculum configuration is immutable"):
        obj.delete()
    with pytest.raises(ValidationError, match="Published curriculum configuration is immutable"):
        model.objects.filter(pk=obj.pk).delete()

    obj.refresh_from_db()
    assert obj.source_notes == original_notes


def test_published_aggregate_cannot_gain_a_child_row(seeded_curriculum):
    with pytest.raises(ValidationError, match="published aggregate"):
        BlueprintSection.objects.create(
            blueprint=seeded_curriculum,
            code="late-section",
            name="Late section",
            position=6,
            question_count=1,
            duration_minutes=1,
            is_current=False,
            version=1,
        )

    profile = seeded_curriculum.weightage_profiles.get()
    with pytest.raises(ValidationError, match="published aggregate"):
        WeightageEntry.objects.create(
            profile=profile,
            subject=Subject.objects.get(code="anatomy"),
            expected_questions=1,
            minimum_coverage_questions=1,
            is_current=False,
            version=2,
        )


def test_new_configuration_cannot_bypass_atomic_publication(seeded_curriculum):
    with pytest.raises(ValidationError, match="created as a draft"):
        ExamBlueprint.objects.create(
            exam_cycle=seeded_curriculum.exam_cycle,
            scoring_policy=seeded_curriculum.scoring_policy,
            code="invalid-direct-publication",
            name="Invalid direct publication",
            total_questions=1,
            duration_minutes=1,
            version=2,
            is_current=False,
            is_published=True,
        )

    with pytest.raises(ValidationError, match="created as a draft"):
        ExamBlueprint.objects.bulk_create(
            [
                ExamBlueprint(
                    exam_cycle=seeded_curriculum.exam_cycle,
                    scoring_policy=seeded_curriculum.scoring_policy,
                    code="invalid-bulk-publication",
                    name="Invalid bulk publication",
                    total_questions=1,
                    duration_minutes=1,
                    version=2,
                    is_current=False,
                    is_published=True,
                )
            ]
        )


def test_atomic_current_pointer_promotion_and_explicit_retirement(seeded_curriculum):
    current = seeded_curriculum.exam_cycle
    successor = ExamCycle.objects.create(
        exam_family=current.exam_family,
        code=current.code,
        name="NEET-PG 2026 corrected notice version",
        starts_at=datetime(2026, 9, 6, 9, 0, tzinfo=ZoneInfo("Asia/Kolkata")),
        ends_at=datetime(2026, 9, 6, 12, 30, tzinfo=ZoneInfo("Asia/Kolkata")),
        status=ExamCycle.Status.SCHEDULED,
        version=2,
        is_current=False,
        is_published=False,
        source_title="Corrected official notice fixture",
    )
    successor.publish()

    with pytest.raises(ValidationError, match="Current-version pointers"):
        current.is_current = False
        current.save(update_fields=("is_current", "updated_at"))

    successor.promote_to_current()
    current.refresh_from_db()
    assert current.is_current is False
    assert successor.is_current is True
    assert ExamCycle.objects.filter(exam_family=current.exam_family, is_current=True).get() == (
        successor
    )

    successor.retire_current()
    assert successor.is_current is False
    assert not ExamCycle.objects.filter(exam_family=current.exam_family, is_current=True).exists()


def test_seed_exact_replay_is_noop_and_semantic_drift_fails_closed(seeded_curriculum):
    governed = [
        seeded_curriculum.scoring_policy,
        seeded_curriculum.exam_cycle,
        seeded_curriculum,
        *seeded_curriculum.sections.order_by("position"),
        seeded_curriculum.weightage_profiles.get(),
        *seeded_curriculum.weightage_profiles.get().entries.order_by("subject__display_order"),
    ]
    updated_at = {obj.pk: obj.updated_at for obj in governed}

    call_command("seed_neetpg_curriculum", verbosity=0)
    for obj in governed:
        obj.refresh_from_db()
        assert obj.updated_at == updated_at[obj.pk]

    models.QuerySet(model=ExamBlueprint).filter(pk=seeded_curriculum.pk).update(total_questions=179)
    with pytest.raises(CommandError, match="total_questions"):
        call_command("seed_neetpg_curriculum", verbosity=0)

    seeded_curriculum.refresh_from_db()
    assert seeded_curriculum.total_questions == 179


def test_current_cycle_countdown_is_public_and_uses_server_time(seeded_curriculum, monkeypatch):
    now = datetime(2026, 8, 29, 9, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
    monkeypatch.setattr("curriculum.views.timezone.now", lambda: now)
    client = APIClient()

    response = client.get(reverse("curriculum:current-exam-cycle"))
    assert response.status_code == status.HTTP_200_OK
    assert response.data["code"] == "neet-pg-2026"
    assert response.data["countdown_state"] == "upcoming"
    assert response.data["seconds_until_start"] == 24 * 60 * 60
    assert response.data["countdown_seconds"] == response.data["seconds_until_start"]
    assert response.data["countdown"]["seconds_remaining"] == 24 * 60 * 60
    assert response.data["countdown"]["starts_at"] == "2026-08-30T09:00:00+05:30"
    assert response.data["server_time"] == "2026-08-29T09:00:00+05:30"
    assert response.data["content_access"] == {
        "mode": "GOVERNED",
        "label": "Governed content",
        "unreviewed_content": False,
        "notice": "",
        "human_review_status": "COMPLETED",
    }


def test_current_cycle_without_configuration_returns_stable_setup_error():
    response = APIClient().get(reverse("curriculum:current-exam-cycle"))

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.data == {
        "error": {
            "status": status.HTTP_503_SERVICE_UNAVAILABLE,
            "code": "exam_cycle_not_configured",
            "detail": {"detail": "No exam cycle is configured."},
        }
    }


@override_settings(DEBUG=True, LOCAL_DRAFT_PREVIEW_RELEASE=CATALOG_RELEASE_ID)
def test_current_cycle_discloses_local_draft_preview(seeded_curriculum):
    response = APIClient().get(reverse("curriculum:current-exam-cycle"))

    assert response.status_code == status.HTTP_200_OK
    assert response.data["content_access"]["mode"] == "LOCAL_DRAFT_PREVIEW"
    assert response.data["content_access"]["release"] == CATALOG_RELEASE_ID
    assert response.data["content_access"]["unreviewed_content"] is True
    assert "have not completed" in response.data["content_access"]["notice"]


def test_blueprint_api_serializes_sections_scoring_weightage_and_server_time(
    seeded_curriculum, monkeypatch
):
    now = datetime(2026, 7, 12, 18, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
    monkeypatch.setattr("curriculum.views.timezone.now", lambda: now)
    client = APIClient()

    response = client.get(reverse("curriculum:blueprint", kwargs={"code": "neet-pg-2026"}))
    assert response.status_code == status.HTTP_200_OK
    assert response.data["total_questions"] == 180
    assert response.data["delivery_language"] == "English"
    assert response.data["options_per_question"] == 4
    assert response.data["section_count_may_vary"] is True
    assert "clause 5.6" in response.data["format_caveat"]
    assert response.data["exam_cycle"]["is_single_shift"] is True
    assert response.data["exam_cycle"]["internship_completion_cutoff"] == "2026-09-30"
    assert "eligibility section 4" in response.data["source_notes"]
    assert response.data["maximum_marks"] == "720.00"
    assert response.data["section_question_total"] == 180
    assert response.data["section_duration_total"] == 210
    assert response.data["sections_match_blueprint"] is True
    assert len(response.data["sections"]) == 5
    assert response.data["scoring_policy"]["marks_correct"] == "4.00"
    profile = response.data["weightage_profiles"][0]
    assert profile["provenance"] == "EDITORIAL"
    assert profile["is_official"] is False
    assert profile["total_expected_questions"] == 180
    assert len(profile["entries"]) == 19
    assert response.data["server_time"] == "2026-07-12T18:00:00+05:30"
