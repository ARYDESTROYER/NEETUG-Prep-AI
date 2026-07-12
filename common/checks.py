from __future__ import annotations

from django.conf import settings
from django.core.checks import Error, Tags, Warning, register


@register(Tags.security, deploy=True)
def production_configuration_checks(app_configs, **kwargs):
    if settings.DEBUG:
        return []

    findings: list[Error | Warning] = []
    if not getattr(settings, "CACHE_URL", ""):
        findings.append(
            Error(
                "Production requires CACHE_URL for shared throttling, idempotency, and readiness.",
                hint="Set CACHE_URL to the production Valkey/Redis cache endpoint.",
                id="common.E001",
            )
        )
    database_engine = settings.DATABASES["default"]["ENGINE"]
    if database_engine != "django.db.backends.postgresql":
        findings.append(
            Error(
                "Production requires PostgreSQL for assessment row locking and concurrency.",
                hint="Set DATABASE_URL to the production PostgreSQL database.",
                id="common.E003",
            )
        )
    if getattr(settings, "AI_TUTOR_ENABLED", False) and not getattr(settings, "OPENAI_API_KEY", ""):
        findings.append(
            Error(
                "AI_TUTOR_ENABLED is true but OPENAI_API_KEY is empty.",
                hint="Provide the key through a managed secret or disable AI tutoring.",
                id="common.E002",
            )
        )
    if getattr(settings, "OPENAI_STORE", False):
        findings.append(
            Warning(
                "OPENAI_STORE is enabled for learner tutoring requests.",
                hint="Confirm the privacy/retention decision or set OPENAI_STORE=false.",
                id="common.W001",
            )
        )
    if not getattr(settings, "PUBLIC_BASE_URL", "").startswith("https://"):
        findings.append(
            Warning(
                "PUBLIC_BASE_URL is not HTTPS.",
                hint="Use an HTTPS public origin in production.",
                id="common.W002",
            )
        )
    return findings
