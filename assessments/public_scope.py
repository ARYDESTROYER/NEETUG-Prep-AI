from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.db.models import QuerySet

from assessments.exceptions import AssessmentNotFound
from curriculum.models import ExamBlueprint, ExamCycle, WeightageProfile

NEET_PG_FAMILY_CODE = "neet-pg"


@dataclass(frozen=True)
class PublicAssessmentScope:
    exam_cycle: ExamCycle
    blueprint: ExamBlueprint
    weightage_profile: WeightageProfile


def current_neet_pg_cycles() -> QuerySet[ExamCycle]:
    return ExamCycle.objects.filter(
        exam_family__code=NEET_PG_FAMILY_CODE,
        exam_family__is_current=True,
        is_current=True,
        is_published=True,
        status__in=(ExamCycle.Status.SCHEDULED, ExamCycle.Status.POSTPONED),
    )


def resolve_public_assessment_scope(
    *,
    exam_cycle_id: Any | None = None,
    blueprint_id: Any | None = None,
    weightage_profile_id: Any | None = None,
) -> PublicAssessmentScope:
    cycles = current_neet_pg_cycles().select_related("exam_family")
    if exam_cycle_id is not None:
        cycles = cycles.filter(pk=exam_cycle_id)
    exam_cycle = cycles.order_by("starts_at", "pk").first()
    if exam_cycle is None:
        raise AssessmentNotFound("Current NEET-PG assessment configuration not found.")

    blueprints = ExamBlueprint.objects.filter(
        exam_cycle=exam_cycle,
        is_current=True,
        is_published=True,
        scoring_policy__exam_family=exam_cycle.exam_family,
        scoring_policy__is_current=True,
        scoring_policy__is_published=True,
    ).select_related("scoring_policy")
    if blueprint_id is not None:
        blueprints = blueprints.filter(pk=blueprint_id)
    blueprint = blueprints.order_by("-version", "-created_at").first()
    if blueprint is None:
        raise AssessmentNotFound("Current NEET-PG assessment configuration not found.")

    profiles = WeightageProfile.objects.filter(
        blueprint=blueprint,
        is_current=True,
        is_published=True,
    )
    if weightage_profile_id is not None:
        profiles = profiles.filter(pk=weightage_profile_id)
    profile = profiles.order_by("-version", "-created_at").first()
    if profile is None:
        raise AssessmentNotFound("Current NEET-PG assessment configuration not found.")
    return PublicAssessmentScope(
        exam_cycle=exam_cycle,
        blueprint=blueprint,
        weightage_profile=profile,
    )
