from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from accounts.models import Learner
from assessments.exceptions import (
    AssessmentContentUnavailable,
    AssessmentNotFound,
    IdempotencyConflict,
    InvalidAttemptState,
    ResponseMutationLimitReached,
    SectionLocked,
)
from assessments.limits import response_event_limit
from assessments.models import (
    Attempt,
    AttemptAnswer,
    AttemptResult,
    AttemptSection,
    FormItem,
    OutboxEvent,
    ResponseEvent,
    TestForm,
)
from assessments.opaque_tokens import resolve_question_token
from question_bank.models import ItemConcept, ItemOption, ItemVersion
from question_bank.services.content_access import assessment_item_versions


@dataclass(frozen=True, slots=True)
class SectionNavigationEntry:
    form_item: FormItem
    state: str
    review_flag: bool


@dataclass(frozen=True, slots=True)
class CurrentDelivery:
    attempt: Attempt
    form_item: FormItem
    answer: AttemptAnswer
    section_state: AttemptSection
    server_time: datetime
    remaining_seconds: int
    answered_count: int
    section_item_count: int
    navigation: tuple[SectionNavigationEntry, ...]


def calculate_score(
    *,
    correct: int,
    incorrect: int,
    omitted: int,
    marks_correct: Decimal,
    marks_incorrect: Decimal,
    marks_unanswered: Decimal,
) -> Decimal:
    if min(correct, incorrect, omitted) < 0:
        raise ValueError("Answer counts cannot be negative.")
    return marks_correct * correct + marks_incorrect * incorrect + marks_unanswered * omitted


def _locked_attempt(*, attempt_id: UUID | str, learner: Learner) -> Attempt:
    try:
        return (
            Attempt.objects.select_for_update(of=("self",))
            .select_related("test_form")
            .get(pk=attempt_id, learner=learner)
        )
    except (Attempt.DoesNotExist, ValueError) as exc:
        raise AssessmentNotFound("Assessment not found.") from exc


def _ordered_section_states(attempt: Attempt) -> list[AttemptSection]:
    return list(
        AttemptSection.objects.select_for_update()
        .filter(attempt=attempt)
        .select_related("section")
        .order_by("section__position")
    )


def assert_form_content_available(attempt: Attempt) -> None:
    """Lock and revalidate every frozen item before an in-flight attempt can progress."""

    frozen_version_ids = list(
        FormItem.objects.filter(test_form_id=attempt.test_form_id)
        .order_by("item_version_id")
        .values_list("item_version_id", flat=True)
    )
    locked_version_ids = list(
        ItemVersion.objects.select_for_update()
        .filter(pk__in=frozen_version_ids)
        .order_by("pk")
        .values_list("pk", flat=True)
    )
    if (
        len(frozen_version_ids) != attempt.test_form.total_items
        or locked_version_ids != frozen_version_ids
    ):
        raise AssessmentContentUnavailable()
    eligible_ids = set(
        assessment_item_versions().filter(pk__in=locked_version_ids).values_list("pk", flat=True)
    )
    if len(eligible_ids) != len(locked_version_ids):
        raise AssessmentContentUnavailable()


def _activate_section(state: AttemptSection, *, started_at: datetime) -> None:
    state.status = AttemptSection.Status.ACTIVE
    state.started_at = started_at
    state.deadline_at = started_at + timedelta(seconds=state.section.duration_seconds)
    state.locked_at = None
    state.save(update_fields=("status", "started_at", "deadline_at", "locked_at", "updated_at"))


def _lock_section(state: AttemptSection, *, locked_at: datetime) -> None:
    state.status = AttemptSection.Status.LOCKED
    state.locked_at = locked_at
    state.save(update_fields=("status", "locked_at", "updated_at"))


def _active_section_deadline(state: AttemptSection) -> datetime:
    if state.deadline_at is None:
        raise InvalidAttemptState("Active section delivery state is missing its deadline.")
    return state.deadline_at


def _sync_section_timers(attempt: Attempt, *, now: datetime) -> list[AttemptSection]:
    """Lazily apply every server deadline, including time elapsed while disconnected."""

    states = _ordered_section_states(attempt)
    while True:
        active = next(
            (state for state in states if state.status == AttemptSection.Status.ACTIVE), None
        )
        if active is None:
            break
        deadline = _active_section_deadline(active)
        if deadline > now:
            break
        transition_at = deadline
        _lock_section(active, locked_at=transition_at)
        next_state = next(
            (
                state
                for state in states
                if state.section.position > active.section.position
                and state.status == AttemptSection.Status.PENDING
            ),
            None,
        )
        if next_state is None:
            attempt.current_section = None
            attempt.save(update_fields=("current_section", "updated_at"))
            break
        _activate_section(next_state, started_at=transition_at)
        attempt.current_section = next_state.section
        attempt.save(update_fields=("current_section", "updated_at"))
    return states


@transaction.atomic
def start_attempt(
    *,
    attempt_id: UUID | str,
    learner: Learner,
    now: datetime | None = None,
) -> Attempt:
    attempt = _locked_attempt(attempt_id=attempt_id, learner=learner)
    if attempt.status == Attempt.Status.COMPLETED:
        return attempt
    if attempt.status in {Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE}:
        assert_form_content_available(attempt)
    if attempt.status == Attempt.Status.ACTIVE:
        _sync_section_timers(attempt, now=now or timezone.now())
        return attempt
    if attempt.status != Attempt.Status.NOT_STARTED:
        raise InvalidAttemptState("Only a not-started assessment can be started.")
    if attempt.test_form.status != TestForm.Status.PUBLISHED:
        raise InvalidAttemptState("This assessment form is not available.")

    sections = list(attempt.test_form.sections.order_by("position"))
    if not sections:
        raise InvalidAttemptState("This assessment form has no sections.")
    existing_states = AttemptSection.objects.filter(attempt=attempt)
    if existing_states.exists():
        raise InvalidAttemptState("Section delivery state already exists for this attempt.")
    states = [
        AttemptSection.objects.create(attempt=attempt, section=section) for section in sections
    ]

    started_at = now or timezone.now()
    attempt.status = Attempt.Status.ACTIVE
    attempt.started_at = started_at
    attempt.current_section = sections[0]
    attempt.save(update_fields=("status", "started_at", "current_section", "updated_at"))
    _activate_section(states[0], started_at=started_at)
    return attempt


@transaction.atomic
def abandon_attempt(
    *,
    attempt_id: UUID | str,
    learner: Learner,
    now: datetime | None = None,
) -> Attempt:
    """Terminally abandon an owned in-flight attempt and release its delivery lock."""

    attempt = _locked_attempt(attempt_id=attempt_id, learner=learner)
    if attempt.status == Attempt.Status.ABANDONED:
        return attempt
    if attempt.status not in {Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE}:
        raise InvalidAttemptState("Only an in-flight assessment can be abandoned.")

    abandoned_at = now or timezone.now()
    if attempt.status == Attempt.Status.ACTIVE:
        states = _sync_section_timers(attempt, now=abandoned_at)
        active = next(
            (state for state in states if state.status == AttemptSection.Status.ACTIVE), None
        )
        if active is not None:
            _lock_section(active, locked_at=abandoned_at)

    attempt.status = Attempt.Status.ABANDONED
    attempt.abandoned_at = abandoned_at
    attempt.current_section = None
    attempt.save(update_fields=("status", "abandoned_at", "current_section", "updated_at"))
    OutboxEvent.objects.get_or_create(
        deduplication_key=f"assessment.attempt.abandoned:{attempt.pk}",
        defaults={
            "topic": "assessment.attempt.abandoned",
            "aggregate_type": "Attempt",
            "aggregate_id": attempt.pk,
            "payload": {
                "attempt_id": str(attempt.pk),
                "learner_id": str(attempt.learner_id),
                "test_form_id": str(attempt.test_form_id),
                "mode": attempt.test_form.mode,
            },
        },
    )
    return attempt


@transaction.atomic
def get_current_item(
    *,
    attempt_id: UUID | str,
    learner: Learner,
    question_token: str | None = None,
    position: int | None = None,
    now: datetime | None = None,
) -> CurrentDelivery:
    if question_token is not None and position is not None:
        raise InvalidAttemptState("Choose a question token or position, not both.")
    if position is not None and position < 1:
        raise AssessmentNotFound("Question not found.")

    attempt = _locked_attempt(attempt_id=attempt_id, learner=learner)
    if attempt.status != Attempt.Status.ACTIVE:
        raise InvalidAttemptState("The assessment is not active.")
    assert_form_content_available(attempt)
    current_time = now or timezone.now()
    states = _sync_section_timers(attempt, now=current_time)
    active = next((state for state in states if state.status == AttemptSection.Status.ACTIVE), None)
    if active is None:
        raise SectionLocked("No section is currently available.")

    form_items = list(
        FormItem.objects.filter(section=active.section)
        .select_related("item_version", "item_version__source", "section")
        .prefetch_related("item_version__options")
        .order_by("position")
    )
    answers = {
        answer.form_item_id: answer
        for answer in AttemptAnswer.objects.filter(
            attempt=attempt,
            form_item__section=active.section,
        ).select_related("selected_option")
    }
    if question_token is not None:
        requested_item = resolve_question_token(attempt=attempt, token=question_token)
        form_item = next(
            (item for item in form_items if item.pk == requested_item.pk),
            None,
        )
        if form_item is None:
            raise SectionLocked("Only questions in the active section are available.")
    elif position is not None:
        form_item = next((item for item in form_items if item.position == position), None)
        if form_item is None:
            raise AssessmentNotFound("Question not found.")
    else:
        form_item = next(
            (
                item
                for item in form_items
                if item.pk not in answers
                or answers[item.pk].state == AttemptAnswer.State.UNANSWERED
            ),
            None,
        )
        if form_item is None:
            form_item = next(
                (item for item in form_items if answers[item.pk].review_flag),
                form_items[0],
            )
    answer, _ = AttemptAnswer.objects.get_or_create(
        attempt=attempt,
        attempt_section=active,
        form_item=form_item,
        defaults={"first_seen_at": current_time},
    )
    answers[form_item.pk] = answer
    answered_count = sum(
        answer.state in {AttemptAnswer.State.ANSWERED, AttemptAnswer.State.OMITTED}
        for answer in answers.values()
    )
    deadline = _active_section_deadline(active)
    return CurrentDelivery(
        attempt=attempt,
        form_item=form_item,
        answer=answer,
        section_state=active,
        server_time=current_time,
        remaining_seconds=max(0, int((deadline - current_time).total_seconds())),
        answered_count=answered_count,
        section_item_count=len(form_items),
        navigation=tuple(
            SectionNavigationEntry(
                form_item=item,
                state=(
                    answers[item.pk].state if item.pk in answers else AttemptAnswer.State.UNANSWERED
                ),
                review_flag=answers[item.pk].review_flag if item.pk in answers else False,
            )
            for item in form_items
        ),
    )


def _response_fingerprint(
    *,
    item_version_id: UUID | str,
    selected_option_id: UUID | str | None,
    omitted: bool,
    review_flag: bool,
    confidence: int | None,
    latency_ms: int | None,
    client_answered_at: datetime | None,
) -> str:
    payload = {
        "item_version_id": str(item_version_id),
        "selected_option_id": str(selected_option_id) if selected_option_id else None,
        "omitted": omitted,
        "review_flag": review_flag,
        "confidence": confidence,
        "latency_ms": latency_ms,
        "client_answered_at": client_answered_at.isoformat() if client_answered_at else None,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@transaction.atomic
def record_response(
    *,
    attempt_id: UUID | str,
    learner: Learner,
    item_version_id: UUID | str,
    idempotency_key: str,
    selected_option_id: UUID | str | None = None,
    omitted: bool = False,
    review_flag: bool = False,
    confidence: int | None = None,
    latency_ms: int | None = None,
    client_answered_at: datetime | None = None,
    now: datetime | None = None,
) -> ResponseEvent:
    if not idempotency_key or len(idempotency_key) > 128:
        raise IdempotencyConflict("A valid idempotency key is required.")
    if omitted and selected_option_id is not None:
        raise InvalidAttemptState("An omitted response cannot select an option.")
    if not omitted and selected_option_id is None:
        raise InvalidAttemptState("Select an option or explicitly mark the item omitted.")
    if confidence is not None and not 1 <= confidence <= 5:
        raise InvalidAttemptState("Confidence must be between 1 and 5.")
    if latency_ms is not None and not 0 <= latency_ms <= 86_400_000:
        raise InvalidAttemptState("Response latency is outside the accepted range.")

    fingerprint = _response_fingerprint(
        item_version_id=item_version_id,
        selected_option_id=selected_option_id,
        omitted=omitted,
        review_flag=review_flag,
        confidence=confidence,
        latency_ms=latency_ms,
        client_answered_at=client_answered_at,
    )
    attempt = _locked_attempt(attempt_id=attempt_id, learner=learner)
    existing = ResponseEvent.objects.filter(
        attempt=attempt,
        idempotency_key=idempotency_key,
    ).first()
    if existing is not None:
        if existing.request_fingerprint != fingerprint:
            raise IdempotencyConflict("The idempotency key was already used for another response.")
        return existing
    if attempt.status != Attempt.Status.ACTIVE:
        raise InvalidAttemptState("The assessment is not active.")
    assert_form_content_available(attempt)

    current_time = now or timezone.now()
    states = _sync_section_timers(attempt, now=current_time)
    active = next((state for state in states if state.status == AttemptSection.Status.ACTIVE), None)
    if active is None:
        raise SectionLocked("The section deadline has passed.")
    try:
        normalized_item_version_id = UUID(str(item_version_id))
        form_item = FormItem.objects.select_related("item_version", "section").get(
            test_form=attempt.test_form,
            item_version_id=normalized_item_version_id,
        )
    except (FormItem.DoesNotExist, ValueError) as exc:
        raise AssessmentNotFound("The item is not part of this assessment.") from exc
    if form_item.section_id != active.section_id:
        raise SectionLocked("Responses are accepted only for the active section.")
    if (
        ResponseEvent.objects.filter(attempt=attempt, form_item=form_item).count()
        >= response_event_limit()
    ):
        raise ResponseMutationLimitReached(
            "The response-change limit for this question has been reached."
        )

    selected_option = None
    response_state = AttemptAnswer.State.OMITTED
    if not omitted:
        if selected_option_id is None:
            raise InvalidAttemptState("Select an option or explicitly mark the item omitted.")
        try:
            selected_option = ItemOption.objects.get(
                pk=UUID(str(selected_option_id)),
                version_id=form_item.item_version_id,
            )
        except (ItemOption.DoesNotExist, ValueError) as exc:
            raise AssessmentNotFound("The option does not belong to this item.") from exc
        response_state = AttemptAnswer.State.ANSWERED

    answer, _ = AttemptAnswer.objects.select_for_update().get_or_create(
        attempt=attempt,
        form_item=form_item,
        defaults={
            "attempt_section": active,
            "first_seen_at": current_time,
        },
    )
    prior_state = answer.state
    prior_selection_id = answer.selected_option_id
    answer_changed = prior_state != AttemptAnswer.State.UNANSWERED and (
        prior_state != response_state or prior_selection_id != getattr(selected_option, "pk", None)
    )
    answer_change_count = answer.answer_change_count + int(answer_changed)

    policy = attempt.test_form.scoring_policy_snapshot
    if response_state == AttemptAnswer.State.ANSWERED:
        is_correct = bool(selected_option and selected_option.is_correct)
        deterministic_points = Decimal(
            policy["marks_correct"] if is_correct else policy["marks_incorrect"]
        )
    else:
        is_correct = None
        deterministic_points = Decimal(policy["marks_unanswered"])

    event = ResponseEvent.objects.create(
        attempt=attempt,
        learner=learner,
        attempt_section=active,
        form_item=form_item,
        idempotency_key=idempotency_key,
        request_fingerprint=fingerprint,
        prior_state=prior_state,
        response_state=response_state,
        selected_option=selected_option,
        server_received_at=current_time,
        client_answered_at=client_answered_at,
        latency_ms=latency_ms,
        answer_change_count=answer_change_count,
        review_flag=review_flag,
        confidence=confidence,
        is_correct=is_correct,
        deterministic_points=deterministic_points,
    )
    timing_anchor = answer.answered_at or answer.first_seen_at or current_time
    server_elapsed_ms = max(0, int((current_time - timing_anchor).total_seconds() * 1000))
    section_cap_ms = active.section.duration_seconds * 1000
    answer.state = response_state
    answer.selected_option = selected_option
    answer.answered_at = current_time
    answer.answer_change_count = answer_change_count
    answer.review_flag = review_flag
    answer.confidence = confidence
    answer.last_latency_ms = latency_ms
    answer.total_time_ms += min(server_elapsed_ms, section_cap_ms)
    answer.save(
        update_fields=(
            "state",
            "selected_option",
            "answered_at",
            "answer_change_count",
            "review_flag",
            "confidence",
            "last_latency_ms",
            "total_time_ms",
            "updated_at",
        )
    )
    return event


@transaction.atomic
def complete_section(
    *,
    attempt_id: UUID | str,
    learner: Learner,
    section_id: UUID | str,
    now: datetime | None = None,
) -> AttemptSection:
    attempt = _locked_attempt(attempt_id=attempt_id, learner=learner)
    if attempt.status != Attempt.Status.ACTIVE:
        raise InvalidAttemptState("The assessment is not active.")
    assert_form_content_available(attempt)
    current_time = now or timezone.now()
    states = _sync_section_timers(attempt, now=current_time)
    try:
        requested = next(state for state in states if str(state.section_id) == str(section_id))
    except StopIteration as exc:
        raise AssessmentNotFound("Section not found.") from exc
    if requested.status == AttemptSection.Status.LOCKED:
        return requested
    if requested.status != AttemptSection.Status.ACTIVE:
        raise SectionLocked("Only the active section can be completed.")
    deadline = _active_section_deadline(requested)
    if attempt.test_form.mode == TestForm.Mode.FULL_MOCK and deadline > current_time:
        raise InvalidAttemptState("Timed full-mock sections cannot be advanced early.")

    _lock_section(requested, locked_at=current_time)
    next_state = next(
        (
            state
            for state in states
            if state.section.position > requested.section.position
            and state.status == AttemptSection.Status.PENDING
        ),
        None,
    )
    if next_state is None:
        attempt.current_section = None
    else:
        _activate_section(next_state, started_at=current_time)
        attempt.current_section = next_state.section
    attempt.save(update_fields=("current_section", "updated_at"))
    return requested


def _new_bucket(identifier: str, code: str, name: str, *, position: int | None = None) -> dict:
    bucket: dict[str, Any] = {
        "id": identifier,
        "code": code,
        "name": name,
        "total": 0,
        "correct": 0,
        "incorrect": 0,
        "omitted": 0,
        "score": Decimal("0"),
        "time_ms": 0,
    }
    if position is not None:
        bucket["position"] = position
    return bucket


def _update_bucket(bucket: dict[str, Any], *, outcome: str, points: Decimal, time_ms: int) -> None:
    bucket["total"] += 1
    bucket[outcome] += 1
    bucket["score"] += points
    bucket["time_ms"] += time_ms


def _finalize_bucket(bucket: dict[str, Any]) -> dict[str, Any]:
    total = bucket["total"]
    attempted = bucket["correct"] + bucket["incorrect"]
    result = dict(bucket)
    result["score"] = _decimal_string(bucket["score"])
    result["accuracy_percent"] = round(100 * bucket["correct"] / total, 2) if total else 0.0
    result["attempted_accuracy_percent"] = (
        round(100 * bucket["correct"] / attempted, 2) if attempted else None
    )
    result["average_time_seconds"] = round(bucket["time_ms"] / total / 1000, 2) if total else 0.0
    return result


def _decimal_string(value: Decimal) -> str:
    return format(value, "f")


def _score_attempt(attempt: Attempt) -> AttemptResult:
    existing = AttemptResult.objects.filter(attempt=attempt).first()
    if existing is not None:
        return existing
    started_at = attempt.started_at
    completed_at = attempt.completed_at
    if started_at is None or completed_at is None:
        raise InvalidAttemptState("Completed assessment is missing its timing metadata.")

    form_items = list(
        FormItem.objects.filter(test_form=attempt.test_form)
        .select_related("section", "item_version")
        .prefetch_related(
            "item_version__options",
            "item_version__concept_links__concept__topic__subject",
        )
        .order_by("global_position")
    )
    answers = {
        answer.form_item_id: answer
        for answer in AttemptAnswer.objects.filter(attempt=attempt).select_related(
            "selected_option"
        )
    }
    section_states = {
        state.section_id: state
        for state in AttemptSection.objects.filter(attempt=attempt).select_related("section")
    }
    policy = attempt.test_form.scoring_policy_snapshot
    correct_marks = Decimal(policy["marks_correct"])
    incorrect_marks = Decimal(policy["marks_incorrect"])
    unanswered_marks = Decimal(policy["marks_unanswered"])

    score = Decimal("0")
    correct_count = incorrect_count = omitted_count = 0
    section_buckets: dict[str, dict[str, Any]] = {}
    subject_buckets: dict[str, dict[str, Any]] = {}
    concept_buckets: dict[str, dict[str, Any]] = {}
    total_time_ms = 0
    expected_time_ms = 0
    slow_count = 0

    for form_item in form_items:
        answer = answers.get(form_item.pk)
        if answer is None:
            try:
                attempt_section = section_states[form_item.section_id]
            except KeyError as exc:
                raise InvalidAttemptState(
                    "A frozen form section is missing its attempt delivery state."
                ) from exc
            answer = AttemptAnswer.objects.create(
                attempt=attempt,
                attempt_section=attempt_section,
                form_item=form_item,
                state=AttemptAnswer.State.OMITTED,
                first_seen_at=None,
            )
            answers[form_item.pk] = answer
        time_ms = answer.total_time_ms if answer else 0
        total_time_ms += time_ms
        expected_ms = form_item.item_version.estimated_seconds * 1000
        expected_time_ms += expected_ms
        slow_count += int(time_ms > expected_ms)
        if answer and answer.state == AttemptAnswer.State.ANSWERED:
            is_correct = bool(answer.selected_option and answer.selected_option.is_correct)
            if is_correct:
                outcome = "correct"
                correct_count += 1
                points = correct_marks
            else:
                outcome = "incorrect"
                incorrect_count += 1
                points = incorrect_marks
            AttemptAnswer.objects.filter(pk=answer.pk).update(
                is_correct=is_correct,
                awarded_points=points,
            )
        else:
            outcome = "omitted"
            omitted_count += 1
            points = unanswered_marks
            AttemptAnswer.objects.filter(pk=answer.pk).update(
                state=AttemptAnswer.State.OMITTED,
                selected_option=None,
                is_correct=None,
                awarded_points=points,
            )
        score += points

        section_key = str(form_item.section_id)
        section_bucket = section_buckets.setdefault(
            section_key,
            _new_bucket(
                section_key,
                form_item.section.code,
                form_item.section.name,
                position=form_item.section.position,
            ),
        )
        _update_bucket(section_bucket, outcome=outcome, points=points, time_ms=time_ms)

        primary_link = next(
            (
                link
                for link in form_item.item_version.concept_links.all()
                if link.role == ItemConcept.Role.PRIMARY
            ),
            None,
        )
        if primary_link is not None:
            concept = primary_link.concept
            subject = concept.topic.subject
            subject_key = str(subject.pk)
            subject_bucket = subject_buckets.setdefault(
                subject_key,
                _new_bucket(subject_key, subject.code, subject.name),
            )
            _update_bucket(subject_bucket, outcome=outcome, points=points, time_ms=time_ms)
            concept_key = str(concept.pk)
            concept_bucket = concept_buckets.setdefault(
                concept_key,
                _new_bucket(concept_key, concept.code, concept.name),
            )
            _update_bucket(concept_bucket, outcome=outcome, points=points, time_ms=time_ms)

    if correct_count + incorrect_count + omitted_count != attempt.test_form.total_items:
        raise InvalidAttemptState("Scoring did not account for every frozen form item.")
    expected_score = calculate_score(
        correct=correct_count,
        incorrect=incorrect_count,
        omitted=omitted_count,
        marks_correct=correct_marks,
        marks_incorrect=incorrect_marks,
        marks_unanswered=unanswered_marks,
    )
    if score != expected_score:
        raise InvalidAttemptState("Per-item scoring disagrees with the frozen scoring policy.")
    maximum_score = correct_marks * attempt.test_form.total_items
    negative_marks = max(Decimal("0"), -(incorrect_marks * incorrect_count))
    duration_seconds = max(
        0,
        int((completed_at - started_at).total_seconds()),
    )
    summary = {
        "sections": [
            _finalize_bucket(bucket)
            for bucket in sorted(section_buckets.values(), key=lambda value: value["position"])
        ],
        "subjects": [
            _finalize_bucket(bucket)
            for bucket in sorted(subject_buckets.values(), key=lambda value: value["name"])
        ],
        "concepts": [
            _finalize_bucket(bucket)
            for bucket in sorted(concept_buckets.values(), key=lambda value: value["name"])
        ],
        "pacing": {
            "total_time_ms": total_time_ms,
            "average_time_seconds": round(total_time_ms / len(form_items) / 1000, 2),
            "expected_total_time_ms": expected_time_ms,
            "slower_than_item_estimate_count": slow_count,
        },
        "negative_mark_impact": _decimal_string(negative_marks),
    }
    result = AttemptResult.objects.create(
        attempt=attempt,
        score=score,
        maximum_score=maximum_score,
        correct_count=correct_count,
        incorrect_count=incorrect_count,
        omitted_count=omitted_count,
        negative_marks=negative_marks,
        duration_seconds=duration_seconds,
        summary=summary,
        scoring_policy_snapshot=policy,
    )
    OutboxEvent.objects.get_or_create(
        deduplication_key=f"assessment.attempt.completed:{attempt.pk}",
        defaults={
            "topic": "assessment.attempt.completed",
            "aggregate_type": "Attempt",
            "aggregate_id": attempt.pk,
            "payload": {
                "attempt_id": str(attempt.pk),
                "result_id": str(result.pk),
                "learner_id": str(attempt.learner_id),
                "test_form_id": str(attempt.test_form_id),
                "mode": attempt.test_form.mode,
            },
        },
    )
    return result


@transaction.atomic
def complete_attempt(
    *,
    attempt_id: UUID | str,
    learner: Learner,
    now: datetime | None = None,
) -> AttemptResult:
    attempt = _locked_attempt(attempt_id=attempt_id, learner=learner)
    if attempt.status == Attempt.Status.COMPLETED:
        result = AttemptResult.objects.filter(attempt=attempt).first()
        if result is None:
            raise InvalidAttemptState("Completed assessment is missing its deterministic result.")
        return result
    if attempt.status != Attempt.Status.ACTIVE:
        raise InvalidAttemptState("The assessment is not active.")
    assert_form_content_available(attempt)

    current_time = now or timezone.now()
    states = _sync_section_timers(attempt, now=current_time)
    if attempt.test_form.mode == TestForm.Mode.FULL_MOCK:
        if any(state.status != AttemptSection.Status.LOCKED for state in states):
            raise InvalidAttemptState("A full mock completes only after every timed section locks.")
    else:
        active = next(
            (state for state in states if state.status == AttemptSection.Status.ACTIVE), None
        )
        pending = [state for state in states if state.status == AttemptSection.Status.PENDING]
        if pending:
            raise InvalidAttemptState("Complete the remaining assessment sections first.")
        if active is not None:
            _lock_section(active, locked_at=current_time)

    attempt.status = Attempt.Status.COMPLETED
    attempt.completed_at = current_time
    attempt.current_section = None
    attempt.save(update_fields=("status", "completed_at", "current_section", "updated_at"))
    return _score_attempt(attempt)
