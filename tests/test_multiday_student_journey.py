from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import pytest
from django.urls import reverse
from django.utils import timezone
from freezegun import freeze_time
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework.throttling import SimpleRateThrottle

from accounts.models import Learner
from assessments.models import Attempt, ResponseEvent
from assessments.opaque_tokens import option_token, resolve_question_token
from assessments.tests.helpers import AssessmentEnvironment, create_environment
from learning.models import ActivityType, MistakeEntry
from learning.tasks import process_assessment_outbox
from question_bank.models import ItemConcept, LearningResource, ReviewStatus

pytestmark = pytest.mark.django_db


@dataclass(frozen=True)
class AttemptReceipt:
    attempt_id: UUID
    total_items: int
    correct_count: int
    incorrect_count: int
    omitted_count: int
    target_items: int
    response_latencies_ms: tuple[int, ...]
    response_confidences: tuple[int | None, ...]


def _add_reviewed_resources(environment: AssessmentEnvironment) -> None:
    source = environment.items[0].source
    for index, concept in enumerate(environment.concepts, start=1):
        resource = LearningResource.objects.create(
            external_id=f"multiday-reviewed-resource-{index}",
            title=f"Reviewed lesson for {concept.name}",
            source=source,
            summary=(
                "A concise independently reviewed lesson used by the isolated "
                "multi-day learner journey."
            ),
            url=f"https://learning.example.test/concepts/{index}",
            estimated_minutes=12,
            approval_status=ReviewStatus.APPROVED,
            reviewed_by="independent-fixture-clinician",
            reviewed_at=timezone.now(),
        )
        resource.concepts.add(concept)


def _primary_concept_id(attempt: Attempt, question_token: str) -> UUID:
    form_item = resolve_question_token(attempt=attempt, token=question_token)
    return form_item.item_version.concept_links.get(role=ItemConcept.Role.PRIMARY).concept_id


def _answer_planned_assessment(
    client: APIClient,
    *,
    target_concept_id: UUID,
    journey_step: str,
    target_answers_wrong: bool,
    omit_one_non_target: bool,
) -> AttemptReceipt:
    provisioned = client.post(reverse("next-action-provision"), {}, format="json")
    assert provisioned.status_code == status.HTTP_201_CREATED, provisioned.data
    attempt_id = UUID(str(provisioned.data["attempt"]["id"]))
    total_items = int(provisioned.data["attempt"]["total_items"])
    started = client.post(
        reverse("assessments:assessment-start", args=[attempt_id]),
        {},
        format="json",
    )
    assert started.status_code == status.HTTP_200_OK, started.data

    attempt = Attempt.objects.get(pk=attempt_id)
    expected_correct = 0
    expected_incorrect = 0
    expected_omitted = 0
    target_items = 0
    omitted_non_target = False
    receipt_latencies: list[int] = []
    receipt_confidences: list[int | None] = []

    for position in range(1, total_items + 1):
        delivery = client.get(
            reverse("assessments:current-item", args=[attempt_id]),
            {"position": position},
        )
        assert delivery.status_code == status.HTTP_200_OK, delivery.data
        question_token = delivery.data["question_token"]
        form_item = resolve_question_token(attempt=attempt, token=question_token)
        item_version = form_item.item_version
        concept_id = _primary_concept_id(attempt, question_token)
        is_target = concept_id == target_concept_id
        target_items += int(is_target)

        should_omit = omit_one_non_target and not is_target and not omitted_non_target
        if should_omit:
            payload: dict[str, Any] = {
                "omitted": True,
                "confidence": 2,
                "latency_ms": 72_000,
                "review_flag": True,
            }
            expected_omitted += 1
            omitted_non_target = True
        else:
            choose_wrong = is_target and target_answers_wrong
            selected = (
                item_version.options.filter(is_correct=False).order_by("position").first()
                if choose_wrong
                else item_version.options.get(is_correct=True)
            )
            assert selected is not None
            payload = {
                "selected_option_token": option_token(
                    attempt_id=attempt.pk,
                    form_item_id=form_item.pk,
                    option_id=selected.pk,
                ),
                "confidence": 5 if choose_wrong else (2 if position % 3 == 0 else 4),
                "latency_ms": 68_000 if choose_wrong else (48_000 if position % 2 else 21_000),
                "review_flag": choose_wrong,
            }
            if choose_wrong:
                expected_incorrect += 1
            else:
                expected_correct += 1

        payload["idempotency_key"] = f"{journey_step}-answer-{position}"
        response = client.put(
            reverse(
                "assessments:response-update",
                args=[attempt_id, question_token],
            ),
            payload,
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK, response.data
        assert response.data["latency_ms"] == payload["latency_ms"]
        assert response.data["confidence"] == payload["confidence"]
        receipt_latencies.append(response.data["latency_ms"])
        receipt_confidences.append(response.data["confidence"])

    if omit_one_non_target:
        assert omitted_non_target is True
    assert target_items > 0
    completed = client.post(
        reverse("assessments:assessment-complete", args=[attempt_id]),
        {},
        format="json",
    )
    assert completed.status_code == status.HTTP_200_OK, completed.data
    assert completed.data["correct_count"] == expected_correct
    assert completed.data["incorrect_count"] == expected_incorrect
    assert completed.data["omitted_count"] == expected_omitted

    worker_receipt = process_assessment_outbox()
    assert worker_receipt["failed"] == 0
    assert worker_receipt["processed"] == 1

    result = client.get(reverse("assessments:assessment-result", args=[attempt_id]))
    review = client.get(reverse("assessments:assessment-review", args=[attempt_id]))
    assert result.status_code == status.HTTP_200_OK
    assert review.status_code == status.HTTP_200_OK
    assert len(review.data["items"]) == total_items
    assert all(row["explanation"] for row in review.data["items"])

    return AttemptReceipt(
        attempt_id=attempt_id,
        total_items=total_items,
        correct_count=expected_correct,
        incorrect_count=expected_incorrect,
        omitted_count=expected_omitted,
        target_items=target_items,
        response_latencies_ms=tuple(receipt_latencies),
        response_confidences=tuple(receipt_confidences),
    )


def _refresh_plan(client: APIClient) -> dict[str, Any]:
    response = client.post(reverse("current-plan"), {}, format="json")
    assert response.status_code in {status.HTTP_200_OK, status.HTTP_201_CREATED}, response.data
    return response.data


def _next(client: APIClient) -> dict[str, Any]:
    response = client.get(reverse("next-action"))
    assert response.status_code == status.HTTP_200_OK, response.data
    assert response.data["full_mock"]["always_available"] is True
    return response.data


def _complete_reviewed_lesson(client: APIClient, activity_id: UUID) -> None:
    provision = client.post(reverse("next-action-provision"), {}, format="json")
    assert provision.status_code == status.HTTP_200_OK, provision.data
    assert provision.data["launch_type"] == "LESSON"
    assert provision.data["launch_url"].endswith("/adapt-lesson/")

    event_url = reverse("activity-event", args=[activity_id])
    started = client.post(
        event_url,
        {
            "event_type": "STARTED",
            "idempotency_key": "multiday-lesson-start",
            "payload": {"surface": "student-simulation"},
        },
        format="json",
    )
    assert started.status_code == status.HTTP_200_OK, started.data
    adapted = client.post(reverse("adapt-lesson", args=[activity_id]), {}, format="json")
    assert adapted.status_code == status.HTTP_201_CREATED, adapted.data
    assert adapted.data["lesson"]["must_know"]
    assert adapted.data["lesson"]["retrieval_prompt"]
    completed = client.post(
        event_url,
        {
            "event_type": "COMPLETED",
            "idempotency_key": "multiday-lesson-complete",
            "payload": {"surface": "student-simulation"},
        },
        format="json",
    )
    assert completed.status_code == status.HTTP_200_OK, completed.data
    assert completed.data["status"] == "COMPLETED"


def test_average_student_multiday_plan_rotates_repeated_weakness_and_resurfaces(
    monkeypatch,
    settings,
):
    """Run a fresh learner from first scan through spaced review using only public APIs."""

    settings.AI_TUTOR_ENABLED = False
    settings.OPENAI_API_KEY = ""
    settings.ASSESSMENT_CREATION_COOLDOWN_SECONDS = 0
    settings.ASSESSMENT_GUEST_CREATION_COOLDOWN_SECONDS = 0
    settings.ASSESSMENT_GUEST_DAILY_LIMIT = 40

    with freeze_time("2026-07-18 03:30:00+00:00") as freezer:
        # DRF stores ``time.time`` as a class attribute. Re-wrap freezegun's
        # replacement as a static method so it is not bound as ``self``.
        monkeypatch.setattr(SimpleRateThrottle, "timer", staticmethod(time.time))
        environment = create_environment(
            total_questions=8,
            section_counts=[8],
            section_minutes=[10],
            subject_count=3,
            item_count=120,
        )
        _add_reviewed_resources(environment)
        target_concept = environment.concepts[0]
        client = APIClient()
        guest = client.post(
            reverse("accounts:anonymous"),
            {
                "daily_minutes": 45,
                "target_score": 600,
                "onboarding_metadata": {"entry": "multiday-student-simulation"},
            },
            format="json",
        )
        assert guest.status_code == status.HTTP_201_CREATED, guest.data
        learner = Learner.objects.get(pk=guest.data["learner_id"])
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {guest.data['token']}")

        initial_preparedness = client.get(reverse("preparedness"))
        assert initial_preparedness.status_code == status.HTTP_200_OK
        assert initial_preparedness.data["state"] == "BASELINE_LOCKED"
        assert initial_preparedness.data["progress_percent"] == 0
        first_next = _next(client)
        assert first_next["next"]["activity_type"] == ActivityType.PATHFINDER
        assert first_next["calibration"]["phase"] == "PATHFINDER"

        pathfinder = _answer_planned_assessment(
            client,
            target_concept_id=target_concept.pk,
            journey_step="day0-pathfinder",
            target_answers_wrong=True,
            omit_one_non_target=True,
        )
        assert pathfinder.incorrect_count == pathfinder.target_items
        assert pathfinder.omitted_count == 1
        assert min(pathfinder.response_latencies_ms) < max(pathfinder.response_latencies_ms)
        assert {2, 4, 5}.issubset(set(pathfinder.response_confidences))
        after_pathfinder = _next(client)
        assert after_pathfinder["next"]["activity_type"] == ActivityType.MIXED_TEST
        assert after_pathfinder["calibration"]["phase"] == "CALIBRATING"

        freezer.move_to("2026-07-19 03:30:00+00:00")
        baseline_mixed = _answer_planned_assessment(
            client,
            target_concept_id=target_concept.pk,
            journey_step="day1-baseline-mixed",
            target_answers_wrong=True,
            omit_one_non_target=True,
        )
        assert baseline_mixed.total_items == 20
        assert baseline_mixed.incorrect_count == baseline_mixed.target_items
        assert baseline_mixed.omitted_count == 1

        personalized = _next(client)
        lesson = personalized["next"]
        assert personalized["calibration"]["phase"] == "PERSONALIZED"
        assert lesson["activity_type"] == ActivityType.LESSON
        assert UUID(str(lesson["concept"])) == target_concept.pk
        assert lesson["metadata"]["content_ready"] is True
        _complete_reviewed_lesson(client, UUID(str(lesson["id"])))

        guided_next = _next(client)["next"]
        assert guided_next["activity_type"] == ActivityType.GUIDED_PRACTICE
        assert UUID(str(guided_next["concept"])) == target_concept.pk
        guided = _answer_planned_assessment(
            client,
            target_concept_id=target_concept.pk,
            journey_step="day1-guided-practice",
            target_answers_wrong=False,
            omit_one_non_target=False,
        )
        assert guided.total_items == 6
        assert guided.correct_count == 6
        assert guided.incorrect_count == 0

        freezer.move_to("2026-07-20 03:30:00+00:00")
        day2_plan = _refresh_plan(client)
        first_review = _next(client)["next"]
        assert first_review["activity_type"] == ActivityType.DUE_REVIEW
        assert UUID(str(first_review["concept"])) == target_concept.pk
        assert first_review["metadata"]["mistake_retest"] is True
        assert first_review["metadata"]["review_rotation"]["recent_attempt_count"] == 0
        first_review_receipt = _answer_planned_assessment(
            client,
            target_concept_id=target_concept.pk,
            journey_step="day2-first-review",
            target_answers_wrong=True,
            omit_one_non_target=False,
        )
        assert first_review_receipt.total_items <= 4
        assert first_review_receipt.incorrect_count == first_review_receipt.target_items
        assert day2_plan["calibration"]["is_baseline_ready"] is True

        freezer.move_to("2026-07-21 03:30:00+00:00")
        _refresh_plan(client)
        second_review = _next(client)["next"]
        assert second_review["activity_type"] == ActivityType.DUE_REVIEW
        assert UUID(str(second_review["concept"])) == target_concept.pk
        assert second_review["metadata"]["review_rotation"]["recent_attempt_count"] == 1
        second_review_receipt = _answer_planned_assessment(
            client,
            target_concept_id=target_concept.pk,
            journey_step="day3-second-review",
            target_answers_wrong=True,
            omit_one_non_target=False,
        )
        assert second_review_receipt.total_items <= 4
        assert second_review_receipt.incorrect_count == second_review_receipt.target_items

        freezer.move_to("2026-07-22 03:30:00+00:00")
        rotated_plan = _refresh_plan(client)
        rotated_next = _next(client)["next"]
        assert rotated_next["activity_type"] == ActivityType.MIXED_TEST
        assert rotated_next["concept"] is None
        assert rotated_next["metadata"]["mistake_review_rotation"] is True
        assert rotated_next["metadata"]["selection_intent"] == "transfer_and_surprise"

        future_review = next(
            activity
            for activity in rotated_plan["activities"]
            if activity["activity_type"] == ActivityType.DUE_REVIEW
            and activity["concept"] is not None
            and UUID(str(activity["concept"])) == target_concept.pk
        )
        rotation = future_review["metadata"]["review_rotation"]
        assert rotation["rotation_outcome"] == "DEFERRED_FOR_VARIETY"
        assert rotation["resurface_learning_date"] == "2026-07-23"
        assert future_review["scheduled_for"].startswith("2026-07-23")

        rotated_mixed = _answer_planned_assessment(
            client,
            target_concept_id=target_concept.pk,
            journey_step="day4-rotated-mixed",
            target_answers_wrong=False,
            omit_one_non_target=True,
        )
        assert rotated_mixed.total_items == 20
        assert rotated_mixed.incorrect_count == 0
        assert rotated_mixed.omitted_count == 1

        freezer.move_to("2026-07-23 03:30:00+00:00")
        _refresh_plan(client)
        resurfaced = _next(client)["next"]
        assert resurfaced["activity_type"] == ActivityType.DUE_REVIEW
        assert UUID(str(resurfaced["concept"])) == target_concept.pk
        assert resurfaced["metadata"]["review_rotation"]["deferred_for_variety"] is False

        final_review = _answer_planned_assessment(
            client,
            target_concept_id=target_concept.pk,
            journey_step="day5-resurfaced-review",
            target_answers_wrong=False,
            omit_one_non_target=False,
        )
        assert final_review.correct_count == final_review.total_items

        final_preparedness = client.get(reverse("preparedness"))
        assert final_preparedness.status_code == status.HTTP_200_OK
        assert 0 < final_preparedness.data["progress_percent"] <= 100
        assert (
            final_preparedness.data["progress_percent"]
            > initial_preparedness.data["progress_percent"]
        )
        history = client.get(reverse("assessments:assessment-create"), {"limit": 20})
        assert history.status_code == status.HTTP_200_OK
        assert len(history.data["results"]) == 7

    assert Attempt.objects.filter(learner=learner, status=Attempt.Status.COMPLETED).count() == 7
    assert MistakeEntry.objects.filter(learner=learner, concept=target_concept).exists()
    response_events = ResponseEvent.objects.filter(attempt__learner=learner)
    assert response_events.filter(confidence=5).exists()
    assert response_events.filter(confidence=2).exists()
    assert response_events.filter(latency_ms__gte=68_000).exists()
    assert response_events.filter(latency_ms__lte=21_000).exists()
