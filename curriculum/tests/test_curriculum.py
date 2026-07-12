from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from curriculum.models import (
    BlueprintSection,
    Concept,
    ExamBlueprint,
    ExamCycle,
    Subject,
    Topic,
    WeightageEntry,
    WeightageProfile,
)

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
    assert Topic.objects.count() == 19
    assert Concept.objects.count() == 19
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
    assert Subject.objects.count() == Topic.objects.count() == Concept.objects.count() == 19
    assert WeightageEntry.objects.count() == 19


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


def test_weightage_expected_marks_are_derived_on_every_save(seeded_curriculum):
    entry = seeded_curriculum.weightage_profiles.get().entries.get(subject__code="anatomy")
    entry.expected_questions = 8
    entry.expected_marks = Decimal("1.00")
    entry.save()
    entry.refresh_from_db()
    assert entry.expected_marks == Decimal("32.00")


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
