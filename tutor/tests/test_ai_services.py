import json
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
from assessments.exceptions import AssessmentReviewUnavailable
from assessments.models import ItemReport, OutboxEvent, QuestionMessage
from assessments.models import TestForm as AssessmentForm
from assessments.opaque_tokens import question_token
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
    ContentReviewDecision,
    EditorialQueueEntry,
    ItemVersion,
    LearningResource,
    ReviewStatus,
)
from question_bank.services.review import review_content_source
from question_bank.tasks import process_editorial_outbox
from tutor.exceptions import (
    TutorActivityNotDue,
    TutorContentNotReady,
    TutorContentUnavailable,
)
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
    provider_payload = json.loads(provider_input)
    assert call["instructions"] == tutor_services.QUESTION_INSTRUCTIONS
    assert "reviewed_rationale" in provider_payload
    assert all("is_reviewed_key" in option for option in provider_payload["options"])
    assert provider_payload["question_token"] == question_token(
        attempt_id=thread.attempt_id,
        form_item_id=thread.form_item_id,
    )
    assert "item_version_id" not in provider_payload
    assert str(thread.form_item.item_version_id) not in provider_input
    assert all("id" not in option for option in provider_payload["options"])
    assert all(
        str(option.pk) not in provider_input
        for option in thread.form_item.item_version.options.all()
    )


def test_draft_preview_tutor_uses_provisional_prompt_and_safe_evidence(settings, monkeypatch):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    _environment, learner, thread = completed_thread()
    item_version = thread.form_item.item_version
    item_version.evidence_citations = [
        {
            "title": "Controlled clinical guideline",
            "publisher": "Evidence publisher",
            "url": "https://evidence.example/guideline",
            "locator": "Recommendation 7",
            "evidence_date": "2025-02-01",
            "verified_on": "2026-07-14",
            "internal_reviewer_note": "must not leave the server boundary",
        }
    ]
    monkeypatch.setattr(
        tutor_services,
        "frozen_content_access",
        lambda _form: {
            "mode": "LOCAL_DRAFT_PREVIEW",
            "unreviewed_content": True,
            "human_review_status": "PENDING",
            "notice": "Local draft preview; answers are provisional.",
        },
    )
    parsed = TutorAnswerSchema(
        answer="The supplied rationale supports option A.",
        misconception_or_gap="Differentiate the alternatives.",
        prerequisite="Review the tested concept.",
        next_check="Answer a fresh draft item.",
        citations=[
            CitationSchema(
                source_id="draft-evidence-1",
                title="Model-invented title",
                url="https://unapproved.example",
                support="Model-invented support",
            )
        ],
        answer_key_dispute=True,
    )
    client = FakeClient(parsed=parsed)

    result = answer_question(
        learner=learner,
        thread=thread,
        learner_question="Why is this the answer?",
        client=client,
    )

    assert result.status == TutorRunStatus.REVIEW_REQUIRED
    assert result.payload["answer"].startswith(
        "Provisional draft explanation (not human-reviewed):"
    )
    assert result.citations == [
        {
            "source_id": "draft-evidence-1",
            "title": "Controlled clinical guideline",
            "url": "https://evidence.example/guideline",
            "support": (
                "Publisher: Evidence publisher; Locator: Recommendation 7; "
                "Evidence date: 2025-02-01; Link verified: 2026-07-14"
            ),
        }
    ]
    run = TutorRun.objects.get(pk=result.run_id)
    assert run.prompt_version == tutor_services.DRAFT_PREVIEW_PROMPT_VERSION
    assert run.source_ids == ["draft-evidence-1"]
    report = ItemReport.objects.get(
        learner=learner,
        form_item=thread.form_item,
        category=ItemReport.Category.INCORRECT_KEY,
    )
    assert "provisional draft answer key" in report.details
    assert "reviewed answer key" not in report.details

    call = client.responses.calls[0]
    assert call["instructions"] == tutor_services.DRAFT_PREVIEW_QUESTION_INSTRUCTIONS
    assert "not completed clinician or item-writing review" in call["instructions"]
    provider_payload = json.loads(call["input"])
    assert provider_payload["content_access"] == {
        "mode": "LOCAL_DRAFT_PREVIEW",
        "unreviewed_content": True,
        "human_review_status": "PENDING",
        "notice": "Local draft preview; answers are provisional.",
    }
    assert "rationale" in provider_payload
    assert "reviewed_rationale" not in provider_payload
    assert all("is_answer_key" in option for option in provider_payload["options"])
    assert all("is_reviewed_key" not in option for option in provider_payload["options"])
    assert provider_payload["sources"] == result.citations
    assert "internal_reviewer_note" not in call["input"]


def test_draft_preview_fallback_never_claims_human_review():
    payload = tutor_services.deterministic_question_fallback(
        {
            "options": [
                {
                    "label": "C",
                    "text": "Controlled draft option",
                    "is_answer_key": True,
                    "rationale": "Controlled draft option rationale.",
                }
            ],
            "rationale": "Controlled draft explanation.",
            "content_access": {"unreviewed_content": True},
            "sources": [
                {
                    "source_id": "draft-evidence-1",
                    "title": "Controlled evidence",
                    "url": "https://evidence.example",
                    "support": "Locator: section 1",
                }
            ],
            "learner_question": "Explain the answer.",
        }
    )

    assert payload["answer"] == (
        "Provisional draft answer (not human-reviewed): C: Controlled draft option. "
        "Controlled draft explanation."
    )
    assert "fresh draft item" in payload["next_check"]
    assert "reviewed key" not in payload["answer"].casefold()
    assert payload["citations"][0]["source_id"] == "draft-evidence-1"


@pytest.mark.parametrize(
    ("message", "opening"),
    (
        ("Thanks!", "You're welcome."),
        ("That makes sense.", "Glad that clicked."),
        ("Okay", "Got it."),
    ),
)
def test_question_tutor_answers_acknowledgements_locally_without_provider_call(
    settings, message, opening
):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    _environment, learner, thread = completed_thread()
    unused_client = FakeClient(error=AssertionError("acknowledgements must stay local"))

    result = answer_question(
        learner=learner,
        thread=thread,
        learner_question=message,
        client=unused_client,
    )

    assert result.status == TutorRunStatus.COMPLETED
    assert result.payload["answer"].startswith(opening)
    assert result.payload["conversation_intent"] == "ACKNOWLEDGEMENT"
    assert result.citations == []
    assert unused_client.responses.calls == []
    run = TutorRun.objects.get(pk=result.run_id)
    assert run.model == "deterministic-conversation"
    assert run.input_tokens is None
    assert run.output_tokens is None
    assert thread.messages.filter(role=QuestionMessage.Role.ASSISTANT).count() == 1


def test_acknowledgement_preface_with_a_real_question_still_uses_grounded_tutor(settings):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    _environment, learner, thread = completed_thread()
    parsed = TutorAnswerSchema(
        answer="Option B misses the defining feature.",
        misconception_or_gap="Differentiate the distractor from the keyed finding.",
        next_check="Compare the options on a fresh item.",
        citations=[],
    )
    client = FakeClient(parsed=parsed)

    result = answer_question(
        learner=learner,
        thread=thread,
        learner_question="Thanks, but why is option B wrong?",
        client=client,
    )

    assert result.status == TutorRunStatus.COMPLETED
    assert result.payload["answer"] == "Option B misses the defining feature."
    assert len(client.responses.calls) == 1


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


def test_question_tutor_redacts_identifiers_and_fails_closed_on_ambiguous_names(settings):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    _environment, learner, thread = completed_thread()
    parsed = TutorAnswerSchema(
        answer="Controlled reviewed answer.",
        misconception_or_gap="Controlled gap.",
        next_check="Use a fresh reviewed item.",
        citations=[],
    )
    client = FakeClient(parsed=parsed)
    raw_question = (
        "My name is Rahul Sharma and I live at 12 MG Road. "
        "Student ID NEET-24-A19 and UHID HSP-7788. Explain the reviewed rationale."
    )

    result = answer_question(
        learner=learner,
        thread=thread,
        learner_question=raw_question,
        client=client,
    )

    assert result.status == TutorRunStatus.COMPLETED
    provider_input = client.responses.calls[0]["input"]
    for raw_value in ("Rahul Sharma", "12 MG Road", "NEET-24-A19", "HSP-7788"):
        assert raw_value not in provider_input
    assert "[REDACTED_NAME]" in provider_input
    assert "[REDACTED_ADDRESS]" in provider_input
    assert "[REDACTED_ID]" in provider_input

    unused_client = FakeClient(error=AssertionError("provider must not be called"))
    fallback = answer_question(
        learner=learner,
        thread=thread,
        learner_question="Rahul Sharma here. Explain the reviewed rationale.",
        client=unused_client,
    )

    assert fallback.status == TutorRunStatus.FALLBACK
    assert unused_client.responses.calls == []
    assert TutorRun.objects.get(pk=fallback.run_id).error_code == "privacy_boundary"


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


def test_question_provider_output_is_discarded_when_source_is_withdrawn_in_flight(
    settings, monkeypatch
):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    _environment, learner, thread = completed_thread()
    parsed = TutorAnswerSchema(
        answer="This generated answer must never be persisted.",
        misconception_or_gap="Controlled gap.",
        next_check="Controlled check.",
        citations=[],
    )
    provider_calls = []

    def revoke_during_provider(**kwargs):
        provider_calls.append(kwargs)
        review_content_source(
            source_id=thread.form_item.item_version.source_id,
            gate=ContentReviewDecision.Gate.SOURCE_RIGHTS,
            decision=ReviewStatus.REJECTED,
            reviewer="Revocation reviewer",
            notes="Rights were withdrawn while the provider request was in flight.",
            idempotency_key="question-provider-in-flight-rights-rejection",
        )
        return SimpleNamespace(parsed=parsed, input_tokens=11, output_tokens=22)

    monkeypatch.setattr(
        tutor_services,
        "request_structured_tutor_output",
        revoke_during_provider,
    )

    with pytest.raises(AssessmentReviewUnavailable):
        answer_question(
            learner=learner,
            thread=thread,
            learner_question="Explain the reviewed rationale.",
        )

    assert len(provider_calls) == 1
    run = TutorRun.objects.get(question_thread=thread)
    assert run.status == TutorRunStatus.PENDING
    assert run.output == {}
    assert run.citations == []
    assert not thread.messages.filter(role=QuestionMessage.Role.ASSISTANT).exists()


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
    with pytest.raises(TutorContentNotReady):
        adapt_lesson(learner=learner, activity=no_resource_activity)
    assert not TutorRun.objects.filter(plan_activity=no_resource_activity).exists()

    api_client = APIClient()
    api_client.force_authenticate(user=learner)
    no_resource_response = api_client.post(
        reverse("adapt-lesson", args=[no_resource_activity.pk]),
        {},
        format="json",
    )
    assert no_resource_response.status_code == status.HTTP_409_CONFLICT
    assert no_resource_response.data["error"]["code"] == "tutor_content_not_ready"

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


def test_future_lesson_cannot_be_adapted_before_its_learning_day():
    learner, _plan, activity, _resource = lesson_setup()
    activity.scheduled_for = timezone.now() + timezone.timedelta(days=1)
    activity.save(update_fields=["scheduled_for", "updated_at"])

    with pytest.raises(TutorActivityNotDue):
        adapt_lesson(learner=learner, activity=activity)

    api_client = APIClient()
    api_client.force_authenticate(user=learner)
    response = api_client.post(reverse("adapt-lesson", args=[activity.pk]), {}, format="json")

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.data["error"]["code"] == "tutor_activity_not_due"
    assert not TutorRun.objects.filter(plan_activity=activity).exists()


@pytest.mark.parametrize(
    "gate",
    (
        ContentReviewDecision.Gate.SOURCE_RIGHTS,
        ContentReviewDecision.Gate.SOURCE_EDITORIAL,
    ),
)
def test_cached_lesson_is_scrubbed_and_blocked_after_source_rejection(settings, gate):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    learner, _plan, activity, resource = lesson_setup()
    parsed = LessonSchema(
        title="Adapted lesson that must be withdrawn",
        evidence_note="Withdrawn evidence note",
        must_know=["Withdrawn approved point"],
        worked_reasoning="Withdrawn reasoning pattern",
        common_trap="Withdrawn trap",
        retrieval_prompt="Withdrawn retrieval prompt",
        deeper_links=[
            CitationSchema(
                source_id=str(resource.source_id),
                title="Provider-selected source",
                url="https://provider.example/lesson",
                support="Provider-selected support",
            )
        ],
    )
    first = adapt_lesson(
        learner=learner,
        activity=activity,
        client=FakeClient(parsed=parsed),
    )
    run = TutorRun.objects.get(pk=first.run_id)
    assert run.status == TutorRunStatus.COMPLETED
    assert run.output["title"] == "Adapted lesson that must be withdrawn"
    assert run.citations
    assert run.source_ids == [str(resource.source_id)]

    review_content_source(
        source_id=resource.source_id,
        gate=gate,
        decision=ReviewStatus.REJECTED,
        reviewer="Withdrawal reviewer",
        notes="The source is no longer eligible for learner disclosure.",
        idempotency_key=f"lesson-{gate.lower()}-rejection",
    )

    replay_client = FakeClient(error=AssertionError("withdrawn content must not reach provider"))
    with pytest.raises(TutorContentUnavailable):
        adapt_lesson(
            learner=learner,
            activity=activity,
            client=replay_client,
        )
    assert replay_client.responses.calls == []

    run.refresh_from_db()
    assert run.status == TutorRunStatus.FAILED
    assert run.output == {}
    assert run.citations == []
    assert run.source_ids == []
    assert run.error_code == "content_unavailable"
    assert run.input_tokens is None
    assert run.output_tokens is None

    api_client = APIClient()
    api_client.force_authenticate(user=learner)
    response = api_client.post(reverse("adapt-lesson", args=[activity.pk]), {}, format="json")
    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.data["error"]["status"] == status.HTTP_409_CONFLICT
    assert response.data["error"]["code"] == "tutor_content_unavailable"
    assert (
        str(response.data["error"]["detail"]["detail"]) == "Tutor content is no longer available."
    )
    assert "Adapted lesson that must be withdrawn" not in str(response.data)


def test_lesson_provider_output_is_discarded_when_source_is_withdrawn_in_flight(
    settings, monkeypatch
):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    learner, _plan, activity, resource = lesson_setup()
    parsed = LessonSchema(
        title="Provider output that must never be disclosed",
        evidence_note="Provider output that must never be persisted",
        must_know=["Provider-only generated point"],
        worked_reasoning="Provider-only generated reasoning",
        common_trap="Provider-only generated trap",
        retrieval_prompt="Provider-only generated prompt",
        deeper_links=[],
    )
    provider_calls = []

    def reject_during_provider(**kwargs):
        provider_calls.append(kwargs)
        review_content_source(
            source_id=resource.source_id,
            gate=ContentReviewDecision.Gate.SOURCE_RIGHTS,
            decision=ReviewStatus.REJECTED,
            reviewer="In-flight withdrawal reviewer",
            notes="Rights were withdrawn while lesson generation was in flight.",
            idempotency_key="lesson-provider-in-flight-rights-rejection",
        )
        return SimpleNamespace(parsed=parsed, input_tokens=11, output_tokens=22)

    monkeypatch.setattr(
        tutor_services,
        "request_structured_tutor_output",
        reject_during_provider,
    )

    with pytest.raises(TutorContentUnavailable):
        adapt_lesson(learner=learner, activity=activity)

    assert len(provider_calls) == 1
    run = TutorRun.objects.get(plan_activity=activity)
    assert run.status == TutorRunStatus.FAILED
    assert run.output == {}
    assert run.citations == []
    assert run.source_ids == []
    assert run.error_code == "content_unavailable"
    assert run.input_tokens is None
    assert run.output_tokens is None

    with pytest.raises(TutorContentUnavailable):
        adapt_lesson(learner=learner, activity=activity)
    assert len(provider_calls) == 1


def test_retired_learning_resource_still_allows_cached_lesson_replay(settings):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    learner, _plan, activity, resource = lesson_setup()
    parsed = LessonSchema(
        title="Historically available adapted lesson",
        evidence_note="Historically available evidence",
        must_know=["Historically available approved point"],
        worked_reasoning="Historically available reasoning",
        common_trap="Historically available trap",
        retrieval_prompt="Historically available prompt",
        deeper_links=[],
    )
    first = adapt_lesson(
        learner=learner,
        activity=activity,
        client=FakeClient(parsed=parsed),
    )

    LearningResource.objects.filter(pk=resource.pk).update(
        is_current=False,
        is_active=False,
    )
    assert not LearningResource.objects.operational().filter(pk=resource.pk).exists()
    assert LearningResource.objects.historical_disclosure_eligible().filter(pk=resource.pk).exists()

    replay_client = FakeClient(error=AssertionError("cached replay must not call provider"))
    replay = adapt_lesson(
        learner=learner,
        activity=activity,
        client=replay_client,
    )

    assert replay.run_id == first.run_id
    assert replay.status == TutorRunStatus.COMPLETED
    assert replay.payload == first.payload
    assert replay.citations == first.citations
    assert replay_client.responses.calls == []
    run = TutorRun.objects.get(pk=first.run_id)
    assert run.status == TutorRunStatus.COMPLETED
    assert run.output == first.payload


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
