from __future__ import annotations

import base64
import secrets
from typing import Any
from uuid import UUID

from django.utils.crypto import salted_hmac

from assessments.exceptions import AssessmentNotFound
from assessments.models import FormItem

QUESTION_SIGNING_CONTEXT = "assessments.question-token.v1"
OPTION_SIGNING_CONTEXT = "assessments.option-token.v1"
TOKEN_LENGTH = 43


def _token(*, salt: str, parts: tuple[Any, ...]) -> str:
    payload = "\x1f".join(str(part) for part in parts)
    digest = salted_hmac(salt, payload, algorithm="sha256").digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def question_token(*, attempt_id: Any, form_item_id: Any) -> str:
    return _token(salt=QUESTION_SIGNING_CONTEXT, parts=(attempt_id, form_item_id))


def option_token(*, attempt_id: Any, form_item_id: Any, option_id: Any) -> str:
    return _token(
        salt=OPTION_SIGNING_CONTEXT,
        parts=(attempt_id, form_item_id, option_id),
    )


def resolve_question_token(*, attempt: Any, token: str) -> FormItem:
    token = token.strip()
    if len(token) != TOKEN_LENGTH:
        raise AssessmentNotFound("Question not found.")
    matched_item = None
    for form_item in (
        FormItem.objects.filter(test_form_id=attempt.test_form_id)
        .select_related("item_version", "section")
        .order_by("global_position")
    ):
        candidate = question_token(attempt_id=attempt.pk, form_item_id=form_item.pk)
        if secrets.compare_digest(candidate, token):
            matched_item = form_item
    if matched_item is not None:
        return matched_item
    raise AssessmentNotFound("Question not found.")


def resolve_option_token(*, attempt: Any, form_item: FormItem, token: str) -> UUID:
    token = token.strip()
    if len(token) != TOKEN_LENGTH:
        raise AssessmentNotFound("Option not found.")
    matched_option_id = None
    for raw_option_id in form_item.frozen_option_order:
        option_id = UUID(str(raw_option_id))
        candidate = option_token(
            attempt_id=attempt.pk,
            form_item_id=form_item.pk,
            option_id=option_id,
        )
        if secrets.compare_digest(candidate, token):
            matched_option_id = option_id
    if matched_option_id is not None:
        return matched_option_id
    raise AssessmentNotFound("Option not found.")
