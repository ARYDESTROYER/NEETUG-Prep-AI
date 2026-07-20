from __future__ import annotations

from collections.abc import Iterable
from urllib.parse import urlsplit

BASE_LOCAL_DRAFT_PREVIEW_RELEASE = "2026-V2"
CORE_LOCAL_DRAFT_PREVIEW_RELEASE = "2026-V2+2026-S1"
COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE = "2026-V2+2026-S1+2026-C1+2026-I1"
LOCAL_PERSONAL_USE_ATTESTATION = "INDEPENDENT_CLINICIANS"
SUPPORTED_LOCAL_DRAFT_PREVIEW_RELEASES = frozenset(
    {
        BASE_LOCAL_DRAFT_PREVIEW_RELEASE,
        CORE_LOCAL_DRAFT_PREVIEW_RELEASE,
        COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE,
    }
)
SAFE_LOCAL_DRAFT_PREVIEW_HOSTS = frozenset(
    {
        "localhost",
        "127.0.0.1",
        "::1",
        "testserver",
        "api",
    }
)
SAFE_LOCAL_PUBLIC_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def local_draft_preview_configuration_issues(
    *,
    release: str,
    debug: bool,
    allowed_hosts: Iterable[str],
    public_base_url: str,
) -> tuple[str, ...]:
    """Return fail-closed configuration defects for the local-only draft-content mode."""

    normalized_release = release.strip().upper()
    if not normalized_release:
        return ()

    issues: list[str] = []
    if normalized_release not in SUPPORTED_LOCAL_DRAFT_PREVIEW_RELEASES:
        supported = ", ".join(sorted(SUPPORTED_LOCAL_DRAFT_PREVIEW_RELEASES))
        issues.append(
            "NEETPG_LOCAL_DRAFT_PREVIEW_RELEASE must name an explicitly supported release "
            f"({supported})."
        )
    if not debug:
        issues.append("Local draft preview requires DJANGO_DEBUG=true.")

    normalized_hosts = {host.strip().casefold() for host in allowed_hosts if host.strip()}
    unsafe_hosts = sorted(normalized_hosts - SAFE_LOCAL_DRAFT_PREVIEW_HOSTS)
    if not normalized_hosts or unsafe_hosts:
        rendered = ", ".join(unsafe_hosts) if unsafe_hosts else "<empty>"
        issues.append(
            "Local draft preview requires loopback/internal-only DJANGO_ALLOWED_HOSTS; "
            f"unsafe values: {rendered}."
        )

    try:
        parsed = urlsplit(public_base_url.strip())
        port = parsed.port
    except ValueError:
        parsed = None
        port = None
    if (
        parsed is None
        or parsed.scheme not in {"http", "https"}
        or (parsed.hostname or "").casefold() not in SAFE_LOCAL_PUBLIC_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or parsed.path not in {"", "/"}
        or (port is None and ":" in parsed.netloc and parsed.hostname != "::1")
    ):
        issues.append(
            "Local draft preview requires PUBLIC_BASE_URL to be a plain loopback HTTP(S) "
            "origin such as http://localhost:8000."
        )
    return tuple(issues)


def local_personal_use_attestation_configuration_issues(
    *,
    attestation: str,
    release: str,
    debug: bool,
    allowed_hosts: Iterable[str],
    public_base_url: str,
) -> tuple[str, ...]:
    """Validate the closed, loopback-only clinician attestation overlay.

    This is deliberately separate from the governed review workflow. It never promotes an item,
    records a reviewer identity, or makes the catalog operational.
    """

    normalized_attestation = attestation.strip().upper()
    if not normalized_attestation:
        return ()

    issues = list(
        local_draft_preview_configuration_issues(
            release=release,
            debug=debug,
            allowed_hosts=allowed_hosts,
            public_base_url=public_base_url,
        )
    )
    if normalized_attestation != LOCAL_PERSONAL_USE_ATTESTATION:
        issues.append(
            f"NEETPG_LOCAL_PERSONAL_USE_ATTESTATION must be {LOCAL_PERSONAL_USE_ATTESTATION}."
        )
    if release.strip().upper() != COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE:
        issues.append(
            "The personal-use clinician attestation is bound to the exact composite release "
            f"{COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE}."
        )
    return tuple(dict.fromkeys(issues))
