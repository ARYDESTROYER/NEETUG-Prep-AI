from __future__ import annotations

import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from typing import Any

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, close_old_connections, models, transaction

from question_bank.models import (
    ExternalCandidateClassification,
    ExternalCandidateProvenance,
    ExternalDatasetSnapshot,
    ExternalQuestionCandidate,
    external_candidate_content_hash,
    stem_fingerprint,
)
from question_bank.services.external_candidates import (
    ALLOWED_DATASETS,
    _snapshot_values,
)
from question_bank.services.external_classification import (
    CLASSIFICATION_VERSION,
    classify_external_candidate_provenance,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _use_one_row_reviewed_partitions(monkeypatch):
    """Keep unit fixtures complete without weakening production admission counts."""

    for dataset_id, dataset in tuple(ALLOWED_DATASETS.items()):
        partitions = tuple(
            replace(partition, expected_rows=1, admission_report={})
            for partition in dataset.partitions
        )
        monkeypatch.setitem(
            ALLOWED_DATASETS,
            dataset_id,
            replace(dataset, partitions=partitions),
        )


def _insert(instance):
    if isinstance(instance, ExternalQuestionCandidate):
        instance.stem_fingerprint = stem_fingerprint(instance.stem)
        instance.content_hash = external_candidate_content_hash(
            stem=instance.stem,
            options=instance.options,
            correct_labels=instance.correct_labels,
            explanation=instance.explanation,
            question_kind=instance.question_kind,
            language=instance.language,
            content_role=instance.content_role,
        )
    instance.save_base(force_insert=True)
    return instance


def _source_fixture(
    *,
    dataset_id: str,
    adapter: str,
    config: str,
    language: str,
    source_row_id: str,
    source_metadata: dict[str, Any],
    source_subject: str,
    source_year: str = "",
    stem: str | None = None,
    snapshot_overrides: dict[str, Any] | None = None,
) -> ExternalCandidateProvenance:
    fingerprint_seed = f"{dataset_id}:{config}:{source_row_id}"
    dataset = ALLOWED_DATASETS[dataset_id]
    partition = next(value for value in dataset.partitions if value.config == config)
    source_file_sha256 = (
        partition.expected_source_file_sha256
        or hashlib.sha256(f"{fingerprint_seed}:source".encode()).hexdigest()
    )
    normalized_file_sha256 = (
        partition.expected_normalized_file_sha256
        or hashlib.sha256(f"{fingerprint_seed}:normalized".encode()).hexdigest()
    )
    snapshot_values = _snapshot_values(
        dataset,
        partition,
        source_file_sha256=source_file_sha256,
        source_file_locator="https://example.org/pinned-source",
        normalized_file_sha256=normalized_file_sha256,
        normalization_method=partition.allowed_normalization_methods[0],
    )
    snapshot_values["adapter"] = adapter
    snapshot_values["language"] = language
    snapshot_values.update(snapshot_overrides or {})
    snapshot = _insert(ExternalDatasetSnapshot(**snapshot_values))
    question_stem = stem or f"Confidential source-classification fixture {fingerprint_seed}"
    is_learning_source = (
        partition.content_role == ExternalDatasetSnapshot.ContentRole.LEARNING_SOURCE
    )
    candidate = _insert(
        ExternalQuestionCandidate(
            content_role=partition.content_role,
            question_kind=(
                ExternalQuestionCandidate.QuestionKind.QA_PAIR
                if is_learning_source
                else ExternalQuestionCandidate.QuestionKind.SINGLE_BEST_ANSWER
            ),
            language=language,
            stem=question_stem,
            options=(
                []
                if is_learning_source
                else [
                    {"label": "A", "text": "Private distractor one"},
                    {"label": "B", "text": "Private distractor two"},
                    {"label": "C", "text": "Private distractor three"},
                    {"label": "D", "text": "Private keyed answer"},
                ]
            ),
            correct_labels=[] if is_learning_source else ["D"],
            explanation="Private learning answer" if is_learning_source else "",
            mapping_method="fixture",
        )
    )
    return _insert(
        ExternalCandidateProvenance(
            snapshot=snapshot,
            candidate=candidate,
            source_row_id=source_row_id,
            source_row_index=0,
            source_record_hash=hashlib.sha256(fingerprint_seed.encode()).hexdigest(),
            source_subject=source_subject,
            source_domain=source_subject,
            source_year=source_year,
            source_metadata=source_metadata,
        )
    )


@pytest.mark.parametrize(
    ("fixture", "expected"),
    [
        (
            {
                "dataset_id": "HPAI-BSC/CareQA",
                "adapter": "careqa",
                "config": "CareQA_en",
                "language": "en",
                "source_row_id": "careqa-row",
                "source_metadata": {"exam_id": 26},
                "source_subject": "Medicine",
                "source_year": "2024",
            },
            {
                "source_exam_family": "SPANISH_FSE",
                "source_exam_name": "Formación Sanitaria Especializada (FSE) 2024",
                "source_authority": "Ministerio de Sanidad (Spain)",
                "source_jurisdiction": "ES",
                "original_language": "es",
                "staged_language": "en",
                "translation_method": "GPT4_0314_SAMPLED_VALIDATION",
                "translation_model": "gpt-4-0314",
                "source_question_number": "26",
                "source_category": "Medicine",
                "cognitive_type": "UNSPECIFIED",
            },
        ),
        (
            {
                "dataset_id": "EleutherAI/headqa",
                "adapter": "headqa",
                "config": "en",
                "language": "en",
                "source_row_id": "headqa-row",
                "source_metadata": {"exam_name": "Cuaderno_2016_1_B", "qid": 17},
                "source_subject": "medicine",
                "source_year": "2016",
            },
            {
                "source_exam_family": "SPANISH_FSE",
                "source_exam_name": "Cuaderno_2016_1_B",
                "source_authority": "Ministerio de Sanidad (Spain)",
                "source_jurisdiction": "ES",
                "original_language": "es",
                "staged_language": "en",
                "translation_method": "DATASET_AUTHOR_TRANSLATION",
                "translation_model": "",
                "source_question_number": "17",
                "source_category": "medicine",
                "cognitive_type": "UNSPECIFIED",
            },
        ),
        (
            {
                "dataset_id": "ANR-MALADES/MediQAl",
                "adapter": "mediqal",
                "config": "mcqu",
                "language": "fr",
                "source_row_id": "mediqal-row",
                "source_metadata": {
                    "task": "QCU",
                    "question_type": "Reasoning",
                    "cc_question_number": None,
                },
                "source_subject": "Cardiology",
            },
            {
                "source_exam_family": "FRENCH_NATIONAL_MEDICAL",
                "source_exam_name": "MediQAl French national medical examination collection",
                "source_jurisdiction": "FR",
                "original_language": "fr",
                "staged_language": "fr",
                "translation_method": "NONE",
                "translation_model": "",
                "source_question_number": "",
                "source_category": "Cardiology",
                "cognitive_type": "REASONING",
            },
        ),
        (
            {
                "dataset_id": "abachaa/MedQuAD",
                "adapter": "medquad",
                "config": "canonical-xml",
                "language": "en",
                "source_row_id": "medquad-qid-1",
                "source_metadata": {"document_source": "National Cancer Institute"},
                "source_subject": "",
            },
            {
                "source_exam_family": "CONSUMER_HEALTH_QA",
                "source_exam_name": "MedQuAD consumer-health question-answer collection",
                "source_authority": "National Cancer Institute",
                "source_jurisdiction": "US",
                "original_language": "en",
                "staged_language": "en",
                "translation_method": "NONE",
                "translation_model": "",
                "source_question_number": "medquad-qid-1",
                "source_category": "",
                "cognitive_type": "UNSPECIFIED",
            },
        ),
    ],
)
def test_v1_classifies_supported_sources_into_typed_non_neetpg_projection(fixture, expected):
    provenance = _source_fixture(**fixture)

    result = classify_external_candidate_provenance()

    assert result["created"] == 1
    classification = ExternalCandidateClassification.objects.get(provenance=provenance)
    for field_name, value in expected.items():
        assert getattr(classification, field_name) == value
    assert classification.classification_version == CLASSIFICATION_VERSION
    assert classification.classification_method == "PINNED_SOURCE_RULES"
    assert classification.modality == "TEXT_ONLY"
    assert classification.neetpg_relationship == "NOT_NEETPG_SOURCE"
    assert classification.neetpg_relationship_basis == "PINNED_SOURCE_DOCUMENTATION"
    assert classification.neetpg_occurrence_status == "NO_PUBLIC_OCCURRENCE_CLAIM"
    assert len(classification.payload_fingerprint) == 64


@pytest.mark.parametrize(
    "snapshot_overrides",
    [
        {"revision": "0" * 40},
        {"config": "unreviewed-config"},
        {"split": "unreviewed-split"},
        {"adapter": "unreviewed-adapter"},
        {"adapter_version": "unreviewed-adapter-v0"},
        {"language": "es"},
        {"manifest_hash": "4" * 64},
        {"dataset_card_license_assertion": "Unreviewed source assertion."},
        {
            "content_role": ExternalDatasetSnapshot.ContentRole.LEARNING_SOURCE,
        },
        {"expected_rows": 2},
        {"normalization_method": "unreviewed-normalization-v0"},
        {"source_file_sha256": "1" * 64},
        {"normalized_file_sha256": "2" * 64},
        {"admission_report": {"unreviewed": True}},
    ],
)
def test_classifier_rejects_every_mismatched_pinned_partition_contract(
    snapshot_overrides,
):
    _source_fixture(
        dataset_id="HPAI-BSC/CareQA",
        adapter="careqa",
        config="CareQA_en",
        language="en",
        source_row_id="careqa-contract-mismatch",
        source_metadata={"exam_id": 92},
        source_subject="Medicine",
        source_year="2024",
        snapshot_overrides=snapshot_overrides,
    )

    result = classify_external_candidate_provenance(batch_size=1)

    assert result["blocked"] is True
    assert result["supported"] == 0
    assert result["source_contract_mismatches"] == 1
    assert result["created"] == 0
    assert ExternalCandidateClassification.objects.count() == 0


def test_classifier_checks_actual_admitted_rows_not_only_stored_expected_rows(
    monkeypatch,
):
    provenance = _source_fixture(
        dataset_id="HPAI-BSC/CareQA",
        adapter="careqa",
        config="CareQA_en",
        language="en",
        source_row_id="careqa-incomplete-admission",
        source_metadata={"exam_id": 95},
        source_subject="Medicine",
        source_year="2024",
    )
    dataset = ALLOWED_DATASETS["HPAI-BSC/CareQA"]
    partition = replace(dataset.partitions[0], expected_rows=2)
    monkeypatch.setitem(
        ALLOWED_DATASETS,
        dataset.dataset_id,
        replace(dataset, partitions=(partition,)),
    )
    canonical_snapshot = _snapshot_values(dataset, partition)
    provenance.snapshot.expected_rows = 2
    provenance.snapshot.manifest_hash = canonical_snapshot["manifest_hash"]
    provenance.snapshot.save_base(update_fields=("expected_rows", "manifest_hash"))

    result = classify_external_candidate_provenance(batch_size=1)

    assert result["blocked"] is True
    assert result["source_contract_mismatches"] == 1
    assert result["created"] == 0
    assert ExternalCandidateClassification.objects.count() == 0


def test_classifier_rejects_incoherent_allowlisted_admission_evidence(monkeypatch):
    dataset = ALLOWED_DATASETS["HPAI-BSC/CareQA"]
    admission_report = {
        "source_rows_observed": 3,
        "admitted_rows": 2,
        "excluded_rows": 1,
        "exclusion_reason": "Fixture-only exclusion rule.",
        "exclusion_manifest_sha256": "3" * 64,
        "exclusion_manifest_locator": "repo://fixture/exclusions.jsonl",
    }
    partition = replace(dataset.partitions[0], admission_report=admission_report)
    monkeypatch.setitem(
        ALLOWED_DATASETS,
        dataset.dataset_id,
        replace(dataset, partitions=(partition,)),
    )
    _source_fixture(
        dataset_id="HPAI-BSC/CareQA",
        adapter="careqa",
        config="CareQA_en",
        language="en",
        source_row_id="careqa-incoherent-admission-report",
        source_metadata={"exam_id": 96},
        source_subject="Medicine",
        source_year="2024",
    )

    result = classify_external_candidate_provenance(batch_size=1)

    assert result["blocked"] is True
    assert result["source_contract_mismatches"] == 1
    assert result["created"] == 0
    assert ExternalCandidateClassification.objects.count() == 0


def test_classifier_does_not_apply_pinned_rules_to_an_unsupported_dataset():
    provenance = _source_fixture(
        dataset_id="HPAI-BSC/CareQA",
        adapter="careqa",
        config="CareQA_en",
        language="en",
        source_row_id="unsupported-source",
        source_metadata={"exam_id": 93},
        source_subject="Medicine",
        source_year="2024",
    )
    provenance.snapshot.dataset_id = "unreviewed/example"
    provenance.snapshot.save_base(update_fields=("dataset_id",))

    result = classify_external_candidate_provenance(batch_size=1)

    assert result["blocked"] is False
    assert result["unsupported"] == 1
    assert result["supported"] == 0
    assert result["source_contract_mismatches"] == 0
    assert result["created"] == 0
    assert ExternalCandidateClassification.objects.count() == 0


def test_classifier_is_dry_run_safe_and_idempotent():
    _source_fixture(
        dataset_id="HPAI-BSC/CareQA",
        adapter="careqa",
        config="CareQA_en",
        language="en",
        source_row_id="careqa-idempotent",
        source_metadata={"exam_id": 91},
        source_subject="Medicine",
        source_year="2023",
    )

    dry_run = classify_external_candidate_provenance(dry_run=True, batch_size=1)
    assert dry_run["would_create"] == 1
    assert dry_run["created"] == 0
    assert ExternalCandidateClassification.objects.count() == 0

    first = classify_external_candidate_provenance(batch_size=1)
    classification = ExternalCandidateClassification.objects.get()
    fingerprint = classification.payload_fingerprint
    second = classify_external_candidate_provenance(batch_size=1)

    assert first["created"] == 1
    assert second["created"] == 0
    assert second["existing"] == 1
    assert second["would_create"] == 0
    assert ExternalCandidateClassification.objects.count() == 1
    assert ExternalCandidateClassification.objects.get().payload_fingerprint == fingerprint


@pytest.mark.postgresql
@pytest.mark.django_db(transaction=True)
def test_concurrent_classifier_runs_are_safely_idempotent():
    _source_fixture(
        dataset_id="HPAI-BSC/CareQA",
        adapter="careqa",
        config="CareQA_en",
        language="en",
        source_row_id="careqa-concurrent",
        source_metadata={"exam_id": 94},
        source_subject="Medicine",
        source_year="2024",
    )

    def classify_on_independent_connection() -> dict[str, Any]:
        close_old_connections()
        try:
            return classify_external_candidate_provenance(batch_size=1)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: classify_on_independent_connection(), range(2)))

    assert sorted(result["created"] for result in results) == [0, 1]
    assert sorted(result["existing"] for result in results) == [0, 1]
    assert all(result["conflicts"] == 0 for result in results)
    assert ExternalCandidateClassification.objects.count() == 1


def test_source_metadata_drift_blocks_entire_append_without_mutating_history():
    provenance = _source_fixture(
        dataset_id="HPAI-BSC/CareQA",
        adapter="careqa",
        config="CareQA_en",
        language="en",
        source_row_id="careqa-drift",
        source_metadata={"exam_id": 101},
        source_subject="Medicine",
        source_year="2024",
    )
    classify_external_candidate_provenance()
    original = ExternalCandidateClassification.objects.get()
    original_fingerprint = original.payload_fingerprint
    _source_fixture(
        dataset_id="ANR-MALADES/MediQAl",
        adapter="mediqal",
        config="mcqu",
        language="fr",
        source_row_id="mediqal-pending",
        source_metadata={
            "task": "QCU",
            "question_type": "Understanding",
            "cc_question_number": None,
        },
        source_subject="Neurology",
    )

    provenance.source_metadata = {"exam_id": 102}
    provenance.save_base(update_fields=("source_metadata",))
    result = classify_external_candidate_provenance()

    assert result["blocked"] is True
    assert result["conflicts"] == 1
    assert result["would_create"] == 1
    assert result["created"] == 0
    assert ExternalCandidateClassification.objects.count() == 1
    assert ExternalCandidateClassification.objects.get().payload_fingerprint == original_fingerprint


def test_classification_model_and_public_orm_are_append_only():
    provenance = _source_fixture(
        dataset_id="EleutherAI/headqa",
        adapter="headqa",
        config="en",
        language="en",
        source_row_id="headqa-immutable",
        source_metadata={"exam_name": "Cuaderno_2017", "qid": 8},
        source_subject="medicine",
        source_year="2017",
    )
    classify_external_candidate_provenance()
    classification = ExternalCandidateClassification.objects.get(provenance=provenance)

    classification.source_exam_name = "Forbidden rewrite"
    with pytest.raises(ValidationError, match="classification service"):
        classification.save()
    with pytest.raises(ValidationError, match="append-only"):
        classification.delete()
    with pytest.raises(ValidationError, match="explicit service workflow"):
        ExternalCandidateClassification.objects.filter(pk=classification.pk).update(
            source_exam_name="Forbidden bulk rewrite"
        )
    with pytest.raises(ValidationError, match="explicit service workflow"):
        ExternalCandidateClassification.objects.filter(pk=classification.pk).delete()
    with pytest.raises(ValidationError, match="explicit service workflow"):
        ExternalCandidateClassification.objects.create(provenance=provenance)


@pytest.mark.postgresql
def test_only_an_authoritative_official_release_can_claim_exact_neetpg_occurrence():
    provenance = _source_fixture(
        dataset_id="HPAI-BSC/CareQA",
        adapter="careqa",
        config="CareQA_en",
        language="en",
        source_row_id="careqa-occurrence-coherence",
        source_metadata={"exam_id": 107},
        source_subject="Medicine",
        source_year="2024",
    )
    classify_external_candidate_provenance()
    classification = ExternalCandidateClassification.objects.get(provenance=provenance)

    classification.neetpg_relationship = (
        ExternalCandidateClassification.NeetPgRelationship.LICENSED_NEETPG_SOURCE
    )
    classification.neetpg_relationship_basis = (
        ExternalCandidateClassification.RelationshipBasis.AUTHORITATIVE_OFFICIAL_RELEASE
    )
    classification.neetpg_occurrence_status = (
        ExternalCandidateClassification.NeetPgOccurrenceStatus.AUTHORITATIVE_EXACT_OCCURRENCE
    )
    with pytest.raises(ValidationError, match="Only an authoritative official NBEMS release"):
        classification.clean()

    with pytest.raises(IntegrityError), transaction.atomic():
        models.QuerySet(model=ExternalCandidateClassification).filter(pk=classification.pk).update(
            neetpg_relationship=(
                ExternalCandidateClassification.NeetPgRelationship.LICENSED_NEETPG_SOURCE
            ),
            neetpg_relationship_basis=(
                ExternalCandidateClassification.RelationshipBasis.AUTHORITATIVE_OFFICIAL_RELEASE
            ),
            neetpg_occurrence_status=(
                ExternalCandidateClassification.NeetPgOccurrenceStatus.AUTHORITATIVE_EXACT_OCCURRENCE
            ),
        )


def test_command_and_report_emit_aggregates_without_question_text_or_answer_keys():
    secret_stem = "NEVER-EMIT-CONFIDENTIAL-STEM-8821"
    _source_fixture(
        dataset_id="HPAI-BSC/CareQA",
        adapter="careqa",
        config="CareQA_en",
        language="en",
        source_row_id="careqa-safe-output",
        source_metadata={"exam_id": 53},
        source_subject="Medicine",
        source_year="2024",
        stem=secret_stem,
    )
    command_stdout = io.StringIO()
    call_command(
        "classify_external_candidates",
        "--batch-size",
        "1",
        stdout=command_stdout,
        verbosity=0,
    )
    command_rendered = command_stdout.getvalue()
    command_payload = json.loads(command_rendered)

    assert command_payload["created"] == 1
    assert command_payload["contains_question_text"] is False
    assert command_payload["contains_answer_keys"] is False
    assert secret_stem not in command_rendered
    assert "Private keyed answer" not in command_rendered
    assert "correct_labels" not in command_rendered

    report_stdout = io.StringIO()
    call_command("report_external_candidates", stdout=report_stdout, verbosity=0)
    report_rendered = report_stdout.getvalue()
    report = json.loads(report_rendered)
    coverage = report["source_classification_coverage"]

    assert report["answer_key_coverage"] == {
        "assessment_candidates": 1,
        "with_answer_key": 1,
        "missing_answer_key": 0,
        "exactly_one_answer_label": 1,
        "coverage_percent": 100.0,
    }
    assert coverage["classified_provenance_count"] == 1
    assert coverage["not_neetpg_source_count"] == 1
    assert coverage["authoritative_neetpg_occurrence_count"] == 0
    assert coverage["groups"] == [
        {
            "provenance__snapshot__dataset_id": "HPAI-BSC/CareQA",
            "source_exam_family": "SPANISH_FSE",
            "provenance__source_year": "2024",
            "cognitive_type": "UNSPECIFIED",
            "translation_method": "GPT4_0314_SAMPLED_VALIDATION",
            "neetpg_relationship": "NOT_NEETPG_SOURCE",
            "neetpg_occurrence_status": "NO_PUBLIC_OCCURRENCE_CLAIM",
            "classification_count": 1,
            "provenance_count": 1,
        }
    ]
    assert secret_stem not in report_rendered
    assert "Private keyed answer" not in report_rendered
    assert "correct_labels" not in report_rendered
