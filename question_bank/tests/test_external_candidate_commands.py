from __future__ import annotations

import io
import json
from dataclasses import dataclass
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from django.core.management.base import CommandError

from question_bank.management.commands import (
    create_external_candidate_adaptation as create_adaptation_command,
)
from question_bank.management.commands import (
    fetch_external_candidates as fetch_command,
)
from question_bank.management.commands import (
    promote_external_candidate as promote_command,
)
from question_bank.management.commands import (
    remap_external_candidates as remap_command,
)
from question_bank.management.commands import (
    review_external_candidate_adaptation as review_adaptation_command,
)
from question_bank.management.commands import (
    review_external_candidate_mapping as review_mapping_command,
)
from question_bank.management.commands import (
    review_external_dataset_rights as review_rights_command,
)
from question_bank.services.external_candidates import (
    ExternalCandidateImportError,
    ExternalImportResult,
)


class QueryStub:
    def __init__(self, value, *, count: int | None = None):
        self.value = value
        self.explicit_count = count

    def select_for_update(self):
        return self

    def select_related(self, *args):
        return self

    def filter(self, **kwargs):
        return self

    def first(self):
        return self.value

    def count(self):
        return (
            self.explicit_count if self.explicit_count is not None else int(self.value is not None)
        )

    def get(self):
        return self.value


def model_stub(value, *, count: int | None = None):
    return SimpleNamespace(objects=QueryStub(value, count=count))


def parsed_output(command) -> dict:
    return json.loads(command.stdout._out.getvalue())


def command_with_output(command_class):
    output = io.StringIO()
    command = command_class(stdout=output)
    command.stdout._out = output
    return command


@pytest.mark.parametrize(
    ("command_class", "arguments"),
    [
        (
            create_adaptation_command.Command,
            [
                str(uuid4()),
                "payload.json",
                "--provenance",
                str(uuid4()),
                "--authored-by",
                "editor",
                "--transformation-method",
                "RATIONALE",
                "--transformation-version",
                "v1",
                "--transformation-notes",
                "Reviewed",
                "--idempotency-key",
                "adapt-1",
            ],
        ),
        (
            fetch_command.Command,
            [
                "--dataset",
                "fixture/data",
                "--revision",
                "a" * 40,
                "--config",
                "en",
                "--split",
                "test",
                "--batch-size",
                "5",
                "--timeout",
                "2",
                "--max-rows",
                "1",
                "--taxonomy-map",
                "taxonomy.json",
                "--dry-run",
                "--stop-on-error",
                "--allow-count-mismatch",
            ],
        ),
        (
            promote_command.Command,
            [
                str(uuid4()),
                "--provenance",
                str(uuid4()),
                "--adaptation",
                str(uuid4()),
            ],
        ),
        (remap_command.Command, ["--batch-size", "25", "--dry-run"]),
        (
            review_adaptation_command.Command,
            [
                str(uuid4()),
                "--gate",
                "EDITOR",
                "--decision",
                "APPROVED",
                "--reviewer",
                "reviewer",
                "--notes",
                "Reviewed",
                "--idempotency-key",
                "review-1",
            ],
        ),
        (
            review_mapping_command.Command,
            [
                str(uuid4()),
                "--concept",
                "fixture-concept",
                "--reviewer",
                "reviewer",
                "--notes",
                "Reviewed",
            ],
        ),
        (
            review_rights_command.Command,
            [
                str(uuid4()),
                "--decision",
                "APPROVED",
                "--reviewer",
                "counsel",
                "--notes",
                "Reviewed",
                "--idempotency-key",
                "rights-1",
                "--provenance-basis",
                "OPEN_LICENSE",
                "--rights-holder",
                "Holder",
                "--license-name",
                "License",
                "--license-url",
                "https://example.test/license",
                "--publisher",
                "Publisher",
                "--attribution",
                "Attribution",
                "--change-disclosure",
                "Adapted",
                "--approved-scope",
                "Assessment adaptation",
                "--permit-internal-review-storage",
                "--permit-derivative-creation",
                "--permit-translation",
                "--permit-commercial-learner-delivery",
                "--permit-external-processor",
                "--expires-at",
                "2027-01-01",
                "--recheck-at",
                "2026-12-01",
                "--source-updated-at",
                "2026-06-01",
                "--takedown-contact",
                "rights@example.test",
            ],
        ),
    ],
)
def test_external_candidate_command_parsers_accept_documented_arguments(command_class, arguments):
    parser = command_class().create_parser("manage.py", "fixture-command")
    options = vars(parser.parse_args(arguments))

    assert options


def test_create_adaptation_command_writes_safe_summary(monkeypatch, tmp_path):
    candidate = SimpleNamespace(pk=uuid4())
    provenance = SimpleNamespace(pk=uuid4())
    adaptation = SimpleNamespace(pk=uuid4(), revision_number=2, payload_hash="b" * 64)
    payload_path = tmp_path / "adaptation.json"
    payload_path.write_text(json.dumps({"stem": "Fixture"}), encoding="utf-8")
    monkeypatch.setattr(
        create_adaptation_command, "ExternalQuestionCandidate", model_stub(candidate)
    )
    monkeypatch.setattr(
        create_adaptation_command, "ExternalCandidateProvenance", model_stub(provenance)
    )
    monkeypatch.setattr(
        create_adaptation_command, "create_candidate_adaptation", lambda **kwargs: adaptation
    )
    command = command_with_output(create_adaptation_command.Command)

    command.handle(
        candidate_id=candidate.pk,
        payload=payload_path,
        provenance=provenance.pk,
        authored_by="editor",
        transformation_method="RATIONALE",
        transformation_version="v1",
        transformation_notes="Reviewed",
        idempotency_key="adapt-1",
    )

    assert parsed_output(command) == {
        "adaptation_id": str(adaptation.pk),
        "candidate_id": str(candidate.pk),
        "revision_number": 2,
        "payload_hash": "b" * 64,
        "approved": False,
        "operational": False,
    }


def test_create_adaptation_command_rejects_missing_or_non_object_payload(monkeypatch, tmp_path):
    monkeypatch.setattr(create_adaptation_command, "ExternalQuestionCandidate", model_stub(None))
    monkeypatch.setattr(create_adaptation_command, "ExternalCandidateProvenance", model_stub(None))
    command = command_with_output(create_adaptation_command.Command)
    with pytest.raises(CommandError, match="not found"):
        command.handle(candidate_id=uuid4(), provenance=uuid4())

    candidate = SimpleNamespace(pk=uuid4())
    provenance = SimpleNamespace(pk=uuid4())
    payload_path = tmp_path / "adaptation.json"
    payload_path.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(
        create_adaptation_command, "ExternalQuestionCandidate", model_stub(candidate)
    )
    monkeypatch.setattr(
        create_adaptation_command, "ExternalCandidateProvenance", model_stub(provenance)
    )
    with pytest.raises(CommandError, match="JSON object"):
        command.handle(
            candidate_id=candidate.pk,
            payload=payload_path,
            provenance=provenance.pk,
            authored_by="editor",
            transformation_method="RATIONALE",
            transformation_version="v1",
            transformation_notes="Reviewed",
            idempotency_key="adapt-2",
        )


@dataclass
class PartitionStub:
    config: str = "en"
    split: str = "test"
    remote_path: str = "data/test.json"
    expected_rows: int = 2


def fetch_options(**overrides):
    options = {
        "dataset": "fixture/data",
        "revision": "a" * 40,
        "config": ["en"],
        "split": ["test"],
        "batch_size": 10,
        "timeout": 3.0,
        "max_rows": 1,
        "taxonomy_map": None,
        "dry_run": True,
        "stop_on_error": True,
        "allow_count_mismatch": True,
    }
    options.update(overrides)
    return options


def test_fetch_command_stages_only_selected_pinned_rows(monkeypatch):
    partition = PartitionStub()
    dataset = SimpleNamespace(dataset_id="fixture/data", revision="a" * 40, partitions=(partition,))
    monkeypatch.setattr(fetch_command, "ALLOWED_DATASETS", {dataset.dataset_id: dataset})
    monkeypatch.setattr(fetch_command, "load_taxonomy_map", lambda path: {"fixture": "map"})
    monkeypatch.setattr(fetch_command, "resolve_allowed_partition", lambda *args: None)
    monkeypatch.setattr(
        fetch_command,
        "load_pinned_hf_records",
        lambda **kwargs: ([{"id": 1}, {"id": 2}], "c" * 64, "https://example.test/data"),
    )
    monkeypatch.setattr(
        fetch_command, "preflight_external_records", lambda records, **kwargs: records
    )
    monkeypatch.setattr(
        fetch_command,
        "stage_external_records",
        lambda records, **kwargs: ExternalImportResult(
            dry_run=True, processed=len(records), candidates_created=len(records), batches=1
        ),
    )
    command = command_with_output(fetch_command.Command)

    command.handle(**fetch_options())

    output = parsed_output(command)
    assert output["dataset"] == "fixture/data"
    assert output["rights_status"] == "PENDING"
    assert output["partitions"][0]["expected_rows"] == 1
    assert output["partitions"][0]["count_matches"] is True
    assert output["total"]["processed"] == 1


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"dataset": "missing/data"}, "not allowlisted"),
        ({"revision": "b" * 40}, "allowlist pin"),
        ({"config": ["missing"]}, "No fetchable"),
    ],
)
def test_fetch_command_rejects_unreviewed_scope(monkeypatch, overrides, message):
    dataset = SimpleNamespace(
        dataset_id="fixture/data", revision="a" * 40, partitions=(PartitionStub(),)
    )
    monkeypatch.setattr(fetch_command, "ALLOWED_DATASETS", {dataset.dataset_id: dataset})

    with pytest.raises(CommandError, match=message):
        fetch_command.Command().handle(**fetch_options(**overrides))


def test_fetch_command_rejects_collegedunia_before_any_network_call(monkeypatch):
    network_called = False

    def forbidden_network_call(**kwargs):
        nonlocal network_called
        network_called = True
        raise AssertionError("A blocked source must never reach the network")

    monkeypatch.setattr(fetch_command, "load_pinned_hf_records", forbidden_network_call)

    with pytest.raises(CommandError, match="blocked from network fetch"):
        fetch_command.Command().handle(
            **fetch_options(dataset="collegedunia/neet-pg-question-paper-collection")
        )

    assert network_called is False


def test_fetch_command_converts_transport_and_row_failures_to_command_errors(monkeypatch):
    dataset = SimpleNamespace(
        dataset_id="fixture/data", revision="a" * 40, partitions=(PartitionStub(),)
    )
    monkeypatch.setattr(fetch_command, "ALLOWED_DATASETS", {dataset.dataset_id: dataset})
    monkeypatch.setattr(fetch_command, "load_taxonomy_map", lambda path: {})
    monkeypatch.setattr(fetch_command, "resolve_allowed_partition", lambda *args: None)
    monkeypatch.setattr(
        fetch_command,
        "load_pinned_hf_records",
        lambda **kwargs: (_ for _ in ()).throw(httpx.HTTPError("transport failed")),
    )
    with pytest.raises(CommandError, match="transport failed"):
        fetch_command.Command().handle(**fetch_options())

    monkeypatch.setattr(
        fetch_command,
        "load_pinned_hf_records",
        lambda **kwargs: ([{"id": 1}], "d" * 64, "https://example.test/data"),
    )
    monkeypatch.setattr(
        fetch_command, "preflight_external_records", lambda records, **kwargs: records
    )
    monkeypatch.setattr(
        fetch_command,
        "stage_external_records",
        lambda records, **kwargs: ExternalImportResult(
            dry_run=True, processed=1, failed=1, errors=[{"error": "invalid"}]
        ),
    )
    with pytest.raises(CommandError, match="1 external candidate"):
        fetch_command.Command().handle(**fetch_options())


@pytest.mark.django_db
def test_promote_command_writes_non_operational_summary(monkeypatch):
    candidate = SimpleNamespace(pk=uuid4())
    provenance = SimpleNamespace(pk=uuid4())
    adaptation = SimpleNamespace(pk=uuid4())
    version = SimpleNamespace(pk=uuid4(), status="DRAFT", is_current=False)
    monkeypatch.setattr(promote_command, "ExternalQuestionCandidate", model_stub(candidate))
    monkeypatch.setattr(promote_command, "ExternalCandidateProvenance", model_stub(provenance))
    monkeypatch.setattr(promote_command, "ExternalCandidateAdaptation", model_stub(adaptation))
    monkeypatch.setattr(
        promote_command, "promote_candidate_to_governed_draft", lambda **kwargs: version
    )
    command = command_with_output(promote_command.Command)

    command.handle(candidate_id=candidate.pk, provenance=provenance.pk, adaptation=adaptation.pk)

    assert parsed_output(command)["operational"] is False
    assert parsed_output(command)["item_status"] == "DRAFT"


@pytest.mark.django_db
def test_promote_command_rejects_missing_or_ineligible_records(monkeypatch):
    monkeypatch.setattr(promote_command, "ExternalQuestionCandidate", model_stub(None))
    monkeypatch.setattr(promote_command, "ExternalCandidateProvenance", model_stub(None))
    monkeypatch.setattr(promote_command, "ExternalCandidateAdaptation", model_stub(None))
    with pytest.raises(CommandError, match="not found"):
        promote_command.Command().handle(
            candidate_id=uuid4(), provenance=uuid4(), adaptation=uuid4()
        )

    candidate = SimpleNamespace(pk=uuid4())
    provenance = SimpleNamespace(pk=uuid4())
    adaptation = SimpleNamespace(pk=uuid4())
    monkeypatch.setattr(promote_command, "ExternalQuestionCandidate", model_stub(candidate))
    monkeypatch.setattr(promote_command, "ExternalCandidateProvenance", model_stub(provenance))
    monkeypatch.setattr(promote_command, "ExternalCandidateAdaptation", model_stub(adaptation))
    monkeypatch.setattr(
        promote_command,
        "promote_candidate_to_governed_draft",
        lambda **kwargs: (_ for _ in ()).throw(ExternalCandidateImportError("not eligible")),
    )
    with pytest.raises(CommandError, match="not eligible"):
        promote_command.Command().handle(
            candidate_id=candidate.pk, provenance=provenance.pk, adaptation=adaptation.pk
        )


def test_remap_command_writes_summary_and_wraps_domain_errors(monkeypatch):
    monkeypatch.setattr(
        remap_command,
        "remap_external_candidates",
        lambda **kwargs: {"processed": 3, "dry_run": kwargs["dry_run"]},
    )
    command = command_with_output(remap_command.Command)
    command.handle(batch_size=10, dry_run=True)
    assert parsed_output(command) == {"processed": 3, "dry_run": True}

    monkeypatch.setattr(
        remap_command,
        "remap_external_candidates",
        lambda **kwargs: (_ for _ in ()).throw(ExternalCandidateImportError("bad mapping")),
    )
    with pytest.raises(CommandError, match="bad mapping"):
        remap_command.Command().handle(batch_size=10, dry_run=False)


def test_review_adaptation_command_writes_bound_decision(monkeypatch):
    adaptation = SimpleNamespace(pk=uuid4())
    decision = SimpleNamespace(
        pk=uuid4(),
        gate="EDITOR",
        decision="APPROVED",
        content_hash_snapshot="e" * 64,
    )
    monkeypatch.setattr(
        review_adaptation_command, "ExternalCandidateAdaptation", model_stub(adaptation)
    )
    monkeypatch.setattr(
        review_adaptation_command, "record_adaptation_decision", lambda **kwargs: decision
    )
    command = command_with_output(review_adaptation_command.Command)

    command.handle(
        adaptation_id=adaptation.pk,
        gate="EDITOR",
        decision="APPROVED",
        reviewer="reviewer",
        notes="Reviewed",
        idempotency_key="decision-1",
    )

    assert parsed_output(command)["content_hash_snapshot"] == "e" * 64
    assert parsed_output(command)["operational"] is False


def test_review_adaptation_command_rejects_missing_or_invalid_revision(monkeypatch):
    monkeypatch.setattr(review_adaptation_command, "ExternalCandidateAdaptation", model_stub(None))
    with pytest.raises(CommandError, match="not found"):
        review_adaptation_command.Command().handle(adaptation_id=uuid4())

    adaptation = SimpleNamespace(pk=uuid4())
    monkeypatch.setattr(
        review_adaptation_command, "ExternalCandidateAdaptation", model_stub(adaptation)
    )
    monkeypatch.setattr(
        review_adaptation_command,
        "record_adaptation_decision",
        lambda **kwargs: (_ for _ in ()).throw(ExternalCandidateImportError("stale hash")),
    )
    with pytest.raises(CommandError, match="stale hash"):
        review_adaptation_command.Command().handle(
            adaptation_id=adaptation.pk,
            gate="EDITOR",
            decision="APPROVED",
            reviewer="reviewer",
            notes="Reviewed",
            idempotency_key="decision-2",
        )


def test_review_mapping_command_writes_reviewed_concept(monkeypatch):
    concept = SimpleNamespace(code="fixture-concept")
    candidate = SimpleNamespace(pk=uuid4(), mapping_status="PARTIAL", mapped_concept=None)
    monkeypatch.setattr(review_mapping_command, "ExternalQuestionCandidate", model_stub(candidate))
    monkeypatch.setattr(review_mapping_command, "Concept", model_stub(concept, count=1))

    def mark_reviewed(**kwargs):
        candidate.mapping_status = "HUMAN_REVIEWED"
        candidate.mapped_concept = concept

    monkeypatch.setattr(review_mapping_command, "mark_mapping_human_reviewed", mark_reviewed)
    command = command_with_output(review_mapping_command.Command)

    command.handle(
        candidate_id=candidate.pk,
        concept=concept.code,
        reviewer="reviewer",
        notes="Reviewed",
    )

    assert parsed_output(command)["mapping_status"] == "HUMAN_REVIEWED"
    assert parsed_output(command)["concept"] == concept.code


def test_review_mapping_command_rejects_missing_or_ambiguous_scope(monkeypatch):
    monkeypatch.setattr(review_mapping_command, "ExternalQuestionCandidate", model_stub(None))
    with pytest.raises(CommandError, match="candidate was not found"):
        review_mapping_command.Command().handle(candidate_id=uuid4())

    candidate = SimpleNamespace(pk=uuid4())
    monkeypatch.setattr(review_mapping_command, "ExternalQuestionCandidate", model_stub(candidate))
    monkeypatch.setattr(review_mapping_command, "Concept", model_stub(None, count=0))
    with pytest.raises(CommandError, match="missing or ambiguous"):
        review_mapping_command.Command().handle(
            candidate_id=candidate.pk,
            concept="missing",
            reviewer="reviewer",
            notes="Reviewed",
        )


def rights_options(snapshot_id):
    return {
        "snapshot_id": snapshot_id,
        "decision": "APPROVED",
        "reviewer": "counsel",
        "notes": "Reviewed",
        "idempotency_key": "rights-1",
        "provenance_basis": "OPEN_LICENSE",
        "rights_holder": "Holder",
        "license_name": "License",
        "license_url": "https://example.test/license",
        "publisher": "Publisher",
        "attribution": "Attribution",
        "change_disclosure": "Adapted",
        "approved_scope": "Assessment adaptation",
        "permit_internal_review_storage": True,
        "permit_derivative_creation": True,
        "permit_translation": True,
        "permit_commercial_learner_delivery": True,
        "permit_external_processor": False,
        "expires_at": None,
        "recheck_at": None,
        "source_updated_at": None,
        "takedown_contact": "rights@example.test",
    }


def test_review_rights_command_writes_projection_and_wraps_errors(monkeypatch):
    snapshot = SimpleNamespace(pk=uuid4(), rights_status="PENDING", rights_verified_by="")
    monkeypatch.setattr(review_rights_command, "ExternalDatasetSnapshot", model_stub(snapshot))
    recorded = {}

    def record_review(**kwargs):
        recorded.update(kwargs)
        snapshot.rights_status = "APPROVED"
        snapshot.rights_verified_by = kwargs["reviewer"]

    monkeypatch.setattr(review_rights_command, "record_dataset_rights_review", record_review)
    command = command_with_output(review_rights_command.Command)
    command.handle(**rights_options(snapshot.pk))
    assert parsed_output(command)["rights_status"] == "APPROVED"
    assert parsed_output(command)["rights_verified_by"] == "counsel"
    assert recorded["permits_internal_review_storage"] is True
    assert recorded["permits_derivative_creation"] is True
    assert recorded["permits_translation"] is True
    assert recorded["permits_commercial_learner_delivery"] is True
    assert recorded["permits_external_processor"] is False
    assert parsed_output(command)["capabilities"] == {
        "internal_review_storage": True,
        "derivative_creation": True,
        "translation": True,
        "commercial_learner_delivery": True,
        "external_processor": False,
    }

    monkeypatch.setattr(
        review_rights_command,
        "record_dataset_rights_review",
        lambda **kwargs: (_ for _ in ()).throw(ExternalCandidateImportError("terms invalid")),
    )
    with pytest.raises(CommandError, match="terms invalid"):
        review_rights_command.Command().handle(**rights_options(snapshot.pk))


def test_review_rights_command_rejects_missing_snapshot(monkeypatch):
    monkeypatch.setattr(review_rights_command, "ExternalDatasetSnapshot", model_stub(None))
    with pytest.raises(CommandError, match="snapshot was not found"):
        review_rights_command.Command().handle(**rights_options(uuid4()))
