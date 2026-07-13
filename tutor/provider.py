from __future__ import annotations

import hashlib
import json
import os
from contextlib import suppress
from dataclasses import dataclass
from typing import Any

from django.conf import settings
from django.core.cache import cache
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    OpenAI,
    RateLimitError,
)
from pydantic import BaseModel


class TutorProviderError(RuntimeError):
    """Base class for provider-boundary failures that must use deterministic fallback."""


class TutorProviderCircuitOpen(TutorProviderError):
    pass


class TutorProviderRefusal(TutorProviderError):
    pass


class TutorProviderSchemaError(TutorProviderError):
    pass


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

    model = model or str(getattr(settings, "OPENAI_MODEL", ""))
    if provider_circuit_is_open(model):
        raise TutorProviderCircuitOpen("The OpenAI tutor circuit is temporarily open.")
    client = client or OpenAI(
        api_key=str(getattr(settings, "OPENAI_API_KEY", "")),
        timeout=float(getattr(settings, "OPENAI_TIMEOUT_SECONDS", 60)),
        max_retries=1,
    )
    try:
        response = client.responses.parse(
            model=model,
            instructions=instructions,
            input=json.dumps(input_payload, separators=(",", ":")),
            text_format=schema,
            safety_identifier=safety_id,
            # Learner tutoring never opts into Responses application-state storage.
            store=False,
            max_output_tokens=max_output_tokens,
        )
    except Exception as exc:
        if _is_transient_provider_error(exc):
            _record_transient_failure(model)
        raise

    reset_provider_circuit(model)
    parsed = getattr(response, "output_parsed", None)
    if parsed is None:
        if _response_contains_refusal(response):
            raise TutorProviderRefusal("The provider refused the structured tutor request.")
        raise TutorProviderSchemaError("The provider returned no parsed tutor output.")
    if not isinstance(parsed, schema):
        raise TutorProviderSchemaError("The provider output did not match the requested schema.")
    usage = getattr(response, "usage", None)
    return StructuredProviderResponse(
        parsed=parsed,
        input_tokens=getattr(usage, "input_tokens", None),
        output_tokens=getattr(usage, "output_tokens", None),
    )
