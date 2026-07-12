from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from decimal import Decimal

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
    ContentSource,
    Item,
    ItemConcept,
    ItemOption,
    ItemVersion,
    ReviewStatus,
    stem_fingerprint,
)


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
) -> AssessmentEnvironment:
    prefix = uuid.uuid4().hex[:10]
    section_counts = section_counts or [total_questions]
    section_minutes = section_minutes or section_counts
    if len(section_counts) != len(section_minutes):
        raise ValueError("Section count and duration fixtures must align")
    if sum(section_counts) != total_questions:
        raise ValueError("Section fixtures must sum to total_questions")
    subject_count = min(subject_count, total_questions)

    family = ExamFamily.objects.create(code=f"neet-pg-{prefix}", name="NEET-PG")
    policy = ScoringPolicy.objects.create(
        exam_family=family,
        code=f"neet-4-minus-1-{prefix}",
        name="NEET +4/-1/0",
        marks_correct=Decimal("4.00"),
        marks_incorrect=Decimal("-1.00"),
        marks_unanswered=Decimal("0.00"),
        is_published=True,
    )
    starts_at = timezone.now() + timezone.timedelta(days=30)
    cycle = ExamCycle.objects.create(
        exam_family=family,
        code=f"neet-pg-cycle-{prefix}",
        name="NEET-PG test cycle",
        starts_at=starts_at,
        ends_at=starts_at + timezone.timedelta(hours=4),
        is_published=True,
    )
    blueprint = ExamBlueprint.objects.create(
        exam_cycle=cycle,
        scoring_policy=policy,
        code=f"blueprint-{prefix}",
        name="Test blueprint",
        total_questions=total_questions,
        duration_minutes=sum(section_minutes),
        is_published=True,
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
        is_published=True,
    )
    quotient, remainder = divmod(total_questions, subject_count)
    for index, subject in enumerate(subjects):
        expected = quotient + int(index < remainder)
        WeightageEntry.objects.create(
            profile=profile,
            subject=subject,
            expected_questions=expected,
            minimum_coverage_questions=min(1, expected),
            confidence=Decimal("0.50"),
        )

    items = create_operational_items(
        concepts=concepts,
        count=item_count if item_count is not None else total_questions,
        prefix=prefix,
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
) -> list[ItemVersion]:
    prefix = prefix or uuid.uuid4().hex[:10]
    reviewed_at = timezone.now()
    source = ContentSource.objects.create(
        external_id=f"source-{prefix}",
        title="Original clinician-authored fixture source",
        source_type=ContentSource.SourceType.INTERNAL,
        provenance=ContentSource.Provenance.ORIGINAL,
        citation="Internal original item-writing record.",
        license_name="Internal original content",
        rights_holder="Fixture medical editorial team",
        rights_status=ContentSource.RightsStatus.APPROVED,
        approval_status=ReviewStatus.APPROVED,
        reviewed_by="fixture-editor",
        reviewed_at=reviewed_at,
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
        stem = f"Original clinical fixture question {index + 1}: choose the best answer."
        version_records.append(
            ItemVersion(
                item=item,
                version_number=1,
                status=ItemVersion.Status.OPERATIONAL,
                is_current=True,
                stem=stem,
                stem_fingerprint=stem_fingerprint(stem),
                explanation=f"Approved explanation for original item {index + 1}.",
                source=source,
                source_citation="Internal original item-writing record.",
                difficulty=Decimal(index % 10) / Decimal("10"),
                estimated_seconds=70,
                content_hash=hashlib.sha256(stem.encode()).hexdigest(),
                rights_holder="Fixture medical editorial team",
                license_name="Internal original content",
                medical_review_status=ReviewStatus.APPROVED,
                medical_reviewer="fixture-clinician",
                medical_reviewed_at=reviewed_at,
                item_writing_review_status=ReviewStatus.APPROVED,
                item_writing_reviewer="fixture-item-writer",
                item_writing_reviewed_at=reviewed_at,
                source_review_status=ReviewStatus.APPROVED,
                source_reviewer="fixture-source-editor",
                source_reviewed_at=reviewed_at,
                rights_review_status=ReviewStatus.APPROVED,
                rights_reviewer="fixture-rights-editor",
                rights_reviewed_at=reviewed_at,
            )
        )
    ItemVersion.objects.bulk_create(version_records)
    options: list[ItemOption] = []
    links: list[ItemConcept] = []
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
                weight=Decimal("1.000"),
            )
        )
    ItemOption.objects.bulk_create(options)
    ItemConcept.objects.bulk_create(links)
    return version_records
