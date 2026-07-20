from __future__ import annotations

import copy
import hashlib
import uuid
from dataclasses import dataclass
from datetime import timedelta
from decimal import ROUND_DOWN, Decimal
from typing import Any

from django.utils import timezone

from curriculum.models import (
    BlueprintSection,
    Concept,
    ExamBlueprint,
    ExamCycle,
    ExamFamily,
    ScoringPolicy,
    Subject,
    Topic,
    WeightageEntry,
    WeightageProfile,
)
from question_bank.models import (
    ContentReviewDecision,
    ContentSource,
    Item,
    ItemConcept,
    ItemOption,
    ItemVersion,
    ReviewStatus,
    stem_fingerprint,
)
from question_bank.services.review import review_content_source, review_item_version
from question_bank.services.validation import promote_to_operational


@dataclass(slots=True)
class AssessmentEnvironment:
    exam_family: ExamFamily
    exam_cycle: ExamCycle
    scoring_policy: ScoringPolicy
    blueprint: ExamBlueprint
    blueprint_sections: list[BlueprintSection]
    subjects: list[Subject]
    concepts: list[Concept]
    weightage_profile: WeightageProfile
    items: list[ItemVersion]


def create_environment(
    *,
    total_questions: int = 3,
    section_counts: list[int] | None = None,
    section_minutes: list[int] | None = None,
    subject_count: int = 3,
    item_count: int | None = None,
    exam_family_code: str = "neet-pg",
    subject_expected_questions: list[int] | None = None,
    minimum_coverage_questions: int | None = None,
    media_assets: list[dict[str, Any]] | None = None,
) -> AssessmentEnvironment:
    prefix = uuid.uuid4().hex[:10]
    section_counts = section_counts or [total_questions]
    section_minutes = section_minutes or section_counts
    if len(section_counts) != len(section_minutes):
        raise ValueError("Section count and duration fixtures must align")
    if sum(section_counts) != total_questions:
        raise ValueError("Section fixtures must sum to total_questions")
    subject_count = min(subject_count, total_questions)
    if subject_expected_questions is not None and (
        len(subject_expected_questions) != subject_count
        or sum(subject_expected_questions) != total_questions
        or min(subject_expected_questions) < 1
    ):
        raise ValueError(
            "subject_expected_questions must contain one positive allocation per subject "
            "and sum to total_questions"
        )

    family = ExamFamily.objects.create(code=exam_family_code, name="NEET-PG")
    policy = ScoringPolicy.objects.create(
        exam_family=family,
        code=f"neet-4-minus-1-{prefix}",
        name="NEET +4/-1/0",
        marks_correct=Decimal("4.00"),
        marks_incorrect=Decimal("-1.00"),
        marks_unanswered=Decimal("0.00"),
        is_published=False,
    )
    policy.publish()
    starts_at = timezone.now() + timedelta(days=30)
    cycle = ExamCycle.objects.create(
        exam_family=family,
        code=f"neet-pg-cycle-{prefix}",
        name="NEET-PG test cycle",
        starts_at=starts_at,
        ends_at=starts_at + timedelta(hours=4),
        is_published=False,
    )
    cycle.publish()
    blueprint = ExamBlueprint.objects.create(
        exam_cycle=cycle,
        scoring_policy=policy,
        code=f"blueprint-{prefix}",
        name="Test blueprint",
        total_questions=total_questions,
        duration_minutes=sum(section_minutes),
        is_published=False,
    )
    blueprint_sections = [
        BlueprintSection.objects.create(
            blueprint=blueprint,
            code=f"section-{position}",
            name=f"Section {position}",
            position=position,
            question_count=count,
            duration_minutes=section_minutes[position - 1],
            is_time_locked=True,
        )
        for position, count in enumerate(section_counts, start=1)
    ]
    blueprint.publish()
    subjects: list[Subject] = []
    concepts: list[Concept] = []
    for index in range(subject_count):
        subject = Subject.objects.create(
            exam_family=family,
            code=f"subject-{prefix}-{index}",
            name=f"Subject {index + 1}",
            display_order=index + 1,
        )
        topic = Topic.objects.create(
            subject=subject,
            code=f"topic-{prefix}-{index}",
            name=f"Topic {index + 1}",
        )
        concept = Concept.objects.create(
            topic=topic,
            code=f"concept-{prefix}-{index}",
            name=f"Concept {index + 1}",
        )
        subjects.append(subject)
        concepts.append(concept)

    profile = WeightageProfile.objects.create(
        blueprint=blueprint,
        code=f"editorial-{prefix}",
        name="Editorial test weightage",
        provenance=WeightageProfile.Provenance.EDITORIAL,
        confidence=WeightageProfile.Confidence.MEDIUM,
        disclaimer="Editorial estimate; not an official NBEMS subject allocation.",
        is_published=False,
    )
    quotient, remainder = divmod(total_questions, subject_count)
    for index, subject in enumerate(subjects):
        expected = (
            subject_expected_questions[index]
            if subject_expected_questions is not None
            else quotient + int(index < remainder)
        )
        WeightageEntry.objects.create(
            profile=profile,
            subject=subject,
            expected_questions=expected,
            minimum_coverage_questions=min(minimum_coverage_questions or 1, expected),
            confidence=Decimal("0.50"),
        )
    profile.publish()

    items = create_operational_items(
        concepts=concepts,
        count=item_count if item_count is not None else total_questions,
        prefix=prefix,
        media_assets=media_assets,
    )
    return AssessmentEnvironment(
        exam_family=family,
        exam_cycle=cycle,
        scoring_policy=policy,
        blueprint=blueprint,
        blueprint_sections=blueprint_sections,
        subjects=subjects,
        concepts=concepts,
        weightage_profile=profile,
        items=items,
    )


def create_operational_items(
    *,
    concepts: list[Concept],
    count: int,
    prefix: str | None = None,
    version_ids: list[uuid.UUID] | None = None,
    secondary_concepts: list[Concept] | None = None,
    media_assets: list[dict[str, Any]] | None = None,
) -> list[ItemVersion]:
    if version_ids is not None and len(version_ids) != count:
        raise ValueError("version_ids must contain exactly one UUID per item")
    prefix = prefix or uuid.uuid4().hex[:10]
    source = ContentSource.objects.create(
        external_id=f"source-{prefix}",
        title="Original clinician-authored fixture source",
        source_type=ContentSource.SourceType.INTERNAL,
        provenance=ContentSource.Provenance.ORIGINAL,
        citation="Internal original item-writing record.",
        license_name="Internal original content",
        rights_holder="Fixture medical editorial team",
    )
    item_records = [
        Item(
            external_id=f"item-{prefix}-{index:04d}",
            title=f"Original test item {index + 1}",
        )
        for index in range(count)
    ]
    Item.objects.bulk_create(item_records)
    version_records: list[ItemVersion] = []
    for index, item in enumerate(item_records):
        stem = f"Original clinical fixture question {prefix}-{index + 1}: choose the best answer."
        version_records.append(
            ItemVersion(
                id=version_ids[index] if version_ids is not None else uuid.uuid4(),
                item=item,
                version_number=1,
                status=ItemVersion.Status.DRAFT,
                is_current=False,
                stem=stem,
                stem_fingerprint=stem_fingerprint(stem),
                explanation=f"Approved explanation for original item {index + 1}.",
                source=source,
                source_citation="Internal original item-writing record.",
                media_assets=copy.deepcopy(media_assets or []),
                difficulty=Decimal(index % 10) / Decimal("10"),
                estimated_seconds=70,
                content_hash=hashlib.sha256(stem.encode()).hexdigest(),
                rights_holder="Fixture medical editorial team",
                license_name="Internal original content",
            )
        )
    ItemVersion.objects.bulk_create(version_records)
    options: list[ItemOption] = []
    links: list[ItemConcept] = []
    secondary_concepts = secondary_concepts or []
    primary_weight = Decimal("0.500") if secondary_concepts else Decimal("1.000")
    secondary_weight = (
        (Decimal("0.500") / len(secondary_concepts)).quantize(Decimal("0.001"), rounding=ROUND_DOWN)
        if secondary_concepts
        else Decimal("0")
    )
    for index, version in enumerate(version_records):
        for position, label in enumerate(("A", "B", "C", "D"), start=1):
            options.append(
                ItemOption(
                    version=version,
                    position=position,
                    label=label,
                    text=f"Option {label} for item {index + 1}",
                    is_correct=position == 1,
                    rationale=f"Approved rationale for option {label}.",
                )
            )
        links.append(
            ItemConcept(
                version=version,
                concept=concepts[index % len(concepts)],
                role=ItemConcept.Role.PRIMARY,
                weight=primary_weight,
            )
        )
        links.extend(
            ItemConcept(
                version=version,
                concept=concept,
                role=ItemConcept.Role.SECONDARY,
                weight=secondary_weight,
            )
            for concept in secondary_concepts
        )
    ItemOption.objects.bulk_create(options)
    ItemConcept.objects.bulk_create(links)

    for gate, reviewer in (
        (ContentReviewDecision.Gate.SOURCE_EDITORIAL, "fixture-source-editor"),
        (ContentReviewDecision.Gate.SOURCE_RIGHTS, "fixture-source-rights-reviewer"),
    ):
        review_content_source(
            source_id=source.pk,
            gate=gate,
            decision=ReviewStatus.APPROVED,
            reviewer=reviewer,
            notes=f"Fixture evidence for {gate} was reviewed.",
            idempotency_key=f"fixture-source:{source.pk}:{gate}",
        )

    operational_versions: list[ItemVersion] = []
    for version in version_records:
        for gate, reviewer in (
            (ContentReviewDecision.Gate.MEDICAL, "fixture-clinician"),
            (ContentReviewDecision.Gate.ITEM_WRITING, "fixture-item-writer"),
            (ContentReviewDecision.Gate.ITEM_SOURCE, "fixture-item-source-reviewer"),
            (ContentReviewDecision.Gate.ITEM_RIGHTS, "fixture-item-rights-reviewer"),
        ):
            review_item_version(
                item_version_id=version.pk,
                gate=gate,
                decision=ReviewStatus.APPROVED,
                reviewer=reviewer,
                notes=f"Fixture evidence for {gate} was reviewed.",
                idempotency_key=f"fixture-item:{version.pk}:{gate}",
            )
        operational_versions.append(promote_to_operational(version))
    return operational_versions
