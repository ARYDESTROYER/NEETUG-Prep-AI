import json
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import Learner
from assessments.models import Attempt, AttemptAnswer, OutboxEvent, ResponseEvent
from assessments.models import TestForm as AssessmentForm
from assessments.serializers import AssessmentCreateSerializer
from assessments.services import (
    abandon_attempt,
    assemble_test_form,
    complete_attempt,
    create_attempt,
    start_attempt,
)
from assessments.tests.helpers import create_environment

pytestmark = pytest.mark.django_db


def test_public_assessment_creation_does_not_expose_target_concept_ids():
    assert "target_concept_ids" not in AssessmentCreateSerializer().fields


def _client_for(learner: Learner) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=learner)
    return client


def _active_attempt(*, question_count: int = 2):
    environment = create_environment(total_questions=question_count)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=question_count,
    )
    attempt = create_attempt(learner=learner, test_form=form)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)
    return environment, learner, form, attempt, started_at


def test_create_and_start_assessment_api_uses_scoped_learner_and_operational_form():
    environment = create_environment(total_questions=8, item_count=10)
    learner = Learner.objects.create()
    client = _client_for(learner)
    response = client.post(
        reverse("assessments:assessment-create"),
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "blueprint_id": str(environment.blueprint.pk),
            "weightage_profile_id": str(environment.weightage_profile.pk),
            "mode": "PATHFINDER",
            "question_count": 8,
            "idempotency_key": "create-pathfinder-1",
        },
        format="json",
    )
    assert response.status_code == status.HTTP_201_CREATED
    assert response.data["status"] == "NOT_STARTED"
    assert response.data["mode"] == "PATHFINDER"
    assert response.data["total_items"] == 8
    retry = client.post(
        reverse("assessments:assessment-create"),
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "blueprint_id": str(environment.blueprint.pk),
            "weightage_profile_id": str(environment.weightage_profile.pk),
            "mode": "PATHFINDER",
            "question_count": 8,
            "idempotency_key": "create-pathfinder-1",
        },
        format="json",
    )
    assert retry.status_code == status.HTTP_200_OK
    assert retry.data["id"] == response.data["id"]

    started = client.post(
        reverse("assessments:assessment-start", args=[response.data["id"]]),
        format="json",
    )
    assert started.status_code == status.HTTP_200_OK
    assert started.data["status"] == "ACTIVE"
    assert started.data["current_section_id"]


def test_assessment_creation_requires_a_bounded_resolved_idempotency_key():
    environment = create_environment(total_questions=8, item_count=8)
    learner = Learner.objects.create()
    client = _client_for(learner)
    url = reverse("assessments:assessment-create")
    payload = {
        "exam_cycle_id": str(environment.exam_cycle.pk),
        "mode": AssessmentForm.Mode.PATHFINDER,
        "question_count": 8,
    }

    missing = client.post(url, payload, format="json")
    oversized = client.post(
        url,
        payload,
        format="json",
        HTTP_IDEMPOTENCY_KEY="x" * 129,
    )
    accepted = client.post(
        url,
        payload,
        format="json",
        HTTP_IDEMPOTENCY_KEY="x" * 128,
    )

    assert missing.status_code == status.HTTP_400_BAD_REQUEST
    assert oversized.status_code == status.HTTP_400_BAD_REQUEST
    assert accepted.status_code == status.HTTP_201_CREATED
    assert Attempt.objects.filter(learner=learner).count() == 1


def test_start_completed_attempt_is_idempotent_for_reload_recovery():
    _environment, learner, _form, attempt, started_at = _active_attempt(question_count=1)
    result = complete_attempt(
        attempt_id=attempt.pk,
        learner=learner,
        now=started_at + timedelta(seconds=5),
    )
    client = _client_for(learner)

    restarted = client.post(
        reverse("assessments:assessment-start", args=[attempt.pk]),
        {},
        format="json",
    )

    assert restarted.status_code == status.HTTP_200_OK
    assert restarted.data["id"] == str(attempt.pk)
    assert restarted.data["status"] == Attempt.Status.COMPLETED
    assert restarted.data["current_section_id"] is None
    assert restarted.data["completed_at"]
    assert (
        OutboxEvent.objects.filter(
            deduplication_key=f"assessment.attempt.completed:{attempt.pk}"
        ).count()
        == 1
    )
    assert str(result.attempt_id) == str(attempt.pk)


def test_assessment_history_is_newest_first_paginated_and_safe():
    environment = create_environment(total_questions=1, subject_count=1, item_count=1)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
    )
    base_time = timezone.now() - timedelta(days=3)

    completed = create_attempt(learner=learner, test_form=form)
    start_attempt(attempt_id=completed.pk, learner=learner, now=base_time)
    complete_attempt(
        attempt_id=completed.pk,
        learner=learner,
        now=base_time + timedelta(seconds=10),
    )
    abandoned = create_attempt(learner=learner, test_form=form)
    abandon_attempt(
        attempt_id=abandoned.pk,
        learner=learner,
        now=base_time + timedelta(days=1),
    )
    active = create_attempt(learner=learner, test_form=form)
    start_attempt(
        attempt_id=active.pk,
        learner=learner,
        now=base_time + timedelta(days=2),
    )
    Attempt.objects.filter(pk=completed.pk).update(created_at=base_time)
    Attempt.objects.filter(pk=abandoned.pk).update(created_at=base_time + timedelta(days=1))
    Attempt.objects.filter(pk=active.pk).update(created_at=base_time + timedelta(days=2))

    client = _client_for(learner)
    first_page = client.get(
        reverse("assessments:assessment-create"),
        {"limit": 2, "offset": 0},
    )

    assert first_page.status_code == status.HTTP_200_OK
    assert first_page.data["limit"] == 2
    assert first_page.data["offset"] == 0
    assert first_page.data["next_offset"] == 2
    assert [item["id"] for item in first_page.data["results"]] == [
        str(active.pk),
        str(abandoned.pk),
    ]
    assert first_page.data["results"][0]["status"] == Attempt.Status.ACTIVE
    assert first_page.data["results"][0]["score"] is None
    assert first_page.data["results"][0]["resume"]["current_item_url"].endswith(
        f"/{active.pk}/current-item/"
    )
    assert first_page.data["results"][1]["status"] == Attempt.Status.ABANDONED
    assert first_page.data["results"][1]["score"] is None
    assert first_page.data["results"][1]["resume"] is None

    second_page = client.get(
        reverse("assessments:assessment-create"),
        {"limit": 2, "offset": 2},
    )
    assert second_page.status_code == status.HTTP_200_OK
    assert second_page.data["next_offset"] is None
    assert [item["id"] for item in second_page.data["results"]] == [str(completed.pk)]
    completed_summary = second_page.data["results"][0]
    assert completed_summary["status"] == Attempt.Status.COMPLETED
    assert {
        key: value for key, value in completed_summary["score"].items() if key != "scored_at"
    } == {
        "score": "0.00",
        "maximum_score": "4.00",
        "correct_count": 0,
        "incorrect_count": 0,
        "omitted_count": 1,
        "negative_marks": "0.00",
        "duration_seconds": 10,
    }
    assert completed_summary["score"]["scored_at"]
    assert completed_summary["resume"] is None
    for field in (
        "mode",
        "title",
        "total_items",
        "duration_seconds",
        "exam_cycle_id",
        "created_at",
        "started_at",
        "completed_at",
        "abandoned_at",
    ):
        assert field in completed_summary
    serialized = json.dumps(first_page.data) + json.dumps(second_page.data)
    for forbidden in (
        "stem",
        "options",
        "answer_key",
        "correct_option",
        "selected_option",
        "explanation",
    ):
        assert forbidden not in serialized


def test_assessment_history_is_learner_scoped_even_with_an_owner_id_query():
    environment = create_environment(total_questions=1, subject_count=1, item_count=1)
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        question_count=1,
    )
    owner = Learner.objects.create()
    intruder = Learner.objects.create()
    owner_attempt = create_attempt(learner=owner, test_form=form)
    abandon_attempt(attempt_id=owner_attempt.pk, learner=owner)
    intruder_attempt = create_attempt(learner=intruder, test_form=form)
    abandon_attempt(attempt_id=intruder_attempt.pk, learner=intruder)

    client = _client_for(intruder)
    rejected_override = client.get(
        reverse("assessments:assessment-create"),
        {"learner_id": str(owner.pk)},
    )
    assert rejected_override.status_code == status.HTTP_400_BAD_REQUEST

    response = client.get(reverse("assessments:assessment-create"))

    assert response.status_code == status.HTTP_200_OK
    assert [item["id"] for item in response.data["results"]] == [str(intruder_attempt.pk)]
    assert str(owner_attempt.pk) not in json.dumps(response.data)


def test_assessment_history_default_and_query_bounds_prevent_unbounded_reads():
    environment = create_environment(total_questions=1, subject_count=1, item_count=1)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
    )
    for _index in range(25):
        attempt = create_attempt(learner=learner, test_form=form)
        abandon_attempt(attempt_id=attempt.pk, learner=learner)
    client = _client_for(learner)
    url = reverse("assessments:assessment-create")

    default_page = client.get(url)
    assert default_page.status_code == status.HTTP_200_OK
    assert default_page.data["limit"] == 20
    assert len(default_page.data["results"]) == 20
    assert default_page.data["next_offset"] == 20
    assert len(client.get(url, {"limit": 50}).data["results"]) == 25

    for params in (
        {"limit": 0},
        {"limit": 51},
        {"limit": "not-an-integer"},
        {"offset": -1},
        {"offset": 10_001},
        {"offset": "not-an-integer"},
    ):
        assert client.get(url, params).status_code == status.HTTP_400_BAD_REQUEST


def test_active_current_item_and_response_receipt_never_leak_answer_material():
    _environment, learner, _form, attempt, _started_at = _active_attempt(question_count=2)
    client = _client_for(learner)
    current = client.get(reverse("assessments:current-item", args=[attempt.pk]))
    assert current.status_code == status.HTTP_200_OK
    assert current.data["stem"]
    assert len(current.data["options"]) == 4
    wire_payload = current.json()
    server_time = parse_datetime(wire_payload["server_time"])
    deadline_at = parse_datetime(wire_payload["section"]["deadline_at"])
    assert server_time is not None
    assert deadline_at is not None
    assert deadline_at > server_time
    forbidden = {"is_correct", "rationale", "explanation", "source_citation", "correct_option_id"}
    assert forbidden.isdisjoint(current.data)
    assert all(forbidden.isdisjoint(option) for option in current.data["options"])

    selected_option_id = current.data["options"][0]["id"]
    item_version_id = current.data["item_version_id"]
    response_url = reverse(
        "assessments:response-update",
        args=[attempt.pk, item_version_id],
    )
    first = client.put(
        response_url,
        {
            "selected_option_id": selected_option_id,
            "idempotency_key": "api-answer-key",
            "confidence": 3,
            "latency_ms": 12_000,
        },
        format="json",
    )
    assert first.status_code == status.HTTP_200_OK
    assert forbidden.isdisjoint(first.data)
    assert "deterministic_points" not in first.data

    retry = client.put(
        response_url,
        {
            "selected_option_id": selected_option_id,
            "idempotency_key": "api-answer-key",
            "confidence": 3,
            "latency_ms": 12_000,
        },
        format="json",
    )
    assert retry.status_code == status.HTTP_200_OK
    assert retry.data["id"] == first.data["id"]
    assert ResponseEvent.objects.filter(attempt=attempt).count() == 1


def test_attempt_access_is_hidden_from_other_learners():
    _environment, _owner, _form, attempt, _started_at = _active_attempt(question_count=1)
    intruder = Learner.objects.create()
    client = _client_for(intruder)
    assert client.get(reverse("assessments:current-item", args=[attempt.pk])).status_code == 404
    assert (
        client.get(reverse("assessments:assessment-result", args=[attempt.pk])).status_code == 404
    )
    assert (
        client.get(reverse("assessments:assessment-review", args=[attempt.pk])).status_code == 404
    )


def test_result_review_report_and_question_thread_unlock_only_after_completion(settings):
    _environment, learner, form, attempt, started_at = _active_attempt(question_count=2)
    client = _client_for(learner)
    result_url = reverse("assessments:assessment-result", args=[attempt.pk])
    review_url = reverse("assessments:assessment-review", args=[attempt.pk])
    first_item = form.form_items.order_by("global_position").first()
    thread_url = reverse(
        "assessments:question-thread",
        args=[attempt.pk, first_item.item_version_id],
    )
    report_url = reverse(
        "assessments:item-report",
        args=[attempt.pk, first_item.item_version_id],
    )
    assert client.get(result_url).status_code == status.HTTP_409_CONFLICT
    assert client.get(review_url).status_code == status.HTTP_409_CONFLICT
    assert client.post(thread_url, {}, format="json").status_code == status.HTTP_409_CONFLICT
    assert (
        client.post(
            report_url,
            {"category": "AMBIGUOUS", "details": "Two options seem defensible."},
            format="json",
        ).status_code
        == status.HTTP_409_CONFLICT
    )

    complete_attempt(
        attempt_id=attempt.pk,
        learner=learner,
        now=started_at + timedelta(seconds=30),
    )
    result = client.get(result_url)
    assert result.status_code == status.HTTP_200_OK
    assert result.data["omitted_count"] == 2
    review = client.get(review_url)
    assert review.status_code == status.HTTP_200_OK
    assert len(review.data["items"]) == 2
    assert all(item["correct_option_id"] for item in review.data["items"])
    assert all("is_correct" in item["options"][0] for item in review.data["items"])

    report = client.post(
        report_url,
        {"category": "AMBIGUOUS", "details": "Two options seem defensible."},
        format="json",
    )
    assert report.status_code == status.HTTP_201_CREATED
    assert report.data["status"] == "OPEN"
    thread = client.post(thread_url, {}, format="json")
    assert thread.status_code == status.HTTP_201_CREATED
    settings.AI_CONSENT_VERSION = "assessment-api-v1"
    learner.ai_tutor_consent_at = timezone.now()
    learner.ai_tutor_consent_version = settings.AI_CONSENT_VERSION
    learner.save(
        update_fields=(
            "ai_tutor_consent_at",
            "ai_tutor_consent_version",
            "updated_at",
        )
    )
    message = client.post(
        reverse("assessments:question-message", args=[thread.data["id"]]),
        {
            "content": "Why is the selected distractor wrong?",
            "idempotency_key": "follow-up-1",
        },
        format="json",
    )
    assert message.status_code == status.HTTP_202_ACCEPTED
    assert message.data["role"] == "LEARNER"
    retry = client.post(
        reverse("assessments:question-message", args=[thread.data["id"]]),
        {
            "content": "Why is the selected distractor wrong?",
            "idempotency_key": "follow-up-1",
        },
        format="json",
    )
    assert retry.status_code == status.HTTP_202_ACCEPTED
    assert retry.data["id"] == message.data["id"]
    conflict = client.post(
        reverse("assessments:question-message", args=[thread.data["id"]]),
        {"content": "Different content", "idempotency_key": "follow-up-1"},
        format="json",
    )
    assert conflict.status_code == status.HTTP_409_CONFLICT
    assert OutboxEvent.objects.filter(topic="assessment.item.reported").count() == 1
    assert OutboxEvent.objects.filter(topic="assessment.question_message.created").count() == 1


def test_full_mock_endpoint_remains_available_with_disclosed_reuse_when_fresh_pool_is_exhausted():
    environment = create_environment(
        total_questions=180,
        section_counts=[36, 36, 36, 36, 36],
        section_minutes=[42, 42, 42, 42, 42],
        subject_count=3,
        item_count=180,
    )
    learner = Learner.objects.create()
    first_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.FULL_MOCK,
        learner=learner,
        seed="first-full-mock",
    )
    first_attempt = create_attempt(learner=learner, test_form=first_form)
    start_attempt(attempt_id=first_attempt.pk, learner=learner)
    section_states = {
        state.section_id: state for state in first_attempt.section_states.select_related("section")
    }
    shown_at = timezone.now()
    AttemptAnswer.objects.bulk_create(
        [
            AttemptAnswer(
                attempt=first_attempt,
                attempt_section=section_states[form_item.section_id],
                form_item=form_item,
                first_seen_at=shown_at,
            )
            for form_item in first_form.form_items.select_related("section")
        ]
    )
    abandon_attempt(attempt_id=first_attempt.pk, learner=learner)
    client = _client_for(learner)

    response = client.post(
        reverse("assessments:full-mock-create"),
        {
            "exam_cycle_id": str(environment.exam_cycle.id),
            "idempotency_key": "repeat-full-mock",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert response.data["mode"] == AssessmentForm.Mode.FULL_MOCK
    assert response.data["total_items"] == 180
    assert response.data["fresh_items_only"] is False
    assert response.data["score_comparability"] == "reduced_item_freshness"


def test_full_mock_create_resumes_existing_full_mock_for_a_new_request_key():
    environment = create_environment(
        total_questions=2,
        section_counts=[1, 1],
        section_minutes=[1, 1],
        subject_count=1,
        item_count=2,
    )
    learner = Learner.objects.create()
    client = _client_for(learner)
    url = reverse("assessments:full-mock-create")
    first = client.post(
        url,
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "idempotency_key": "full-mock-first-key",
        },
        format="json",
    )
    assert first.status_code == status.HTTP_201_CREATED

    resumed = client.post(
        url,
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "idempotency_key": "full-mock-new-key",
        },
        format="json",
    )

    assert resumed.status_code == status.HTTP_200_OK
    assert resumed.data["attempt"]["id"] == first.data["id"]
    assert resumed.data["attempt"]["mode"] == AssessmentForm.Mode.FULL_MOCK
    assert resumed.data["requested_mode"] == AssessmentForm.Mode.FULL_MOCK
    assert resumed.data["reused_in_flight"] is True
    assert resumed.data["conflict"] is None
    assert resumed.data["resume"]["start_url"].endswith(f"/{first.data['id']}/start/")
    assert Attempt.objects.filter(learner=learner).count() == 1


def test_full_mock_create_reports_resumable_conflict_for_another_in_flight_mode():
    environment = create_environment(total_questions=8, subject_count=1, item_count=8)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=learner,
        question_count=8,
    )
    attempt = create_attempt(learner=learner, test_form=form)
    client = _client_for(learner)

    response = client.post(
        reverse("assessments:full-mock-create"),
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "idempotency_key": "full-mock-blocked-by-pathfinder",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.data["detail"] == (
        "Complete or abandon the current assessment before creating a full mock."
    )
    assert response.data["attempt"]["id"] == str(attempt.pk)
    assert response.data["conflict"] == {
        "code": "IN_FLIGHT_ASSESSMENT",
        "detail": "Complete or abandon the current assessment before creating a full mock.",
        "existing_mode": AssessmentForm.Mode.PATHFINDER,
    }
    assert response.data["reused_in_flight"] is False
    assert response.data["full_mock_available_after_abandonment"] is True
    assert response.data["resume"]["abandon_url"].endswith(f"/{attempt.pk}/abandon/")
    assert response.data["in_flight_url"] == reverse("assessments:assessment-in-flight")


def test_in_flight_lookup_is_learner_scoped_and_never_leaks_answer_material():
    _environment, learner, _form, attempt, _started_at = _active_attempt(question_count=1)
    client = _client_for(learner)

    response = client.get(reverse("assessments:assessment-in-flight"))

    assert response.status_code == status.HTTP_200_OK
    assert response.data["attempt"]["id"] == str(attempt.pk)
    assert response.data["attempt"]["status"] == Attempt.Status.ACTIVE
    serialized = str(response.data)
    for forbidden in ("selected_option", "is_correct", "explanation", "correct_option"):
        assert forbidden not in serialized

    other_learner = Learner.objects.create()
    absent = _client_for(other_learner).get(reverse("assessments:assessment-in-flight"))
    assert absent.status_code == status.HTTP_200_OK
    assert absent.data == {"attempt": None, "resume": None}


def test_section_complete_and_assessment_complete_endpoints_are_idempotent():
    _environment, learner, form, attempt, _started_at = _active_attempt(question_count=1)
    client = _client_for(learner)
    section = form.sections.get()
    section_url = reverse(
        "assessments:section-complete",
        args=[attempt.pk, section.pk],
    )
    locked = client.post(section_url, {}, format="json")
    assert locked.status_code == status.HTTP_200_OK
    assert locked.data["status"] == "LOCKED"
    retry = client.post(section_url, {}, format="json")
    assert retry.status_code == status.HTTP_200_OK
    assert retry.data["locked_at"] == locked.data["locked_at"]

    complete_url = reverse("assessments:assessment-complete", args=[attempt.pk])
    completed = client.post(complete_url, {}, format="json")
    assert completed.status_code == status.HTTP_200_OK
    assert completed.data["omitted_count"] == 1
    completed_retry = client.post(complete_url, {}, format="json")
    assert completed_retry.status_code == status.HTTP_200_OK
    assert completed_retry.data["id"] == completed.data["id"]


def test_abandon_endpoint_is_terminal_idempotent_and_locks_active_delivery():
    _environment, learner, _form, attempt, _started_at = _active_attempt(question_count=1)
    client = _client_for(learner)
    abandon_url = reverse("assessments:assessment-abandon", args=[attempt.pk])

    abandoned = client.post(abandon_url, {}, format="json")

    assert abandoned.status_code == status.HTTP_200_OK
    assert abandoned.data["status"] == "ABANDONED"
    assert abandoned.data["abandoned_at"] is not None
    assert abandoned.data["current_section_id"] is None
    assert attempt.section_states.get().status == "LOCKED"
    assert OutboxEvent.objects.filter(topic="assessment.attempt.abandoned").count() == 1
    assert client.get(reverse("assessments:current-item", args=[attempt.pk])).status_code == 409
    assert (
        client.post(reverse("assessments:assessment-complete", args=[attempt.pk])).status_code
        == 409
    )

    retry = client.post(abandon_url, {}, format="json")

    assert retry.status_code == status.HTTP_200_OK
    assert retry.data["abandoned_at"] == abandoned.data["abandoned_at"]
    assert OutboxEvent.objects.filter(topic="assessment.attempt.abandoned").count() == 1


def test_response_api_requires_one_consistent_idempotency_key():
    _environment, learner, _form, attempt, _started_at = _active_attempt(question_count=1)
    client = _client_for(learner)
    current = client.get(reverse("assessments:current-item", args=[attempt.pk])).data
    url = reverse(
        "assessments:response-update",
        args=[attempt.pk, current["item_version_id"]],
    )
    option_id = current["options"][0]["id"]
    missing = client.put(url, {"selected_option_id": option_id}, format="json")
    assert missing.status_code == status.HTTP_400_BAD_REQUEST
    mismatch = client.put(
        url,
        {"selected_option_id": option_id, "idempotency_key": "body-key"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="header-key",
    )
    assert mismatch.status_code == status.HTTP_400_BAD_REQUEST
    accepted = client.put(
        url,
        {"selected_option_id": option_id},
        format="json",
        HTTP_IDEMPOTENCY_KEY="header-key",
    )
    assert accepted.status_code == status.HTTP_200_OK
