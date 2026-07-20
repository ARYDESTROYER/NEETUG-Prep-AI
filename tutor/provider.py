from __future__ import annotations

import hashlib
import json
import math
import os
from contextlib import suppress
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    OpenAI,
    RateLimitError,
)
from pydantic import BaseModel

from common.privacy import screen_personal_identifiers


class TutorProviderError(RuntimeError):
    """Base class for provider-boundary failures that must use deterministic fallback."""


class TutorProviderCircuitOpen(TutorProviderError):
    pass


class TutorProviderRefusal(TutorProviderError):
    pass


class TutorProviderSchemaError(TutorProviderError):
    pass


class TutorProviderPrivacyError(TutorProviderError):
    pass


class TutorProviderBudgetExceeded(TutorProviderError):
    """The shared provider budget could not safely admit another request."""


@dataclass(frozen=True)
class StructuredProviderResponse:
    parsed: BaseModel
    input_tokens: int | None
    output_tokens: int | None


def _positive_int_setting(name: str, default: int, maximum: int) -> int:
    raw = getattr(settings, name, os.getenv(name, str(default)))
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    return max(1, min(value, maximum))


def _provider_budget_key(day: str | None = None) -> str:
    return f"tutor:openai:reserved-tokens:{day or timezone.localdate().isoformat()}"


def _provider_budget_timeout_seconds() -> int:
    """Keep today's counter past local midnight so delayed workers cannot revive it."""

    now = timezone.localtime()
    tomorrow = datetime.combine(
        now.date() + timedelta(days=1),
        datetime.min.time(),
        tzinfo=now.tzinfo,
    )
    return max(60, math.ceil((tomorrow - now).total_seconds()) + 3600)


def provider_budget_status() -> dict[str, int | str]:
    """Return non-sensitive aggregate budget state for operations and tests."""

    budget = _positive_int_setting("OPENAI_DAILY_TOKEN_BUDGET", 50_000, 10_000_000)
    try:
        reserved = int(cache.get(_provider_budget_key(), 0) or 0)
    except Exception as exc:
        raise TutorProviderBudgetExceeded(
            "The shared OpenAI budget counter is unavailable."
        ) from exc
    return {
        "day": timezone.localdate().isoformat(),
        "budget_tokens": budget,
        "reserved_tokens": max(0, reserved),
        "remaining_tokens": max(0, budget - reserved),
    }


def reset_provider_budget(*, day: str | None = None) -> None:
    """Explicit maintenance/test helper; normal operation relies on daily expiry."""

    with suppress(Exception):
        cache.delete(_provider_budget_key(day))


def _reserve_provider_budget(*, input_bytes: int, max_output_tokens: int) -> int:
    max_input_bytes = _positive_int_setting("OPENAI_MAX_INPUT_BYTES", 32_768, 1_000_000)
    if input_bytes > max_input_bytes:
        raise TutorProviderBudgetExceeded(
            "The minimized tutor request exceeds the configured provider input limit."
        )

    # UTF-8 bytes / 3 deliberately overestimates typical English tokenization. Reserve for
    # the SDK's configured retry as well; a successful response later reconciles to reported
    # usage, while an indeterminate transport failure keeps the conservative reservation.
    estimated_input_tokens = max(1, math.ceil(input_bytes / 3))
    reservation = 2 * (estimated_input_tokens + max_output_tokens)
    daily_budget = _positive_int_setting(
        "OPENAI_DAILY_TOKEN_BUDGET",
        50_000,
        10_000_000,
    )
    key = _provider_budget_key()
    timeout = _provider_budget_timeout_seconds()
    try:
        cache.add(key, 0, timeout=timeout)
        reserved = int(cache.incr(key, reservation))
    except Exception as exc:
        raise TutorProviderBudgetExceeded(
            "The shared OpenAI budget counter is unavailable."
        ) from exc
    if reserved > daily_budget:
        with suppress(Exception):
            cache.decr(key, reservation)
        raise TutorProviderBudgetExceeded(
            "The configured daily OpenAI token budget has been exhausted."
        )
    return reservation


def _reconcile_provider_budget(*, reservation: int, actual_tokens: int | None) -> None:
    if actual_tokens is None or actual_tokens < 0:
        return
    adjustment = actual_tokens - reservation
    if adjustment == 0:
        return
    key = _provider_budget_key()
    try:
        if adjustment > 0:
            cache.incr(key, adjustment)
        else:
            cache.decr(key, -adjustment)
    except Exception:
        # Reconciliation must never make the counter more permissive after cache uncertainty.
        return


def _circuit_keys(model: str) -> tuple[str, str]:
    model_digest = hashlib.sha256(model.encode("utf-8")).hexdigest()[:24]
    prefix = f"tutor:openai:circuit:{model_digest}"
    return f"{prefix}:failures", f"{prefix}:open"


def provider_circuit_is_open(model: str) -> bool:
    _, open_key = _circuit_keys(model)
    try:
        return bool(cache.get(open_key))
    except Exception:
        # Cache/readiness failures are handled elsewhere; do not turn them into AI outages.
        return False


def reset_provider_circuit(model: str) -> None:
    failure_key, open_key = _circuit_keys(model)
    with suppress(Exception):
        cache.delete_many((failure_key, open_key))


def _record_transient_failure(model: str) -> None:
    failure_key, open_key = _circuit_keys(model)
    threshold = _positive_int_setting("OPENAI_CIRCUIT_FAILURE_THRESHOLD", 3, 100)
    cooldown = _positive_int_setting("OPENAI_CIRCUIT_COOLDOWN_SECONDS", 60, 3600)
    try:
        cache.add(failure_key, 0, timeout=cooldown)
        failures = cache.incr(failure_key)
        if failures >= threshold:
            cache.set(open_key, True, timeout=cooldown)
            cache.delete(failure_key)
    except Exception:
        return


def _is_transient_provider_error(exc: Exception) -> bool:
    if isinstance(
        exc,
        APIConnectionError | APITimeoutError | RateLimitError | TimeoutError | ConnectionError,
    ):
        return True
    return isinstance(exc, APIStatusError) and exc.status_code >= 500


def _response_contains_refusal(response: Any) -> bool:
    for output in getattr(response, "output", ()) or ():
        for content in getattr(output, "content", ()) or ():
            if getattr(content, "type", "") == "refusal":
                return True
    return False


def _privacy_safe_input_payload(input_payload: dict[str, Any]) -> dict[str, Any]:
    """Copy and screen every learner-authored field immediately before provider use."""

    safe_payload = deepcopy(input_payload)
    if "learner_question" in safe_payload:
        screening = screen_personal_identifiers(str(safe_payload.get("learner_question", "")))
        if not screening.provider_safe:
            raise TutorProviderPrivacyError(
                "Learner-authored content could not be safely de-identified locally."
            )
        safe_payload["learner_question"] = screening.text

    history = safe_payload.get("prior_thread_messages")
    if isinstance(history, list):
        for message in history:
            if not isinstance(message, dict) or "content" not in message:
                continue
            screening = screen_personal_identifiers(str(message.get("content", "")))
            if not screening.provider_safe:
                raise TutorProviderPrivacyError(
                    "Thread history could not be safely de-identified locally."
                )
            message["content"] = screening.text
    return safe_payload


def request_structured_tutor_output(
    *,
    instructions: str,
    input_payload: dict[str, Any],
    schema: type[BaseModel],
    safety_id: str,
    max_output_tokens: int,
    client: Any | None = None,
    model: str | None = None,
) -> StructuredProviderResponse:
    """Call Responses once through a privacy-preserving, circuit-protected boundary."""

    input_payload = _privacy_safe_input_payload(input_payload)
    model = model or str(getattr(settings, "OPENAI_MODEL", ""))
    if provider_circuit_is_open(model):
        raise TutorProviderCircuitOpen("The OpenAI tutor circuit is temporarily open.")
    effective_max_output_tokens = min(
        max(1, int(max_output_tokens)),
        _positive_int_setting("OPENAI_MAX_OUTPUT_TOKENS_PER_REQUEST", 1_400, 100_000),
    )
    serialized_input = json.dumps(input_payload, separators=(",", ":"), ensure_ascii=False)
    budget_reservation = _reserve_provider_budget(
        input_bytes=len(instructions.encode("utf-8")) + len(serialized_input.encode("utf-8")),
        max_output_tokens=effective_max_output_tokens,
    )
    client = client or OpenAI(
        api_key=str(getattr(settings, "OPENAI_API_KEY", "")),
        timeout=float(getattr(settings, "OPENAI_TIMEOUT_SECONDS", 60)),
        max_retries=1,
    )
    try:
        response = client.responses.parse(
            model=model,
            instructions=instructions,
            input=serialized_input,
            text_format=schema,
            safety_identifier=safety_id,
            # Learner tutoring never opts into Responses application-state storage.
            store=False,
            max_output_tokens=effective_max_output_tokens,
        )
    except Exception as exc:
        if _is_transient_provider_error(exc):
            _record_transient_failure(model)
        raise

    reset_provider_circuit(model)
    usage = getattr(response, "usage", None)
    input_tokens = getattr(usage, "input_tokens", None)
    output_tokens = getattr(usage, "output_tokens", None)
    actual_tokens = (
        int(input_tokens) + int(output_tokens)
        if input_tokens is not None and output_tokens is not None
        else None
    )
    _reconcile_provider_budget(
        reservation=budget_reservation,
        actual_tokens=actual_tokens,
    )
    parsed = getattr(response, "output_parsed", None)
    if parsed is None:
        if _response_contains_refusal(response):
            raise TutorProviderRefusal("The provider refused the structured tutor request.")
        raise TutorProviderSchemaError("The provider returned no parsed tutor output.")
    if not isinstance(parsed, schema):
        raise TutorProviderSchemaError("The provider output did not match the requested schema.")
    return StructuredProviderResponse(
        parsed=parsed,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )
