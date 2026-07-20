from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit


def _bounded_text(value: Any, *, maximum: int, fallback: str = "") -> str:
    if not isinstance(value, str):
        return fallback
    normalized = " ".join(value.split()).strip()
    return normalized[:maximum] or fallback


def _safe_url(value: Any) -> str:
    url = _bounded_text(value, maximum=2_000)
    if not url:
        return ""
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    return url


def learner_citation_display(value: Any) -> list[dict[str, str]]:
    """Release only human-readable, server-owned citation fields to learners.

    Tutor citation IDs are internal allowlist selectors and may contain canonical source
    UUIDs. They remain available to the provider/persistence boundary but never cross the
    learner API boundary.
    """

    if not isinstance(value, list):
        return []
    displayed: list[dict[str, str]] = []
    for raw in value[:20]:
        if not isinstance(raw, Mapping):
            continue
        title = _bounded_text(raw.get("title"), maximum=500, fallback="Reviewed source")
        displayed.append(
            {
                "title": title,
                "url": _safe_url(raw.get("url")),
                "support": _bounded_text(raw.get("support"), maximum=2_000),
            }
        )
    return displayed


def learner_evidence_citation_display(value: Any) -> list[dict[str, str]]:
    """Release normalized question evidence without internal workflow metadata."""

    if not isinstance(value, list):
        return []
    displayed: list[dict[str, str]] = []
    for raw in value[:20]:
        if not isinstance(raw, Mapping):
            continue
        displayed.append(
            {
                "title": _bounded_text(raw.get("title"), maximum=500, fallback="Reviewed source"),
                "publisher": _bounded_text(raw.get("publisher"), maximum=255),
                "url": _safe_url(raw.get("url")),
                "locator": _bounded_text(raw.get("locator"), maximum=1_000),
                "evidence_date": _bounded_text(raw.get("evidence_date"), maximum=10),
                "verified_on": _bounded_text(raw.get("verified_on"), maximum=10),
            }
        )
    return displayed
