from __future__ import annotations

from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db import transaction

from accounts.consent import current_ai_consent_grant
from accounts.models import Learner
from assessments.exceptions import (
    AssessmentBoundaryError,
    AssessmentNotFound,
    IdempotencyConflict,
    InvalidAttemptState,
)
from assessments.models import (
    Attempt,
    AttemptAnswer,
    FormItem,
    ItemReport,
    OutboxEvent,
    QuestionMessage,
    QuestionThread,
)
from common.privacy import redact_personal_identifiers
from question_bank.models import ItemConcept


def _completed_attempt(*, attempt_id: UUID | str, learner: Learner) -> Attempt:
    try:
        attempt = Attempt.objects.select_related("test_form").get(pk=attempt_id, learner=learner)
    except (Attempt.DoesNotExist, ValueError) as exc:
        raise AssessmentNotFound("Assessment not found.") from exc
    if attempt.status != Attempt.Status.COMPLETED:
        raise AssessmentBoundaryError(
            "Answers, explanations, reports, and tutoring unlock only after assessment completion."
        )
    return attempt


def _form_item(
    *,
    attempt: Attempt,
    item_version_id: UUID | str,
) -> FormItem:
    try:
        normalized_item_version_id = UUID(str(item_version_id))
        return FormItem.objects.select_related("item_version", "section").get(
            test_form=attempt.test_form,
            item_version_id=normalized_item_version_id,
        )
    except (FormItem.DoesNotExist, ValueError) as exc:
        raise AssessmentNotFound("The item is not part of this assessment.") from exc


def _decimal_string(value: Decimal | None) -> str | None:
    return format(value, "f") if value is not None else None


def get_attempt_review(*, attempt_id: UUID | str, learner: Learner) -> list[dict[str, Any]]:
    attempt = _completed_attempt(attempt_id=attempt_id, learner=learner)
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
    review: list[dict[str, Any]] = []
    for form_item in form_items:
        item = form_item.item_version
        answer = answers.get(form_item.pk)
        option_map = {str(option.pk): option for option in item.options.all()}
        ordered_options = []
        correct_option_id = None
        selected_display_label = None
        for index, option_id in enumerate(map(str, form_item.frozen_option_order)):
            option = option_map[option_id]
            display_label = chr(ord("A") + index)
            if option.is_correct:
                correct_option_id = str(option.pk)
            if answer and str(answer.selected_option_id) == str(option.pk):
                selected_display_label = display_label
            ordered_options.append(
                {
                    "id": str(option.pk),
                    "display_label": display_label,
                    "text": option.text,
                    "is_correct": option.is_correct,
                    "rationale": option.rationale,
                }
            )

        if answer and answer.state == AttemptAnswer.State.ANSWERED:
            outcome = "CORRECT" if answer.is_correct else "INCORRECT"
            selected_option_id = str(answer.selected_option_id)
        else:
            outcome = "OMITTED"
            selected_option_id = None
        correct_display_label = next(
            option["display_label"]
            for option in ordered_options
            if option["id"] == correct_option_id
        )
        concept_links = []
        for link in item.concept_links.all():
            concept_links.append(
                {
                    "id": str(link.concept_id),
                    "code": link.concept.code,
                    "name": link.concept.name,
                    "role": link.role,
                    "subject": {
                        "id": str(link.concept.topic.subject_id),
                        "code": link.concept.topic.subject.code,
                        "name": link.concept.topic.subject.name,
                    },
                }
            )
        primary_concept = next(
            (link for link in concept_links if link["role"] == ItemConcept.Role.PRIMARY),
            None,
        )
        review.append(
            {
                "form_item_id": str(form_item.pk),
                "item_version_id": str(item.pk),
                "global_position": form_item.global_position,
                "section": {
                    "id": str(form_item.section_id),
                    "code": form_item.section.code,
                    "name": form_item.section.name,
                    "position": form_item.section.position,
                },
                "stem": item.stem,
                "options": ordered_options,
                "selected_option_id": selected_option_id,
                "selected_display_label": selected_display_label,
                "correct_option_id": correct_option_id,
                "correct_display_label": correct_display_label,
                "outcome": outcome,
                "awarded_points": _decimal_string(answer.awarded_points) if answer else None,
                "explanation": item.explanation,
                "source_citation": item.source_citation,
                "concepts": concept_links,
                "primary_concept": primary_concept,
                "review_flag": answer.review_flag if answer else False,
                "confidence": answer.confidence if answer else None,
                "time_ms": answer.total_time_ms if answer else 0,
                "answer_change_count": answer.answer_change_count if answer else 0,
            }
        )
    return review


@transaction.atomic
def open_question_thread(
    *,
    attempt_id: UUID | str,
    learner: Learner,
    item_version_id: UUID | str,
) -> QuestionThread:
    attempt = _completed_attempt(attempt_id=attempt_id, learner=learner)
    form_item = _form_item(attempt=attempt, item_version_id=item_version_id)
    thread, _created = QuestionThread.objects.get_or_create(
        learner=learner,
        attempt=attempt,
        form_item=form_item,
    )
    return thread


@transaction.atomic
def create_question_message(
    *,
    thread_id: UUID | str,
    learner: Learner,
    content: str,
    idempotency_key: str = "",
) -> QuestionMessage:
    content = redact_personal_identifiers(content).strip()
    if not content:
        raise InvalidAttemptState("Message content cannot be empty.")
    idempotency_key = idempotency_key.strip()
    if len(idempotency_key) > 128:
        raise IdempotencyConflict("Message idempotency key is too long.")
    locked_learner = Learner.objects.select_for_update().get(pk=learner.pk)
    try:
        thread = QuestionThread.objects.select_for_update().get(
            pk=thread_id,
            learner=locked_learner,
        )
    except (QuestionThread.DoesNotExist, ValueError) as exc:
        raise AssessmentNotFound("Question thread not found.") from exc
    if thread.status != QuestionThread.Status.OPEN:
        raise InvalidAttemptState("This question thread is closed.")
    _completed_attempt(attempt_id=thread.attempt_id, learner=locked_learner)
    if idempotency_key:
        existing = QuestionMessage.objects.filter(
            thread=thread,
            idempotency_key=idempotency_key,
        ).first()
        if existing is not None:
            if existing.content != content or existing.role != QuestionMessage.Role.LEARNER:
                raise IdempotencyConflict(
                    "The message idempotency key was already used for different content."
                )
            return existing
    consent = current_ai_consent_grant(locked_learner)
    message = QuestionMessage.objects.create(
        thread=thread,
        role=QuestionMessage.Role.LEARNER,
        content=content,
        status=QuestionMessage.Status.COMPLETED,
        idempotency_key=idempotency_key,
        ai_consent_version_snapshot=consent.version if consent else "",
        ai_consent_granted_at_snapshot=consent.granted_at if consent else None,
    )
    OutboxEvent.objects.create(
        topic="assessment.question_message.created",
        aggregate_type="QuestionMessage",
        aggregate_id=message.pk,
        deduplication_key=f"assessment.question_message.created:{message.pk}",
        payload={
            "message_id": str(message.pk),
            "thread_id": str(thread.pk),
            "learner_id": str(locked_learner.pk),
            "ai_consent": {
                "eligible": consent is not None,
                "version": consent.version if consent else "",
                "granted_at": consent.granted_at.isoformat() if consent else None,
            },
        },
    )
    return message


@transaction.atomic
def create_item_report(
    *,
    attempt_id: UUID | str,
    learner: Learner,
    item_version_id: UUID | str,
    category: str,
    details: str,
) -> ItemReport:
    if category not in ItemReport.Category.values:
        raise InvalidAttemptState("Unknown item-report category.")
    details = details.strip()
    if not details:
        raise InvalidAttemptState("Report details cannot be empty.")
    attempt = _completed_attempt(attempt_id=attempt_id, learner=learner)
    form_item = _form_item(attempt=attempt, item_version_id=item_version_id)
    report, created = ItemReport.objects.get_or_create(
        learner=learner,
        attempt=attempt,
        form_item=form_item,
        category=category,
        defaults={"details": details},
    )
    if created:
        OutboxEvent.objects.create(
            topic="assessment.item.reported",
            aggregate_type="ItemReport",
            aggregate_id=report.pk,
            deduplication_key=f"assessment.item.reported:{report.pk}",
            payload={
                "report_id": str(report.pk),
                "attempt_id": str(attempt.pk),
                "learner_id": str(learner.pk),
                "form_item_id": str(form_item.pk),
                "item_version_id": str(form_item.item_version_id),
                "category": category,
            },
        )
    return report
