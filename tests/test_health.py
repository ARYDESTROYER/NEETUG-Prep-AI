from datetime import timedelta
from unittest.mock import patch

import pytest
from django.conf import settings
from django.core import checks
from django.db import OperationalError
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from assessments.models import OutboxEvent
from assessments.tests.helpers import create_environment


def test_liveness_is_process_only(client):
    response = client.get(reverse("health"))

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_startup_checks_required_schema(client):
    response = client.get(reverse("startup"))

    assert response.status_code == 200
    assert response.json() == {"status": "started", "database": True, "schema": True}


def test_api_schema_is_public(client):
    response = client.get(reverse("schema"))

    assert response.status_code == 200
    assert "NEET-PG Prep AI API" in response.content.decode()


@override_settings(
    DEBUG=False,
    CACHE_URL="",
    AI_TUTOR_ENABLED=True,
    OPENAI_API_KEY="",
    OPENAI_STORE=True,
    PUBLIC_BASE_URL="http://api.example.test",
)
def test_production_configuration_checks_fail_closed():
    findings = checks.run_checks(tags=[checks.Tags.security], include_deployment_checks=True)
    project_findings = {finding.id for finding in findings if finding.id.startswith("common.")}

    expected = {
        "common.E001",
        "common.E002",
        "common.W001",
        "common.W002",
    }
    if settings.DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
        expected.add("common.E003")
    assert project_findings == expected


@pytest.mark.django_db
def test_readiness_fails_closed_without_operational_content(client):
    response = client.get(reverse("readiness"))

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "database": True,
        "cache": True,
        "exam_configuration": False,
        "operational_content": False,
        "outbox_backlog_healthy": True,
    }


@pytest.mark.django_db
def test_readiness_succeeds_with_operational_content_and_healthy_dependencies(client):
    environment = create_environment(total_questions=1, subject_count=1)

    with override_settings(
        MIN_OPERATIONAL_ITEMS_FOR_READINESS=1,
        READINESS_EXAM_FAMILY_CODE=environment.exam_family.code,
    ):
        response = client.get(reverse("readiness"))

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": True,
        "cache": True,
        "exam_configuration": True,
        "operational_content": True,
        "outbox_backlog_healthy": True,
    }


@pytest.mark.django_db
@override_settings(MIN_OPERATIONAL_ITEMS_FOR_READINESS=1, READINESS_EXAM_FAMILY_CODE="neet-pg")
def test_readiness_rejects_operational_content_from_another_exam_family(client):
    create_environment(total_questions=1, subject_count=1)

    response = client.get(reverse("readiness"))

    assert response.status_code == 503
    assert response.json()["exam_configuration"] is False
    assert response.json()["operational_content"] is False


@pytest.mark.django_db
def test_readiness_reports_stale_outbox_backlog(client):
    event = OutboxEvent.objects.create(
        topic="test.stale",
        aggregate_type="test",
        aggregate_id="00000000-0000-0000-0000-000000000001",
        deduplication_key="test:stale",
        available_at=timezone.now() - timedelta(minutes=10),
    )
    OutboxEvent.objects.filter(pk=event.pk).update(
        created_at=timezone.now() - timedelta(minutes=10)
    )

    response = client.get(reverse("readiness"))

    assert response.status_code == 503
    assert response.json()["outbox_backlog_healthy"] is False


@pytest.mark.django_db
def test_readiness_returns_503_instead_of_crashing_when_schema_queries_fail(client):
    with patch(
        "curriculum.models.ExamCycle.objects.select_related",
        side_effect=OperationalError("missing schema"),
    ):
        response = client.get(reverse("readiness"))

    assert response.status_code == 503
    assert response.json()["database"] is True
    assert response.json()["exam_configuration"] is False
    assert response.json()["operational_content"] is False
    assert response.json()["outbox_backlog_healthy"] is False


def test_health_probes_are_not_throttled():
    from common.views import HealthView, ReadinessView, StartupView

    assert HealthView.throttle_classes == []
    assert StartupView.throttle_classes == []
    assert ReadinessView.throttle_classes == []
