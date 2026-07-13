from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from django.conf import settings


@dataclass(frozen=True)
class AIConsentGrant:
    """The exact consent grant authorizing one queued tutor request."""

    version: str
    granted_at: datetime


def current_ai_consent_grant(learner: Any) -> AIConsentGrant | None:
    current_version = str(getattr(settings, "AI_CONSENT_VERSION", "")).strip()
    granted_at = getattr(learner, "ai_tutor_consent_at", None)
    granted_version = str(getattr(learner, "ai_tutor_consent_version", "")).strip()
    if not current_version or granted_at is None or granted_version != current_version:
        return None
    return AIConsentGrant(version=granted_version, granted_at=granted_at)


def ai_consent_matches_snapshot(
    learner: Any,
    *,
    version: str,
    granted_at: datetime | None,
) -> bool:
    """Reject revoked, superseded, and revoke-then-regrant queue authorizations."""

    current = current_ai_consent_grant(learner)
    return bool(
        current is not None
        and version
        and granted_at is not None
        and current.version == version
        and current.granted_at == granted_at
    )
