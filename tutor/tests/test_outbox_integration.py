from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import Learner
from assessments.models import OutboxEvent, QuestionMessage
from assessments.models import TestForm as AssessmentForm
from assessments.services import (
    assemble_test_form,
    complete_attempt,
    create_attempt,
    create_question_message,
    open_question_thread,
    start_attempt,
)
from assessments.tests.helpers import create_environment
from tutor.models import TutorRun, TutorRunStatus
from tutor.tasks import process_tutor_outbox, purge_expired_tutor_data

pytestmark = pytest.mark.django_db


def _completed_question_thread(*, learner: Learner, seed: str):
    environment = create_environment(total_questions=1, item_count=1, subject_count=1)
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
        seed=seed,
    )
    attempt = create_attempt(learner=learner, test_form=form)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.id, learner=learner, now=started_at)
    complete_attempt(
        attempt_id=attempt.id,
        learner=learner,
        now=started_at + timedelta(seconds=5),
    )
    return open_question_thread(
        attempt_id=attempt.id,
        learner=learner,
        item_version_id=form.form_items.get().item_version_id,
    )


def test_queued_post_exam_followup_gets_one_grounded_deterministic_reply(settings):
    settings.AI_TUTOR_ENABLED = False
    settings.AI_CONSENT_VERSION = "tutor-outbox-v1"
    environment = create_environment(total_questions=1, item_count=2, subject_count=1)
    learner = Learner.objects.create(
        ai_tutor_consent_at=timezone.now(),
        ai_tutor_consent_version=settings.AI_CONSENT_VERSION,
    )
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
        seed="tutor-integration",
    )
    attempt = create_attempt(learner=learner, test_form=form)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.id, learner=learner, now=started_at)
    complete_attempt(
        attempt_id=attempt.id,
        learner=learner,
        now=started_at + timedelta(seconds=5),
    )
    item_version = form.form_items.get().item_version
    thread = open_question_thread(
        attempt_id=attempt.id,
        learner=learner,
        item_version_id=item_version.id,
    )
    learner_message = create_question_message(
        thread_id=thread.id,
        learner=learner,
        content="Why is the reviewed option correct?",
    )
    pending = TutorRun.objects.create(
        learner=learner,
        mode="QUESTION",
        question_thread=thread,
        source_message=learner_message,
        status=TutorRunStatus.PENDING,
        model="interrupted-worker",
        input_hash="a" * 64,
    )

    api_client = APIClient()
    api_client.force_authenticate(user=learner)
    thread_list = api_client.get(reverse("tutor-question-thread-list"))
    assert thread_list.status_code == status.HTTP_200_OK
    assert thread_list.data["count"] == 1
    assert thread_list.data["results"][0]["message_count"] == 1
    thread_detail = api_client.get(reverse("tutor-question-thread-detail", args=[thread.id]))
    assert thread_detail.status_code == status.HTTP_200_OK
    message_url = reverse("tutor-question-message-list", args=[thread.id])
    queued_messages = api_client.get(message_url)
    assert queued_messages.status_code == status.HTTP_200_OK
    assert queued_messages.data["results"][0]["processing_status"] == TutorRunStatus.PENDING
    assert queued_messages.data["results"][0]["tutor_run_id"] == str(pending.id)

    other_client = APIClient()
    other_client.force_authenticate(user=Learner.objects.create())
    assert other_client.get(message_url).status_code == status.HTTP_404_NOT_FOUND

    result = process_tutor_outbox()

    assert result == {"seen": 1, "processed": 1, "failed": 0}
    run = TutorRun.objects.get(source_message=learner_message)
    assert run.id == pending.id
    assert run.status == TutorRunStatus.FALLBACK
    assert run.output["answer"]
    assert run.output["answer_key_dispute"] is False
    assistant = thread.messages.get(role=QuestionMessage.Role.ASSISTANT)
    assert assistant.content == run.output["answer"]
    assert assistant.model_metadata["in_reply_to"] == str(learner_message.id)
    completed_messages = api_client.get(message_url)
    assert [row["role"] for row in completed_messages.data["results"]] == [
        QuestionMessage.Role.LEARNER,
        QuestionMessage.Role.ASSISTANT,
    ]
    assert completed_messages.data["results"][0]["processing_status"] == TutorRunStatus.FALLBACK
    assert completed_messages.data["results"][0]["reply_id"] == str(assistant.id)
    assert completed_messages.data["results"][1]["in_reply_to"] == str(learner_message.id)
    assert (
        OutboxEvent.objects.get(topic="assessment.question_message.created").processed_at
        is not None
    )

    second_message = create_question_message(
        thread_id=thread.id,
        learner=learner,
        content="Can you restate the approved explanation?",
    )
    terminal_payload = {
        "answer": "Recovered terminal answer.",
        "misconception_or_gap": "",
        "prerequisite": "",
        "next_check": "Use a fresh item.",
        "citations": [],
        "answer_key_dispute": False,
        "safety_redirect": False,
    }
    terminal = TutorRun.objects.create(
        learner=learner,
        mode="QUESTION",
        question_thread=thread,
        source_message=second_message,
        status=TutorRunStatus.FALLBACK,
        model="completed-before-reply-crash",
        input_hash="b" * 64,
        output=terminal_payload,
    )

    repaired = process_tutor_outbox()

    assert repaired == {"seen": 1, "processed": 1, "failed": 0}
    assert second_message.reply.content == terminal_payload["answer"]
    assert second_message.reply.model_metadata["run_id"] == str(terminal.id)
    assert process_tutor_outbox() == {"seen": 0, "processed": 0, "failed": 0}
    assert TutorRun.objects.filter(source_message=learner_message).count() == 1
    assert thread.messages.count() == 4

    settings.TUTOR_MESSAGE_RETENTION_DAYS = 1
    old = timezone.now() - timedelta(days=2)
    TutorRun.objects.filter(question_thread=thread).update(created_at=old)
    QuestionMessage.objects.filter(thread=thread).update(created_at=old)
    type(thread).objects.filter(id=thread.id).update(created_at=old)

    purged = purge_expired_tutor_data()

    assert purged["runs_deleted"] >= 2
    assert purged["messages_deleted"] >= 4
    assert purged["threads_deleted"] >= 1


def test_worker_forces_fallback_after_consent_is_revoked_and_regranted(settings, monkeypatch):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "must-not-be-used"
    settings.AI_CONSENT_VERSION = "tutor-outbox-v1"
    consented_at = timezone.now()
    environment = create_environment(total_questions=1, item_count=1, subject_count=1)
    learner = Learner.objects.create(
        ai_tutor_consent_at=consented_at,
        ai_tutor_consent_version=settings.AI_CONSENT_VERSION,
    )
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
        seed="tutor-consent-recheck",
    )
    attempt = create_attempt(learner=learner, test_form=form)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.id, learner=learner, now=started_at)
    complete_attempt(
        attempt_id=attempt.id,
        learner=learner,
        now=started_at + timedelta(seconds=5),
    )
    item_version = form.form_items.get().item_version
    thread = open_question_thread(
        attempt_id=attempt.id,
        learner=learner,
        item_version_id=item_version.id,
    )
    message = create_question_message(
        thread_id=thread.id,
        learner=learner,
        content="Explain the reviewed rationale.",
        idempotency_key="consent-race-1",
    )
    event = OutboxEvent.objects.get(topic="assessment.question_message.created")
    assert message.ai_consent_version_snapshot == settings.AI_CONSENT_VERSION
    assert message.ai_consent_granted_at_snapshot == consented_at
    assert event.payload["ai_consent"] == {
        "eligible": True,
        "version": settings.AI_CONSENT_VERSION,
        "granted_at": consented_at.isoformat(),
    }

    Learner.objects.filter(pk=learner.pk).update(
        ai_tutor_consent_at=consented_at + timedelta(seconds=1),
        ai_tutor_consent_version=settings.AI_CONSENT_VERSION,
    )

    def provider_must_not_run(**_kwargs):
        raise AssertionError("Tutor processing must stop when the queued consent grant changes.")

    monkeypatch.setattr(
        "tutor.services.request_structured_tutor_output",
        provider_must_not_run,
    )
    result = process_tutor_outbox()

    assert result == {"seen": 1, "processed": 1, "failed": 0}
    run = TutorRun.objects.get(source_message=message)
    assert run.status == TutorRunStatus.FALLBACK
    assert run.error_code == ""
    assert run.model == "deterministic-fallback"
    assert run.output["answer"]
    message.refresh_from_db()
    event.refresh_from_db()
    assert message.status == QuestionMessage.Status.COMPLETED
    assert event.processed_at is not None
    assert event.last_error == ""
    assert thread.messages.filter(role=QuestionMessage.Role.ASSISTANT).count() == 1


def test_consent_granted_after_submission_cannot_authorize_the_queued_provider_call(
    settings, monkeypatch
):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "must-not-be-used"
    settings.AI_CONSENT_VERSION = "tutor-outbox-v1"
    learner = Learner.objects.create()
    thread = _completed_question_thread(learner=learner, seed="tutor-late-consent")
    message = create_question_message(
        thread_id=thread.id,
        learner=learner,
        content="Explain the reviewed rationale.",
        idempotency_key="late-consent-1",
    )
    event = OutboxEvent.objects.get(topic="assessment.question_message.created")
    assert message.ai_consent_version_snapshot == ""
    assert message.ai_consent_granted_at_snapshot is None
    assert event.payload["ai_consent"] == {
        "eligible": False,
        "version": "",
        "granted_at": None,
    }

    Learner.objects.filter(pk=learner.pk).update(
        ai_tutor_consent_at=timezone.now(),
        ai_tutor_consent_version=settings.AI_CONSENT_VERSION,
    )

    def provider_must_not_run(**_kwargs):
        raise AssertionError("Consent granted after queueing must not authorize the provider.")

    monkeypatch.setattr(
        "tutor.services.request_structured_tutor_output",
        provider_must_not_run,
    )
    assert process_tutor_outbox() == {"seen": 1, "processed": 1, "failed": 0}

    run = TutorRun.objects.get(source_message=message)
    assert run.status == TutorRunStatus.FALLBACK
    assert run.model == "deterministic-fallback"
    assert run.output["answer"]
    assert thread.messages.filter(role=QuestionMessage.Role.ASSISTANT).count() == 1


def test_unchanged_current_consent_authorizes_worker_provider_eligibility(settings, monkeypatch):
    settings.AI_CONSENT_VERSION = "tutor-outbox-v1"
    learner = Learner.objects.create(
        ai_tutor_consent_at=timezone.now(),
        ai_tutor_consent_version=settings.AI_CONSENT_VERSION,
    )
    thread = _completed_question_thread(learner=learner, seed="tutor-current-consent")
    create_question_message(
        thread_id=thread.id,
        learner=learner,
        content="Explain the reviewed rationale.",
        idempotency_key="current-consent-1",
    )
    captured = []

    def capture_worker_authorization(**kwargs):
        captured.append(kwargs["provider_consent_allowed"])

    monkeypatch.setattr("tutor.tasks.answer_question", capture_worker_authorization)

    assert process_tutor_outbox() == {"seen": 1, "processed": 1, "failed": 0}
    assert captured == [True]
