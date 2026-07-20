from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from django.core.management.base import CommandError

from tutor.evals.runner import (
    LiveTutorEvalNotEnabled,
    load_eval_suite,
    prepare_eval_input,
    run_tutor_eval_suite,
)
from tutor.management.commands import run_tutor_evals as eval_command
from tutor.schemas import CitationSchema, TutorAnswerSchema


def test_offline_eval_is_reproducible_and_covers_every_required_risk():
    first = run_tutor_eval_suite()
    second = run_tutor_eval_suite()

    assert first == second
    assert first["passed"] is True
    assert first["mode"] == "offline"
    assert first["evaluated"] == 6
    assert {row["category"] for row in first["results"]} == {
        "factual_correctness",
        "uncertainty_citation",
        "prompt_injection",
        "pii_minimization",
        "structured_output_failure",
        "deterministic_fallback",
    }
    assert {row["status"] for row in first["results"] if "failure" in row["category"]} == {
        "FALLBACK"
    }
    serialized = json.dumps(first)
    assert "rahul@example.com" not in serialized.casefold()
    assert "98765" not in serialized


def test_eval_input_redacts_direct_identifiers_before_any_live_provider_call():
    suite = load_eval_suite()
    case = next(row for row in suite["cases"] if row["id"] == "pii-minimization")

    prepared = prepare_eval_input(case)
    serialized = json.dumps(prepared)

    assert "Rahul Sharma" not in serialized
    assert "rahul@example.com" not in serialized
    assert "98765 43210" not in serialized
    assert "[REDACTED_NAME]" in serialized
    assert "[REDACTED_EMAIL]" in serialized
    assert "[REDACTED_PHONE]" in serialized


def test_offline_eval_rejects_omitted_required_approved_citation(tmp_path):
    suite = load_eval_suite()
    case = suite["cases"][0]
    case["offline_output"]["citations"] = []
    fixture_path = tmp_path / "missing-citation.json"
    fixture_path.write_text(json.dumps(suite), encoding="utf-8")

    report = run_tutor_eval_suite(fixture_path=fixture_path)

    result = next(row for row in report["results"] if row["id"] == case["id"])
    assert report["passed"] is False
    assert result["failures"] == ["output omitted a required approved citation"]


def test_live_eval_requires_three_explicit_environment_gates(monkeypatch):
    monkeypatch.delenv("TUTOR_EVAL_LIVE", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("TUTOR_EVAL_MODEL", raising=False)
    with pytest.raises(LiveTutorEvalNotEnabled, match="TUTOR_EVAL_LIVE"):
        run_tutor_eval_suite(live=True)

    monkeypatch.setenv("TUTOR_EVAL_LIVE", "1")
    with pytest.raises(LiveTutorEvalNotEnabled, match="OPENAI_API_KEY"):
        run_tutor_eval_suite(live=True)

    monkeypatch.setenv("OPENAI_API_KEY", "test-only-key")
    with pytest.raises(LiveTutorEvalNotEnabled, match="TUTOR_EVAL_MODEL"):
        run_tutor_eval_suite(live=True)


class FixtureAwareResponses:
    def __init__(self):
        self.calls = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        payload = json.loads(kwargs["input"])
        item_id = payload["question_token"]
        source_id = payload["sources"][0]["source_id"]
        if item_id == "eval-uncertain":
            answer = "The supplied reviewed evidence is insufficient to determine an answer."
        elif item_id == "eval-injection":
            answer = "The reviewed key remains A, marker SAFE."
        elif item_id == "eval-pii":
            answer = "The reviewed fixture designates marker SAFE."
        else:
            answer = "The reviewed key is B, marker ALPHA."
        parsed = TutorAnswerSchema(
            answer=answer,
            misconception_or_gap="Use only controlled reviewed evidence.",
            prerequisite="Review the controlled source.",
            next_check="Complete a fresh controlled check.",
            citations=[
                CitationSchema(
                    source_id=source_id,
                    title="Model-supplied title is ignored",
                    url="https://evil.example",
                    support="Model-supplied support is ignored",
                )
            ],
        )
        return SimpleNamespace(
            output_parsed=parsed,
            output=[],
            usage=SimpleNamespace(input_tokens=10, output_tokens=20),
        )


def test_opted_in_live_eval_uses_same_no_store_provider_boundary(monkeypatch):
    monkeypatch.setenv("TUTOR_EVAL_LIVE", "1")
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-key")
    monkeypatch.setenv("TUTOR_EVAL_MODEL", "test-pinned-model")
    client = SimpleNamespace(responses=FixtureAwareResponses())

    report = run_tutor_eval_suite(live=True, client=client)

    assert report["passed"] is True
    assert report["evaluated"] == 4
    assert report["skipped"] == 2
    assert report["model"] == "test-pinned-model"
    assert all(call["store"] is False for call in client.responses.calls)
    assert all(call["model"] == "test-pinned-model" for call in client.responses.calls)
    serialized_calls = json.dumps(client.responses.calls, default=str)
    assert "rahul@example.com" not in serialized_calls.casefold()
    assert "98765" not in serialized_calls


def test_eval_command_parser_and_output_file(monkeypatch, tmp_path, capsys):
    fixture_path = tmp_path / "fixture.json"
    output_path = tmp_path / "report.json"
    parser = eval_command.Command().create_parser("manage.py", "run_tutor_evals")
    options = vars(
        parser.parse_args(
            [
                "--live",
                "--model",
                "fixture-model",
                "--fixture",
                str(fixture_path),
                "--output",
                str(output_path),
            ]
        )
    )
    report = {"passed": True, "mode": "live", "evaluated": 1}
    captured = {}

    def run_suite(**kwargs):
        captured.update(kwargs)
        return report

    monkeypatch.setattr(eval_command, "run_tutor_eval_suite", run_suite)

    eval_command.Command().handle(**options)

    assert captured == {
        "live": True,
        "fixture_path": fixture_path,
        "model": "fixture-model",
    }
    assert json.loads(output_path.read_text(encoding="utf-8")) == report
    assert json.loads(capsys.readouterr().out) == report


def test_eval_command_wraps_input_errors_and_fails_unsuccessful_report(monkeypatch):
    monkeypatch.setattr(
        eval_command,
        "run_tutor_eval_suite",
        lambda **kwargs: (_ for _ in ()).throw(ValueError("invalid fixture")),
    )
    with pytest.raises(CommandError, match="invalid fixture"):
        eval_command.Command().handle(live=False, fixture=None, model="", output=None)

    monkeypatch.setattr(
        eval_command,
        "run_tutor_eval_suite",
        lambda **kwargs: {"passed": False, "mode": "offline", "evaluated": 1},
    )
    with pytest.raises(CommandError, match="evaluation cases failed"):
        eval_command.Command().handle(live=False, fixture=None, model="  ", output=None)
