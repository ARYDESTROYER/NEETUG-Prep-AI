from __future__ import annotations

import math
import secrets
import uuid
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from accounts.models import Learner
from assessments.exceptions import FormAssemblyError
from assessments.models import Attempt, AttemptAnswer, FormItem, FormSection, TestForm
from curriculum.models import Concept, ExamBlueprint, ExamCycle, Subject, WeightageProfile
from question_bank.models import ItemConcept, ItemVersion

ASSEMBLY_POLICY_VERSION = "weighted-constrained-v1"
DEFAULT_ITEM_COUNTS = {
    TestForm.Mode.PATHFINDER: 8,
    TestForm.Mode.TARGETED: 20,
    TestForm.Mode.MIXED: 40,
}
MAX_TARGET_CONCEPT_IDS = 50


def _decimal_string(value: Any) -> str:
    return format(Decimal(value), "f")


def _scoring_snapshot(blueprint: ExamBlueprint) -> dict[str, Any]:
    policy = blueprint.scoring_policy
    return {
        "id": str(policy.pk),
        "code": policy.code,
        "name": policy.name,
        "marks_correct": _decimal_string(policy.marks_correct),
        "marks_incorrect": _decimal_string(policy.marks_incorrect),
        "marks_unanswered": _decimal_string(policy.marks_unanswered),
    }


def _blueprint_snapshot(blueprint: ExamBlueprint) -> dict[str, Any]:
    sections = list(blueprint.sections.order_by("position"))
    return {
        "id": str(blueprint.pk),
        "code": blueprint.code,
        "name": blueprint.name,
        "version": blueprint.version,
        "total_questions": blueprint.total_questions,
        "duration_minutes": blueprint.duration_minutes,
        "sections": [
            {
                "id": str(section.pk),
                "code": section.code,
                "name": section.name,
                "position": section.position,
                "question_count": section.question_count,
                "duration_minutes": section.duration_minutes,
                "is_time_locked": section.is_time_locked,
            }
            for section in sections
        ],
        "authentic_neet_pg_2026_shape": (
            blueprint.total_questions == 180
            and len(sections) == 5
            and all(
                section.question_count == 36
                and section.duration_minutes == 42
                and section.is_time_locked
                for section in sections
            )
        ),
    }


def _weightage_snapshot(profile: WeightageProfile | None) -> dict[str, Any]:
    if profile is None:
        return {}
    entries = list(profile.entries.select_related("subject").order_by("subject__display_order"))
    return {
        "id": str(profile.pk),
        "code": profile.code,
        "name": profile.name,
        "provenance": profile.provenance,
        "is_official": profile.is_official,
        "confidence": profile.confidence,
        "disclaimer": profile.disclaimer,
        "entries": [
            {
                "subject_id": str(entry.subject_id),
                "subject_code": entry.subject.code,
                "subject_name": entry.subject.name,
                "expected_questions": entry.expected_questions,
                "minimum_coverage_questions": entry.minimum_coverage_questions,
                "confidence": _decimal_string(entry.confidence),
            }
            for entry in entries
        ],
    }


def _primary_subject(item: ItemVersion) -> Subject | None:
    for link in item.concept_links.all():
        if link.role == ItemConcept.Role.PRIMARY:
            return link.concept.topic.subject
    return None


def _valid_item(item: ItemVersion) -> bool:
    options = list(item.options.all())
    return (
        len(options) == 4
        and sum(option.is_correct for option in options) == 1
        and bool(_primary_subject(item))
    )


def _weightage_inputs(
    profile: WeightageProfile | None,
    pools: dict[uuid.UUID, list[ItemVersion]],
) -> tuple[dict[uuid.UUID, float], dict[uuid.UUID, int]]:
    weights: dict[uuid.UUID, float] = {subject_id: 1.0 for subject_id in pools}
    minimums: dict[uuid.UUID, int] = {subject_id: 0 for subject_id in pools}
    if profile is None:
        return weights, minimums
    for entry in profile.entries.all():
        if entry.subject_id in pools:
            weights[entry.subject_id] = max(float(entry.expected_questions), 0.001)
            minimums[entry.subject_id] = entry.minimum_coverage_questions
    return weights, minimums


def _proportional_select(
    pools: dict[uuid.UUID, list[ItemVersion]],
    *,
    count: int,
    weights: dict[uuid.UUID, float],
    minimums: dict[uuid.UUID, int] | None,
    rng: secrets.SystemRandom,
) -> list[ItemVersion]:
    mutable = {subject_id: list(items) for subject_id, items in pools.items() if items}
    for items in mutable.values():
        rng.shuffle(items)
    minimums = minimums or {}
    selected: list[ItemVersion] = []
    selected_by_subject: defaultdict[uuid.UUID, int] = defaultdict(int)

    floor_order = sorted(
        mutable,
        key=lambda subject_id: (weights.get(subject_id, 1.0), str(subject_id)),
        reverse=True,
    )
    progress = True
    while len(selected) < count and progress:
        progress = False
        for subject_id in floor_order:
            floor = minimums.get(subject_id, 0)
            if selected_by_subject[subject_id] < floor and mutable[subject_id]:
                selected.append(mutable[subject_id].pop())
                selected_by_subject[subject_id] += 1
                progress = True
                if len(selected) == count:
                    break

    while len(selected) < count:
        available = [subject_id for subject_id, items in mutable.items() if items]
        if not available:
            break
        subject_id = max(
            available,
            key=lambda candidate: (
                weights.get(candidate, 1.0) / (selected_by_subject[candidate] + 1),
                rng.random(),
            ),
        )
        selected.append(mutable[subject_id].pop())
        selected_by_subject[subject_id] += 1
    return selected


def _select_items(
    pools: dict[uuid.UUID, list[ItemVersion]],
    *,
    count: int,
    mode: str,
    weak_subject_ids: set[uuid.UUID],
    weights: dict[uuid.UUID, float],
    minimums: dict[uuid.UUID, int],
    rng: secrets.SystemRandom,
) -> list[ItemVersion]:
    if mode == TestForm.Mode.PATHFINDER:
        # A short Pathfinder values breadth over spurious fine-grained certainty.
        subject_ids = list(pools)
        rng.shuffle(subject_ids)
        subject_ids.sort(key=lambda value: weights.get(value, 1.0), reverse=True)
        selected = [
            pools[subject_id][rng.randrange(len(pools[subject_id]))]
            for subject_id in subject_ids[:count]
        ]
        if len(selected) < count:
            remaining_pools = {
                subject_id: [item for item in items if item not in selected]
                for subject_id, items in pools.items()
            }
            selected.extend(
                _proportional_select(
                    remaining_pools,
                    count=count - len(selected),
                    weights=weights,
                    minimums=None,
                    rng=rng,
                )
            )
        return selected

    if mode == TestForm.Mode.TARGETED and weak_subject_ids:
        weak_pools = {
            subject_id: items
            for subject_id, items in pools.items()
            if subject_id in weak_subject_ids
        }
        sentinel_pools = {
            subject_id: items
            for subject_id, items in pools.items()
            if subject_id not in weak_subject_ids
        }
        target_count = min(math.ceil(count * 0.7), sum(map(len, weak_pools.values())))
        selected = _proportional_select(
            weak_pools,
            count=target_count,
            weights=weights,
            minimums=None,
            rng=rng,
        )
        selected.extend(
            _proportional_select(
                sentinel_pools,
                count=count - len(selected),
                weights=weights,
                minimums=None,
                rng=rng,
            )
        )
        if len(selected) < count:
            selected_ids = {item.pk for item in selected}
            remaining = {
                subject_id: [item for item in items if item.pk not in selected_ids]
                for subject_id, items in pools.items()
            }
            selected.extend(
                _proportional_select(
                    remaining,
                    count=count - len(selected),
                    weights=weights,
                    minimums=None,
                    rng=rng,
                )
            )
        return selected

    effective_weights = dict(weights)
    if mode == TestForm.Mode.MIXED:
        for subject_id in weak_subject_ids:
            if subject_id in effective_weights:
                effective_weights[subject_id] *= 1.5
    return _proportional_select(
        pools,
        count=count,
        weights=effective_weights,
        minimums=minimums,
        rng=rng,
    )


def _resolve_blueprint(exam_cycle: ExamCycle, blueprint: ExamBlueprint | None) -> ExamBlueprint:
    if blueprint is None:
        blueprint = exam_cycle.blueprints.filter(is_current=True, is_published=True).first()
    if blueprint is None:
        raise FormAssemblyError("The exam cycle has no current published blueprint.")
    if blueprint.exam_cycle_id != exam_cycle.pk:
        raise FormAssemblyError("The blueprint does not belong to the selected exam cycle.")
    if not blueprint.is_published:
        raise FormAssemblyError("Only published blueprints can assemble learner assessments.")
    if not blueprint.scoring_policy.is_published:
        raise FormAssemblyError("The blueprint scoring policy is not published.")
    return blueprint


def _resolve_weightage(
    blueprint: ExamBlueprint,
    profile: WeightageProfile | None,
) -> WeightageProfile | None:
    if profile is None:
        profile = blueprint.weightage_profiles.filter(is_current=True, is_published=True).first()
    if profile is None:
        return None
    if profile.blueprint_id != blueprint.pk:
        raise FormAssemblyError("The weightage profile does not belong to the selected blueprint.")
    if not profile.is_published:
        raise FormAssemblyError(
            "Only published weightage profiles can assemble learner assessments."
        )
    if profile.total_expected_questions != blueprint.total_questions:
        raise FormAssemblyError(
            "Published weightage entries must total the blueprint question count."
        )
    return profile


def _normalise_weak_subject_ids(values: Iterable[uuid.UUID | str]) -> set[uuid.UUID]:
    try:
        return {uuid.UUID(str(value)) for value in values}
    except (TypeError, ValueError, AttributeError) as exc:
        raise FormAssemblyError("Weak subject IDs must be valid UUIDs.") from exc


def _resolve_target_concept_ids(
    *,
    values: Sequence[uuid.UUID | str],
    mode: str,
    exam_cycle: ExamCycle,
    weak_subject_ids: set[uuid.UUID],
) -> set[uuid.UUID]:
    if len(values) > MAX_TARGET_CONCEPT_IDS:
        raise FormAssemblyError(
            f"At most {MAX_TARGET_CONCEPT_IDS} target concept IDs can be assembled at once."
        )
    try:
        target_ids = {uuid.UUID(str(value)) for value in values}
    except (TypeError, ValueError, AttributeError) as exc:
        raise FormAssemblyError("Target concept IDs must be valid UUIDs.") from exc
    if not target_ids:
        return set()
    if mode != TestForm.Mode.TARGETED:
        raise FormAssemblyError("Target concept IDs can only be used for targeted forms.")
    if not weak_subject_ids:
        raise FormAssemblyError(
            "Targeted concept assembly requires at least one selected weak subject."
        )

    current_weak_subject_ids = set(
        Subject.objects.filter(
            pk__in=weak_subject_ids,
            exam_family=exam_cycle.exam_family,
            is_current=True,
            is_active=True,
        ).values_list("pk", flat=True)
    )
    if current_weak_subject_ids != weak_subject_ids:
        raise FormAssemblyError(
            "Selected weak subjects must be current, active subjects in the exam family."
        )

    valid_target_ids = set(
        Concept.objects.filter(
            pk__in=target_ids,
            is_current=True,
            is_active=True,
            topic__is_current=True,
            topic__is_active=True,
            topic__subject_id__in=current_weak_subject_ids,
            topic__subject__exam_family=exam_cycle.exam_family,
            topic__subject__is_current=True,
            topic__subject__is_active=True,
        ).values_list("pk", flat=True)
    )
    if valid_target_ids != target_ids:
        raise FormAssemblyError(
            "Target concepts must be current, active, belong to the exam family, "
            "and fall within the selected weak subjects."
        )
    return target_ids


@transaction.atomic
def assemble_test_form(
    *,
    exam_cycle: ExamCycle,
    mode: str,
    learner: Learner | None = None,
    blueprint: ExamBlueprint | None = None,
    weightage_profile: WeightageProfile | None = None,
    weak_subject_ids: Sequence[uuid.UUID | str] = (),
    target_concept_ids: Sequence[uuid.UUID | str] = (),
    question_count: int | None = None,
    title: str = "",
    seed: str | None = None,
    feature_snapshot: dict[str, Any] | None = None,
) -> TestForm:
    """Assemble and publish a complete form from operational, rights-cleared items."""

    if mode not in TestForm.Mode.values:
        raise FormAssemblyError("Unknown assessment mode.")
    if not exam_cycle.is_published:
        raise FormAssemblyError("Only published exam cycles can be assessed.")
    blueprint = _resolve_blueprint(exam_cycle, blueprint)
    weightage_profile = _resolve_weightage(blueprint, weightage_profile)
    weak_ids = _normalise_weak_subject_ids(weak_subject_ids)
    target_ids = _resolve_target_concept_ids(
        values=target_concept_ids,
        mode=mode,
        exam_cycle=exam_cycle,
        weak_subject_ids=weak_ids,
    )

    if mode == TestForm.Mode.FULL_MOCK:
        expected_count = blueprint.total_questions
        if question_count is not None and question_count != expected_count:
            raise FormAssemblyError("A full mock must use the blueprint's exact question count.")
        question_count = expected_count
    else:
        question_count = question_count or DEFAULT_ITEM_COUNTS[TestForm.Mode(mode)]
    if question_count < 1 or question_count > 500:
        raise FormAssemblyError("Question count must be between 1 and 500.")

    rng = secrets.SystemRandom()
    assembly_run_id = str(uuid.uuid4())
    base_pool_query = (
        ItemVersion.objects.operational()
        .select_related("item")
        .prefetch_related("options", "concept_links__concept__topic__subject")
        .order_by("pk")
    )
    if learner is not None:
        exposed_ids = AttemptAnswer.objects.filter(
            attempt__learner=learner,
            first_seen_at__isnull=False,
        ).values_list(
            "form_item__item_version_id",
            flat=True,
        )
        base_pool_query = base_pool_query.exclude(pk__in=exposed_ids)

    pools: defaultdict[uuid.UUID, list[ItemVersion]] = defaultdict(list)
    subject_names: dict[uuid.UUID, str] = {}
    if weightage_profile:
        subject_specs = [
            (entry.subject, float(entry.expected_questions))
            for entry in weightage_profile.entries.select_related("subject").all()
        ]
    else:
        subjects = Subject.objects.filter(
            exam_family=exam_cycle.exam_family,
            is_current=True,
            is_active=True,
        )
        subject_specs = [(subject, 1.0) for subject in subjects]
    total_weight = sum(weight for _subject, weight in subject_specs) or 1.0
    candidate_limits: dict[str, int] = {}
    for subject, subject_weight in subject_specs:
        proportional_need = math.ceil(question_count * subject_weight / total_weight)
        candidate_limit = max(20, proportional_need * 4 + 8)
        if subject.pk in weak_ids:
            candidate_limit = max(candidate_limit, question_count)
        candidate_limit = min(candidate_limit, 500)
        candidate_limits[str(subject.pk)] = candidate_limit
        candidate_filters: dict[str, Any] = {
            "concept_links__role": ItemConcept.Role.PRIMARY,
            "concept_links__concept__topic__subject": subject,
        }
        if target_ids:
            candidate_filters["concept_links__concept_id__in"] = target_ids
        candidates = list(base_pool_query.filter(**candidate_filters).distinct()[:candidate_limit])
        valid_candidates = [item for item in candidates if _valid_item(item)]
        if valid_candidates:
            pools[subject.pk].extend(valid_candidates)
            subject_names[subject.pk] = subject.name
    if sum(map(len, pools.values())) < question_count:
        raise FormAssemblyError(
            f"Only {sum(map(len, pools.values()))} fresh operational items "
            "(from bounded subject candidates) are available; "
            f"{question_count} are required."
        )

    weights, minimums = _weightage_inputs(weightage_profile, pools)
    selected = _select_items(
        pools,
        count=question_count,
        mode=mode,
        weak_subject_ids=weak_ids,
        weights=weights,
        minimums=minimums,
        rng=rng,
    )
    if len(selected) != question_count:
        raise FormAssemblyError("The operational pool cannot satisfy the requested constraints.")
    rng.shuffle(selected)
    realized_subject_counts = Counter(
        str(selected_subject.pk)
        for item in selected
        if (selected_subject := _primary_subject(item)) is not None
    )

    blueprint_snapshot = _blueprint_snapshot(blueprint)
    scoring_snapshot = _scoring_snapshot(blueprint)
    weightage_snapshot = _weightage_snapshot(weightage_profile)
    if mode == TestForm.Mode.FULL_MOCK:
        section_specs = list(blueprint.sections.order_by("position"))
        if (
            not section_specs
            or sum(section.question_count for section in section_specs) != question_count
        ):
            raise FormAssemblyError(
                "Blueprint section counts do not match its total question count."
            )
        duration_seconds = sum(section.duration_minutes * 60 for section in section_specs)
    else:
        authentic_seconds_per_item = max(
            1,
            round(blueprint.duration_minutes * 60 / blueprint.total_questions),
        )
        duration_seconds = (
            600 if mode == TestForm.Mode.PATHFINDER else authentic_seconds_per_item * question_count
        )
        section_specs = []

    form = TestForm.objects.create(
        exam_cycle=exam_cycle,
        blueprint=blueprint,
        weightage_profile=weightage_profile,
        mode=mode,
        title=title.strip() or f"{blueprint.name} {TestForm.Mode(mode).label}",
        duration_seconds=duration_seconds,
        total_items=question_count,
        blueprint_snapshot=blueprint_snapshot,
        weightage_snapshot=weightage_snapshot,
        scoring_policy_snapshot=scoring_snapshot,
        assembly_policy={
            "version": ASSEMBLY_POLICY_VERSION,
            "assembly_run_id": assembly_run_id,
            # Compatibility input is recorded only as a boolean. It intentionally
            # cannot make item or option order predictable in a scored assessment.
            "caller_seed_supplied": seed is not None,
            "weak_subject_ids": sorted(map(str, weak_ids)),
            "target_concept_ids": sorted(map(str, target_ids)),
            "fresh_items_only": learner is not None,
            "freshness_basis": "first_seen_item_versions",
            "subject_pool_sizes": {
                str(subject_id): {"name": subject_names[subject_id], "count": len(items)}
                for subject_id, items in pools.items()
            },
            "candidate_limits": candidate_limits,
            "realized_subject_counts": dict(sorted(realized_subject_counts.items())),
        },
        feature_snapshot=feature_snapshot or {},
    )

    if mode == TestForm.Mode.FULL_MOCK:
        sections = [
            FormSection.objects.create(
                test_form=form,
                blueprint_section=spec,
                code=spec.code,
                name=spec.name,
                position=spec.position,
                duration_seconds=spec.duration_minutes * 60,
                item_count=spec.question_count,
                is_time_locked=spec.is_time_locked,
            )
            for spec in section_specs
        ]
    else:
        sections = [
            FormSection.objects.create(
                test_form=form,
                code=mode,
                name=TestForm.Mode(mode).label,
                position=1,
                duration_seconds=duration_seconds,
                item_count=question_count,
                is_time_locked=False,
            )
        ]

    global_position = 0
    selected_offset = 0
    frozen_items: list[FormItem] = []
    for section in sections:
        section_items = selected[selected_offset : selected_offset + section.item_count]
        selected_offset += section.item_count
        for position, item in enumerate(section_items, start=1):
            global_position += 1
            options = list(item.options.all())
            rng.shuffle(options)
            primary_subject = _primary_subject(item)
            primary_link = next(
                link for link in item.concept_links.all() if link.role == ItemConcept.Role.PRIMARY
            )
            frozen_items.append(
                FormItem(
                    test_form=form,
                    section=section,
                    item_version=item,
                    position=position,
                    global_position=global_position,
                    frozen_option_order=[str(option.pk) for option in options],
                    selection_metadata={
                        "subject_id": str(primary_subject.pk) if primary_subject else None,
                        "primary_concept_id": str(primary_link.concept_id),
                        "difficulty": _decimal_string(item.difficulty),
                        "policy_version": ASSEMBLY_POLICY_VERSION,
                    },
                )
            )
    FormItem.objects.bulk_create(frozen_items)

    publish_form(form)
    return form


def publish_form(form: TestForm) -> TestForm:
    if form.status != TestForm.Status.DRAFT:
        raise FormAssemblyError("Only draft forms can be published.")
    sections = list(form.sections.prefetch_related("items__item_version__options"))
    if sum(section.item_count for section in sections) != form.total_items:
        raise FormAssemblyError("Frozen section counts do not match the form total.")
    if sum(section.items.count() for section in sections) != form.total_items:
        raise FormAssemblyError("Assembled item count does not match the form total.")
    for section in sections:
        if section.items.count() != section.item_count:
            raise FormAssemblyError(f"Section {section.code} has the wrong item count.")
        for form_item in section.items.all():
            option_ids = {str(option.pk) for option in form_item.item_version.options.all()}
            if set(map(str, form_item.frozen_option_order)) != option_ids:
                raise FormAssemblyError("A frozen option order does not match its item version.")
    form.status = TestForm.Status.PUBLISHED
    form.published_at = timezone.now()
    form.save(update_fields=("status", "published_at", "updated_at"))
    return form


def create_attempt(
    *,
    learner: Learner,
    test_form: TestForm,
    idempotency_key: str = "",
    creation_fingerprint: str = "",
) -> Attempt:
    if test_form.status != TestForm.Status.PUBLISHED:
        raise FormAssemblyError("Only published forms can be attempted.")
    return Attempt.objects.create(
        learner=learner,
        test_form=test_form,
        creation_idempotency_key=idempotency_key,
        creation_fingerprint=creation_fingerprint,
    )
