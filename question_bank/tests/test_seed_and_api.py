from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db.models import Count, Q
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from assessments.tests.helpers import create_environment
from question_bank.models import Item, ItemVersion, LearningResource, ReviewStatus

pytestmark = pytest.mark.django_db


@pytest.mark.slow
def test_development_seed_has_1900_balanced_unique_idempotent_items(seeded_curriculum):
    call_command("seed_development_question_bank", verbosity=0)

    assert Item.objects.filter(development_only=True).count() == 1900
    assert ItemVersion.objects.filter(status=ItemVersion.Status.DRAFT).count() == 1900
    assert ItemVersion.objects.filter(is_current=True).count() == 0
    assert ItemVersion.objects.operational().count() == 0
    assert ItemVersion.objects.values("stem_fingerprint").distinct().count() == 1900
    distribution = list(
        ItemVersion.objects.values("concept_links__concept__topic__subject__code")
        .annotate(count=Count("id", distinct=True))
        .order_by("concept_links__concept__topic__subject__code")
    )
    assert len(distribution) == 19
    assert {row["count"] for row in distribution} == {100}
    malformed_options = (
        ItemVersion.objects.annotate(
            option_count=Count("options", distinct=True),
            correct_count=Count("options", filter=Q(options__is_correct=True), distinct=True),
        )
        .exclude(option_count=4, correct_count=1)
        .count()
    )
    malformed_concepts = (
        ItemVersion.objects.annotate(
            primary_count=Count(
                "concept_links",
                filter=Q(concept_links__role="PRIMARY"),
                distinct=True,
            )
        )
        .exclude(primary_count=1)
        .count()
    )
    assert malformed_options == 0
    assert malformed_concepts == 0

    call_command("seed_development_question_bank", verbosity=0)

    assert Item.objects.count() == 1900
    assert ItemVersion.objects.count() == 1900


def test_development_seed_size_is_configurable():
    call_command("seed_development_question_bank", items_per_subject=2, verbosity=0)

    assert Item.objects.count() == 38
    assert ItemVersion.objects.count() == 38
    assert ItemVersion.objects.operational().count() == 0

    with pytest.raises(CommandError, match="positive integer"):
        call_command("seed_development_question_bank", items_per_subject=0, verbosity=0)


def test_staff_bank_endpoints_are_private_and_do_not_expose_answers(seeded_curriculum):
    call_command("import_sample_question_bank", verbosity=0)
    client = APIClient()
    stats_url = reverse("question_bank:stats")
    validation_url = reverse("question_bank:validation")

    assert client.get(stats_url).status_code in {401, 403}
    assert client.get(validation_url).status_code in {401, 403}

    user_model = get_user_model()
    staff = user_model.objects.create_user(
        username="bank-reviewer",
        password="not-a-real-secret",
        is_staff=True,
    )
    client.force_authenticate(staff)
    stats = client.get(stats_url)
    validation = client.get(validation_url)

    assert stats.status_code == 200
    assert stats.data["items"] == 19
    assert stats.data["operational_versions"] == 0
    assert stats.data["operational_versions_by_subject"] == []
    assert stats.data["operational_approved_learning_resources"] == 0
    assert stats.data["learner_content_readiness"] == {
        "minimum_operational_items_required": 180,
        "operational_total": 0,
        "pathfinder_minimum_items": 8,
        "pathfinder_ready": False,
        "full_mock_ready": False,
        "readiness_threshold_met": False,
    }
    assert validation.status_code == 200
    assert validation.data["count"] == 19
    assert client.get(f"{validation_url}?limit=invalid").status_code == 200
    serialized = str(validation.data).casefold()
    assert "is_correct" not in serialized
    assert "options" not in serialized
    assert "stem" not in serialized


def test_staff_stats_report_operational_readiness_without_exposing_question_content(settings):
    settings.MIN_OPERATIONAL_ITEMS_FOR_READINESS = 10
    environment = create_environment(total_questions=8, item_count=8, subject_count=2)
    resource = LearningResource.objects.create(
        external_id="readiness-reviewed-resource",
        title="Readiness reviewed resource",
        source=environment.items[0].source,
        summary="Clinician-reviewed aggregate-readiness fixture.",
        approval_status=ReviewStatus.APPROVED,
        reviewed_by="fixture-clinician",
        reviewed_at=timezone.now(),
    )
    resource.concepts.add(environment.concepts[0])
    staff = get_user_model().objects.create_user(
        username="readiness-reviewer",
        password="not-a-real-secret",
        is_staff=True,
    )
    client = APIClient()
    client.force_authenticate(staff)

    response = client.get(reverse("question_bank:stats"))

    assert response.status_code == 200
    assert response.data["operational_versions"] == 8
    assert response.data["operational_approved_learning_resources"] == 1
    assert response.data["learner_content_readiness"] == {
        "minimum_operational_items_required": 10,
        "operational_total": 8,
        "pathfinder_minimum_items": 8,
        "pathfinder_ready": True,
        "full_mock_ready": False,
        "readiness_threshold_met": False,
    }
    subject_counts = response.data["operational_versions_by_subject"]
    assert sum(row["count"] for row in subject_counts) == 8
    assert {row["subject_code"] for row in subject_counts} == {
        subject.code for subject in environment.subjects
    }
    serialized = str(response.data).casefold()
    assert "stem" not in serialized
    assert "is_correct" not in serialized
    assert "options" not in serialized
