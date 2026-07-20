import secrets
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthSerializer(serializers.Serializer):
    status = serializers.CharField(read_only=True)


class HealthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []
    serializer_class = HealthSerializer

    @extend_schema(operation_id="health_liveness", responses=HealthSerializer)
    def get(self, request) -> Response:
        return Response({"status": "ok"})


class StartupSerializer(serializers.Serializer):
    status = serializers.CharField(read_only=True)
    database = serializers.BooleanField(read_only=True)
    schema = serializers.BooleanField(read_only=True)


class StartupView(APIView):
    """Check that the process has a database connection and the required schema."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []
    serializer_class = StartupSerializer

    @extend_schema(
        operation_id="health_startup",
        responses={200: StartupSerializer, 503: StartupSerializer},
    )
    def get(self, request) -> Response:
        from django.db.migrations.executor import MigrationExecutor

        database_ok = False
        schema_ok = False
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                database_ok = cursor.fetchone() == (1,)
            executor = MigrationExecutor(connection)
            schema_ok = not executor.migration_plan(executor.loader.graph.leaf_nodes())
        except Exception:  # pragma: no cover - requires database/schema failure
            schema_ok = False
        started = database_ok and schema_ok
        return Response(
            {
                "status": "started" if started else "not_started",
                "database": database_ok,
                "schema": schema_ok,
            },
            status=200 if started else 503,
        )


class ReadinessSerializer(serializers.Serializer):
    status = serializers.CharField(read_only=True)
    database = serializers.BooleanField(read_only=True)
    cache = serializers.BooleanField(read_only=True)
    exam_configuration = serializers.BooleanField(read_only=True)
    operational_content = serializers.BooleanField(read_only=True)
    outbox_backlog_healthy = serializers.BooleanField(read_only=True)


class ReadinessView(APIView):
    """Report whether the API can safely accept learner assessment traffic."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []
    serializer_class = ReadinessSerializer

    @extend_schema(
        operation_id="health_readiness",
        responses={200: ReadinessSerializer, 503: ReadinessSerializer},
    )
    def get(self, request) -> Response:
        from assessments.exceptions import AssessmentNotFound
        from assessments.models import OutboxEvent
        from assessments.public_scope import resolve_public_assessment_scope
        from question_bank.services.reporting import content_readiness_report

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                database_ok = cursor.fetchone() == (1,)
        except Exception:  # pragma: no cover - exercised by infrastructure failure tests
            database_ok = False

        cache_key = f"readiness:{secrets.token_urlsafe(12)}"
        try:
            cache.set(cache_key, "ok", timeout=10)
            cache_ok = cache.get(cache_key) == "ok"
            cache.delete(cache_key)
        except Exception:  # pragma: no cover - exercised by infrastructure failure tests
            cache_ok = False

        operational_content_ok = False
        exam_configuration_ok = False
        outbox_ok = False
        if database_ok:
            try:
                scope = resolve_public_assessment_scope()
                if scope.exam_cycle.exam_family.code != getattr(
                    settings, "READINESS_EXAM_FAMILY_CODE", "neet-pg"
                ):
                    raise AssessmentNotFound(
                        "The configured readiness family is not the public assessment family."
                    )
                report = content_readiness_report(exam_cycle=scope.exam_cycle)
                exam_configuration_ok = bool(report.get("configuration_available"))
                minimum_items = max(
                    int(getattr(settings, "MIN_OPERATIONAL_ITEMS_FOR_READINESS", 180)),
                    scope.blueprint.total_questions,
                )
                operational_content_ok = bool(
                    report.get("content_serving_ready")
                    and int(report.get("operational_items", 0)) >= minimum_items
                )
                backlog_cutoff = timezone.now() - timedelta(
                    seconds=getattr(settings, "OUTBOX_MAX_AGE_SECONDS", 300)
                )
                outbox_ok = not OutboxEvent.objects.filter(
                    processed_at__isnull=True,
                    dead_lettered_at__isnull=True,
                    created_at__lte=backlog_cutoff,
                ).exists()
            except AssessmentNotFound:
                exam_configuration_ok = False
                operational_content_ok = False
                outbox_ok = not OutboxEvent.objects.filter(
                    processed_at__isnull=True,
                    dead_lettered_at__isnull=True,
                    created_at__lte=timezone.now()
                    - timedelta(seconds=getattr(settings, "OUTBOX_MAX_AGE_SECONDS", 300)),
                ).exists()
            except Exception:  # pragma: no cover - requires missing/corrupt schema
                exam_configuration_ok = False
                operational_content_ok = False
                outbox_ok = False

        ready = (
            database_ok
            and cache_ok
            and exam_configuration_ok
            and operational_content_ok
            and outbox_ok
        )
        payload = {
            "status": "ready" if ready else "not_ready",
            "database": database_ok,
            "cache": cache_ok,
            "exam_configuration": exam_configuration_ok,
            "operational_content": operational_content_ok,
            "outbox_backlog_healthy": outbox_ok,
        }
        return Response(payload, status=200 if ready else 503)
