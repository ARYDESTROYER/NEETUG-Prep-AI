from __future__ import annotations

import os
from pathlib import Path

import dj_database_url

from config.content_preview import (
    local_draft_preview_configuration_issues,
    local_personal_use_attestation_configuration_issues,
)

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int, *, minimum: int = 0) -> int:
    try:
        return max(minimum, int(os.getenv(name, str(default))))
    except ValueError:
        return default


SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "unsafe-local-development-key-change-me")
GATEWAY_CLIENT_IDENTITY_SECRET = os.getenv("GATEWAY_CLIENT_IDENTITY_SECRET", "").strip()
DEBUG = env_bool("DJANGO_DEBUG", default=True)
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",")
    if host.strip()
]
INTERNAL_HEALTHCHECK_HOST = os.getenv("INTERNAL_HEALTHCHECK_HOST", "127.0.0.1").strip()
if INTERNAL_HEALTHCHECK_HOST and INTERNAL_HEALTHCHECK_HOST not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(INTERNAL_HEALTHCHECK_HOST)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "django_filters",
    "drf_spectacular",
    "common",
    "accounts",
    "curriculum",
    "question_bank",
    "assessments",
    "learning",
    "tutor",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "accounts.middleware.GatewayIdentityValidationMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    }
]

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=60,
        conn_health_checks=True,
    )
}

CACHE_URL = os.getenv("CACHE_URL", "")
CACHES = {
    "default": (
        {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": CACHE_URL,
        }
        if CACHE_URL
        else {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "neetprep-local",
        }
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
QUESTION_MEDIA_ROOT = Path(
    os.getenv(
        "QUESTION_MEDIA_ROOT",
        str(BASE_DIR / "question_bank" / "media" / "original"),
    )
).resolve()
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

ASSESSMENT_CREATION_COOLDOWN_SECONDS = env_int("ASSESSMENT_CREATION_COOLDOWN_SECONDS", 15)
ASSESSMENT_GUEST_CREATION_COOLDOWN_SECONDS = env_int(
    "ASSESSMENT_GUEST_CREATION_COOLDOWN_SECONDS", 30
)
ASSESSMENT_DAILY_LIMIT = env_int("ASSESSMENT_DAILY_LIMIT", 12, minimum=1)
ASSESSMENT_GUEST_DAILY_LIMIT = env_int("ASSESSMENT_GUEST_DAILY_LIMIT", 6, minimum=1)
ASSESSMENT_FULL_MOCK_DAILY_LIMIT = env_int("ASSESSMENT_FULL_MOCK_DAILY_LIMIT", 2, minimum=1)
ASSESSMENT_GUEST_FULL_MOCK_DAILY_LIMIT = env_int(
    "ASSESSMENT_GUEST_FULL_MOCK_DAILY_LIMIT", 1, minimum=1
)
ASSESSMENT_RESPONSE_EVENTS_PER_ITEM_LIMIT = env_int(
    "ASSESSMENT_RESPONSE_EVENTS_PER_ITEM_LIMIT", 8, minimum=1
)

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "accounts.authentication.GuestTokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "120/minute",
        "user": "600/minute",
        "auth_anonymous": "20/hour",
        "auth_register": "10/hour",
        "auth_login": "10/minute",
        "auth_claim": "10/hour",
        "auth_gateway_safety": os.getenv("AUTH_GATEWAY_SAFETY_RATE", "600/hour"),
        "activity_event": "120/hour",
        "tutor_question": "30/hour",
        "tutor_lesson": "20/hour",
        "tutor_gateway_safety": os.getenv("TUTOR_GATEWAY_SAFETY_RATE", "240/hour"),
    },
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "EXCEPTION_HANDLER": "common.exceptions.api_exception_handler",
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "NEET-PG Prep AI API",
    "DESCRIPTION": "Adaptive assessment and personalized learning backend.",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", default=DEBUG)
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULE = {
    "process-completed-assessments": {
        "task": "learning.tasks.process_assessment_outbox",
        "schedule": 30.0,
    },
    "answer-post-assessment-questions": {
        "task": "tutor.tasks.process_tutor_outbox",
        "schedule": 5.0,
    },
    "purge-expired-tutor-data": {
        "task": "tutor.tasks.purge_expired_tutor_data",
        "schedule": 86400.0,
    },
    "purge-expired-guest-learners": {
        "task": "accounts.tasks.purge_expired_guests",
        "schedule": 86400.0,
        "kwargs": {
            "grace_days": int(os.getenv("GUEST_PURGE_GRACE_DAYS", "7")),
            "batch_size": int(os.getenv("GUEST_PURGE_BATCH_SIZE", "100")),
        },
    },
    "process-editorial-reports": {
        "task": "question_bank.tasks.process_editorial_outbox",
        "schedule": 30.0,
    },
}

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.1-2025-11-13")
OPENAI_STORE = env_bool("OPENAI_STORE", default=False)
AI_TUTOR_ENABLED = env_bool("AI_TUTOR_ENABLED", default=False)
OPENAI_TIMEOUT_SECONDS = float(os.getenv("OPENAI_TIMEOUT_SECONDS", "60"))
OPENAI_DAILY_TOKEN_BUDGET = int(os.getenv("OPENAI_DAILY_TOKEN_BUDGET", "50000"))
OPENAI_MAX_OUTPUT_TOKENS_PER_REQUEST = int(
    os.getenv("OPENAI_MAX_OUTPUT_TOKENS_PER_REQUEST", "1400")
)
OPENAI_MAX_INPUT_BYTES = int(os.getenv("OPENAI_MAX_INPUT_BYTES", "32768"))
AI_CONSENT_VERSION = os.getenv("AI_CONSENT_VERSION", "2026-07")
TUTOR_MESSAGE_RETENTION_DAYS = int(os.getenv("TUTOR_MESSAGE_RETENTION_DAYS", "90"))

PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000")
GUEST_TOKEN_TTL_DAYS = int(os.getenv("GUEST_TOKEN_TTL_DAYS", "30"))
LOCAL_DRAFT_PREVIEW_RELEASE = (
    os.getenv(
        "NEETPG_LOCAL_DRAFT_PREVIEW_RELEASE",
        "",
    )
    .strip()
    .upper()
)
LOCAL_PERSONAL_USE_ATTESTATION = (
    os.getenv(
        "NEETPG_LOCAL_PERSONAL_USE_ATTESTATION",
        "",
    )
    .strip()
    .upper()
)

_local_draft_preview_issues = local_draft_preview_configuration_issues(
    release=LOCAL_DRAFT_PREVIEW_RELEASE,
    debug=DEBUG,
    allowed_hosts=ALLOWED_HOSTS,
    public_base_url=PUBLIC_BASE_URL,
)
if _local_draft_preview_issues:
    raise RuntimeError(
        "Unsafe local draft-preview configuration: " + " ".join(_local_draft_preview_issues)
    )

_local_personal_use_attestation_issues = local_personal_use_attestation_configuration_issues(
    attestation=LOCAL_PERSONAL_USE_ATTESTATION,
    release=LOCAL_DRAFT_PREVIEW_RELEASE,
    debug=DEBUG,
    allowed_hosts=ALLOWED_HOSTS,
    public_base_url=PUBLIC_BASE_URL,
)
if _local_personal_use_attestation_issues:
    raise RuntimeError(
        "Unsafe local personal-use attestation configuration: "
        + " ".join(_local_personal_use_attestation_issues)
    )

STAGNATION_MIN_DAYS = int(os.getenv("STAGNATION_MIN_DAYS", "10"))
STAGNATION_MIN_EVIDENCE = int(os.getenv("STAGNATION_MIN_EVIDENCE", "12"))
STAGNATION_MIN_ATTEMPTS = int(os.getenv("STAGNATION_MIN_ATTEMPTS", "3"))
STAGNATION_MAX_MASTERY_GAIN = float(os.getenv("STAGNATION_MAX_MASTERY_GAIN", "0.05"))
LOW_WEIGHT_MAX_MARKS = float(os.getenv("LOW_WEIGHT_MAX_MARKS", "24"))
SENTINEL_INTERVAL_DAYS = int(os.getenv("SENTINEL_INTERVAL_DAYS", "7"))
OUTBOX_MAX_AGE_SECONDS = max(1, int(os.getenv("OUTBOX_MAX_AGE_SECONDS", "300")))
OUTBOX_MAX_PROCESSING_ATTEMPTS = max(
    1,
    int(os.getenv("OUTBOX_MAX_PROCESSING_ATTEMPTS", "8")),
)
MIN_OPERATIONAL_ITEMS_FOR_READINESS = max(
    1,
    int(os.getenv("MIN_OPERATIONAL_ITEMS_FOR_READINESS", "180")),
)
READINESS_EXAM_FAMILY_CODE = os.getenv("READINESS_EXAM_FAMILY_CODE", "neet-pg").strip()

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

if not DEBUG:
    if SECRET_KEY == "unsafe-local-development-key-change-me":
        raise RuntimeError("DJANGO_SECRET_KEY must be set when DEBUG is false")
    if DATABASES["default"]["ENGINE"] != "django.db.backends.postgresql":
        raise RuntimeError("DATABASE_URL must use PostgreSQL when DEBUG is false")
    if not CACHE_URL:
        raise RuntimeError("CACHE_URL must be set when DEBUG is false")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", default=True)
    SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_SECURE_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
