from datetime import timedelta
from unittest.mock import patch

import pytest
from django.conf import settings
from django.core import checks
from django.core.management import call_command
from django.db import OperationalError
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from assessments.models import OutboxEvent
from assessments.tests.helpers import create_environment
from question_bank.data.neetpg_mock_v1.catalog import CATALOG_RELEASE_ID
from question_bank.models import ItemVersion, LearningResource, ReviewStatus


def _add_reviewed_resource_for_every_subject(environment) -> None:
    resource = LearningResource.objects.create(
        external_id=f"readiness-resource-{environment.exam_cycle.pk}",
        title="Reviewed readiness fixture",
        source=environment.items[0].source,
        summary="Clinician-reviewed resource used only by the readiness integration test.",
        approval_status=ReviewStatus.APPROVED,
        reviewed_by="fixture-clinician",
        reviewed_at=timezone.now(),
    )
    resource.concepts.add(*environment.concepts)


def test_liveness_is_process_only(client):
    response = client.get(reverse("health"))

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@override_settings(
    SECURE_SSL_REDIRECT=True,
    SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"),
)
def test_ssl_redirect_accepts_gateway_forwarded_https(client):
    insecure_response = client.get(reverse("health"))
    forwarded_https_response = client.get(
        reverse("health"),
        HTTP_X_FORWARDED_PROTO="https",
    )

    assert insecure_response.status_code == 301
    assert insecure_response["Location"] == "https://testserver/health/"
    assert forwarded_https_response.status_code == 200
    assert forwarded_https_response.json() == {"status": "ok"}


@pytest.mark.postgresql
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
@pytest.mark.postgresql
def test_production_configuration_checks_fail_closed():
    findings = checks.run_checks(tags=[checks.Tags.security], include_deployment_checks=True)
    project_findings = {finding.id for finding in findings if finding.id.startswith("common.")}

    expected = {
        "common.E001",
        "common.E002",
        "common.E004",
        "common.W001",
        "common.W002",
    }
    if settings.DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
        expected.add("common.E003")
    assert project_findings == expected


@override_settings(
    DEBUG=False,
    GATEWAY_CLIENT_IDENTITY_SECRET=(
        "test-only-independent-gateway-signing-secret-at-least-32-bytes"
    ),
)
def test_production_configuration_accepts_strong_gateway_identity_secret():
    findings = checks.run_checks(tags=[checks.Tags.security], include_deployment_checks=True)

    assert "common.E004" not in {finding.id for finding in findings}


@override_settings(
    DEBUG=False,
    GATEWAY_CLIENT_IDENTITY_SECRET=(
        "local-compose-only-gateway-client-identity-secret-change-in-production"
    ),
)
def test_production_configuration_rejects_known_local_gateway_secret():
    findings = checks.run_checks(tags=[checks.Tags.security], include_deployment_checks=True)

    assert "common.E004" in {finding.id for finding in findings}


def test_local_draft_preview_configuration_check_accepts_only_loopback_debug_mode():
    safe_configuration = {
        "DEBUG": True,
        "LOCAL_DRAFT_PREVIEW_RELEASE": CATALOG_RELEASE_ID,
        "ALLOWED_HOSTS": ["localhost", "127.0.0.1", "testserver", "api"],
        "PUBLIC_BASE_URL": "http://localhost:8000",
    }
    with override_settings(**safe_configuration):
        messages = [
            finding.msg for finding in checks.run_checks() if finding.id.startswith("common.E00")
        ]
        assert not any("draft preview" in message.casefold() for message in messages)

    invalid_configurations = (
        ({**safe_configuration, "DEBUG": False}, "DJANGO_DEBUG=true"),
        (
            {**safe_configuration, "ALLOWED_HOSTS": ["localhost", "example.test"]},
            "unsafe values",
        ),
        (
            {**safe_configuration, "PUBLIC_BASE_URL": "https://example.test"},
            "loopback HTTP(S) origin",
        ),
        (
            {**safe_configuration, "LOCAL_DRAFT_PREVIEW_RELEASE": "2026-V999"},
            "explicitly supported release",
        ),
    )
    for configuration, expected in invalid_configurations:
        with override_settings(**configuration):
            findings = checks.run_checks()
            assert any(
                expected in finding.msg
                for finding in findings
                if finding.id.startswith("common.E00")
            )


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
@override_settings(
    DEBUG=True,
    LOCAL_DRAFT_PREVIEW_RELEASE=CATALOG_RELEASE_ID,
    MIN_OPERATIONAL_ITEMS_FOR_READINESS=180,
)
def test_local_preview_never_satisfies_operational_readiness(client):
    call_command("seed_neetpg_curriculum", verbosity=0)
    call_command("seed_neetpg_mock_v1", verbosity=0)

    assert ItemVersion.objects.operational().count() == 0
    response = client.get(reverse("readiness"))

    assert response.status_code == 503
    assert response.json()["exam_configuration"] is True
    assert response.json()["operational_content"] is False


@pytest.mark.django_db
def test_readiness_succeeds_with_operational_content_and_healthy_dependencies(client):
    environment = create_environment(total_questions=1, subject_count=1)
    _add_reviewed_resource_for_every_subject(environment)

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
def test_readiness_never_allows_configured_floor_below_current_blueprint(client):
    environment = create_environment(total_questions=2, item_count=1, subject_count=2)
    _add_reviewed_resource_for_every_subject(environment)

    with override_settings(
        MIN_OPERATIONAL_ITEMS_FOR_READINESS=1,
        READINESS_EXAM_FAMILY_CODE=environment.exam_family.code,
    ):
        response = client.get(reverse("readiness"))

    assert response.status_code == 503
    assert response.json()["exam_configuration"] is True
    assert response.json()["operational_content"] is False


@pytest.mark.django_db
@override_settings(MIN_OPERATIONAL_ITEMS_FOR_READINESS=1, READINESS_EXAM_FAMILY_CODE="neet-pg")
def test_readiness_rejects_operational_content_from_another_exam_family(client):
    create_environment(total_questions=1, subject_count=1, exam_family_code="fmge")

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
        "assessments.public_scope.resolve_public_assessment_scope",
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
