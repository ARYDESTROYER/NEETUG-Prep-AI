import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import Learner, LearnerSession
from assessments.models import Attempt, OutboxEvent
from assessments.opaque_tokens import option_token, resolve_question_token
from assessments.tests.helpers import create_environment
from learning.models import (
    ActivityStatus,
    ForecastSnapshot,
    LearningEvidence,
    MistakeEntry,
    StudyPlan,
    StudyPlanStatus,
)
from learning.tasks import process_assessment_outbox
from tutor.models import TutorRun, TutorRunStatus
from tutor.tasks import process_tutor_outbox

pytestmark = pytest.mark.django_db


def test_guest_pathfinder_learning_claim_and_full_mock_recovery_journey(settings):
    """Exercise the durable learner journey entirely through public APIs."""

    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-key-that-must-not-be-used-without-consent"
    settings.AI_CONSENT_VERSION = "acceptance-v1"
    settings.ASSESSMENT_CREATION_COOLDOWN_SECONDS = 0
    environment = create_environment(
        total_questions=8,
        section_counts=[8],
        section_minutes=[10],
        subject_count=3,
        item_count=24,
    )
    client = APIClient()

    guest = client.post(
        reverse("accounts:anonymous"),
        {
            "daily_minutes": 45,
            "target_score": 600,
            "onboarding_metadata": {"entry": "try-now"},
        },
        format="json",
    )
    assert guest.status_code == status.HTTP_201_CREATED
    learner_id = guest.data["learner_id"]
    guest_token = guest.data["token"]
    learner = Learner.objects.get(pk=learner_id)
    assert learner.user_id is None
    assert LearnerSession.objects.get(learner=learner).token_hash != guest_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {guest_token}")

    next_action = client.get(reverse("next-action"))
    assert next_action.status_code == status.HTTP_200_OK
    assert next_action.data["next"]["activity_type"] == "PATHFINDER"
    assert next_action.data["full_mock"]["always_available"] is True
    initial_plan_id = next_action.data["next"]["id"]

    provisioned = client.post(reverse("next-action-provision"), {}, format="json")
    assert provisioned.status_code == status.HTTP_201_CREATED
    assert provisioned.data["attempt"]["mode"] == "PATHFINDER"
    assert provisioned.data["attempt"]["total_items"] == 8
    assert provisioned.data["activity"]["id"] == initial_plan_id
    assert provisioned.data["activity"]["status"] == ActivityStatus.IN_PROGRESS
    pathfinder_id = provisioned.data["attempt"]["id"]

    started = client.post(
        reverse("assessments:assessment-start", args=[pathfinder_id]),
        {},
        format="json",
    )
    assert started.status_code == status.HTTP_200_OK
    assert started.data["status"] == Attempt.Status.ACTIVE
    current = client.get(reverse("assessments:current-item", args=[pathfinder_id]))
    assert current.status_code == status.HTTP_200_OK
    assert len(current.data["options"]) == 4
    assert "is_correct" not in str(current.data)

    attempt = Attempt.objects.get(pk=pathfinder_id)
    form_item = resolve_question_token(
        attempt=attempt,
        token=current.data["question_token"],
    )
    item_version = form_item.item_version
    wrong_option = item_version.options.filter(is_correct=False).order_by("position").first()
    assert wrong_option is not None
    wrong_option_token = option_token(
        attempt_id=attempt.pk,
        form_item_id=form_item.pk,
        option_id=wrong_option.pk,
    )
    answered = client.put(
        reverse(
            "assessments:response-update",
            args=[pathfinder_id, current.data["question_token"]],
        ),
        {
            "selected_option_token": wrong_option_token,
            "confidence": 5,
            "latency_ms": 8_000,
            "idempotency_key": "acceptance-pathfinder-answer-1",
        },
        format="json",
    )
    assert answered.status_code == status.HTTP_200_OK
    assert "is_correct" not in answered.data

    completed = client.post(
        reverse("assessments:assessment-complete", args=[pathfinder_id]),
        {},
        format="json",
    )
    assert completed.status_code == status.HTTP_200_OK
    assert completed.data["incorrect_count"] == 1
    assert completed.data["omitted_count"] == 7
    assert OutboxEvent.objects.filter(topic="assessment.attempt.completed").count() == 1
    assert process_assessment_outbox() == {"seen": 1, "processed": 1, "failed": 0}

    result = client.get(reverse("assessments:assessment-result", args=[pathfinder_id]))
    review = client.get(reverse("assessments:assessment-review", args=[pathfinder_id]))
    assert result.status_code == status.HTTP_200_OK
    assert result.data["score"] == completed.data["score"]
    assert review.status_code == status.HTTP_200_OK
    assert len(review.data["items"]) == 8
    reviewed_wrong = next(
        row
        for row in review.data["items"]
        if row["question_token"] == current.data["question_token"]
    )
    assert reviewed_wrong["outcome"] == "INCORRECT"
    assert reviewed_wrong["correct_option_token"]
    assert reviewed_wrong["explanation"]

    assert LearningEvidence.objects.filter(learner=learner).count() == 8
    assert MistakeEntry.objects.filter(learner=learner).count() == 1
    active_plan = StudyPlan.objects.get(learner=learner, status=StudyPlanStatus.ACTIVE)
    assert active_plan.weakness_snapshot == []
    assert not active_plan.activities.filter(activity_type="PATHFINDER").exists()
    calibration = active_plan.activities.get(activity_type="MIXED_TEST")
    assert calibration.metadata["calibration_only"] is True
    assert not active_plan.activities.filter(
        activity_type__in={"LESSON", "GUIDED_PRACTICE", "TARGETED_TEST"}
    ).exists()
    assert ForecastSnapshot.objects.filter(
        learner=learner, exam_cycle=environment.exam_cycle
    ).exists()
    plan = client.get(reverse("current-plan"))
    forecast = client.get(reverse("forecast"))
    progress = client.get(reverse("progress"))
    assert plan.status_code == status.HTTP_200_OK
    assert str(plan.data["id"]) == str(active_plan.pk)
    assert forecast.status_code == status.HTTP_200_OK
    assert forecast.data["is_ready"] is False
    assert forecast.data["evidence_count"] == 1
    assert progress.data["evidence"]["completed_tests"] == 1
    assert progress.data["evidence"]["concept_count_measured"] == 1
    tailored_next = client.get(reverse("next-action")).data["next"]
    assert tailored_next["activity_type"] == "MIXED_TEST"
    assert tailored_next["concept"] is None

    thread = client.post(
        reverse(
            "assessments:question-thread",
            args=[pathfinder_id, current.data["question_token"]],
        ),
        {},
        format="json",
    )
    assert thread.status_code == status.HTTP_201_CREATED
    question_url = reverse("assessments:question-message", args=[thread.data["id"]])
    question = client.post(
        question_url,
        {
            "content": "Why is the reviewed option correct?",
            "idempotency_key": "acceptance-follow-up-1",
        },
        format="json",
    )
    assert question.status_code == status.HTTP_202_ACCEPTED
    queued = OutboxEvent.objects.get(topic="assessment.question_message.created")
    assert queued.payload["ai_consent"] == {
        "eligible": False,
        "version": "",
        "granted_at": None,
    }
    assert process_tutor_outbox() == {"seen": 1, "processed": 1, "failed": 0}
    tutor_run = TutorRun.objects.get(source_message_id=question.data["id"])
    assert tutor_run.status == TutorRunStatus.FALLBACK
    assert tutor_run.model == "deterministic-fallback"
    assert tutor_run.output["answer"]
    messages = client.get(reverse("tutor-question-message-list", args=[thread.data["id"]]))
    assert [row["role"] for row in messages.data["results"]] == ["LEARNER", "ASSISTANT"]

    consent_url = reverse("accounts:ai-tutor-consent")
    stale_consent = client.post(
        consent_url,
        {"granted": True, "consent_version": "stale"},
        format="json",
    )
    assert stale_consent.status_code == status.HTTP_400_BAD_REQUEST
    granted = client.post(
        consent_url,
        {"granted": True, "consent_version": settings.AI_CONSENT_VERSION},
        format="json",
    )
    assert granted.status_code == status.HTTP_200_OK
    assert granted.data["granted"] is True
    revoked = client.post(consent_url, {"granted": False}, format="json")
    assert revoked.status_code == status.HTTP_200_OK
    assert revoked.data["granted"] is False

    claimed = client.post(
        reverse("accounts:claim"),
        {
            "email": "acceptance.student@example.com",
            "password": "correct horse battery staple 87!",
        },
        format="json",
    )
    assert claimed.status_code == status.HTTP_200_OK
    account_token = claimed.data["token"]
    assert account_token != guest_token
    assert str(claimed.data["learner_id"]) == str(learner_id)
    assert client.get(reverse("accounts:me")).status_code == status.HTTP_401_UNAUTHORIZED
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {account_token}")
    me = client.get(reverse("accounts:me"))
    assert me.status_code == status.HTTP_200_OK
    assert me.data["is_registered"] is True
    assert str(me.data["id"]) == str(learner_id)
    assert MistakeEntry.objects.filter(learner_id=learner_id).count() == 1
    assert (
        StudyPlan.objects.filter(learner_id=learner_id, status=StudyPlanStatus.ACTIVE).count() == 1
    )

    full_mock = client.post(
        reverse("assessments:full-mock-create"),
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "idempotency_key": "acceptance-full-mock-1",
        },
        format="json",
    )
    assert full_mock.status_code == status.HTTP_201_CREATED
    assert full_mock.data["mode"] == "FULL_MOCK"
    assert full_mock.data["total_items"] == 8
    full_mock_id = full_mock.data["id"]

    recovered = client.post(
        reverse("assessments:full-mock-create"),
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "idempotency_key": "acceptance-full-mock-recovery",
        },
        format="json",
    )
    assert recovered.status_code == status.HTTP_200_OK
    assert recovered.data["reused_in_flight"] is True
    assert recovered.data["attempt"]["id"] == str(full_mock_id)
    in_flight = client.get(reverse("assessments:assessment-in-flight"))
    assert in_flight.status_code == status.HTTP_200_OK
    assert in_flight.data["attempt"]["id"] == str(full_mock_id)

    abandoned = client.post(
        reverse("assessments:assessment-abandon", args=[full_mock_id]),
        {},
        format="json",
    )
    assert abandoned.status_code == status.HTTP_200_OK
    assert abandoned.data["status"] == Attempt.Status.ABANDONED
    assert process_assessment_outbox() == {"seen": 1, "processed": 1, "failed": 0}
    assert client.get(reverse("assessments:assessment-in-flight")).data == {
        "attempt": None,
        "resume": None,
    }
