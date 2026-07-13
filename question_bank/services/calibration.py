from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from django.db import transaction

from assessments.models import Attempt, AttemptAnswer
from question_bank.models import ContentSource, ItemCalibrationSnapshot, ItemVersion

CALIBRATABLE_STATUSES = (ItemVersion.Status.FIELD_TEST, ItemVersion.Status.OPERATIONAL)
CALIBRATABLE_PROVENANCE = (
    ContentSource.Provenance.ORIGINAL,
    ContentSource.Provenance.LICENSED,
    ContentSource.Provenance.OPEN_LICENSE,
    ContentSource.Provenance.PUBLIC_DOMAIN,
)


@dataclass(frozen=True, slots=True)
class CalibrationResult:
    item_version_id: str
    status: str
    reason: str
    sample_size: int
    facility: Decimal | None = None
    difficulty_estimate: Decimal | None = None
    discrimination: Decimal | None = None
    snapshot_id: str | None = None


def _correlation(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 2 or len(xs) != len(ys):
        return None
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    variance_x = sum((value - mean_x) ** 2 for value in xs)
    variance_y = sum((value - mean_y) ** 2 for value in ys)
    if variance_x <= 0 or variance_y <= 0:
        return None
    covariance = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True))
    return max(-1.0, min(1.0, covariance / math.sqrt(variance_x * variance_y)))


def _quantized(value: float, places: str) -> Decimal:
    return Decimal(str(value)).quantize(Decimal(places))


@transaction.atomic
def calibrate_item_version(
    *,
    item_version: ItemVersion,
    min_responses: int = 30,
    operator: str,
    dry_run: bool = False,
) -> CalibrationResult:
    if min_responses < 1 or min_responses > 1_000_000:
        raise ValueError("min_responses must be between 1 and 1000000.")
    operator = operator.strip()
    if not operator:
        raise ValueError("A named calibration operator is required.")
    version = (
        ItemVersion.objects.select_for_update()
        .select_related("item", "source")
        .get(pk=item_version.pk)
    )
    if (
        version.status not in CALIBRATABLE_STATUSES
        or version.item.development_only
        or version.source.provenance not in CALIBRATABLE_PROVENANCE
    ):
        return CalibrationResult(
            item_version_id=str(version.pk),
            status="SKIPPED",
            reason="Only governed field-test or operational content is calibratable.",
            sample_size=0,
        )

    answers = list(
        AttemptAnswer.objects.filter(
            form_item__item_version=version,
            attempt__status=Attempt.Status.COMPLETED,
            first_seen_at__isnull=False,
            state__in=(AttemptAnswer.State.ANSWERED, AttemptAnswer.State.OMITTED),
            awarded_points__isnull=False,
            attempt__result__isnull=False,
        )
        .select_related("attempt__result", "attempt__test_form")
        .order_by("pk")
    )
    sample_size = len(answers)
    if sample_size < min_responses:
        return CalibrationResult(
            item_version_id=str(version.pk),
            status="SKIPPED",
            reason=(
                f"At least {min_responses} completed, actually exposed responses are required."
            ),
            sample_size=sample_size,
        )

    evidence_payload = [
        {
            "answer_id": str(answer.pk),
            "state": answer.state,
            "correct": answer.is_correct is True,
            "points": str(answer.awarded_points),
            "result_score": str(answer.attempt.result.score),
            "result_maximum": str(answer.attempt.result.maximum_score),
        }
        for answer in answers
    ]
    evidence_fingerprint = hashlib.sha256(
        json.dumps(evidence_payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    existing = ItemCalibrationSnapshot.objects.filter(
        item_version=version,
        evidence_fingerprint=evidence_fingerprint,
    ).first()
    if existing is not None:
        return CalibrationResult(
            item_version_id=str(version.pk),
            status="UNCHANGED",
            reason="This completed-response evidence has already been calibrated.",
            sample_size=existing.sample_size,
            facility=existing.facility,
            difficulty_estimate=existing.difficulty_estimate,
            discrimination=existing.discrimination,
            snapshot_id=str(existing.pk),
        )

    outcomes = [1.0 if answer.is_correct is True else 0.0 for answer in answers]
    rest_scores: list[float] = []
    for answer in answers:
        result = answer.attempt.result
        awarded_points = answer.awarded_points
        if awarded_points is None:  # Defensive: the evidence query excludes this state.
            raise ValueError("Calibration evidence is missing awarded points.")
        correct_marks = Decimal(answer.attempt.test_form.scoring_policy_snapshot["marks_correct"])
        rest_maximum = result.maximum_score - correct_marks
        if rest_maximum > 0:
            rest_scores.append(float((result.score - awarded_points) / rest_maximum))
        else:
            rest_scores.append(0.0)
    facility = _quantized(sum(outcomes) / sample_size, "0.00001")
    difficulty_estimate = _quantized(1.0 - float(facility), "0.00001")
    correlation = _correlation(outcomes, rest_scores)
    discrimination = _quantized(correlation, "0.000001") if correlation is not None else None
    if dry_run:
        return CalibrationResult(
            item_version_id=str(version.pk),
            status="WOULD_CALIBRATE",
            reason="Dry run; no calibration snapshot was written.",
            sample_size=sample_size,
            facility=facility,
            difficulty_estimate=difficulty_estimate,
            discrimination=discrimination,
        )

    snapshot = ItemCalibrationSnapshot.objects.create(
        item_version=version,
        evidence_fingerprint=evidence_fingerprint,
        sample_size=sample_size,
        correct_count=sum(int(value) for value in outcomes),
        facility=facility,
        difficulty_estimate=difficulty_estimate,
        discrimination=discrimination,
        operator=operator[:255],
        item_status_snapshot=version.status,
        source_provenance_snapshot=version.source.provenance,
    )
    return CalibrationResult(
        item_version_id=str(version.pk),
        status="CALIBRATED",
        reason="Immutable calibration snapshot created; serving status was not changed.",
        sample_size=sample_size,
        facility=facility,
        difficulty_estimate=difficulty_estimate,
        discrimination=discrimination,
        snapshot_id=str(snapshot.pk),
    )


def calibrate_eligible_items(
    *,
    min_responses: int = 30,
    operator: str,
    dry_run: bool = False,
    item_version_ids: list[Any] | None = None,
) -> list[CalibrationResult]:
    if item_version_ids:
        # Explicit scopes are reported even when ineligible, so operators can see a safe SKIPPED
        # result for drafts/synthetic content rather than mistaking an empty report for success.
        versions = ItemVersion.objects.filter(pk__in=item_version_ids).order_by("pk")
    else:
        versions = ItemVersion.objects.filter(status__in=CALIBRATABLE_STATUSES).order_by("pk")
    return [
        calibrate_item_version(
            item_version=version,
            min_responses=min_responses,
            operator=operator,
            dry_run=dry_run,
        )
        for version in versions
    ]
