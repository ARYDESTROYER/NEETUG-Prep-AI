from __future__ import annotations

import math
import secrets
import uuid
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.db.models import Count, Max
from django.utils import timezone

from accounts.models import Learner
from assessments.exceptions import FormAssemblyError, FullMockFreshnessError
from assessments.item_context import (
    build_selection_rationale_snapshot,
    build_source_snapshot,
)
from assessments.models import Attempt, AttemptAnswer, FormItem, FormSection, TestForm
from curriculum.models import (
    Concept,
    ExamBlueprint,
    ExamCycle,
    Subject,
    WeightageEntry,
    WeightageProfile,
)
from question_bank.models import ItemConcept, ItemVersion
from question_bank.services.content_access import (
    LocalDraftPreviewUnavailable,
    assert_local_preview_catalog_ready,
    assessment_item_versions,
    current_content_access_snapshot,
)

ASSEMBLY_POLICY_VERSION = "adaptive-transfer-v4"
DEFAULT_ITEM_COUNTS = {
    TestForm.Mode.PATHFINDER: 8,
    TestForm.Mode.TARGETED: 20,
    TestForm.Mode.MIXED: 40,
}
MAX_TARGET_CONCEPT_IDS = 50

CURATION_TIER_EXACT = "EXACT_FRESH_WEAKNESS"
CURATION_TIER_DOMAIN = "RELATED_DOMAIN_TRANSFER"
CURATION_TIER_SUBJECT = "WEAK_SUBJECT_TRANSFER"
CURATION_TIER_SURPRISE = "MIXED_SENTINEL_SURPRISE"
CURATION_TIER_BASE = "BASE_POLICY_FRESH"
CURATION_TIER_REVISIT = "SPACED_CATALOG_REVISIT"


@dataclass(frozen=True, slots=True)
class LearnerExposureProfile:
    """Derived serving history used for cooldowns without mutable catalogue state."""

    counts: dict[uuid.UUID, int]
    last_seen_at: dict[uuid.UUID, datetime]
    immediate_item_ids: set[uuid.UUID]
    wrong_counts_by_concept: dict[uuid.UUID, int]

    @classmethod
    def empty(cls) -> LearnerExposureProfile:
        return cls(counts={}, last_seen_at={}, immediate_item_ids=set(), wrong_counts_by_concept={})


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


def _primary_concept_id(item: ItemVersion) -> uuid.UUID | None:
    for link in item.concept_links.all():
        if link.role == ItemConcept.Role.PRIMARY:
            return link.concept_id
    return None


def _primary_domain_id(item: ItemVersion) -> uuid.UUID | None:
    for link in item.concept_links.all():
        if link.role == ItemConcept.Role.PRIMARY:
            return link.concept.topic.domain_id
    return None


def _learner_exposure_profile(learner: Learner | None) -> LearnerExposureProfile:
    if learner is None:
        return LearnerExposureProfile.empty()

    seen_answers = AttemptAnswer.objects.filter(
        attempt__learner=learner,
        first_seen_at__isnull=False,
    )
    exposure_rows = seen_answers.values("form_item__item_version_id").annotate(
        exposure_count=Count("pk"),
        last_seen=Max("first_seen_at"),
    )
    counts: dict[uuid.UUID, int] = {}
    last_seen_at: dict[uuid.UUID, datetime] = {}
    for row in exposure_rows:
        item_id = row["form_item__item_version_id"]
        counts[item_id] = int(row["exposure_count"])
        if row["last_seen"] is not None:
            last_seen_at[item_id] = row["last_seen"]

    latest_attempt_id = (
        seen_answers.order_by("-first_seen_at", "-created_at")
        .values_list("attempt_id", flat=True)
        .first()
    )
    immediate_item_ids = (
        set(
            seen_answers.filter(attempt_id=latest_attempt_id).values_list(
                "form_item__item_version_id",
                flat=True,
            )
        )
        if latest_attempt_id is not None
        else set()
    )
    wrong_rows = (
        seen_answers.filter(
            is_correct=False,
            form_item__item_version__concept_links__role=ItemConcept.Role.PRIMARY,
        )
        .values("form_item__item_version__concept_links__concept_id")
        .annotate(wrong_count=Count("pk", distinct=True))
    )
    wrong_counts_by_concept = {
        row["form_item__item_version__concept_links__concept_id"]: int(row["wrong_count"])
        for row in wrong_rows
    }
    return LearnerExposureProfile(
        counts=counts,
        last_seen_at=last_seen_at,
        immediate_item_ids=immediate_item_ids,
        wrong_counts_by_concept=wrong_counts_by_concept,
    )


def _deduplicated_items(items: Iterable[ItemVersion]) -> list[ItemVersion]:
    unique: dict[uuid.UUID, ItemVersion] = {}
    for item in items:
        unique.setdefault(item.pk, item)
    return list(unique.values())


def _items_by_subject(items: Iterable[ItemVersion]) -> dict[uuid.UUID, list[ItemVersion]]:
    pools: defaultdict[uuid.UUID, list[ItemVersion]] = defaultdict(list)
    for item in items:
        subject = _primary_subject(item)
        if subject is not None:
            pools[subject.pk].append(item)
    return dict(pools)


def _oldest_seen_items(
    items: Iterable[ItemVersion],
    *,
    exposure: LearnerExposureProfile,
) -> list[ItemVersion]:
    return sorted(
        _deduplicated_items(items),
        key=lambda item: (
            exposure.last_seen_at[item.pk].timestamp()
            if item.pk in exposure.last_seen_at
            else -1.0,
            exposure.counts.get(item.pk, 0),
            str(item.pk),
        ),
    )


def _weighted_fresh_items(
    items: Iterable[ItemVersion],
    *,
    count: int,
    weights: dict[uuid.UUID, float],
    rng: secrets.SystemRandom,
) -> list[ItemVersion]:
    pools = _items_by_subject(_deduplicated_items(items))
    return _proportional_select(
        pools,
        count=count,
        weights=weights,
        minimums=None,
        rng=rng,
    )


def _fair_exact_items(
    items: Iterable[ItemVersion],
    *,
    target_concept_ids: set[uuid.UUID],
    total_limit: int,
    per_concept_limits: dict[uuid.UUID, int],
    rng: secrets.SystemRandom,
) -> list[ItemVersion]:
    by_concept: defaultdict[uuid.UUID, list[ItemVersion]] = defaultdict(list)
    for item in _deduplicated_items(items):
        concept_id = _primary_concept_id(item)
        if concept_id in target_concept_ids:
            by_concept[concept_id].append(item)
    for candidates in by_concept.values():
        rng.shuffle(candidates)
    selected: list[ItemVersion] = []
    selected_counts: defaultdict[uuid.UUID, int] = defaultdict(int)
    concept_order = sorted(target_concept_ids, key=str)
    while len(selected) < total_limit:
        progressed = False
        for concept_id in concept_order:
            if selected_counts[concept_id] >= per_concept_limits.get(concept_id, 0):
                continue
            candidates = by_concept.get(concept_id, [])
            if not candidates:
                continue
            selected.append(candidates.pop())
            selected_counts[concept_id] += 1
            progressed = True
            if len(selected) == total_limit:
                break
        if not progressed:
            break
        rng.shuffle(concept_order)
    return selected


def _adaptive_target_select(
    pools: dict[uuid.UUID, list[ItemVersion]],
    *,
    count: int,
    weak_subject_ids: set[uuid.UUID],
    target_concept_ids: set[uuid.UUID],
    mistake_retest: bool,
    weights: dict[uuid.UUID, float],
    exposure: LearnerExposureProfile,
    rng: secrets.SystemRandom,
) -> tuple[list[ItemVersion], dict[uuid.UUID, dict[str, Any]], dict[str, int]]:
    """Curate a weakness form with transfer checks before any catalogue reuse.

    Exact-concept exposure is intentionally bounded. Repeated wrong answers narrow the exact
    cap rather than drilling the same representation indefinitely; nearby-domain, same-subject,
    and broad sentinel items then test whether the underlying knowledge transfers.
    """

    candidates = _deduplicated_items(item for items in pools.values() for item in items)
    target_domains = set(
        Concept.objects.filter(pk__in=target_concept_ids).values_list("topic__domain_id", flat=True)
    )
    target_domains.discard(None)

    categories: dict[str, list[ItemVersion]] = {
        CURATION_TIER_EXACT: [],
        CURATION_TIER_DOMAIN: [],
        CURATION_TIER_SUBJECT: [],
        CURATION_TIER_SURPRISE: [],
    }
    for item in candidates:
        concept_id = _primary_concept_id(item)
        subject = _primary_subject(item)
        domain_id = _primary_domain_id(item)
        if concept_id in target_concept_ids:
            categories[CURATION_TIER_EXACT].append(item)
        elif domain_id is not None and domain_id in target_domains:
            categories[CURATION_TIER_DOMAIN].append(item)
        elif subject is not None and subject.pk in weak_subject_ids:
            categories[CURATION_TIER_SUBJECT].append(item)
        else:
            categories[CURATION_TIER_SURPRISE].append(item)

    per_concept_limits = {
        concept_id: (
            1
            if exposure.wrong_counts_by_concept.get(concept_id, 0) >= 3
            else (2 if mistake_retest else 3)
        )
        for concept_id in target_concept_ids
    }
    exact_budget = min(
        count,
        max(len(target_concept_ids), math.ceil(count * 0.4)),
        sum(per_concept_limits.values()),
    )
    domain_budget = min(count, max(1, math.ceil(count * 0.3)))
    subject_budget = min(count, max(1, math.ceil(count * 0.2)))

    selected: list[ItemVersion] = []
    selected_ids: set[uuid.UUID] = set()
    metadata: dict[uuid.UUID, dict[str, Any]] = {}
    tier_counts: Counter[str] = Counter()

    def remaining(items: Iterable[ItemVersion], *, freshness: str) -> list[ItemVersion]:
        values = [item for item in items if item.pk not in selected_ids]
        if freshness == "fresh":
            return [item for item in values if exposure.counts.get(item.pk, 0) == 0]
        if freshness == "cooled":
            return [
                item
                for item in values
                if exposure.counts.get(item.pk, 0) > 0
                and item.pk not in exposure.immediate_item_ids
            ]
        return [
            item
            for item in values
            if exposure.counts.get(item.pk, 0) > 0 and item.pk in exposure.immediate_item_ids
        ]

    def add(
        items: Iterable[ItemVersion],
        *,
        limit: int,
        relation_tier: str,
        freshness: str,
        exact: bool = False,
    ) -> None:
        slots = min(limit, count - len(selected))
        if slots <= 0:
            return
        available = remaining(items, freshness=freshness)
        if exact:
            selected_exact_counts = Counter(
                _primary_concept_id(item)
                for item in selected
                if _primary_concept_id(item) in target_concept_ids
            )
            remaining_limits = {
                concept_id: max(
                    0,
                    per_concept_limits[concept_id] - selected_exact_counts.get(concept_id, 0),
                )
                for concept_id in target_concept_ids
            }
            chosen = _fair_exact_items(
                available,
                target_concept_ids=target_concept_ids,
                total_limit=slots,
                per_concept_limits=remaining_limits,
                rng=rng,
            )
        elif freshness == "fresh":
            chosen = _weighted_fresh_items(
                available,
                count=slots,
                weights=weights,
                rng=rng,
            )
        else:
            chosen = _oldest_seen_items(available, exposure=exposure)[:slots]
        for item in chosen:
            selected.append(item)
            selected_ids.add(item.pk)
            prior_exposures = exposure.counts.get(item.pk, 0)
            actual_tier = relation_tier if prior_exposures == 0 else CURATION_TIER_REVISIT
            metadata[item.pk] = {
                "tier": actual_tier,
                "focus_relation": relation_tier,
                "fresh": prior_exposures == 0,
                "prior_exposures": prior_exposures,
                "immediate_repeat": item.pk in exposure.immediate_item_ids,
            }
            tier_counts[actual_tier] += 1

    # Fresh exact weakness evidence first, followed by controlled transfer and surprise checks.
    add(
        categories[CURATION_TIER_EXACT],
        limit=exact_budget,
        relation_tier=CURATION_TIER_EXACT,
        freshness="fresh",
        exact=True,
    )
    add(
        categories[CURATION_TIER_DOMAIN],
        limit=domain_budget,
        relation_tier=CURATION_TIER_DOMAIN,
        freshness="fresh",
    )
    add(
        categories[CURATION_TIER_SUBJECT],
        limit=subject_budget,
        relation_tier=CURATION_TIER_SUBJECT,
        freshness="fresh",
    )
    add(
        categories[CURATION_TIER_SURPRISE],
        limit=count,
        relation_tier=CURATION_TIER_SURPRISE,
        freshness="fresh",
    )
    # If broad coverage is sparse, unused transfer capacity may fill the form. Exact exposure
    # remains capped even when the catalogue contains only parallel variants of one concept.
    add(
        categories[CURATION_TIER_DOMAIN],
        limit=count,
        relation_tier=CURATION_TIER_DOMAIN,
        freshness="fresh",
    )
    add(
        categories[CURATION_TIER_SUBJECT],
        limit=count,
        relation_tier=CURATION_TIER_SUBJECT,
        freshness="fresh",
    )

    # Catalogue reuse is a last resort. Prefer the oldest non-immediate exposure and only then
    # permit an item from the immediately preceding served assessment.
    for freshness in ("cooled", "immediate"):
        for relation_tier in (
            CURATION_TIER_DOMAIN,
            CURATION_TIER_SUBJECT,
            CURATION_TIER_SURPRISE,
        ):
            add(
                categories[relation_tier],
                limit=count,
                relation_tier=relation_tier,
                freshness=freshness,
            )
        add(
            categories[CURATION_TIER_EXACT],
            limit=max(
                0,
                exact_budget
                - sum(_primary_concept_id(item) in target_concept_ids for item in selected),
            ),
            relation_tier=CURATION_TIER_EXACT,
            freshness=freshness,
            exact=True,
        )
    return selected, metadata, dict(sorted(tier_counts.items()))


def _fresh_then_cooldown_select(
    pools: dict[uuid.UUID, list[ItemVersion]],
    *,
    count: int,
    mode: str,
    weak_subject_ids: set[uuid.UUID],
    weights: dict[uuid.UUID, float],
    minimums: dict[uuid.UUID, int],
    exposure: LearnerExposureProfile,
    rng: secrets.SystemRandom,
) -> tuple[list[ItemVersion], dict[uuid.UUID, dict[str, Any]], dict[str, int]]:
    fresh_pools = {
        subject_id: [item for item in items if exposure.counts.get(item.pk, 0) == 0]
        for subject_id, items in pools.items()
    }
    selected = _select_items(
        fresh_pools,
        count=count,
        mode=mode,
        weak_subject_ids=weak_subject_ids,
        target_concept_ids=set(),
        exact_targeting=False,
        target_minimum_per_concept=0,
        weights=weights,
        minimums=minimums,
        exact_quotas=None,
        rng=rng,
    )
    selected_ids = {item.pk for item in selected}
    cooled = _oldest_seen_items(
        (
            item
            for items in pools.values()
            for item in items
            if item.pk not in selected_ids
            and exposure.counts.get(item.pk, 0) > 0
            and item.pk not in exposure.immediate_item_ids
        ),
        exposure=exposure,
    )
    selected.extend(cooled[: max(0, count - len(selected))])
    selected_ids = {item.pk for item in selected}
    immediate = _oldest_seen_items(
        (
            item
            for items in pools.values()
            for item in items
            if item.pk not in selected_ids
            and exposure.counts.get(item.pk, 0) > 0
            and item.pk in exposure.immediate_item_ids
        ),
        exposure=exposure,
    )
    selected.extend(immediate[: max(0, count - len(selected))])
    metadata = {
        item.pk: {
            "tier": (
                CURATION_TIER_BASE
                if exposure.counts.get(item.pk, 0) == 0
                else CURATION_TIER_REVISIT
            ),
            "focus_relation": CURATION_TIER_BASE,
            "fresh": exposure.counts.get(item.pk, 0) == 0,
            "prior_exposures": exposure.counts.get(item.pk, 0),
            "immediate_repeat": item.pk in exposure.immediate_item_ids,
        }
        for item in selected
    }
    tier_counts: Counter[str] = Counter(str(value["tier"]) for value in metadata.values())
    return selected, metadata, dict(sorted(tier_counts.items()))


def _valid_item(item: ItemVersion) -> bool:
    options = list(item.options.all())
    option_texts = [option.text.strip() for option in options]
    option_rationales = [option.rationale.strip() for option in options]
    return (
        len(options) == 4
        and sum(option.is_correct for option in options) == 1
        and bool(item.stem.strip())
        and bool(item.explanation.strip())
        and all(option_texts)
        and len({text.casefold() for text in option_texts}) == 4
        and all(option_rationales)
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


def _exact_quota_select(
    pools: dict[uuid.UUID, list[ItemVersion]],
    *,
    quotas: dict[uuid.UUID, int],
    rng: secrets.SystemRandom,
) -> list[ItemVersion]:
    """Select exact subject quotas while maximizing distinct primary concepts.

    A mature bank can contain parallel items for the same teachable target. Sampling the flat
    subject pool could place both variants in one mock and omit a different target. Round-robin
    selection across concept pools prevents that whenever the available taxonomy supports it,
    while legacy or still-growing subjects with fewer concepts remain usable.
    """

    selected: list[ItemVersion] = []
    for subject_id in sorted(quotas, key=str):
        candidates = list(pools.get(subject_id, []))
        by_concept: defaultdict[uuid.UUID | None, list[ItemVersion]] = defaultdict(list)
        for candidate in candidates:
            by_concept[_primary_concept_id(candidate)].append(candidate)
        concept_order = list(by_concept)
        rng.shuffle(concept_order)
        for concept_candidates in by_concept.values():
            rng.shuffle(concept_candidates)

        subject_selected: list[ItemVersion] = []
        quota = quotas[subject_id]
        while len(subject_selected) < quota:
            progressed = False
            for concept_id in concept_order:
                concept_candidates = by_concept[concept_id]
                if not concept_candidates:
                    continue
                subject_selected.append(concept_candidates.pop())
                progressed = True
                if len(subject_selected) == quota:
                    break
            if not progressed:
                break
            rng.shuffle(concept_order)
        selected.extend(subject_selected)
    return selected


def _fair_target_select(
    pools: dict[uuid.UUID, list[ItemVersion]],
    *,
    count: int,
    target_concept_ids: set[uuid.UUID],
    minimum_per_concept: int,
    weights: dict[uuid.UUID, float],
    rng: secrets.SystemRandom,
) -> list[ItemVersion]:
    """Select a target quota per concept before filling the remaining target focus."""

    by_concept: defaultdict[uuid.UUID, list[ItemVersion]] = defaultdict(list)
    for items in pools.values():
        for item in items:
            concept_id = _primary_concept_id(item)
            if concept_id in target_concept_ids:
                by_concept[concept_id].append(item)
    selected: list[ItemVersion] = []
    for concept_id in sorted(target_concept_ids, key=str):
        candidates = list(by_concept.get(concept_id, []))
        rng.shuffle(candidates)
        selected.extend(candidates[:minimum_per_concept])

    selected_ids = {item.pk for item in selected}
    remaining_pools = {
        subject_id: [item for item in items if item.pk not in selected_ids]
        for subject_id, items in pools.items()
    }
    selected.extend(
        _proportional_select(
            remaining_pools,
            count=max(0, count - len(selected)),
            weights=weights,
            minimums=None,
            rng=rng,
        )
    )
    return selected


def _select_items(
    pools: dict[uuid.UUID, list[ItemVersion]],
    *,
    count: int,
    mode: str,
    weak_subject_ids: set[uuid.UUID],
    target_concept_ids: set[uuid.UUID],
    exact_targeting: bool,
    target_minimum_per_concept: int,
    weights: dict[uuid.UUID, float],
    minimums: dict[uuid.UUID, int],
    exact_quotas: dict[uuid.UUID, int] | None,
    rng: secrets.SystemRandom,
) -> list[ItemVersion]:
    if mode == TestForm.Mode.FULL_MOCK and exact_quotas is not None:
        return _exact_quota_select(pools, quotas=exact_quotas, rng=rng)

    if exact_targeting:
        exact_pools = {
            subject_id: [item for item in items if _primary_concept_id(item) in target_concept_ids]
            for subject_id, items in pools.items()
            if subject_id in weak_subject_ids
        }
        return _fair_target_select(
            exact_pools,
            count=count,
            target_concept_ids=target_concept_ids,
            minimum_per_concept=target_minimum_per_concept,
            weights=weights,
            rng=rng,
        )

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
        weak_focus_ceiling = count - 1 if any(sentinel_pools.values()) and count > 1 else count
        weak_focus_count = min(
            math.ceil(count * 0.7),
            weak_focus_ceiling,
            sum(map(len, weak_pools.values())),
        )
        targeted_selected: list[ItemVersion] = []
        if target_concept_ids:
            target_pools = {
                subject_id: [
                    item for item in items if _primary_concept_id(item) in target_concept_ids
                ]
                for subject_id, items in weak_pools.items()
            }
            targeted_selected.extend(
                _fair_target_select(
                    target_pools,
                    count=min(weak_focus_count, sum(map(len, target_pools.values()))),
                    target_concept_ids=target_concept_ids,
                    minimum_per_concept=target_minimum_per_concept,
                    weights=weights,
                    rng=rng,
                )
            )
        if len(targeted_selected) < weak_focus_count:
            selected_ids = {item.pk for item in targeted_selected}
            remaining_weak_pools = {
                subject_id: [item for item in items if item.pk not in selected_ids]
                for subject_id, items in weak_pools.items()
            }
            targeted_selected.extend(
                _proportional_select(
                    remaining_weak_pools,
                    count=weak_focus_count - len(targeted_selected),
                    weights=weights,
                    minimums=None,
                    rng=rng,
                )
            )
        targeted_selected.extend(
            _proportional_select(
                sentinel_pools,
                count=count - len(targeted_selected),
                weights=weights,
                minimums=None,
                rng=rng,
            )
        )
        if len(targeted_selected) < count:
            selected_ids = {item.pk for item in targeted_selected}
            remaining = {
                subject_id: [item for item in items if item.pk not in selected_ids]
                for subject_id, items in pools.items()
            }
            targeted_selected.extend(
                _proportional_select(
                    remaining,
                    count=count - len(targeted_selected),
                    weights=weights,
                    minimums=None,
                    rng=rng,
                )
            )
        return targeted_selected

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


def _validate_weak_subject_ids(
    weak_subject_ids: set[uuid.UUID],
    exam_cycle: ExamCycle,
) -> None:
    if not weak_subject_ids:
        return
    current_ids = set(
        Subject.objects.filter(
            pk__in=weak_subject_ids,
            exam_family=exam_cycle.exam_family,
            is_current=True,
            is_active=True,
        ).values_list("pk", flat=True)
    )
    if current_ids != weak_subject_ids:
        raise FormAssemblyError(
            "Selected weak subjects must be current, active subjects in the exam family."
        )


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

    valid_target_ids = set(
        Concept.objects.filter(
            pk__in=target_ids,
            is_current=True,
            is_active=True,
            topic__is_current=True,
            topic__is_active=True,
            topic__subject_id__in=weak_subject_ids,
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
    """Assemble and publish a complete form from the currently eligible content pool."""

    if mode not in TestForm.Mode.values:
        raise FormAssemblyError("Unknown assessment mode.")
    if not exam_cycle.is_published:
        raise FormAssemblyError("Only published exam cycles can be assessed.")
    blueprint = _resolve_blueprint(exam_cycle, blueprint)
    weightage_profile = _resolve_weightage(blueprint, weightage_profile)
    if mode == TestForm.Mode.FULL_MOCK and weightage_profile is None:
        raise FormAssemblyError("A full mock requires a current published weightage profile.")
    try:
        assert_local_preview_catalog_ready()
    except LocalDraftPreviewUnavailable as exc:
        raise FormAssemblyError(
            "The configured local question preview is unavailable because its exact release "
            "integrity check failed."
        ) from exc
    content_access_snapshot = current_content_access_snapshot(catalog_verified=True)
    feature_snapshot = dict(feature_snapshot or {})
    weak_ids = _normalise_weak_subject_ids(weak_subject_ids)
    _validate_weak_subject_ids(weak_ids, exam_cycle)
    target_ids = _resolve_target_concept_ids(
        values=target_concept_ids,
        mode=mode,
        exam_cycle=exam_cycle,
        weak_subject_ids=weak_ids,
    )
    if feature_snapshot.get("mistake_retest") and not target_ids:
        raise FormAssemblyError("Mistake retests require an exact target concept.")
    exact_targeting = bool(target_ids and feature_snapshot.get("mistake_retest"))

    if mode == TestForm.Mode.FULL_MOCK:
        expected_count = blueprint.total_questions
        if question_count is not None and question_count != expected_count:
            raise FormAssemblyError("A full mock must use the blueprint's exact question count.")
        question_count = expected_count
    else:
        question_count = question_count or DEFAULT_ITEM_COUNTS[TestForm.Mode(mode)]
    if question_count < 1 or question_count > 500:
        raise FormAssemblyError("Question count must be between 1 and 500.")

    requested_question_count = question_count
    rng = secrets.SystemRandom()
    assembly_run_id = str(uuid.uuid4())
    adaptive_curation = learner is not None and mode != TestForm.Mode.FULL_MOCK
    exposure = _learner_exposure_profile(learner)
    exposed_ids = set(exposure.counts)
    base_pool_query = (
        assessment_item_versions()
        .select_related("item", "source")
        .prefetch_related(
            "options",
            "concept_links__concept__topic__subject",
            "concept_links__concept__topic__domain",
        )
        .order_by("pk")
    )
    if learner is not None and mode == TestForm.Mode.FULL_MOCK:
        base_pool_query = base_pool_query.exclude(pk__in=exposed_ids)

    pools: defaultdict[uuid.UUID, list[ItemVersion]] = defaultdict(list)
    subject_names: dict[uuid.UUID, str] = {}
    target_ids_by_subject: defaultdict[uuid.UUID, set[uuid.UUID]] = defaultdict(set)
    if target_ids:
        for target_subject_id, target_concept_id in Concept.objects.filter(
            pk__in=target_ids
        ).values_list("topic__subject_id", "pk"):
            target_ids_by_subject[target_subject_id].add(target_concept_id)
    target_candidate_limits: dict[str, int] = {}
    weightage_entries: dict[uuid.UUID, WeightageEntry] = (
        {
            entry.subject_id: entry
            for entry in weightage_profile.entries.select_related("subject").all()
        }
        if weightage_profile
        else {}
    )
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
        if mode == TestForm.Mode.FULL_MOCK:
            entry = weightage_entries.get(subject.pk)
            if entry is not None:
                candidate_limit = max(candidate_limit, entry.minimum_coverage_questions)
        if subject.pk in weak_ids:
            candidate_limit = max(
                candidate_limit,
                question_count * 4 if adaptive_curation else question_count,
            )
        candidate_limit = min(candidate_limit, 500)
        candidate_limits[str(subject.pk)] = candidate_limit
        candidate_filters: dict[str, Any] = {
            "concept_links__role": ItemConcept.Role.PRIMARY,
            "concept_links__concept__topic__subject": subject,
        }
        subject_query = base_pool_query.filter(**candidate_filters).distinct()
        targeted_candidates: list[ItemVersion] = []
        targeted_candidate_ids: set[uuid.UUID] = set()
        for target_id in sorted(target_ids_by_subject.get(subject.pk, set()), key=str):
            target_candidate_limits[str(target_id)] = candidate_limit
            exact_primary_query = base_pool_query.filter(
                concept_links__role=ItemConcept.Role.PRIMARY,
                concept_links__concept_id=target_id,
                concept_links__concept__topic__subject=subject,
            ).distinct()
            if adaptive_curation:
                exact_primary_candidates = [
                    *exact_primary_query.exclude(pk__in=exposed_ids)[:candidate_limit],
                    *exact_primary_query.filter(pk__in=exposed_ids)[:candidate_limit],
                ]
            else:
                exact_primary_candidates = list(exact_primary_query[:candidate_limit])
            for item in exact_primary_candidates:
                if item.pk not in targeted_candidate_ids:
                    targeted_candidates.append(item)
                    targeted_candidate_ids.add(item.pk)
        if exact_targeting and not adaptive_curation:
            candidates = [] if subject.pk not in weak_ids else targeted_candidates
        elif target_ids and subject.pk in weak_ids:
            if adaptive_curation:
                broad_query = subject_query.exclude(pk__in=targeted_candidate_ids)
                broad_candidates = [
                    *broad_query.exclude(pk__in=exposed_ids)[:candidate_limit],
                    *broad_query.filter(pk__in=exposed_ids)[:candidate_limit],
                ]
            else:
                remaining_slots = max(0, candidate_limit - len(targeted_candidates))
                broad_candidates = (
                    list(subject_query.exclude(pk__in=targeted_candidate_ids)[:remaining_slots])
                    if remaining_slots
                    else []
                )
            candidates = targeted_candidates + broad_candidates
        else:
            if adaptive_curation:
                candidates = [
                    *subject_query.exclude(pk__in=exposed_ids)[:candidate_limit],
                    *subject_query.filter(pk__in=exposed_ids)[:candidate_limit],
                ]
            else:
                candidates = list(subject_query[:candidate_limit])
        valid_candidates = [item for item in _deduplicated_items(candidates) if _valid_item(item)]
        if valid_candidates:
            pools[subject.pk].extend(valid_candidates)
            subject_names[subject.pk] = subject.name
    target_candidate_counts = Counter(
        str(primary_concept_id)
        for items in pools.values()
        for item in items
        if (primary_concept_id := _primary_concept_id(item)) is not None
        and primary_concept_id in target_ids
    )
    target_candidate_count = sum(target_candidate_counts.values())
    fresh_target_candidate_count = sum(
        1
        for items in pools.values()
        for item in items
        if item.pk not in exposed_ids and _primary_concept_id(item) in target_ids
    )
    sentinel_candidate_count = sum(
        len(items) for subject_id, items in pools.items() if subject_id not in weak_ids
    )
    target_focus_required = 0
    target_minimum_per_concept = 0
    if target_ids and not adaptive_curation:
        target_focus_required = (
            question_count
            if exact_targeting
            else min(
                math.ceil(question_count * 0.7),
                question_count - 1
                if sentinel_candidate_count and question_count > 1
                else question_count,
            )
        )
        if len(target_ids) > target_focus_required:
            raise FormAssemblyError(
                f"The {target_focus_required}-item target focus cannot represent all "
                f"{len(target_ids)} selected target concepts."
            )
        if target_candidate_count < target_focus_required:
            raise FormAssemblyError(
                f"Only {target_candidate_count} fresh operational items match the selected "
                f"target concepts; {target_focus_required} are required for the frozen "
                "targeting policy."
            )
        target_minimum_per_concept = target_focus_required // len(target_ids)
        underfilled_target_count = sum(
            target_candidate_counts.get(str(concept_id), 0) < target_minimum_per_concept
            for concept_id in target_ids
        )
        if underfilled_target_count:
            raise FormAssemblyError(
                f"Each selected target concept requires at least "
                f"{target_minimum_per_concept} fresh operational items; "
                f"{underfilled_target_count} target concepts are underfilled."
            )
    exact_full_mock_quotas: dict[uuid.UUID, int] | None = None
    full_mock_distinct_requirements: dict[uuid.UUID, int] = {}
    if mode == TestForm.Mode.FULL_MOCK and weightage_profile is not None:
        exact_full_mock_quotas = {
            entry.subject_id: entry.expected_questions for entry in weightage_entries.values()
        }
        full_mock_distinct_requirements = {
            entry.subject_id: min(
                entry.expected_questions,
                assessment_item_versions()
                .filter(
                    concept_links__role=ItemConcept.Role.PRIMARY,
                    concept_links__concept__topic__subject_id=entry.subject_id,
                )
                .order_by()
                .values("concept_links__concept_id")
                .distinct()
                .count(),
            )
            for entry in weightage_entries.values()
        }
        distinct_primary_concepts = {
            subject_id: {
                concept_id
                for item in pools.get(subject_id, [])
                if (concept_id := _primary_concept_id(item)) is not None
            }
            for subject_id in exact_full_mock_quotas
        }
        underfilled_subjects = [
            entry
            for entry in weightage_entries.values()
            if len(pools.get(entry.subject_id, [])) < entry.expected_questions
            or len(distinct_primary_concepts.get(entry.subject_id, set()))
            < full_mock_distinct_requirements[entry.subject_id]
        ]
        if underfilled_subjects:
            available = sum(len(pools.get(entry.subject_id, [])) for entry in underfilled_subjects)
            distinct_available = sum(
                len(distinct_primary_concepts.get(entry.subject_id, set()))
                for entry in underfilled_subjects
            )
            required = sum(entry.expected_questions for entry in underfilled_subjects)
            distinct_required = sum(
                full_mock_distinct_requirements[entry.subject_id] for entry in underfilled_subjects
            )
            error_type = FullMockFreshnessError if learner is not None else FormAssemblyError
            raise error_type(
                f"Only {available} fresh operational items spanning {distinct_available} "
                f"distinct primary concepts are available across {len(underfilled_subjects)} "
                f"underfilled full-mock subjects; {required} items and {distinct_required} "
                "distinct "
                f"primary concepts are required by the frozen subject allocation and subject "
                "minimum-coverage floors."
            )
    if sum(map(len, pools.values())) < question_count and not adaptive_curation:
        error_type = (
            FullMockFreshnessError
            if mode == TestForm.Mode.FULL_MOCK and learner is not None
            else FormAssemblyError
        )
        raise error_type(
            f"Only {sum(map(len, pools.values()))} fresh operational items "
            "(from bounded subject candidates) are available; "
            f"{question_count} are required."
        )

    weights, minimums = _weightage_inputs(weightage_profile, pools)
    item_curation: dict[uuid.UUID, dict[str, Any]] = {}
    curation_tier_counts: dict[str, int] = {}
    if adaptive_curation and target_ids:
        selected, item_curation, curation_tier_counts = _adaptive_target_select(
            pools,
            count=question_count,
            weak_subject_ids=weak_ids,
            target_concept_ids=target_ids,
            mistake_retest=exact_targeting,
            weights=weights,
            exposure=exposure,
            rng=rng,
        )
    elif adaptive_curation:
        selected, item_curation, curation_tier_counts = _fresh_then_cooldown_select(
            pools,
            count=question_count,
            mode=mode,
            weak_subject_ids=weak_ids,
            weights=weights,
            minimums=minimums,
            exposure=exposure,
            rng=rng,
        )
    else:
        selected = _select_items(
            pools,
            count=question_count,
            mode=mode,
            weak_subject_ids=weak_ids,
            target_concept_ids=target_ids,
            exact_targeting=exact_targeting,
            target_minimum_per_concept=target_minimum_per_concept,
            weights=weights,
            minimums=minimums,
            exact_quotas=exact_full_mock_quotas,
            rng=rng,
        )
    if not selected:
        raise FormAssemblyError("No eligible operational item is available for this assessment.")
    if len(selected) != question_count:
        if not adaptive_curation:
            raise FormAssemblyError(
                "The operational pool cannot satisfy the requested constraints."
            )
        question_count = len(selected)
        feature_snapshot.update(
            {
                "catalog_limited_question_count": True,
                "requested_question_count": requested_question_count,
            }
        )
    contains_exposed_items = any(exposure.counts.get(item.pk, 0) > 0 for item in selected)
    if adaptive_curation and contains_exposed_items:
        feature_snapshot.update(
            {
                "contains_exposed_items": True,
                "score_comparability": "reduced_item_freshness",
            }
        )
    rng.shuffle(selected)
    realized_subject_counts = Counter(
        str(selected_subject.pk)
        for item in selected
        if (selected_subject := _primary_subject(item)) is not None
    )
    realized_target_concept_counts = Counter(
        str(primary_concept_id)
        for item in selected
        if (primary_concept_id := _primary_concept_id(item)) is not None
        and primary_concept_id in target_ids
    )
    realized_target_concept_count = sum(realized_target_concept_counts.values())
    realized_primary_concepts_by_subject: defaultdict[str, set[uuid.UUID]] = defaultdict(set)
    for item in selected:
        selected_subject = _primary_subject(item)
        primary_concept_id = _primary_concept_id(item)
        if selected_subject is not None and primary_concept_id is not None:
            realized_primary_concepts_by_subject[str(selected_subject.pk)].add(primary_concept_id)
    if (
        target_ids
        and not adaptive_curation
        and any(
            realized_target_concept_counts.get(str(concept_id), 0) < target_minimum_per_concept
            for concept_id in target_ids
        )
    ):
        raise FormAssemblyError(
            "The operational pool could not realize every selected target concept quota."
        )
    if mode == TestForm.Mode.FULL_MOCK:
        under_realized_subjects = [
            entry
            for entry in weightage_entries.values()
            if realized_subject_counts.get(str(entry.subject_id), 0) != entry.expected_questions
            or len(realized_primary_concepts_by_subject.get(str(entry.subject_id), set()))
            != full_mock_distinct_requirements[entry.subject_id]
        ]
        if under_realized_subjects:
            raise FormAssemblyError(
                "The operational pool could not realize the frozen full-mock subject allocation, "
                "distinct-primary-concept breadth, and minimum-coverage floors."
            )
    if adaptive_curation and target_ids:
        targeting_strategy = "exact_weakness_then_transfer_and_surprise"
    elif exact_targeting:
        targeting_strategy = "exact_mistake_retest"
    elif target_ids:
        targeting_strategy = "weak_focus_with_sentinel_coverage"
    elif mode == TestForm.Mode.PATHFINDER:
        targeting_strategy = "diagnostic_breadth"
    elif mode == TestForm.Mode.FULL_MOCK:
        targeting_strategy = "full_mock_blueprint"
    elif mode == TestForm.Mode.TARGETED and weak_ids:
        targeting_strategy = "weak_subject_focus_with_sentinel_coverage"
    elif mode == TestForm.Mode.MIXED and weak_ids:
        targeting_strategy = "weightage_with_weak_subject_boost"
    else:
        targeting_strategy = "subject_weighted"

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
            "content_access": content_access_snapshot,
            # Compatibility input is recorded only as a boolean. It intentionally
            # cannot make item or option order predictable in a scored assessment.
            "caller_seed_supplied": seed is not None,
            "weak_subject_ids": sorted(map(str, weak_ids)),
            "target_concept_ids": sorted(map(str, target_ids)),
            "targeting_strategy": targeting_strategy,
            "fresh_items_only": learner is not None and not contains_exposed_items,
            "freshness_basis": "first_seen_item_versions",
            "requested_question_count": requested_question_count,
            "realized_question_count": question_count,
            "catalog_limited_question_count": question_count < requested_question_count,
            "curation_tier_counts": curation_tier_counts,
            "cooldown_policy": {
                "immediate_scope": "latest_served_attempt",
                "preference": "fresh_then_oldest_non_immediate_then_immediate",
                "exact_concept_share_cap": "40_percent_with_per_concept_cap",
                "recurring_wrong_threshold": 3,
                "recurring_wrong_exact_cap": 1,
            },
            "contains_exposed_items": contains_exposed_items,
            "immediate_repeat_count": sum(
                item.pk in exposure.immediate_item_ids for item in selected
            ),
            "subject_pool_sizes": {
                str(subject_id): {"name": subject_names[subject_id], "count": len(items)}
                for subject_id, items in pools.items()
            },
            "candidate_limits": candidate_limits,
            "target_candidate_limits": {
                concept_id: target_candidate_limits[concept_id]
                for concept_id in sorted(target_candidate_limits)
            },
            "target_candidate_count": target_candidate_count,
            "fresh_target_candidate_count": fresh_target_candidate_count,
            "target_candidate_counts": {
                str(concept_id): target_candidate_counts.get(str(concept_id), 0)
                for concept_id in sorted(target_ids, key=str)
            },
            "target_minimum_per_concept": target_minimum_per_concept,
            "sentinel_candidate_count": sentinel_candidate_count,
            "full_mock_distinct_concept_requirements": {
                str(subject_id): count
                for subject_id, count in sorted(
                    full_mock_distinct_requirements.items(),
                    key=lambda item: str(item[0]),
                )
            },
            "realized_subject_counts": dict(sorted(realized_subject_counts.items())),
            "realized_distinct_primary_concepts": {
                subject_id: len(concept_ids)
                for subject_id, concept_ids in sorted(realized_primary_concepts_by_subject.items())
            },
            "realized_target_concept_count": realized_target_concept_count,
            "realized_target_concept_counts": {
                str(concept_id): realized_target_concept_counts.get(str(concept_id), 0)
                for concept_id in sorted(target_ids, key=str)
            },
            "recurring_wrong_counts": {
                str(concept_id): exposure.wrong_counts_by_concept.get(concept_id, 0)
                for concept_id in sorted(target_ids, key=str)
            },
        },
        feature_snapshot=feature_snapshot,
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
            weightage_entry = weightage_entries.get(primary_subject.pk) if primary_subject else None
            weightage_context = None
            if weightage_profile is not None and weightage_entry is not None:
                weightage_context = {
                    "profile_name": weightage_profile.name,
                    "expected_questions": weightage_entry.expected_questions,
                    "total_questions": blueprint.total_questions,
                    "provenance": weightage_profile.provenance,
                    "is_official": weightage_profile.is_official,
                    "confidence": weightage_profile.confidence,
                    "entry_confidence": _decimal_string(weightage_entry.confidence),
                    "basis_label": (
                        "Official published allocation"
                        if weightage_profile.is_official
                        else "Editorial estimate, not an official NBEMS allocation"
                    ),
                    "disclaimer": weightage_profile.disclaimer,
                }
            snapshot_subject_id = str(primary_subject.pk) if primary_subject else ""
            snapshot_concept_id = str(primary_link.concept_id)
            curation = item_curation.get(item.pk, {})
            frozen_items.append(
                FormItem(
                    test_form=form,
                    section=section,
                    item_version=item,
                    position=position,
                    global_position=global_position,
                    frozen_option_order=[str(option.pk) for option in options],
                    selection_metadata={
                        "subject_id": snapshot_subject_id or None,
                        "primary_concept_id": snapshot_concept_id,
                        "difficulty": _decimal_string(item.difficulty),
                        "policy_version": ASSEMBLY_POLICY_VERSION,
                        "curation": curation,
                        "selection_rationale": build_selection_rationale_snapshot(
                            mode=mode,
                            subject_id=snapshot_subject_id,
                            subject_name=primary_subject.name if primary_subject else "",
                            concept_id=snapshot_concept_id,
                            concept_name=primary_link.concept.name,
                            weak_subject_ids={str(value) for value in weak_ids},
                            target_concept_ids={str(value) for value in target_ids},
                            feature_snapshot=feature_snapshot,
                            weightage=weightage_context,
                            curation=curation,
                        ),
                        "source_snapshot": build_source_snapshot(
                            provenance=item.source.provenance,
                            title=item.source.title,
                            publisher=item.source.publisher,
                            publication_year=item.source.publication_year,
                        ),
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
