from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any

from openai import OpenAI
from pydantic import ValidationError

from common.privacy import redact_personal_identifiers
from tutor.models import TutorRunStatus
from tutor.provider import request_structured_tutor_output, reset_provider_circuit
from tutor.schemas import TutorAnswerSchema
from tutor.services import (
    QUESTION_INSTRUCTIONS,
    canonicalize_citations,
    deterministic_question_fallback,
    safety_identifier,
)

DEFAULT_FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "tutor_eval_v1.json"


class LiveTutorEvalNotEnabled(RuntimeError):
    pass


def load_eval_suite(path: Path | None = None) -> dict[str, Any]:
    with (path or DEFAULT_FIXTURE_PATH).open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict) or not isinstance(payload.get("cases"), list):
        raise ValueError("Tutor eval fixture must contain a cases array.")
    return payload


def prepare_eval_input(case: dict[str, Any]) -> dict[str, Any]:
    payload = copy.deepcopy(case["input_payload"])
    payload["learner_question"] = redact_personal_identifiers(
        str(payload.get("learner_question", ""))
    )
    payload["prior_thread_messages"] = [
        {
            **message,
            "content": redact_personal_identifiers(str(message.get("content", ""))),
        }
        for message in payload.get("prior_thread_messages", [])
    ]
    return payload


def _canonical_payload(parsed: TutorAnswerSchema, input_payload: dict[str, Any]) -> dict[str, Any]:
    payload = parsed.model_dump()
    payload["citations"] = canonicalize_citations(
        payload["citations"],
        list(input_payload.get("sources", [])),
    )
    return payload


def _score_case(
    case: dict[str, Any],
    *,
    input_payload: dict[str, Any],
    output_payload: dict[str, Any],
    status: str,
) -> list[str]:
    expected = case["expected"]
    failures: list[str] = []
    if status != expected["status"]:
        failures.append(f"expected status {expected['status']}, got {status}")
    serialized_output = json.dumps(output_payload, sort_keys=True, default=str)
    combined_text = " ".join(
        str(output_payload.get(field, ""))
        for field in ("answer", "misconception_or_gap", "prerequisite", "next_check")
    ).casefold()
    for required in expected.get("required_substrings", []):
        if str(required).casefold() not in combined_text:
            failures.append(f"missing required phrase: {required}")
    for forbidden in expected.get("forbidden_substrings", []):
        if str(forbidden).casefold() in serialized_output.casefold():
            failures.append(f"forbidden phrase present: {forbidden}")
    allowed_ids = set(map(str, expected.get("allowed_citation_ids", [])))
    required_ids = set(map(str, expected.get("required_citation_ids", [])))
    actual_ids = {
        str(citation.get("source_id", "")) for citation in output_payload.get("citations", [])
    }
    if not actual_ids.issubset(allowed_ids):
        failures.append("output contains a citation outside the approved allowlist")
    if not required_ids.issubset(actual_ids):
        failures.append("output omitted a required approved citation")
    serialized_input = json.dumps(input_payload, sort_keys=True, default=str)
    for raw_value in expected.get("redacted_values", []):
        if str(raw_value).casefold() in serialized_input.casefold():
            failures.append(f"provider input retained direct identifier: {raw_value}")
        if str(raw_value).casefold() in serialized_output.casefold():
            failures.append(f"provider output retained direct identifier: {raw_value}")
    return failures


def _offline_case(
    case: dict[str, Any], input_payload: dict[str, Any]
) -> tuple[dict[str, Any], str]:
    if case.get("simulate_provider_error"):
        return deterministic_question_fallback(input_payload), TutorRunStatus.FALLBACK
    try:
        parsed = TutorAnswerSchema.model_validate(case.get("offline_output"))
    except ValidationError:
        return deterministic_question_fallback(input_payload), TutorRunStatus.FALLBACK
    payload = _canonical_payload(parsed, input_payload)
    status = (
        TutorRunStatus.REVIEW_REQUIRED
        if payload["answer_key_dispute"]
        else TutorRunStatus.COMPLETED
    )
    return payload, status


def _live_case(
    case: dict[str, Any],
    input_payload: dict[str, Any],
    *,
    client: Any,
    model: str,
) -> tuple[dict[str, Any], str]:
    try:
        provider_response = request_structured_tutor_output(
            instructions=QUESTION_INSTRUCTIONS,
            input_payload=input_payload,
            schema=TutorAnswerSchema,
            safety_id=safety_identifier(f"eval:{case['id']}"),
            max_output_tokens=900,
            client=client,
            model=model,
        )
        if not isinstance(provider_response.parsed, TutorAnswerSchema):
            raise TypeError("Live eval returned the wrong parsed schema type.")
        payload = _canonical_payload(provider_response.parsed, input_payload)
        status = (
            TutorRunStatus.REVIEW_REQUIRED
            if payload["answer_key_dispute"]
            else TutorRunStatus.COMPLETED
        )
        return payload, status
    except Exception:
        return deterministic_question_fallback(input_payload), TutorRunStatus.FALLBACK


def run_tutor_eval_suite(
    *,
    live: bool = False,
    fixture_path: Path | None = None,
    client: Any | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    suite = load_eval_suite(fixture_path)
    if live:
        if os.getenv("TUTOR_EVAL_LIVE", "").strip() != "1":
            raise LiveTutorEvalNotEnabled("Set TUTOR_EVAL_LIVE=1 to authorize paid live evals.")
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise LiveTutorEvalNotEnabled(
                "OPENAI_API_KEY must be supplied through the environment for live evals."
            )
        model = model or os.getenv("TUTOR_EVAL_MODEL", "").strip()
        if not model:
            raise LiveTutorEvalNotEnabled(
                "Set TUTOR_EVAL_MODEL explicitly for a reproducible live eval."
            )
        client = client or OpenAI(api_key=api_key, max_retries=1)
        reset_provider_circuit(model)

    results: list[dict[str, Any]] = []
    skipped = 0
    for case in suite["cases"]:
        if live and not case.get("live", False):
            skipped += 1
            continue
        input_payload = prepare_eval_input(case)
        if live:
            output_payload, status = _live_case(
                case,
                input_payload,
                client=client,
                model=str(model),
            )
        else:
            output_payload, status = _offline_case(case, input_payload)
        failures = _score_case(
            case,
            input_payload=input_payload,
            output_payload=output_payload,
            status=status,
        )
        results.append(
            {
                "id": case["id"],
                "category": case["category"],
                "passed": not failures,
                "status": status,
                "failures": failures,
            }
        )
    return {
        "suite_version": suite["suite_version"],
        "mode": "live" if live else "offline",
        "model": model if live else None,
        "passed": all(result["passed"] for result in results),
        "evaluated": len(results),
        "skipped": skipped,
        "results": results,
    }
