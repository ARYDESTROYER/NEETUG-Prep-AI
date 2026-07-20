import json
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import Learner
from assessments.models import OutboxEvent, QuestionMessage, QuestionThread
from assessments.models import TestForm as AssessmentForm
from assessments.opaque_tokens import question_token
from assessments.services import (
    assemble_test_form,
    complete_attempt,
    create_attempt,
    create_question_message,
    open_question_thread,
    start_attempt,
)
from assessments.tests.helpers import create_environment
from question_bank.models import ContentReviewDecision, ReviewStatus
from question_bank.services.review import review_content_source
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
    assert learner_message.status == QuestionMessage.Status.PENDING

    api_client = APIClient()
    api_client.force_authenticate(user=learner)
    message_url = reverse("tutor-question-message-list", args=[thread.id])
    queued_without_run = api_client.get(message_url)
    assert queued_without_run.status_code == status.HTTP_200_OK
    assert queued_without_run.data["results"][0]["status"] == QuestionMessage.Status.PENDING
    assert queued_without_run.data["results"][0]["processing_status"] == TutorRunStatus.PENDING
    assert queued_without_run.data["results"][0]["tutor_run_id"] is None

    QuestionMessage.objects.filter(pk=learner_message.pk).update(
        status=QuestionMessage.Status.COMPLETED
    )
    legacy_queued = api_client.get(message_url)
    assert legacy_queued.data["results"][0]["status"] == QuestionMessage.Status.COMPLETED
    assert legacy_queued.data["results"][0]["processing_status"] == TutorRunStatus.PENDING
    QuestionMessage.objects.filter(pk=learner_message.pk).update(
        status=QuestionMessage.Status.PENDING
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

    thread_list = api_client.get(reverse("tutor-question-thread-list"))
    assert thread_list.status_code == status.HTTP_200_OK
    assert thread_list.data["count"] == 1
    assert thread_list.data["results"][0]["message_count"] == 1
    thread_detail = api_client.get(reverse("tutor-question-thread-detail", args=[thread.id]))
    assert thread_detail.status_code == status.HTTP_200_OK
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
    public_citations = completed_messages.data["results"][1]["citations"]
    assert public_citations == [
        {
            "title": thread.form_item.item_version.source.title,
            "url": "",
            "support": thread.form_item.item_version.source_citation,
        }
    ]
    serialized_citations = json.dumps(public_citations)
    assert "source_id" not in serialized_citations
    assert str(thread.form_item.item_version.source_id) not in serialized_citations
    reopened = api_client.post(
        reverse(
            "assessments:question-thread",
            args=[
                thread.attempt_id,
                question_token(
                    attempt_id=thread.attempt_id,
                    form_item_id=thread.form_item_id,
                ),
            ],
        ),
        {},
        format="json",
    )
    assert reopened.status_code == status.HTTP_201_CREATED
    assert reopened.data["messages"][1]["citations"] == public_citations
    assert str(thread.form_item.item_version.source_id) not in json.dumps(reopened.data)
    learner_message.refresh_from_db()
    assert learner_message.status == QuestionMessage.Status.COMPLETED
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


def test_queued_thanks_gets_a_brief_local_reply_without_provider_call(settings, monkeypatch):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    settings.AI_CONSENT_VERSION = "tutor-acknowledgement-v1"
    granted_at = timezone.now()
    learner = Learner.objects.create(
        ai_tutor_consent_at=granted_at,
        ai_tutor_consent_version=settings.AI_CONSENT_VERSION,
    )
    thread = _completed_question_thread(learner=learner, seed="tutor-thanks")
    message = create_question_message(
        thread_id=thread.id,
        learner=learner,
        content="Thanks!",
        idempotency_key="thanks-1",
    )

    def provider_must_not_run(**_kwargs):
        raise AssertionError("An acknowledgement must not make a provider request.")

    monkeypatch.setattr(
        "tutor.services.request_structured_tutor_output",
        provider_must_not_run,
    )

    assert process_tutor_outbox() == {"seen": 1, "processed": 1, "failed": 0}

    message.refresh_from_db()
    run = TutorRun.objects.get(source_message=message)
    reply = message.reply
    assert message.status == QuestionMessage.Status.COMPLETED
    assert run.status == TutorRunStatus.COMPLETED
    assert run.model == "deterministic-conversation"
    assert run.output["conversation_intent"] == "ACKNOWLEDGEMENT"
    assert reply.content == (
        "You're welcome. When you're ready, ask about any option or the underlying concept."
    )
    assert reply.citations == []


def test_tutor_retry_exhaustion_dead_letters_and_terminalizes_the_visible_message(
    settings,
    monkeypatch,
):
    settings.OUTBOX_MAX_PROCESSING_ATTEMPTS = 1
    learner = Learner.objects.create()
    thread = _completed_question_thread(learner=learner, seed="dead-lettered-tutor-reply")
    learner_message = create_question_message(
        thread_id=thread.id,
        learner=learner,
        content="Why did the reviewed reasoning rule out my choice?",
    )
    run = TutorRun.objects.create(
        learner=learner,
        mode="QUESTION",
        question_thread=thread,
        source_message=learner_message,
        status=TutorRunStatus.PENDING,
        model="retry-exhaustion-fixture",
        input_hash="c" * 64,
    )

    def fail_before_reply(**kwargs):
        raise RuntimeError("synthetic worker failure")

    monkeypatch.setattr("tutor.tasks.answer_question", fail_before_reply)

    result = process_tutor_outbox()

    assert result == {"seen": 1, "processed": 0, "failed": 1}
    event = OutboxEvent.objects.get(topic="assessment.question_message.created")
    learner_message.refresh_from_db()
    run.refresh_from_db()
    assert event.dead_lettered_at is not None
    assert learner_message.status == QuestionMessage.Status.FAILED
    assert learner_message.model_metadata == {
        "status": "FAILED",
        "error_code": "reply_unavailable",
    }
    assert run.status == TutorRunStatus.FAILED
    assert run.error_code == "outbox_retry_exhausted"
    assert not thread.messages.filter(role=QuestionMessage.Role.ASSISTANT).exists()
    assert process_tutor_outbox() == {"seen": 0, "processed": 0, "failed": 0}

    api_client = APIClient()
    api_client.force_authenticate(user=learner)
    messages = api_client.get(reverse("tutor-question-message-list", args=[thread.id]))
    assert messages.status_code == status.HTTP_200_OK
    assert messages.data["results"][0]["processing_status"] == TutorRunStatus.FAILED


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


def test_withdrawn_queued_question_is_terminalized_without_provider_or_history_disclosure(
    settings, monkeypatch
):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "must-not-be-used"
    settings.AI_CONSENT_VERSION = "tutor-withdrawal-v1"
    learner = Learner.objects.create(
        ai_tutor_consent_at=timezone.now(),
        ai_tutor_consent_version=settings.AI_CONSENT_VERSION,
    )
    thread = _completed_question_thread(learner=learner, seed="tutor-withdrawn-queued")
    message = create_question_message(
        thread_id=thread.id,
        learner=learner,
        content="Explain the now-withdrawn reviewed rationale.",
        idempotency_key="withdrawn-queued-1",
    )
    source = thread.form_item.item_version.source
    cached = TutorRun.objects.create(
        learner=learner,
        mode="QUESTION",
        question_thread=thread,
        source_message=message,
        status=TutorRunStatus.FALLBACK,
        model="completed-before-reply-crash",
        input_hash="c" * 64,
        output={"answer": "Withdrawn cached answer.", "citations": []},
        citations=[{"source_id": str(source.pk), "title": source.title}],
        source_ids=[str(source.pk)],
    )
    event = OutboxEvent.objects.get(topic="assessment.question_message.created")

    review_content_source(
        source_id=source.pk,
        gate=ContentReviewDecision.Gate.SOURCE_RIGHTS,
        decision=ReviewStatus.REJECTED,
        reviewer="Revocation reviewer",
        notes="This source must not be used by queued tutor work.",
        idempotency_key="tutor-withdrawn-queued-source-rights",
    )

    def provider_must_not_run(**_kwargs):
        raise AssertionError("Withdrawn content must never reach the tutor provider.")

    monkeypatch.setattr(
        "tutor.services.request_structured_tutor_output",
        provider_must_not_run,
    )
    client = APIClient()
    client.force_authenticate(user=learner)
    message_url = reverse("tutor-question-message-list", args=[thread.pk])
    blocked_history = client.get(message_url)
    assert blocked_history.status_code == status.HTTP_409_CONFLICT
    serialized = str(blocked_history.data)
    assert message.content not in serialized
    assert source.title not in serialized
    assert client.get(reverse("tutor-question-thread-list")).status_code == status.HTTP_200_OK
    assert (
        client.get(reverse("tutor-question-thread-detail", args=[thread.pk])).status_code
        == status.HTTP_200_OK
    )

    assert process_tutor_outbox() == {"seen": 1, "processed": 1, "failed": 0}

    event.refresh_from_db()
    message.refresh_from_db()
    thread.refresh_from_db()
    cached.refresh_from_db()
    assert event.processed_at is not None
    assert event.processing_attempts == 1
    assert event.last_error == "assessment_review_unavailable"
    assert message.status == QuestionMessage.Status.FAILED
    assert thread.status == QuestionThread.Status.CLOSED
    assert cached.status == TutorRunStatus.FAILED
    assert cached.output == {}
    assert cached.citations == []
    assert cached.source_ids == []
    assert cached.error_code == "content_unavailable"
    assert not thread.messages.filter(role=QuestionMessage.Role.ASSISTANT).exists()
    assert process_tutor_outbox() == {"seen": 0, "processed": 0, "failed": 0}
