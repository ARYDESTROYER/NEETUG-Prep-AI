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


def test_queued_post_exam_followup_gets_one_grounded_deterministic_reply(settings):
    settings.AI_TUTOR_ENABLED = False
    environment = create_environment(total_questions=1, item_count=2, subject_count=1)
    learner = Learner.objects.create()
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
