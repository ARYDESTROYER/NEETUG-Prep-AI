from __future__ import annotations

import json
from collections import Counter, defaultdict
from collections.abc import Mapping
from typing import Any

from django.core.management.base import BaseCommand
from django.db.models import Count

from curriculum.models import Domain, Subject
from question_bank.models import (
    ExternalCandidateAdaptation,
    ExternalCandidateAdaptationDecision,
    ExternalCandidateClassification,
    ExternalCandidateProvenance,
    ExternalDatasetRightsDecision,
    ExternalDatasetSnapshot,
    ExternalQuestionCandidate,
    ItemVersion,
    normalize_stem,
)
from question_bank.services.external_candidates import blocked_dataset_manifests
from question_bank.services.external_classification import CLASSIFICATION_VERSION


def _percentage(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return round((numerator / denominator) * 100, 2)


def _candidate_shape_quality() -> dict[str, Any]:
    option_counts: Counter[int] = Counter()
    blank_option_candidates = 0
    normalized_duplicate_option_candidates = 0
    keyed_duplicate_option_candidates = 0
    explanation_available_candidates = 0
    candidate_count = 0

    rows = ExternalQuestionCandidate.objects.values(
        "options",
        "correct_labels",
        "explanation",
    ).iterator(chunk_size=2_000)
    for row in rows:
        candidate_count += 1
        options = row["options"] if isinstance(row["options"], list) else []
        option_counts[len(options)] += 1

        normalized_options: list[tuple[str, str]] = []
        for option in options:
            if not isinstance(option, Mapping):
                normalized_options.append(("", ""))
                continue
            label = str(option.get("label", "")).strip().upper()
            normalized_text = normalize_stem(str(option.get("text", "")))
            normalized_options.append((label, normalized_text))

        if any(not text for _, text in normalized_options):
            blank_option_candidates += 1

        text_counts = Counter(text for _, text in normalized_options)
        duplicate_texts = {text for text, count in text_counts.items() if count > 1}
        if duplicate_texts:
            normalized_duplicate_option_candidates += 1
            correct_labels = (
                {
                    str(label).strip().upper()
                    for label in row["correct_labels"]
                    if isinstance(label, str)
                }
                if isinstance(row["correct_labels"], list)
                else set()
            )
            if any(
                label in correct_labels and text in duplicate_texts
                for label, text in normalized_options
            ):
                keyed_duplicate_option_candidates += 1

        if normalize_stem(str(row["explanation"] or "")):
            explanation_available_candidates += 1

    explanation_missing_candidates = candidate_count - explanation_available_candidates
    return {
        "candidate_count": candidate_count,
        "option_count_distribution": [
            {"option_count": option_count, "candidate_count": count}
            for option_count, count in sorted(option_counts.items())
        ],
        "blank_option_candidates": blank_option_candidates,
        "normalized_duplicate_option_candidates": normalized_duplicate_option_candidates,
        "keyed_duplicate_option_candidates": keyed_duplicate_option_candidates,
        "explanation_availability": {
            "available_candidates": explanation_available_candidates,
            "missing_candidates": explanation_missing_candidates,
            "coverage_percent": _percentage(
                explanation_available_candidates,
                candidate_count,
            ),
        },
    }


def _answer_key_coverage() -> dict[str, int | float]:
    assessment_count = 0
    with_answer_key = 0
    exactly_one_label = 0
    rows = ExternalQuestionCandidate.objects.filter(
        content_role=ExternalDatasetSnapshot.ContentRole.ASSESSMENT_CANDIDATE
    ).values_list("correct_labels", flat=True)
    for labels in rows.iterator(chunk_size=2_000):
        assessment_count += 1
        normalized_labels = (
            [label for label in labels if isinstance(label, str) and label.strip()]
            if isinstance(labels, list)
            else []
        )
        if normalized_labels:
            with_answer_key += 1
        if len(normalized_labels) == 1:
            exactly_one_label += 1
    return {
        "assessment_candidates": assessment_count,
        "with_answer_key": with_answer_key,
        "missing_answer_key": assessment_count - with_answer_key,
        "exactly_one_answer_label": exactly_one_label,
        "coverage_percent": _percentage(with_answer_key, assessment_count),
    }


def _classification_coverage() -> dict[str, Any]:
    provenance_count = ExternalCandidateProvenance.objects.count()
    classifications = ExternalCandidateClassification.objects.filter(
        classification_version=CLASSIFICATION_VERSION
    )
    classified_provenance_count = classifications.values("provenance_id").distinct().count()
    authoritative_occurrence_count = classifications.filter(
        neetpg_occurrence_status=(
            ExternalCandidateClassification.NeetPgOccurrenceStatus.AUTHORITATIVE_EXACT_OCCURRENCE
        )
    ).count()
    grouped = list(
        classifications.values(
            "provenance__snapshot__dataset_id",
            "source_exam_family",
            "provenance__source_year",
            "cognitive_type",
            "translation_method",
            "neetpg_relationship",
            "neetpg_occurrence_status",
        )
        .annotate(
            classification_count=Count("id"),
            provenance_count=Count("provenance_id", distinct=True),
        )
        .order_by(
            "provenance__snapshot__dataset_id",
            "source_exam_family",
            "provenance__source_year",
            "cognitive_type",
            "translation_method",
            "neetpg_relationship",
            "neetpg_occurrence_status",
        )
    )
    return {
        "classification_version": CLASSIFICATION_VERSION,
        "provenance_count": provenance_count,
        "classified_provenance_count": classified_provenance_count,
        "unclassified_provenance_count": provenance_count - classified_provenance_count,
        "coverage_percent": _percentage(classified_provenance_count, provenance_count),
        "source_question_number_present": classifications.exclude(
            source_question_number=""
        ).count(),
        "source_category_present": classifications.exclude(source_category="").count(),
        "not_neetpg_source_count": classifications.filter(
            neetpg_relationship=(
                ExternalCandidateClassification.NeetPgRelationship.NOT_NEETPG_SOURCE
            )
        ).count(),
        "authoritative_neetpg_occurrence_count": authoritative_occurrence_count,
        "groups": grouped,
    }


def _source_year_completeness() -> dict[str, Any]:
    snapshot_counts: dict[tuple[str, str, str, str], dict[str, int]] = defaultdict(
        lambda: {"provenance_count": 0, "with_source_year": 0}
    )
    rows = ExternalCandidateProvenance.objects.values_list(
        "snapshot__dataset_id",
        "snapshot__revision",
        "snapshot__config",
        "snapshot__split",
        "source_year",
    ).iterator(chunk_size=4_000)
    for dataset_id, revision, config, split, source_year in rows:
        identity = (dataset_id, revision, config, split)
        snapshot_counts[identity]["provenance_count"] += 1
        if str(source_year or "").strip():
            snapshot_counts[identity]["with_source_year"] += 1

    by_snapshot: list[dict[str, Any]] = []
    total = 0
    with_source_year = 0
    for identity in sorted(snapshot_counts):
        counts = snapshot_counts[identity]
        snapshot_total = counts["provenance_count"]
        snapshot_with_year = counts["with_source_year"]
        total += snapshot_total
        with_source_year += snapshot_with_year
        by_snapshot.append(
            {
                "dataset_id": identity[0],
                "revision": identity[1],
                "config": identity[2],
                "split": identity[3],
                "provenance_count": snapshot_total,
                "with_source_year": snapshot_with_year,
                "missing_source_year": snapshot_total - snapshot_with_year,
                "coverage_percent": _percentage(snapshot_with_year, snapshot_total),
            }
        )

    return {
        "provenance_count": total,
        "with_source_year": with_source_year,
        "missing_source_year": total - with_source_year,
        "coverage_percent": _percentage(with_source_year, total),
        "by_snapshot": by_snapshot,
    }


def _exact_duplicate_provenance() -> dict[str, int]:
    duplicate_groups = list(
        ExternalQuestionCandidate.objects.values("id")
        .annotate(
            provenance_observations=Count("provenances", distinct=True),
            snapshot_count=Count("provenances__snapshot", distinct=True),
            split_count=Count("provenances__snapshot__split", distinct=True),
            dataset_count=Count("provenances__snapshot__dataset_id", distinct=True),
        )
        .filter(provenance_observations__gt=1)
        .order_by("id")
    )
    observation_count = sum(row["provenance_observations"] for row in duplicate_groups)
    return {
        "candidate_groups": len(duplicate_groups),
        "provenance_observations": observation_count,
        "extra_provenance_observations": observation_count - len(duplicate_groups),
        "cross_snapshot_groups": sum(row["snapshot_count"] > 1 for row in duplicate_groups),
        "cross_split_groups": sum(row["split_count"] > 1 for row in duplicate_groups),
        "cross_dataset_groups": sum(row["dataset_count"] > 1 for row in duplicate_groups),
        "maximum_observations_per_candidate": max(
            (row["provenance_observations"] for row in duplicate_groups),
            default=0,
        ),
    }


def _same_stem_divergent_signature_clusters() -> dict[str, int]:
    clusters = list(
        ExternalQuestionCandidate.objects.values("stem_fingerprint")
        .annotate(
            candidate_count=Count("id", distinct=True),
            signature_count=Count("content_hash", distinct=True),
            provenance_count=Count("provenances"),
        )
        .filter(signature_count__gt=1)
        .order_by("stem_fingerprint")
    )
    candidate_count = sum(row["candidate_count"] for row in clusters)
    return {
        "cluster_count": len(clusters),
        "candidate_count": candidate_count,
        "provenance_observations": sum(row["provenance_count"] for row in clusters),
        "extra_candidates_over_one_per_cluster": candidate_count - len(clusters),
        "maximum_candidates_per_cluster": max(
            (row["candidate_count"] for row in clusters),
            default=0,
        ),
    }


def _taxonomy_coverage(candidate_count: int) -> dict[str, Any]:
    candidates = ExternalQuestionCandidate.objects
    subject_mapped = candidates.filter(mapped_subject__isnull=False).count()
    domain_mapped = candidates.filter(mapped_domain__isnull=False).count()

    current_subjects = Subject.objects.filter(
        exam_family__code="neet-pg",
        exam_family__is_current=True,
        is_current=True,
        is_active=True,
    )
    current_domains = Domain.objects.filter(
        subject__exam_family__code="neet-pg",
        subject__exam_family__is_current=True,
        subject__is_current=True,
        subject__is_active=True,
        is_current=True,
        is_active=True,
    )
    available_subjects = current_subjects.count()
    available_domains = current_domains.count()
    covered_subjects = (
        current_subjects.filter(external_question_candidates__isnull=False).distinct().count()
    )
    covered_domains = (
        current_domains.filter(external_question_candidates__isnull=False).distinct().count()
    )

    return {
        "subjects": {
            "mapped_candidates": subject_mapped,
            "unmapped_candidates": candidate_count - subject_mapped,
            "distinct_mapped_nodes": candidates.exclude(mapped_subject__isnull=True)
            .values("mapped_subject_id")
            .distinct()
            .count(),
            "current_active_nodes": available_subjects,
            "current_active_covered_nodes": covered_subjects,
            "current_active_uncovered_nodes": available_subjects - covered_subjects,
            "current_active_coverage_percent": _percentage(
                covered_subjects,
                available_subjects,
            ),
        },
        "domains": {
            "mapped_candidates": domain_mapped,
            "unmapped_candidates": candidate_count - domain_mapped,
            "distinct_mapped_nodes": candidates.exclude(mapped_domain__isnull=True)
            .values("mapped_domain_id")
            .distinct()
            .count(),
            "current_active_nodes": available_domains,
            "current_active_covered_nodes": covered_domains,
            "current_active_uncovered_nodes": available_domains - covered_domains,
            "current_active_coverage_percent": _percentage(
                covered_domains,
                available_domains,
            ),
        },
        "hierarchy": {
            "subject_and_domain_mapped_candidates": candidates.filter(
                mapped_subject__isnull=False,
                mapped_domain__isnull=False,
            ).count(),
            "subject_without_domain_candidates": candidates.filter(
                mapped_subject__isnull=False,
                mapped_domain__isnull=True,
            ).count(),
            "domain_without_subject_candidates": candidates.filter(
                mapped_subject__isnull=True,
                mapped_domain__isnull=False,
            ).count(),
        },
    }


class Command(BaseCommand):
    help = "Report safe aggregate external-candidate counts without emitting question text or keys."

    def handle(self, *args, **options):
        shape_quality = _candidate_shape_quality()
        candidate_count = shape_quality["candidate_count"]
        snapshot_query: Any = ExternalDatasetSnapshot.objects.annotate(
            provenance_count=Count("candidate_provenances"),
            candidate_count=Count("candidate_provenances__candidate", distinct=True),
        )
        snapshots = list(
            snapshot_query.order_by("dataset_id", "revision", "config", "split").values(
                "id",
                "dataset_id",
                "revision",
                "config",
                "split",
                "content_role",
                "manifest_hash",
                "expected_rows",
                "rights_status",
                "dataset_card_license_name",
                "source_file_sha256",
                "source_file_locator",
                "normalized_file_sha256",
                "normalization_method",
                "admission_report",
                "provenance_count",
                "candidate_count",
            )
        )
        payload = {
            "totals": {
                "snapshots": len(snapshots),
                "candidates": candidate_count,
                "quarantined": ExternalQuestionCandidate.objects.filter(
                    status=ExternalQuestionCandidate.Status.QUARANTINED
                ).count(),
                "governed_operational": ItemVersion.objects.operational().count(),
                "mapped_subject": ExternalQuestionCandidate.objects.filter(
                    mapped_subject__isnull=False
                ).count(),
                "mapped_domain": ExternalQuestionCandidate.objects.filter(
                    mapped_domain__isnull=False
                ).count(),
                "mapped_topic": ExternalQuestionCandidate.objects.filter(
                    mapped_topic__isnull=False
                ).count(),
                "mapped_concept": ExternalQuestionCandidate.objects.filter(
                    mapped_concept__isnull=False
                ).count(),
                "adaptations": ExternalCandidateAdaptation.objects.count(),
                "adaptation_decisions": ExternalCandidateAdaptationDecision.objects.count(),
                "rights_decisions": ExternalDatasetRightsDecision.objects.count(),
                "source_classifications": ExternalCandidateClassification.objects.filter(
                    classification_version=CLASSIFICATION_VERSION
                ).count(),
            },
            "candidate_shape_quality": shape_quality,
            "answer_key_coverage": _answer_key_coverage(),
            "source_classification_coverage": _classification_coverage(),
            "source_year_completeness": _source_year_completeness(),
            "exact_duplicate_provenance": _exact_duplicate_provenance(),
            "same_stem_divergent_signature_clusters": (_same_stem_divergent_signature_clusters()),
            "taxonomy_coverage": _taxonomy_coverage(candidate_count),
            "by_status": list(
                ExternalQuestionCandidate.objects.values("status")
                .annotate(count=Count("id"))
                .order_by("status")
            ),
            "by_mapping": list(
                ExternalQuestionCandidate.objects.values("mapping_status")
                .annotate(count=Count("id"))
                .order_by("mapping_status")
            ),
            "by_language_question_kind": list(
                ExternalQuestionCandidate.objects.values("language", "question_kind")
                .annotate(count=Count("id"))
                .order_by("language", "question_kind")
            ),
            "by_source_year": list(
                ExternalCandidateProvenance.objects.values(
                    "snapshot__dataset_id",
                    "snapshot__revision",
                    "snapshot__config",
                    "snapshot__split",
                    "source_year",
                )
                .annotate(
                    provenance_count=Count("id"),
                    candidate_count=Count("candidate", distinct=True),
                )
                .order_by(
                    "snapshot__dataset_id",
                    "snapshot__revision",
                    "snapshot__config",
                    "snapshot__split",
                    "source_year",
                )
            ),
            "by_subject_weightage": list(
                ExternalQuestionCandidate.objects.values(
                    "mapped_subject__code",
                    "mapped_subject__name",
                    "mapped_weightage_entry__expected_questions",
                    "mapped_weightage_entry__expected_marks",
                    "mapped_weightage_entry__profile__provenance",
                    "mapped_weightage_entry__profile__confidence",
                )
                .annotate(count=Count("id"))
                .order_by(
                    "mapped_subject__display_order",
                    "mapped_subject__code",
                    "mapped_weightage_entry__profile__code",
                )
            ),
            "by_domain": list(
                ExternalQuestionCandidate.objects.values(
                    "mapped_subject__code",
                    "mapped_domain__code",
                    "mapped_domain__name",
                )
                .annotate(count=Count("id"))
                .order_by(
                    "mapped_subject__display_order",
                    "mapped_subject__code",
                    "mapped_domain__display_order",
                    "mapped_domain__code",
                )
            ),
            "by_subject_domain_weightage": list(
                ExternalQuestionCandidate.objects.values(
                    "mapped_subject__code",
                    "mapped_subject__name",
                    "mapped_domain__code",
                    "mapped_domain__name",
                    "mapped_weightage_entry__profile__code",
                    "mapped_weightage_entry__profile__name",
                    "mapped_weightage_entry__profile__provenance",
                    "mapped_weightage_entry__profile__confidence",
                    "mapped_weightage_entry__expected_questions",
                    "mapped_weightage_entry__expected_marks",
                )
                .annotate(count=Count("id"))
                .order_by(
                    "mapped_subject__display_order",
                    "mapped_subject__code",
                    "mapped_domain__display_order",
                    "mapped_domain__code",
                    "mapped_weightage_entry__profile__code",
                )
            ),
            "snapshots": snapshots,
            "blocked_sources": list(blocked_dataset_manifests()),
            "contains_question_text": False,
        }
        self.stdout.write(json.dumps(payload, indent=2, default=str))
