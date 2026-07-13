from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

import tutor.services as tutor_services
from accounts.models import Learner
from accounts.services import delete_learner_data
from assessments.models import ItemReport, OutboxEvent, QuestionMessage
from assessments.models import TestForm as AssessmentForm
from assessments.services import (
    assemble_test_form,
    complete_attempt,
    create_attempt,
    create_item_report,
    open_question_thread,
    start_attempt,
)
from assessments.tests.helpers import create_environment
from learning.models import ActivityType, LearningEvidence, PlanActivity, StudyPlan
from question_bank.models import (
    EditorialQueueEntry,
    ItemVersion,
    LearningResource,
    ReviewStatus,
)
from question_bank.tasks import process_editorial_outbox
from tutor.models import TutorRun, TutorRunStatus
from tutor.schemas import CitationSchema, LessonSchema, TutorAnswerSchema
from tutor.services import adapt_lesson, answer_question

pytestmark = pytest.mark.django_db


class FakeResponses:
    def __init__(self, parsed=None, error: Exception | None = None):
        self.parsed = parsed
        self.error = error
        self.calls = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(
            output_parsed=self.parsed,
            usage=SimpleNamespace(input_tokens=11, output_tokens=22),
        )


class FakeClient:
    def __init__(self, parsed=None, error: Exception | None = None):
        self.responses = FakeResponses(parsed=parsed, error=error)


def completed_thread():
    environment = create_environment(total_questions=1, item_count=3, subject_count=1)
    learner = Learner.objects.create(
        ai_tutor_consent_at=timezone.now(),
        ai_tutor_consent_version="2026-07",
    )
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
        seed="ai-service-thread",
    )
    attempt = create_attempt(learner=learner, test_form=form)
    now = timezone.now()
    start_attempt(attempt_id=attempt.id, learner=learner, now=now)
    complete_attempt(attempt_id=attempt.id, learner=learner, now=now + timedelta(seconds=5))
    form_item = form.form_items.select_related("item_version__source").get()
    thread = open_question_thread(
        attempt_id=attempt.id,
        learner=learner,
        item_version_id=form_item.item_version_id,
    )
    return environment, learner, thread


def test_structured_question_tutor_canonicalizes_citation_and_flags_key_dispute(settings):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    _environment, learner, thread = completed_thread()
    answer = thread.attempt.answers.get(form_item=thread.form_item)
    evidence = LearningEvidence.objects.create(
        learner=learner,
        concept=_environment.concepts[0],
        attempt_answer=answer,
        attempt_id_snapshot=thread.attempt_id,
        is_correct=False,
        is_omitted=True,
        evidence_weight=0.5,
        occurred_at=timezone.now(),
    )
    source = thread.form_item.item_version.source
    parsed = TutorAnswerSchema(
        answer="The approved rationale and source appear inconsistent.",
        misconception_or_gap="Differentiate the tested concepts.",
        prerequisite="Review the primary concept.",
        next_check="Answer a fresh item.",
        citations=[
            CitationSchema(
                source_id=str(source.id),
                title="Model-invented title",
                url="https://unapproved.example",
                support="Model-invented support",
            )
        ],
        answer_key_dispute=True,
    )
    client = FakeClient(parsed=parsed)
    QuestionMessage.objects.create(
        thread=thread,
        role=QuestionMessage.Role.LEARNER,
        content="Patient Rahul Sharma, email rahul@example.com, asked an earlier question.",
    )

    result = answer_question(
        learner=learner,
        thread=thread,
        learner_question="Why is this the reviewed key?",
        client=client,
    )

    assert result.status == TutorRunStatus.REVIEW_REQUIRED
    assert result.citations == [
        {
            "source_id": str(source.id),
            "title": source.title,
            "url": source.url,
            "support": thread.form_item.item_version.source_citation,
        }
    ]
    run = TutorRun.objects.get(id=result.run_id)
    assert run.input_tokens == 11
    assert run.output_tokens == 22
    assert run.requires_editorial_review is True
    assert ItemReport.objects.filter(
        learner=learner,
        form_item=thread.form_item,
        category=ItemReport.Category.INCORRECT_KEY,
    ).exists()
    thread.form_item.item_version.refresh_from_db()
    assert thread.form_item.item_version.status == ItemVersion.Status.OPERATIONAL
    assert thread.form_item.item_version.is_current is True
    evidence.refresh_from_db()
    assert evidence.is_valid is True
    assert OutboxEvent.objects.filter(topic="assessment.item.reported").exists()
    assert process_editorial_outbox() == {"seen": 1, "processed": 1, "failed": 0}
    entry = EditorialQueueEntry.objects.get(report__form_item=thread.form_item)
    assert entry.adjudication_decision == EditorialQueueEntry.AdjudicationDecision.PENDING

    staff_user = get_user_model().objects.create_user(
        username="clinician@example.com",
        email="clinician@example.com",
        password="review-only-password",
        is_staff=True,
    )
    staff_learner = Learner.objects.create(user=staff_user)
    staff_client = APIClient()
    staff_client.force_authenticate(user=staff_learner)
    adjudication_url = reverse("question_bank:editorial-adjudicate", args=[entry.id])
    adjudicated = staff_client.post(
        adjudication_url,
        {"decision": "UPHOLD", "resolution_notes": "Clinician confirmed the key conflict."},
        format="json",
        HTTP_IDEMPOTENCY_KEY="uphold-key-dispute-1",
    )
    assert adjudicated.status_code == status.HTTP_200_OK
    assert adjudicated.data["invalidated_evidence_count"] == 1
    thread.form_item.item_version.refresh_from_db()
    evidence.refresh_from_db()
    assert thread.form_item.item_version.status == ItemVersion.Status.QUARANTINED
    assert thread.form_item.item_version.is_current is False
    assert evidence.is_valid is False
    assert evidence.invalidation_reason == "EDITORIAL_KEY_DISPUTE_UPHELD"

    replay = staff_client.post(
        adjudication_url,
        {"decision": "UPHOLD", "resolution_notes": "Clinician confirmed the key conflict."},
        format="json",
        HTTP_IDEMPOTENCY_KEY="uphold-key-dispute-1",
    )
    assert replay.status_code == status.HTTP_200_OK
    conflicting = staff_client.post(
        adjudication_url,
        {"decision": "REJECT", "resolution_notes": "A conflicting retry."},
        format="json",
        HTTP_IDEMPOTENCY_KEY="different-decision",
    )
    assert conflicting.status_code == status.HTTP_409_CONFLICT
    call = client.responses.calls[0]
    assert call["store"] is False
    assert call["safety_identifier"] != str(learner.id)
    provider_input = call["input"]
    assert "Rahul Sharma" not in provider_input
    assert "rahul@example.com" not in provider_input
    assert "[REDACTED_NAME]" in provider_input
    assert "[REDACTED_EMAIL]" in provider_input


def test_question_tutor_redirects_personal_care_and_falls_back_on_provider_error(settings):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    _environment, learner, thread = completed_thread()
    unused_client = FakeClient(error=AssertionError("provider must not be called"))

    safety = answer_question(
        learner=learner,
        thread=thread,
        learner_question="What medicine should I give my patient?",
        client=unused_client,
    )
    assert safety.status == TutorRunStatus.SAFETY_REDIRECT
    assert safety.payload["safety_redirect"] is True
    assert unused_client.responses.calls == []

    failed_client = FakeClient(error=RuntimeError("provider unavailable"))
    fallback = answer_question(
        learner=learner,
        thread=thread,
        learner_question="Explain the reviewed rationale in another way.",
        client=failed_client,
    )
    assert fallback.status == TutorRunStatus.FALLBACK
    assert fallback.payload["answer"]
    assert TutorRun.objects.get(id=fallback.run_id).error_code == "RuntimeError"


def test_post_provider_processing_failure_remains_retryable(settings, monkeypatch):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    _environment, learner, thread = completed_thread()
    parsed = TutorAnswerSchema(
        answer="Controlled answer.",
        misconception_or_gap="Controlled gap.",
        next_check="Controlled next check.",
        citations=[],
    )
    client = FakeClient(parsed=parsed)
    source_message = QuestionMessage.objects.create(
        thread=thread,
        role=QuestionMessage.Role.LEARNER,
        content="Explain the reviewed key.",
    )

    def fail_commit(**_kwargs):
        raise RuntimeError("database write unavailable")

    monkeypatch.setattr(tutor_services, "_commit_question_result", fail_commit)

    with pytest.raises(RuntimeError, match="database write unavailable"):
        answer_question(
            learner=learner,
            thread=thread,
            learner_question=source_message.content,
            source_message=source_message,
            client=client,
        )

    run = TutorRun.objects.get(source_message=source_message)
    assert run.status == TutorRunStatus.PENDING
    assert run.output == {}
    assert len(client.responses.calls) == 1


def test_rejected_key_dispute_does_not_mutate_item_and_survives_learner_erasure():
    _environment, learner, thread = completed_thread()
    create_item_report(
        attempt_id=thread.attempt_id,
        learner=learner,
        item_version_id=thread.form_item.item_version_id,
        category=ItemReport.Category.INCORRECT_KEY,
        details="Learner requested a review of the approved key.",
    )
    assert process_editorial_outbox() == {"seen": 1, "processed": 1, "failed": 0}
    entry = EditorialQueueEntry.objects.get(report__form_item=thread.form_item)
    item_version_id = entry.item_version_id

    delete_learner_data(learner_id=learner.id)

    entry.refresh_from_db()
    assert entry.report_id is None
    assert entry.source_event_id is None
    assert entry.item_version_id == item_version_id

    nonstaff_client = APIClient()
    nonstaff_client.force_authenticate(user=Learner.objects.create())
    url = reverse("question_bank:editorial-adjudicate", args=[entry.id])
    forbidden = nonstaff_client.post(
        url,
        {"decision": "REJECT", "resolution_notes": "The reviewed key is supported."},
        format="json",
        HTTP_IDEMPOTENCY_KEY="reject-key-dispute-nonstaff",
    )
    assert forbidden.status_code == status.HTTP_403_FORBIDDEN

    staff_user = get_user_model().objects.create_user(
        username="second-clinician@example.com",
        email="second-clinician@example.com",
        password="review-only-password",
        is_staff=True,
    )
    staff_client = APIClient()
    staff_client.force_authenticate(user=Learner.objects.create(user=staff_user))
    rejected = staff_client.post(
        url,
        {"decision": "REJECT", "resolution_notes": "The reviewed source supports the key."},
        format="json",
        HTTP_IDEMPOTENCY_KEY="reject-key-dispute-1",
    )

    assert rejected.status_code == status.HTTP_200_OK
    assert rejected.data["invalidated_evidence_count"] == 0
    item_version = ItemVersion.objects.get(pk=item_version_id)
    assert item_version.status == ItemVersion.Status.OPERATIONAL
    assert item_version.is_current is True
    entry.refresh_from_db()
    assert entry.status == EditorialQueueEntry.Status.DISMISSED
    assert entry.adjudication_decision == EditorialQueueEntry.AdjudicationDecision.REJECT


def lesson_setup():
    environment = create_environment(total_questions=1, item_count=2, subject_count=1)
    learner = Learner.objects.create(
        ai_tutor_consent_at=timezone.now(),
        ai_tutor_consent_version="2026-07",
    )
    source = environment.items[0].source
    resource = LearningResource.objects.create(
        external_id="reviewed-focused-lesson",
        title="Reviewed focused lesson",
        source=source,
        summary="Approved micro-lesson content.",
        url="https://approved.example/lesson",
        approval_status=ReviewStatus.APPROVED,
        reviewed_by="fixture-clinician",
        reviewed_at=timezone.now(),
    )
    resource.concepts.add(environment.concepts[0])
    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        starts_on=timezone.localdate(),
        ends_on=timezone.localdate() + timedelta(days=13),
    )
    activity = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.LESSON,
        subject=environment.subjects[0],
        concept=environment.concepts[0],
        resource=resource,
        expected_minutes=10,
        rationale="Close the measured concept gap.",
    )
    return learner, plan, activity, resource


def test_structured_lesson_uses_approved_links_is_cached_and_has_safe_fallbacks(settings):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    learner, plan, activity, resource = lesson_setup()
    parsed = LessonSchema(
        title="Adapted reviewed lesson",
        evidence_note="This addresses the measured gap.",
        must_know=["Approved point"],
        worked_reasoning="Approved reasoning pattern",
        common_trap="Common trap",
        retrieval_prompt="Recall the approved point.",
        deeper_links=[
            CitationSchema(
                source_id=str(resource.source_id),
                title="Invented",
                url="https://unapproved.example",
                support="Invented",
            )
        ],
    )
    client = FakeClient(parsed=parsed)

    first = adapt_lesson(learner=learner, activity=activity, client=client)
    second = adapt_lesson(learner=learner, activity=activity, client=FakeClient())

    assert first.status == TutorRunStatus.COMPLETED
    assert second.run_id == first.run_id
    assert first.citations[0]["url"] == resource.url
    assert first.citations[0]["title"] == resource.source.title
    assert TutorRun.objects.filter(plan_activity=activity).count() == 1

    no_resource_activity = PlanActivity.objects.create(
        plan=plan,
        sequence=2,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.LESSON,
        subject=activity.subject,
        concept=activity.concept,
        expected_minutes=10,
        rationale="Content gap must remain blocked.",
    )
    no_resource = adapt_lesson(learner=learner, activity=no_resource_activity)
    assert no_resource.status == TutorRunStatus.FALLBACK
    assert "not been attached" in no_resource.payload["must_know"][0]

    failing_activity = PlanActivity.objects.create(
        plan=plan,
        sequence=3,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.LESSON,
        subject=activity.subject,
        concept=activity.concept,
        resource=resource,
        expected_minutes=10,
        rationale="Exercise the provider failure path.",
    )
    failure = adapt_lesson(
        learner=learner,
        activity=failing_activity,
        client=FakeClient(error=TimeoutError("provider timeout")),
    )
    assert failure.status == TutorRunStatus.FALLBACK
    assert "approved source directly" in failure.payload["worked_reasoning"]
    failure_run = TutorRun.objects.get(pk=failure.run_id)
    assert failure_run.output == failure.payload
    retry_client = FakeClient(error=AssertionError("cached fallback must prevent a paid retry"))
    cached_failure = adapt_lesson(
        learner=learner,
        activity=failing_activity,
        client=retry_client,
    )
    assert cached_failure.run_id == failure.run_id
    assert cached_failure.status == TutorRunStatus.FALLBACK
    assert retry_client.responses.calls == []


def test_lesson_and_feedback_api_are_learner_scoped(settings):
    settings.AI_TUTOR_ENABLED = False
    learner, _plan, activity, _resource = lesson_setup()
    client = APIClient()
    client.force_authenticate(user=learner)

    lesson = client.post(reverse("adapt-lesson", args=[activity.id]), {}, format="json")
    assert lesson.status_code == status.HTTP_201_CREATED
    feedback = client.post(
        reverse("tutor-feedback", args=[lesson.data["run_id"]]),
        {"helpful": True, "issue_code": "", "comment": "Useful."},
        format="json",
    )
    assert feedback.status_code == status.HTTP_200_OK
    assert feedback.data["saved"] is True
