from __future__ import annotations

from typing import Any

from django.db.models import Count

from curriculum.models import (
    Concept,
    ExamBlueprint,
    ExamCycle,
    Subject,
    WeightageEntry,
    WeightageProfile,
)
from question_bank.models import ItemCalibrationSnapshot, ItemConcept, ItemVersion, LearningResource


def content_readiness_report(*, exam_cycle: ExamCycle | None = None) -> dict[str, Any]:
    if exam_cycle is None:
        exam_cycle = (
            ExamCycle.objects.filter(
                exam_family__code="neet-pg",
                exam_family__is_current=True,
                is_current=True,
                is_published=True,
            )
            .select_related("exam_family")
            .first()
        )
    if exam_cycle is None:
        return {
            "configuration_available": False,
            "content_serving_ready": False,
            "psychometric_launch_ready": None,
            "reasons": ["No current published NEET-PG exam cycle is configured."],
            "subjects": [],
        }
    blueprint = ExamBlueprint._base_manager.filter(
        exam_cycle=exam_cycle,
        is_current=True,
        is_published=True,
    ).first()
    if blueprint is None:
        return {
            "configuration_available": False,
            "exam_cycle_id": str(exam_cycle.pk),
            "content_serving_ready": False,
            "psychometric_launch_ready": None,
            "reasons": ["No current published blueprint is configured."],
            "subjects": [],
        }
    profile = WeightageProfile._base_manager.filter(
        blueprint=blueprint,
        is_current=True,
        is_published=True,
    ).first()
    expected_by_subject = (
        {
            entry.subject_id: entry.expected_questions
            for entry in WeightageEntry._base_manager.filter(profile=profile).select_related(
                "subject"
            )
        }
        if profile is not None
        else {}
    )
    operational = ItemVersion.objects.operational().filter(
        concept_links__role=ItemConcept.Role.PRIMARY,
        concept_links__concept__topic__subject__exam_family=exam_cycle.exam_family,
    )
    operational_total = operational.distinct().count()
    operational_counts = {
        row["concept_links__concept__topic__subject_id"]: row["count"]
        for row in operational.values("concept_links__concept__topic__subject_id").annotate(
            count=Count("pk", distinct=True)
        )
    }
    resource_counts = {
        row["concepts__topic__subject_id"]: row["count"]
        for row in LearningResource.objects.operational()
        .filter(concepts__topic__subject__exam_family=exam_cycle.exam_family)
        .values("concepts__topic__subject_id")
        .annotate(count=Count("pk", distinct=True))
    }
    covered_concept_ids = set(
        operational.values_list("concept_links__concept_id", flat=True).distinct()
    )
    subjects = list(
        Subject.objects.filter(
            exam_family=exam_cycle.exam_family,
            is_current=True,
            is_active=True,
        ).order_by("display_order", "name")
    )
    subject_rows = []
    for subject in subjects:
        expected = expected_by_subject.get(subject.pk, 0)
        count = operational_counts.get(subject.pk, 0)
        concept_ids = set(
            Concept.objects.filter(
                topic__subject=subject,
                topic__is_current=True,
                topic__is_active=True,
                is_current=True,
                is_active=True,
            ).values_list("pk", flat=True)
        )
        subject_rows.append(
            {
                "subject_id": str(subject.pk),
                "subject_code": subject.code,
                "subject_name": subject.name,
                "expected_questions": expected,
                "operational_items": count,
                "item_deficit": max(0, expected - count),
                "concepts_total": len(concept_ids),
                "concepts_with_operational_items": len(concept_ids & covered_concept_ids),
                "uncovered_concepts": len(concept_ids - covered_concept_ids),
                "approved_learning_resources": resource_counts.get(subject.pk, 0),
                "weightage_ready": expected > 0 and count >= expected,
            }
        )
    profile_ready = profile is not None and bool(expected_by_subject)
    subject_coverage_ready = profile_ready and all(
        row["weightage_ready"] for row in subject_rows if row["expected_questions"] > 0
    )
    resource_coverage_ready = profile_ready and all(
        row["approved_learning_resources"] > 0
        for row in subject_rows
        if row["expected_questions"] > 0
    )
    calibrated_operational = (
        operational.filter(calibration_snapshots__isnull=False).distinct().count()
    )
    reasons = []
    if not profile_ready:
        reasons.append("No published weightage profile is available.")
    if operational_total < blueprint.total_questions:
        reasons.append(
            f"{blueprint.total_questions - operational_total} additional operational items "
            "are required for one full mock."
        )
    if not subject_coverage_ready:
        reasons.append("Operational items do not meet the editorial subject allocation.")
    if not resource_coverage_ready:
        reasons.append("Every weighted subject must have at least one approved learning resource.")
    content_serving_ready = not reasons
    return {
        "configuration_available": True,
        "exam_cycle_id": str(exam_cycle.pk),
        "blueprint_id": str(blueprint.pk),
        "weightage_profile_id": str(profile.pk) if profile else None,
        "required_full_mock_items": blueprint.total_questions,
        "operational_items": operational_total,
        "pathfinder_ready": operational_total >= 8,
        "full_mock_count_ready": operational_total >= blueprint.total_questions,
        "subject_coverage_ready": subject_coverage_ready,
        "resource_coverage_ready": resource_coverage_ready,
        "operational_items_with_calibration": calibrated_operational,
        "calibration_snapshots": ItemCalibrationSnapshot.objects.filter(
            item_version__in=operational
        ).count(),
        "content_serving_ready": content_serving_ready,
        "psychometric_launch_ready": None,
        "launch_readiness_disclosure": (
            "Not assessed by software. Calibration coverage is diagnostic and requires "
            "qualified psychometric and clinical sign-off on representative evidence."
        ),
        "reasons": reasons,
        "subjects": subject_rows,
    }
