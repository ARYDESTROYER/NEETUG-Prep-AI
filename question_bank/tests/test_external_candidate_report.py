from __future__ import annotations

import hashlib
import io
import json
from typing import Any

import pytest
from django.core.management import call_command

from curriculum.models import Concept, Subject
from question_bank.models import (
    ExternalCandidateProvenance,
    ExternalDatasetSnapshot,
    ExternalQuestionCandidate,
    external_candidate_content_hash,
    stem_fingerprint,
)

pytestmark = pytest.mark.django_db


def _privileged_fixture_insert(instance):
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


def _snapshot(*, split: str, expected_rows: int) -> ExternalDatasetSnapshot:
    return _privileged_fixture_insert(
        ExternalDatasetSnapshot(
            dataset_id="fixture/report-safe-aggregates",
            revision="a" * 40,
            config="en",
            split=split,
            dataset_url="https://example.org/dataset/revision",
            dataset_card_url="https://example.org/dataset",
            dataset_card_license_name="Fixture assertion",
            dataset_card_license_assertion="Unreviewed fixture assertion.",
            adapter="fixture",
            adapter_version="report-v1",
            language="en",
            content_role=ExternalDatasetSnapshot.ContentRole.ASSESSMENT_CANDIDATE,
            manifest_hash=hashlib.sha256(split.encode()).hexdigest(),
            expected_rows=expected_rows,
            source_file_sha256=hashlib.sha256(f"source-{split}".encode()).hexdigest(),
            source_file_locator=f"https://example.org/{split}.json",
            normalized_file_sha256=hashlib.sha256(f"normalized-{split}".encode()).hexdigest(),
            normalization_method="identity-json-v1",
        )
    )


def _candidate(
    *,
    stem: str,
    options: list[str],
    correct_label: str,
    explanation: str = "",
    subject: Subject | None = None,
    domain: Any = None,
) -> ExternalQuestionCandidate:
    return _privileged_fixture_insert(
        ExternalQuestionCandidate(
            content_role=ExternalDatasetSnapshot.ContentRole.ASSESSMENT_CANDIDATE,
            question_kind=ExternalQuestionCandidate.QuestionKind.SINGLE_BEST_ANSWER,
            language="en",
            stem=stem,
            options=[
                {"label": chr(ord("A") + index), "text": text} for index, text in enumerate(options)
            ],
            correct_labels=[correct_label],
            explanation=explanation,
            mapped_subject=subject,
            mapped_domain=domain,
            mapping_status=ExternalQuestionCandidate.MappingStatus.PARTIAL,
            mapping_method="fixture",
        )
    )


def _provenance(
    *,
    snapshot: ExternalDatasetSnapshot,
    candidate: ExternalQuestionCandidate,
    index: int,
    source_year: str,
) -> None:
    _privileged_fixture_insert(
        ExternalCandidateProvenance(
            snapshot=snapshot,
            candidate=candidate,
            source_row_id=f"{snapshot.split}-{index}",
            source_row_index=index,
            source_record_hash=hashlib.sha256(
                f"{snapshot.split}-{index}-{candidate.pk}".encode()
            ).hexdigest(),
            source_year=source_year,
        )
    )


def _render_report() -> tuple[str, dict[str, Any]]:
    stdout = io.StringIO()
    call_command("report_external_candidates", stdout=stdout, verbosity=0)
    rendered = stdout.getvalue()
    return rendered, json.loads(rendered)


def test_report_emits_deterministic_safe_quality_and_provenance_aggregates(
    seeded_curriculum,
):
    subject = Subject.objects.get(code="pharmacology")
    domain = Concept.objects.filter(topic__subject=subject).select_related("topic__domain").first()
    assert domain is not None
    pharmacology_domain = domain.topic.domain

    train = _snapshot(split="train", expected_rows=2)
    test = _snapshot(split="test", expected_rows=3)

    first = _candidate(
        stem="Confidential same-stem fixture",
        options=["Private alpha", "Private beta", "Private gamma", "Private delta"],
        correct_label="A",
        explanation="Private reviewed explanation",
        subject=subject,
        domain=pharmacology_domain,
    )
    second = _candidate(
        stem="  CONFIDENTIAL  same-stem fixture  ",
        options=["Private repeat", " private repeat ", "Private other", ""],
        correct_label="A",
        subject=subject,
    )
    third = _candidate(
        stem="Confidential different fixture one",
        options=[
            "Private duplicate",
            " private duplicate ",
            "Private keyed",
            "Private four",
            "Private five",
        ],
        correct_label="C",
    )
    fourth = _candidate(
        stem="Confidential different fixture two",
        options=[
            "Private one",
            "Private two",
            "Private three",
            "Private four unique",
            "Private five unique",
        ],
        correct_label="D",
        explanation="   ",
    )

    _provenance(snapshot=train, candidate=first, index=0, source_year="2024")
    _provenance(snapshot=train, candidate=second, index=1, source_year="")
    _provenance(snapshot=test, candidate=first, index=0, source_year="")
    _provenance(snapshot=test, candidate=third, index=1, source_year="2025")
    _provenance(snapshot=test, candidate=fourth, index=2, source_year="   ")

    rendered, report = _render_report()
    second_rendered, second_report = _render_report()
    assert rendered == second_rendered
    assert report == second_report

    snapshot_manifest_hashes = {row["split"]: row["manifest_hash"] for row in report["snapshots"]}
    assert snapshot_manifest_hashes == {
        "test": hashlib.sha256(b"test").hexdigest(),
        "train": hashlib.sha256(b"train").hexdigest(),
    }
    assert {row["dataset_id"] for row in report["blocked_sources"]} == {
        "openlifescienceai/medmcqa",
        "jind11/MedQA",
        "actual-or-recalled-neet-pg-content",
        "collegedunia/neet-pg-question-paper-collection",
        "prepp/neet-pg-2025-memory-based-paper-pair",
    }
    assert all(row["question_text_stored"] is False for row in report["blocked_sources"])
    collegedunia = next(
        row
        for row in report["blocked_sources"]
        if row["dataset_id"] == "collegedunia/neet-pg-question-paper-collection"
    )
    assert collegedunia["landing_url"] == ("https://collegedunia.com/exams/neet-pg/question-paper")
    assert collegedunia["usage_policy_url"] == ("https://collegedunia.com/website-usage-policy")
    assert collegedunia["audit_date"] == "2026-07-13"
    assert len(collegedunia["reviewed_pdf_urls"]) == 17
    assert collegedunia["answer_keys_stored"] is False
    assert collegedunia["network_fetch_permitted"] is False
    prepp = next(
        row
        for row in report["blocked_sources"]
        if row["dataset_id"] == "prepp/neet-pg-2025-memory-based-paper-pair"
    )
    assert prepp["audit_date"] == "2026-07-18"
    assert prepp["declared_question_count"] == 200
    assert prepp["source_classification"] == "MEMORY_BASED_RECALLED_NEET_PG_CONTENT"
    assert [(row["page_count"], row["byte_count"]) for row in prepp["artifacts"]] == [
        (80, 2_531_625),
        (8, 543_234),
    ]
    assert prepp["answer_keys_stored"] is False
    assert prepp["images_stored"] is False
    assert prepp["network_fetch_permitted"] is False
    assert prepp["learner_serving_permitted"] is False
    assert "/Users/" not in rendered

    quality = report["candidate_shape_quality"]
    assert quality == {
        "candidate_count": 4,
        "option_count_distribution": [
            {"option_count": 4, "candidate_count": 2},
            {"option_count": 5, "candidate_count": 2},
        ],
        "blank_option_candidates": 1,
        "normalized_duplicate_option_candidates": 2,
        "keyed_duplicate_option_candidates": 1,
        "explanation_availability": {
            "available_candidates": 1,
            "missing_candidates": 3,
            "coverage_percent": 25.0,
        },
    }

    source_year = report["source_year_completeness"]
    assert source_year["provenance_count"] == 5
    assert source_year["with_source_year"] == 2
    assert source_year["missing_source_year"] == 3
    assert source_year["coverage_percent"] == 40.0
    assert [row["split"] for row in source_year["by_snapshot"]] == ["test", "train"]

    assert report["exact_duplicate_provenance"] == {
        "candidate_groups": 1,
        "provenance_observations": 2,
        "extra_provenance_observations": 1,
        "cross_snapshot_groups": 1,
        "cross_split_groups": 1,
        "cross_dataset_groups": 0,
        "maximum_observations_per_candidate": 2,
    }
    assert report["same_stem_divergent_signature_clusters"] == {
        "cluster_count": 1,
        "candidate_count": 2,
        "provenance_observations": 3,
        "extra_candidates_over_one_per_cluster": 1,
        "maximum_candidates_per_cluster": 2,
    }

    coverage = report["taxonomy_coverage"]
    assert coverage["subjects"]["mapped_candidates"] == 2
    assert coverage["subjects"]["unmapped_candidates"] == 2
    assert coverage["subjects"]["distinct_mapped_nodes"] == 1
    assert coverage["subjects"]["current_active_covered_nodes"] == 1
    assert coverage["domains"]["mapped_candidates"] == 1
    assert coverage["domains"]["unmapped_candidates"] == 3
    assert coverage["domains"]["distinct_mapped_nodes"] == 1
    assert coverage["domains"]["current_active_covered_nodes"] == 1
    assert coverage["hierarchy"] == {
        "subject_and_domain_mapped_candidates": 1,
        "subject_without_domain_candidates": 1,
        "domain_without_subject_candidates": 0,
    }

    assert report["contains_question_text"] is False
    for confidential_text in (
        "Confidential same-stem fixture",
        "Private alpha",
        "Private repeat",
        "Private reviewed explanation",
    ):
        assert confidential_text not in rendered


def test_empty_report_has_zero_safe_quality_totals(db):
    _, report = _render_report()

    assert report["candidate_shape_quality"] == {
        "candidate_count": 0,
        "option_count_distribution": [],
        "blank_option_candidates": 0,
        "normalized_duplicate_option_candidates": 0,
        "keyed_duplicate_option_candidates": 0,
        "explanation_availability": {
            "available_candidates": 0,
            "missing_candidates": 0,
            "coverage_percent": 0.0,
        },
    }
    assert report["source_year_completeness"] == {
        "provenance_count": 0,
        "with_source_year": 0,
        "missing_source_year": 0,
        "coverage_percent": 0.0,
        "by_snapshot": [],
    }
    assert report["exact_duplicate_provenance"]["candidate_groups"] == 0
    assert report["same_stem_divergent_signature_clusters"]["cluster_count"] == 0
