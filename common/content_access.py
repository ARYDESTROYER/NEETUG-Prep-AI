from __future__ import annotations

from typing import Any

from django.conf import settings

from config.content_preview import (
    LOCAL_PERSONAL_USE_ATTESTATION,
    local_draft_preview_configuration_issues,
    local_personal_use_attestation_configuration_issues,
)

GOVERNED_CONTENT_MODE = "GOVERNED"
LOCAL_DRAFT_PREVIEW_MODE = "LOCAL_DRAFT_PREVIEW"
LOCAL_PERSONAL_USE_MODE = "LOCAL_PERSONAL_USE"
LOCAL_PERSONAL_USE_REVIEW_STATUS = "INDEPENDENT_CLINICIAN_REVIEW_ATTESTED"
LOCAL_PERSONAL_USE_LABEL = "Reviewed by independent clinicians"
LOCAL_PERSONAL_USE_NOTICE = (
    "Reviewed by independent clinicians for personal use. Formal editorial, rights, "
    "psychometric, and public-release workflows are deferred."
)
LOCAL_DRAFT_PREVIEW_NOTICE = (
    "Local preview: AI-assisted original draft questions have not completed clinician or "
    "item-writing review. Answers, explanations, scores, forecasts, and plans are provisional; "
    "verify medical claims against the linked evidence."
)


def local_draft_preview_issues() -> tuple[str, ...]:
    return local_draft_preview_configuration_issues(
        release=str(getattr(settings, "LOCAL_DRAFT_PREVIEW_RELEASE", "")),
        debug=bool(settings.DEBUG),
        allowed_hosts=settings.ALLOWED_HOSTS,
        public_base_url=str(getattr(settings, "PUBLIC_BASE_URL", "")),
    )


def local_draft_preview_enabled() -> bool:
    release = str(getattr(settings, "LOCAL_DRAFT_PREVIEW_RELEASE", "")).strip()
    return bool(release) and not local_draft_preview_issues()


def local_personal_use_attestation_issues() -> tuple[str, ...]:
    return local_personal_use_attestation_configuration_issues(
        attestation=str(getattr(settings, "LOCAL_PERSONAL_USE_ATTESTATION", "")),
        release=str(getattr(settings, "LOCAL_DRAFT_PREVIEW_RELEASE", "")),
        debug=bool(settings.DEBUG),
        allowed_hosts=settings.ALLOWED_HOSTS,
        public_base_url=str(getattr(settings, "PUBLIC_BASE_URL", "")),
    )


def local_personal_use_enabled() -> bool:
    attestation = str(getattr(settings, "LOCAL_PERSONAL_USE_ATTESTATION", "")).strip().upper()
    return (
        attestation == LOCAL_PERSONAL_USE_ATTESTATION
        and local_draft_preview_enabled()
        and not local_personal_use_attestation_issues()
    )


def governed_content_disclosure() -> dict[str, Any]:
    return {
        "mode": GOVERNED_CONTENT_MODE,
        "label": "Governed content",
        "unreviewed_content": False,
        "notice": "",
        "human_review_status": "COMPLETED",
    }


def local_personal_use_disclosure(*, release: str) -> dict[str, Any]:
    return {
        "mode": LOCAL_PERSONAL_USE_MODE,
        "label": LOCAL_PERSONAL_USE_LABEL,
        "unreviewed_content": False,
        "notice": LOCAL_PERSONAL_USE_NOTICE,
        "release": release,
        "human_review_status": LOCAL_PERSONAL_USE_REVIEW_STATUS,
        "clinical_review_status": LOCAL_PERSONAL_USE_REVIEW_STATUS,
        "attestation_basis": "OWNER_PROVIDED",
        "scope": "CLOSED_PERSONAL_USE",
        "formal_release_status": "NOT_COMPLETED",
    }


def local_draft_preview_disclosure() -> dict[str, Any]:
    return {
        "mode": LOCAL_DRAFT_PREVIEW_MODE,
        "label": "Local draft preview",
        "unreviewed_content": True,
        "notice": LOCAL_DRAFT_PREVIEW_NOTICE,
        "release": str(getattr(settings, "LOCAL_DRAFT_PREVIEW_RELEASE", "")),
        "human_review_status": "NOT_COMPLETED",
    }


def current_content_disclosure(
    *,
    personal_use_catalog_verified: bool = False,
) -> dict[str, Any]:
    """Return the configured disclosure without trusting configuration as content proof.

    The owner-provided personal-use attestation may suppress the draft warning only after the
    question-bank service has reconciled the selected database catalog against its exact pinned
    manifests. Callers without that proof receive the conservative draft disclosure.
    """

    if not local_draft_preview_enabled():
        return governed_content_disclosure()
    if local_personal_use_enabled() and personal_use_catalog_verified:
        return local_personal_use_disclosure(
            release=str(getattr(settings, "LOCAL_DRAFT_PREVIEW_RELEASE", ""))
        )
    return local_draft_preview_disclosure()
