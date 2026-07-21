import json
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import Learner
from assessments.exceptions import FormAssemblyError
from assessments.models import Attempt, AttemptAnswer, OutboxEvent, ResponseEvent
from assessments.models import TestForm as AssessmentForm
from assessments.opaque_tokens import question_token, resolve_question_token
from assessments.serializers import AssessmentCreateSerializer, QuestionThreadSerializer
from assessments.services import (
    abandon_attempt,
    assemble_test_form,
    complete_attempt,
    create_attempt,
    start_attempt,
)
from assessments.tests.helpers import create_environment, create_operational_items
from curriculum.models import Domain
from learning.models import LearnerConceptState, LearningEvidence
from question_bank.models import ContentReviewDecision, Item, ItemVersion
from question_bank.services.review import review_content_source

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


def _assert_content_unavailable(response) -> None:
    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.data == {
        "error": {
            "status": status.HTTP_409_CONFLICT,
            "code": "assessment_content_unavailable",
            "detail": {
                "detail": (
                    "This assessment is no longer available. Abandon it and create a new "
                    "assessment."
                )
            },
        }
    }


def _assert_review_content_unavailable(response) -> None:
    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.data == {
        "error": {
            "status": status.HTTP_409_CONFLICT,
            "code": "assessment_review_unavailable",
            "detail": {"detail": "Question review content is no longer available."},
        }
    }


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


def test_public_targeted_assessment_derives_exact_concept_from_independent_evidence():
    environment = create_environment(total_questions=20, item_count=40, subject_count=2)
    learner = Learner.objects.create()
    domain = Domain.objects.create(
        subject=environment.subjects[0],
        code="api-derived-weak-domain",
        name="API-derived weak domain",
    )
    target_topic = environment.concepts[0].topic
    target_topic.domain = domain
    target_topic.save(update_fields=["domain", "updated_at"])
    for concept in environment.concepts:
        LearnerConceptState.objects.create(learner=learner, concept=concept)
    target_attempt_ids = [uuid4(), uuid4()]
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=environment.concepts[0],
                attempt_id_snapshot=target_attempt_ids[index % 2],
                is_correct=False,
                occurred_at=timezone.now(),
            )
            for index in range(3)
        ]
        + [
            LearningEvidence(
                learner=learner,
                concept=environment.concepts[1],
                is_correct=False,
                is_assisted=True,
                occurred_at=timezone.now(),
            )
            for _ in range(8)
        ]
    )

    response = _client_for(learner).post(
        reverse("assessments:assessment-create"),
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "blueprint_id": str(environment.blueprint.pk),
            "weightage_profile_id": str(environment.weightage_profile.pk),
            "mode": AssessmentForm.Mode.TARGETED,
            "question_count": 20,
            "idempotency_key": "server-derived-target-1",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    form = Attempt.objects.get(pk=response.data["id"]).test_form
    assert form.assembly_policy["target_concept_ids"] == [str(environment.concepts[0].pk)]
    assert form.assembly_policy["realized_target_concept_count"] == 3
    assert form.feature_snapshot["selection_basis"] == (
        "independent_evidence_and_editorial_weightage"
    )
    assert form.feature_snapshot["target_domain_ids"] == [str(domain.pk)]
    assert {
        item.selection_metadata["selection_rationale"]["code"] for item in form.form_items.all()
    } == {"WEAK_CONCEPT_RETEST", "SURPRISE_COVERAGE"}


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


def test_creation_cooldown_is_guest_safe_and_does_not_block_idempotent_retries(settings):
    settings.ASSESSMENT_GUEST_CREATION_COOLDOWN_SECONDS = 60
    settings.ASSESSMENT_GUEST_DAILY_LIMIT = 10
    environment = create_environment(total_questions=8, item_count=8)
    learner = Learner.objects.create()
    client = _client_for(learner)
    url = reverse("assessments:assessment-create")
    payload = {
        "exam_cycle_id": str(environment.exam_cycle.pk),
        "mode": AssessmentForm.Mode.PATHFINDER,
        "question_count": 8,
        "idempotency_key": "cooldown-original",
    }
    with patch.object(
        Learner.objects,
        "select_for_update",
        wraps=Learner.objects.select_for_update,
    ) as learner_lock:
        created = client.post(url, payload, format="json")
    assert created.status_code == status.HTTP_201_CREATED
    learner_lock.assert_called_once_with()
    abandon_attempt(
        attempt_id=created.data["id"],
        learner=learner,
    )

    limited = client.post(
        url,
        {**payload, "idempotency_key": "cooldown-new-allocation"},
        format="json",
    )
    retry = client.post(url, payload, format="json")

    assert limited.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    assert limited.data["error"]["code"] == "assessment_creation_cooldown"
    assert limited.data["error"]["detail"]["detail"] == (
        "Please wait before creating another assessment."
    )
    assert 1 <= limited.data["error"]["detail"]["retry_after_seconds"] <= 60
    assert int(limited["Retry-After"]) >= 1
    assert retry.status_code == status.HTTP_200_OK
    assert retry.data["id"] == created.data["id"]
    assert Attempt.objects.filter(learner=learner).count() == 1


def test_daily_creation_quota_accepts_boundary_then_rejects_without_orphan_form(settings):
    settings.ASSESSMENT_GUEST_CREATION_COOLDOWN_SECONDS = 0
    settings.ASSESSMENT_GUEST_DAILY_LIMIT = 2
    environment = create_environment(total_questions=8, item_count=8)
    learner = Learner.objects.create()
    client = _client_for(learner)
    url = reverse("assessments:assessment-create")
    payload = {
        "exam_cycle_id": str(environment.exam_cycle.pk),
        "mode": AssessmentForm.Mode.PATHFINDER,
        "question_count": 8,
    }
    accepted_ids = []
    for index in range(2):
        response = client.post(
            url,
            {**payload, "idempotency_key": f"daily-boundary-{index}"},
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED
        accepted_ids.append(response.data["id"])
        if index == 0:
            started_at = timezone.now()
            start_attempt(
                attempt_id=response.data["id"],
                learner=learner,
                now=started_at,
            )
            complete_attempt(
                attempt_id=response.data["id"],
                learner=learner,
                now=started_at + timedelta(seconds=1),
            )
        else:
            abandon_attempt(attempt_id=response.data["id"], learner=learner)
    form_count = AssessmentForm.objects.count()

    rejected = client.post(
        url,
        {**payload, "idempotency_key": "daily-over-boundary"},
        format="json",
    )

    assert rejected.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    assert rejected.data["error"]["code"] == "assessment_daily_limit"
    assert rejected.data["error"]["detail"]["retry_after_seconds"] > 0
    recovery = rejected.data["error"]["detail"]["assessment_limit"]
    assert recovery["code"] == "assessment_daily_limit"
    assert recovery["retry_after_seconds"] > 0
    assert parse_datetime(recovery["retry_at"]) > timezone.now()
    assert recovery["limit"] == 2
    assert recovery["attempts_used"] == 2
    assert recovery["latest_completed_attempt_id"] == str(accepted_ids[0])
    assert int(rejected["Retry-After"]) == recovery["retry_after_seconds"]
    assert {
        str(attempt_id)
        for attempt_id in Attempt.objects.filter(learner=learner).values_list("id", flat=True)
    } == set(accepted_ids)
    assert AssessmentForm.objects.count() == form_count


def test_full_mock_has_a_stricter_rolling_daily_quota(settings):
    settings.ASSESSMENT_GUEST_CREATION_COOLDOWN_SECONDS = 0
    settings.ASSESSMENT_GUEST_DAILY_LIMIT = 10
    settings.ASSESSMENT_GUEST_FULL_MOCK_DAILY_LIMIT = 1
    environment = create_environment(total_questions=1, item_count=1)
    learner = Learner.objects.create()
    client = _client_for(learner)
    url = reverse("assessments:full-mock-create")
    first = client.post(
        url,
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "idempotency_key": "full-mock-daily-1",
        },
        format="json",
    )
    assert first.status_code == status.HTTP_201_CREATED
    abandon_attempt(attempt_id=first.data["id"], learner=learner)

    rejected = client.post(
        url,
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "idempotency_key": "full-mock-daily-2",
        },
        format="json",
    )

    assert rejected.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    assert rejected.data["error"]["code"] == "full_mock_daily_limit"
    recovery = rejected.data["error"]["detail"]["assessment_limit"]
    assert recovery["code"] == "full_mock_daily_limit"
    assert recovery["limit"] == 1
    assert recovery["attempts_used"] == 1
    assert recovery["latest_completed_attempt_id"] is None
    assert parse_datetime(recovery["retry_at"]) > timezone.now()
    assert Attempt.objects.filter(learner=learner).count() == 1


def test_full_mock_skips_short_cooldown_after_a_finished_assessment(settings):
    settings.ASSESSMENT_GUEST_CREATION_COOLDOWN_SECONDS = 300
    settings.ASSESSMENT_GUEST_DAILY_LIMIT = 10
    environment = create_environment(total_questions=1, item_count=2)
    learner = Learner.objects.create()
    earlier_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=learner,
        question_count=1,
    )
    earlier_attempt = create_attempt(learner=learner, test_form=earlier_form)
    abandon_attempt(attempt_id=earlier_attempt.pk, learner=learner)

    response = _client_for(learner).post(
        reverse("assessments:full-mock-create"),
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "idempotency_key": "full-mock-immediate-after-finished-test",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert response.data["mode"] == AssessmentForm.Mode.FULL_MOCK
    assert Attempt.objects.filter(learner=learner).count() == 2


@pytest.mark.parametrize("family_code", ["fmge", "neet-pg-obsolete"])
def test_public_creation_rejects_noncanonical_exam_family(family_code):
    environment = create_environment(total_questions=8, item_count=8)
    learner = Learner.objects.create()
    client = _client_for(learner)
    assessment_url = reverse("assessments:assessment-create")
    full_mock_url = reverse("assessments:full-mock-create")

    environment.exam_family.code = family_code
    environment.exam_family.save(update_fields=["code", "updated_at"])
    rejected_family = client.post(
        assessment_url,
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "blueprint_id": str(environment.blueprint.pk),
            "weightage_profile_id": str(environment.weightage_profile.pk),
            "mode": AssessmentForm.Mode.PATHFINDER,
            "question_count": 8,
            "idempotency_key": f"other-family-{family_code}",
        },
        format="json",
    )
    rejected_full_mock = client.post(
        full_mock_url,
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "idempotency_key": f"other-family-full-mock-{family_code}",
        },
        format="json",
    )
    assert rejected_family.status_code == status.HTTP_404_NOT_FOUND
    assert rejected_full_mock.status_code == status.HTTP_404_NOT_FOUND
    assert Attempt.objects.filter(learner=learner).count() == 0
    assert AssessmentForm.objects.count() == 0


def test_public_creation_rejects_stale_cycle_blueprint_and_weightage_profile():
    environment = create_environment(total_questions=8, item_count=8)
    learner = Learner.objects.create()
    client = _client_for(learner)
    url = reverse("assessments:assessment-create")
    base_payload = {
        "exam_cycle_id": str(environment.exam_cycle.pk),
        "blueprint_id": str(environment.blueprint.pk),
        "weightage_profile_id": str(environment.weightage_profile.pk),
        "mode": AssessmentForm.Mode.PATHFINDER,
        "question_count": 8,
    }

    environment.exam_cycle.retire_current()
    stale_cycle = client.post(
        url,
        {**base_payload, "idempotency_key": "stale-cycle"},
        format="json",
    )
    environment.exam_cycle.promote_to_current()
    cancelled = type(environment.exam_cycle).objects.create(
        exam_family=environment.exam_family,
        code=f"{environment.exam_cycle.code}-cancelled",
        name="Cancelled NEET-PG test cycle version",
        starts_at=environment.exam_cycle.starts_at,
        ends_at=environment.exam_cycle.ends_at,
        status=environment.exam_cycle.Status.CANCELLED,
        is_current=False,
        is_published=False,
    )
    cancelled.publish()
    cancelled.promote_to_current()
    cancelled_cycle = client.post(
        url,
        {
            **base_payload,
            "exam_cycle_id": str(cancelled.pk),
            "idempotency_key": "cancelled-cycle",
        },
        format="json",
    )
    environment.exam_cycle.promote_to_current()
    environment.blueprint.retire_current()
    stale_blueprint = client.post(
        url,
        {**base_payload, "idempotency_key": "stale-blueprint"},
        format="json",
    )
    environment.blueprint.promote_to_current()
    environment.weightage_profile.retire_current()
    stale_profile = client.post(
        url,
        {**base_payload, "idempotency_key": "stale-profile"},
        format="json",
    )

    assert stale_cycle.status_code == status.HTTP_404_NOT_FOUND
    assert cancelled_cycle.status_code == status.HTTP_404_NOT_FOUND
    assert stale_blueprint.status_code == status.HTTP_404_NOT_FOUND
    assert stale_profile.status_code == status.HTTP_404_NOT_FOUND
    assert Attempt.objects.filter(learner=learner).count() == 0
    assert AssessmentForm.objects.count() == 0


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


def test_start_fails_closed_when_rights_withdrawal_quarantines_frozen_content():
    environment = create_environment(total_questions=2, subject_count=1, item_count=2)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=2,
    )
    attempt = create_attempt(learner=learner, test_form=form)
    quarantined_id = form.form_items.order_by("global_position").first().item_version_id
    # Governed rights withdrawal removes already published content by quarantining its version.
    ItemVersion.objects.filter(pk=quarantined_id).update(
        status=ItemVersion.Status.QUARANTINED,
        is_current=False,
    )

    response = _client_for(learner).post(
        reverse("assessments:assessment-start", args=[attempt.pk]),
        {},
        format="json",
    )

    _assert_content_unavailable(response)
    serialized = json.dumps(response.data)
    assert str(quarantined_id) not in serialized
    assert "QUARANTINED" not in serialized
    assert "rights" not in serialized.casefold()
    attempt.refresh_from_db()
    assert attempt.status == Attempt.Status.NOT_STARTED
    assert not attempt.section_states.exists()


def test_active_attempt_blocks_delivery_response_and_completion_after_quarantine():
    _environment, learner, form, attempt, _started_at = _active_attempt(question_count=2)
    client = _client_for(learner)
    current_url = reverse("assessments:current-item", args=[attempt.pk])
    delivered = client.get(current_url)
    assert delivered.status_code == status.HTTP_200_OK
    delivered_form_item = resolve_question_token(
        attempt=attempt,
        token=delivered.data["question_token"],
    )
    quarantined_id = (
        form.form_items.exclude(pk=delivered_form_item.pk)
        .values_list("item_version_id", flat=True)
        .get()
    )
    ItemVersion.objects.filter(pk=quarantined_id).update(
        status=ItemVersion.Status.QUARANTINED,
        is_current=False,
    )

    _assert_content_unavailable(client.get(current_url))
    _assert_content_unavailable(
        client.put(
            reverse(
                "assessments:response-update",
                args=[attempt.pk, delivered.data["question_token"]],
            ),
            {
                "selected_option_token": delivered.data["options"][0]["token"],
                "idempotency_key": "blocked-after-quarantine",
            },
            format="json",
        )
    )
    section = form.sections.get()
    _assert_content_unavailable(
        client.post(
            reverse("assessments:section-complete", args=[attempt.pk, section.pk]),
            {},
            format="json",
        )
    )
    _assert_content_unavailable(
        client.post(
            reverse("assessments:assessment-complete", args=[attempt.pk]),
            {},
            format="json",
        )
    )
    assert not ResponseEvent.objects.filter(attempt=attempt).exists()
    attempt.refresh_from_db()
    assert attempt.status == Attempt.Status.ACTIVE


def test_completed_review_remains_available_after_ordinary_item_retirement():
    _environment, learner, form, attempt, started_at = _active_attempt(question_count=1)
    complete_attempt(
        attempt_id=attempt.pk,
        learner=learner,
        now=started_at + timedelta(seconds=5),
    )
    item_version_id = form.form_items.get().item_version_id
    ItemVersion.objects.filter(pk=item_version_id).update(
        status=ItemVersion.Status.RETIRED,
        is_current=False,
    )
    Item.objects.filter(pk=form.form_items.get().item_version.item_id).update(is_active=False)
    client = _client_for(learner)

    restarted = client.post(
        reverse("assessments:assessment-start", args=[attempt.pk]),
        {},
        format="json",
    )
    review = client.get(reverse("assessments:assessment-review", args=[attempt.pk]))
    result = client.get(reverse("assessments:assessment-result", args=[attempt.pk]))

    assert restarted.status_code == status.HTTP_200_OK
    assert restarted.data["status"] == Attempt.Status.COMPLETED
    assert review.status_code == status.HTTP_200_OK
    assert review.data["items"][0]["question_token"] == question_token(
        attempt_id=attempt.pk,
        form_item_id=form.form_items.get().pk,
    )
    assert str(item_version_id) not in json.dumps(review.data)
    assert result.status_code == status.HTTP_200_OK


@pytest.mark.parametrize(
    "gate",
    (
        ContentReviewDecision.Gate.SOURCE_RIGHTS,
        ContentReviewDecision.Gate.SOURCE_EDITORIAL,
    ),
)
def test_completed_review_fails_closed_after_internal_source_rejection(gate):
    _environment, learner, form, attempt, started_at = _active_attempt(question_count=1)
    complete_attempt(
        attempt_id=attempt.pk,
        learner=learner,
        now=started_at + timedelta(seconds=5),
    )
    item_version = form.form_items.select_related("item_version__source").get().item_version
    client = _client_for(learner)

    review_content_source(
        source_id=item_version.source_id,
        gate=gate,
        decision="REJECTED",
        reviewer="Revocation reviewer",
        notes="The source must no longer be shown to learners.",
        idempotency_key=f"completed-review-revocation:{gate}",
    )
    review = client.get(reverse("assessments:assessment-review", args=[attempt.pk]))
    result = client.get(reverse("assessments:assessment-result", args=[attempt.pk]))

    _assert_review_content_unavailable(review)
    assert item_version.stem not in json.dumps(review.data)
    assert item_version.explanation not in json.dumps(review.data)
    assert item_version.source.title not in json.dumps(review.data)
    assert result.status_code == status.HTTP_200_OK


def test_withdrawn_question_blocks_thread_reopen_and_new_messages_without_queueing_work():
    _environment, learner, form, attempt, started_at = _active_attempt(question_count=1)
    complete_attempt(
        attempt_id=attempt.pk,
        learner=learner,
        now=started_at + timedelta(seconds=5),
    )
    form_item = form.form_items.select_related("item_version__source").get()
    client = _client_for(learner)
    thread_url = reverse(
        "assessments:question-thread",
        args=[
            attempt.pk,
            question_token(attempt_id=attempt.pk, form_item_id=form_item.pk),
        ],
    )
    opened = client.post(thread_url, {}, format="json")
    assert opened.status_code == status.HTTP_201_CREATED

    review_content_source(
        source_id=form_item.item_version.source_id,
        gate=ContentReviewDecision.Gate.SOURCE_RIGHTS,
        decision="REJECTED",
        reviewer="Revocation reviewer",
        notes="The source must no longer be used for learner-facing tutoring.",
        idempotency_key="withdrawn-thread-rights-rejection",
    )

    _assert_review_content_unavailable(client.post(thread_url, {}, format="json"))
    blocked_message = client.post(
        reverse("assessments:question-message", args=[opened.data["id"]]),
        {
            "content": "Explain this question.",
            "idempotency_key": "must-not-queue-after-withdrawal",
        },
        format="json",
    )
    _assert_review_content_unavailable(blocked_message)
    assert not OutboxEvent.objects.filter(topic="assessment.question_message.created").exists()


def test_thread_reopen_serializes_messages_inside_the_historical_content_lock(monkeypatch):
    _environment, learner, form, attempt, started_at = _active_attempt(question_count=1)
    complete_attempt(
        attempt_id=attempt.pk,
        learner=learner,
        now=started_at + timedelta(seconds=5),
    )
    form_item = form.form_items.get()
    observed_atomic_state: list[bool] = []
    original = QuestionThreadSerializer.to_representation

    def observe_transaction(serializer, instance):
        observed_atomic_state.append(transaction.get_connection().in_atomic_block)
        return original(serializer, instance)

    monkeypatch.setattr(QuestionThreadSerializer, "to_representation", observe_transaction)
    response = _client_for(learner).post(
        reverse(
            "assessments:question-thread",
            args=[
                attempt.pk,
                question_token(attempt_id=attempt.pk, form_item_id=form_item.pk),
            ],
        ),
        {},
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert observed_atomic_state == [True]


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
    assert current.data["why_asked"]["code"] == "ROUTINE_STRENGTH_CHECK"
    assert current.data["why_asked"]["label"] == "Routine subject strength check"
    assert current.data["why_asked"]["detail"]
    assert current.data["why_asked"]["subject"]["name"]
    assert current.data["why_asked"]["concept"] is None
    assert current.data["why_asked"]["weightage"]["expected_questions"] >= 1
    assert current.data["why_asked"]["weightage"]["is_official"] is False
    assert current.data["source"] == {
        "kind": "ORIGINAL_MOCK",
        "label": "Original mock question",
        "official_exam_question": False,
    }
    assert {
        "title",
        "publisher",
        "publication_year",
        "citation",
        "url",
    }.isdisjoint(current.data["source"])
    forbidden = {
        "is_correct",
        "rationale",
        "explanation",
        "source_citation",
        "correct_option_token",
    }
    assert forbidden.isdisjoint(current.data)
    assert all(forbidden.isdisjoint(option) for option in current.data["options"])
    serialized_current = json.dumps(wire_payload)
    active_item = resolve_question_token(
        attempt=attempt,
        token=current.data["question_token"],
    )
    primary_concept = active_item.item_version.concept_links.get(role="PRIMARY").concept
    assert str(primary_concept.pk) not in serialized_current
    assert primary_concept.name not in serialized_current
    assert active_item.item_version.source.title not in serialized_current
    for forbidden_key in (
        "is_correct",
        "correct_option_token",
        "explanation",
        "source_citation",
    ):
        assert f'"{forbidden_key}"' not in serialized_current
    assert str(active_item.item_version_id) not in serialized_current
    assert str(active_item.pk) not in serialized_current
    assert str(active_item.item_version.item_id) not in serialized_current
    assert str(active_item.item_version.source_id) not in serialized_current
    assert all(
        str(option.pk) not in serialized_current
        for option in active_item.item_version.options.all()
    )

    selected_option_token = current.data["options"][0]["token"]
    public_question_token = current.data["question_token"]
    response_url = reverse(
        "assessments:response-update",
        args=[attempt.pk, public_question_token],
    )
    first = client.put(
        response_url,
        {
            "selected_option_token": selected_option_token,
            "idempotency_key": "api-answer-key",
            "confidence": 3,
            "latency_ms": 12_000,
        },
        format="json",
    )
    assert first.status_code == status.HTTP_200_OK
    assert first.data["question_token"] == public_question_token
    assert first.data["selected_option_token"] == selected_option_token
    assert str(active_item.item_version_id) not in json.dumps(first.data)
    assert forbidden.isdisjoint(first.data)
    assert "deterministic_points" not in first.data

    retry = client.put(
        response_url,
        {
            "selected_option_token": selected_option_token,
            "idempotency_key": "api-answer-key",
            "confidence": 3,
            "latency_ms": 12_000,
        },
        format="json",
    )
    assert retry.status_code == status.HTTP_200_OK
    assert retry.data["id"] == first.data["id"]
    assert ResponseEvent.objects.filter(attempt=attempt).count() == 1


@pytest.mark.postgresql
def test_full_mock_current_item_supports_safe_active_section_navigation():
    environment = create_environment(
        total_questions=5,
        section_counts=[3, 2],
        section_minutes=[1, 1],
        subject_count=1,
    )
    learner = Learner.objects.create()
    other_learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.FULL_MOCK,
        learner=learner,
    )
    attempt = create_attempt(learner=learner, test_form=form)
    other_attempt = create_attempt(learner=other_learner, test_form=form)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)
    start_attempt(attempt_id=other_attempt.pk, learner=other_learner, now=started_at)
    client = _client_for(learner)
    other_client = _client_for(other_learner)
    current_url = reverse("assessments:current-item", args=[attempt.pk])
    first_section_items = list(
        form.form_items.filter(section__position=1)
        .select_related("item_version")
        .prefetch_related("item_version__options")
        .order_by("position")
    )

    initial = client.get(current_url)
    assert initial.status_code == status.HTTP_200_OK
    assert initial.data["section"]["position"] == 1
    assert initial.data["section"]["total_sections"] == 2
    assert initial.data["section"]["is_final"] is False
    assert [entry["position"] for entry in initial.data["navigation"]] == [1, 2, 3]
    assert [entry["state"] for entry in initial.data["navigation"]] == [
        AttemptAnswer.State.UNANSWERED,
        AttemptAnswer.State.UNANSWERED,
        AttemptAnswer.State.UNANSWERED,
    ]
    assert [entry["is_current"] for entry in initial.data["navigation"]] == [True, False, False]
    navigation_tokens = [entry["question_token"] for entry in initial.data["navigation"]]
    assert navigation_tokens == [
        question_token(attempt_id=attempt.pk, form_item_id=form_item.pk)
        for form_item in first_section_items
    ]
    serialized = json.dumps(initial.data, default=str)
    for form_item in first_section_items:
        assert str(form_item.pk) not in serialized
        assert str(form_item.item_version_id) not in serialized
        assert all(
            str(option.pk) not in serialized for option in form_item.item_version.options.all()
        )

    third = client.get(current_url, {"position": 3})
    assert third.status_code == status.HTTP_200_OK
    assert third.data["question_token"] == navigation_tokens[2]
    answered = client.put(
        reverse(
            "assessments:response-update",
            args=[attempt.pk, third.data["question_token"]],
        ),
        {
            "selected_option_token": third.data["options"][0]["token"],
            "review_flag": True,
            "idempotency_key": "navigated-flagged-answer",
        },
        format="json",
    )
    assert answered.status_code == status.HTTP_200_OK

    second = client.get(current_url, {"position": 2})
    assert second.status_code == status.HTTP_200_OK
    assert second.data["question_token"] == navigation_tokens[1]
    assert second.data["response"]["state"] == AttemptAnswer.State.UNANSWERED
    assert [entry["state"] for entry in second.data["navigation"]] == [
        AttemptAnswer.State.UNANSWERED,
        AttemptAnswer.State.UNANSWERED,
        AttemptAnswer.State.ANSWERED,
    ]
    assert [entry["review_flag"] for entry in second.data["navigation"]] == [
        False,
        False,
        True,
    ]
    assert second.data["answered_count"] == 1

    flagged = client.get(current_url, {"question_token": navigation_tokens[2]})
    assert flagged.status_code == status.HTTP_200_OK
    assert flagged.data["response"]["state"] == AttemptAnswer.State.ANSWERED
    assert flagged.data["response"]["review_flag"] is True
    assert (
        flagged.data["response"]["selected_option_token"] == answered.data["selected_option_token"]
    )

    assert (
        client.get(
            current_url,
            {"question_token": navigation_tokens[0], "position": 1},
        ).status_code
        == status.HTTP_400_BAD_REQUEST
    )
    assert client.get(current_url, {"position": 0}).status_code == status.HTTP_400_BAD_REQUEST
    assert client.get(current_url, {"question_token": "x" * 43}).status_code == 404
    assert (
        other_client.get(
            reverse("assessments:current-item", args=[other_attempt.pk]),
            {"question_token": navigation_tokens[0]},
        ).status_code
        == status.HTTP_404_NOT_FOUND
    )

    future_item = form.form_items.get(section__position=2, position=1)
    future_token = question_token(attempt_id=attempt.pk, form_item_id=future_item.pk)
    future = client.get(current_url, {"question_token": future_token})
    assert future.status_code == status.HTTP_409_CONFLICT
    assert future_item.item_version.stem not in json.dumps(future.data)

    with patch(
        "assessments.services.delivery.timezone.now",
        return_value=started_at + timedelta(seconds=61),
    ):
        expired = client.get(current_url, {"question_token": navigation_tokens[0]})
        next_section = client.get(current_url, {"position": 1})
    assert expired.status_code == status.HTTP_409_CONFLICT
    assert first_section_items[0].item_version.stem not in json.dumps(expired.data)
    assert next_section.status_code == status.HTTP_200_OK
    assert next_section.data["question_token"] == future_token
    assert len(next_section.data["navigation"]) == 2
    assert next_section.data["section"]["position"] == 2
    assert next_section.data["section"]["total_sections"] == 2
    assert next_section.data["section"]["is_final"] is True
    assert set(navigation_tokens).isdisjoint(
        {entry["question_token"] for entry in next_section.data["navigation"]}
    )


def test_response_mutation_cap_returns_a_safe_conflict_and_keeps_retries_idempotent(settings):
    settings.ASSESSMENT_RESPONSE_EVENTS_PER_ITEM_LIMIT = 1
    _environment, learner, _form, attempt, _started_at = _active_attempt(question_count=1)
    client = _client_for(learner)
    current = client.get(reverse("assessments:current-item", args=[attempt.pk]))
    response_url = reverse(
        "assessments:response-update",
        args=[attempt.pk, current.data["question_token"]],
    )
    payload = {
        "selected_option_token": current.data["options"][0]["token"],
        "idempotency_key": "bounded-api-change-1",
    }
    accepted = client.put(response_url, payload, format="json")
    rejected = client.put(
        response_url,
        {**payload, "idempotency_key": "bounded-api-change-2"},
        format="json",
    )
    retry = client.put(response_url, payload, format="json")

    assert accepted.status_code == status.HTTP_200_OK
    assert rejected.status_code == status.HTTP_409_CONFLICT
    assert rejected.data == {
        "error": {
            "status": status.HTTP_409_CONFLICT,
            "code": "response_mutation_limit",
            "detail": {"detail": "The response-change limit for this question has been reached."},
        }
    }
    assert retry.status_code == status.HTTP_200_OK
    assert retry.data["id"] == accepted.data["id"]
    assert ResponseEvent.objects.filter(attempt=attempt).count() == 1


def test_question_and_option_tokens_are_attempt_scoped_across_reused_and_distinct_forms():
    environment = create_environment(total_questions=1, item_count=1)
    learner_a = Learner.objects.create()
    learner_b = Learner.objects.create()
    learner_c = Learner.objects.create()
    reused_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner_a,
        question_count=1,
        seed="opaque-reused-form",
    )
    distinct_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner_c,
        question_count=1,
        seed="opaque-distinct-form",
    )
    attempt_a = create_attempt(learner=learner_a, test_form=reused_form)
    attempt_b = create_attempt(learner=learner_b, test_form=reused_form)
    attempt_c = create_attempt(learner=learner_c, test_form=distinct_form)
    started_at = timezone.now()
    for attempt, learner in (
        (attempt_a, learner_a),
        (attempt_b, learner_b),
        (attempt_c, learner_c),
    ):
        start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)

    current_a = _client_for(learner_a).get(reverse("assessments:current-item", args=[attempt_a.pk]))
    current_b = _client_for(learner_b).get(reverse("assessments:current-item", args=[attempt_b.pk]))
    current_c = _client_for(learner_c).get(reverse("assessments:current-item", args=[attempt_c.pk]))
    assert current_a.status_code == current_b.status_code == current_c.status_code == 200

    public_questions = {
        current_a.data["question_token"],
        current_b.data["question_token"],
        current_c.data["question_token"],
    }
    assert len(public_questions) == 3
    option_token_sets = [
        {option["token"] for option in response.data["options"]}
        for response in (current_a, current_b, current_c)
    ]
    assert all(len(tokens) == 4 for tokens in option_token_sets)
    assert option_token_sets[0].isdisjoint(option_token_sets[1])
    assert option_token_sets[0].isdisjoint(option_token_sets[2])
    assert option_token_sets[1].isdisjoint(option_token_sets[2])

    reused_item = reused_form.form_items.get()
    distinct_item = distinct_form.form_items.get()
    assert reused_item.item_version_id == distinct_item.item_version_id
    for response, form_item in (
        (current_a, reused_item),
        (current_b, reused_item),
        (current_c, distinct_item),
    ):
        serialized = json.dumps(response.data, default=str)
        assert str(form_item.pk) not in serialized
        assert str(form_item.item_version_id) not in serialized
        assert all(
            str(option.pk) not in serialized for option in form_item.item_version.options.all()
        )

    client_b = _client_for(learner_b)
    cached_question_a = current_a.data["question_token"]
    cached_option_a = current_a.data["options"][0]["token"]
    own_question_b = current_b.data["question_token"]
    own_option_b = current_b.data["options"][0]["token"]
    assert (
        client_b.put(
            reverse(
                "assessments:response-update",
                args=[attempt_b.pk, cached_question_a],
            ),
            {
                "selected_option_token": cached_option_a,
                "idempotency_key": "colluding-question-cache",
            },
            format="json",
        ).status_code
        == status.HTTP_404_NOT_FOUND
    )
    assert (
        client_b.put(
            reverse(
                "assessments:response-update",
                args=[attempt_b.pk, own_question_b],
            ),
            {
                "selected_option_token": cached_option_a,
                "idempotency_key": "colluding-option-cache",
            },
            format="json",
        ).status_code
        == status.HTTP_404_NOT_FOUND
    )
    accepted = client_b.put(
        reverse(
            "assessments:response-update",
            args=[attempt_b.pk, own_question_b],
        ),
        {
            "selected_option_token": own_option_b,
            "idempotency_key": "attempt-b-own-token",
        },
        format="json",
    )
    assert accepted.status_code == status.HTTP_200_OK
    assert accepted.data["question_token"] == own_question_b
    assert accepted.data["selected_option_token"] == own_option_b

    client_c = _client_for(learner_c)
    own_question_c = current_c.data["question_token"]
    assert (
        client_c.put(
            reverse(
                "assessments:response-update",
                args=[attempt_c.pk, own_question_b],
            ),
            {
                "selected_option_token": own_option_b,
                "idempotency_key": "cross-form-question-cache",
            },
            format="json",
        ).status_code
        == status.HTTP_404_NOT_FOUND
    )
    assert (
        client_c.put(
            reverse(
                "assessments:response-update",
                args=[attempt_c.pk, own_question_c],
            ),
            {
                "selected_option_token": own_option_b,
                "idempotency_key": "cross-form-option-cache",
            },
            format="json",
        ).status_code
        == status.HTTP_404_NOT_FOUND
    )

    complete_attempt(
        attempt_id=attempt_b.pk,
        learner=learner_b,
        now=started_at + timedelta(seconds=5),
    )
    review = client_b.get(reverse("assessments:assessment-review", args=[attempt_b.pk]))
    assert review.status_code == status.HTTP_200_OK
    reviewed_item = review.data["items"][0]
    assert reviewed_item["question_token"] == own_question_b
    assert reviewed_item["selected_option_token"] == own_option_b
    assert {option["token"] for option in reviewed_item["options"]} == option_token_sets[1]
    serialized_review = json.dumps(review.data, default=str)
    assert str(reused_item.pk) not in serialized_review
    assert str(reused_item.item_version_id) not in serialized_review
    assert str(reused_item.item_version.item_id) not in serialized_review
    assert str(reused_item.item_version.source_id) not in serialized_review
    assert all(
        str(option.pk) not in serialized_review for option in reused_item.item_version.options.all()
    )


def test_option_tokens_cannot_be_replayed_against_another_question_in_one_attempt():
    _environment, learner, _form, attempt, _started_at = _active_attempt(question_count=2)
    client = _client_for(learner)
    first = client.get(reverse("assessments:current-item", args=[attempt.pk]))
    first_question = first.data["question_token"]
    first_option = first.data["options"][0]["token"]
    saved = client.put(
        reverse("assessments:response-update", args=[attempt.pk, first_question]),
        {
            "selected_option_token": first_option,
            "idempotency_key": "first-question-answer",
        },
        format="json",
    )
    assert saved.status_code == status.HTTP_200_OK

    second = client.get(reverse("assessments:current-item", args=[attempt.pk]))
    second_question = second.data["question_token"]
    second_tokens = {option["token"] for option in second.data["options"]}
    assert second_question != first_question
    assert first_option not in second_tokens
    replay = client.put(
        reverse("assessments:response-update", args=[attempt.pk, second_question]),
        {
            "selected_option_token": first_option,
            "idempotency_key": "cross-question-option-replay",
        },
        format="json",
    )
    assert replay.status_code == status.HTTP_404_NOT_FOUND
    assert attempt.response_events.count() == 1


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
    first_question_token = question_token(
        attempt_id=attempt.pk,
        form_item_id=first_item.pk,
    )
    thread_url = reverse(
        "assessments:question-thread",
        args=[attempt.pk, first_question_token],
    )
    report_url = reverse(
        "assessments:item-report",
        args=[attempt.pk, first_question_token],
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
    assert all(item["correct_option_token"] for item in review.data["items"])
    assert all("is_correct" in item["options"][0] for item in review.data["items"])
    assert all(item["why_asked"]["code"] for item in review.data["items"])
    assert all(item["why_asked"]["concept"]["id"] for item in review.data["items"])
    assert all(item["why_asked"]["concept"]["name"] for item in review.data["items"])
    assert all(item["source"]["label"] == "Original mock question" for item in review.data["items"])
    assert all(
        item["source"]["title"] == "Original clinician-authored fixture source"
        for item in review.data["items"]
    )
    assert all(
        item["source"]["citation"] == "Internal original item-writing record."
        for item in review.data["items"]
    )
    assert all(item["source"]["url"] is None for item in review.data["items"])
    assert all(item["source"]["official_exam_question"] is False for item in review.data["items"])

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
    assert message.data["status"] == "PENDING"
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


def test_full_mock_endpoint_remains_available_with_disclosed_reuse_when_fresh_pool_is_exhausted(
    settings,
):
    settings.ASSESSMENT_GUEST_CREATION_COOLDOWN_SECONDS = 0
    settings.ASSESSMENT_GUEST_FULL_MOCK_DAILY_LIMIT = 2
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


def test_full_mock_reuses_reviewed_items_when_only_one_subject_freshness_floor_is_exhausted(
    settings,
):
    settings.ASSESSMENT_GUEST_CREATION_COOLDOWN_SECONDS = 0
    settings.ASSESSMENT_GUEST_FULL_MOCK_DAILY_LIMIT = 2
    environment = create_environment(
        total_questions=10,
        subject_count=2,
        item_count=10,
        minimum_coverage_questions=3,
    )
    create_operational_items(concepts=[environment.concepts[1]], count=4)
    learner = Learner.objects.create()
    first_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.FULL_MOCK,
        learner=learner,
    )
    first_attempt = create_attempt(learner=learner, test_form=first_form)
    start_attempt(attempt_id=first_attempt.pk, learner=learner)
    section_states = {
        state.section_id: state for state in first_attempt.section_states.select_related("section")
    }
    exposed_form_items = [
        form_item
        for form_item in first_form.form_items.select_related("section", "item_version")
        if form_item.selection_metadata["subject_id"] == str(environment.subjects[0].pk)
    ][:3]
    assert len(exposed_form_items) == 3
    shown_at = timezone.now()
    AttemptAnswer.objects.bulk_create(
        [
            AttemptAnswer(
                attempt=first_attempt,
                attempt_section=section_states[form_item.section_id],
                form_item=form_item,
                first_seen_at=shown_at,
            )
            for form_item in exposed_form_items
        ]
    )
    abandon_attempt(attempt_id=first_attempt.pk, learner=learner)

    response = _client_for(learner).post(
        reverse("assessments:full-mock-create"),
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "idempotency_key": "partial-subject-freshness-reuse",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert response.data["fresh_items_only"] is False
    assert response.data["score_comparability"] == "reduced_item_freshness"
    reused_form = Attempt.objects.get(pk=response.data["id"]).test_form
    exposed_version_ids = {form_item.item_version_id for form_item in exposed_form_items}
    assert reused_form.form_items.filter(item_version_id__in=exposed_version_ids).exists()
    assert (
        reused_form.assembly_policy["realized_subject_counts"][str(environment.subjects[0].pk)] >= 3
    )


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

    explicit_resume = client.post(
        url,
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "replace_attempt_id": first.data["id"],
            "idempotency_key": "full-mock-explicit-self-replacement",
        },
        format="json",
    )

    assert explicit_resume.status_code == status.HTTP_200_OK
    assert explicit_resume.data["attempt"]["id"] == first.data["id"]
    assert explicit_resume.data["reused_in_flight"] is True
    assert explicit_resume.data["conflict"] is None
    assert Attempt.objects.get(pk=first.data["id"]).status == Attempt.Status.NOT_STARTED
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


def test_full_mock_atomically_replaces_an_active_short_assessment():
    environment = create_environment(
        total_questions=8,
        subject_count=1,
        item_count=16,
    )
    learner = Learner.objects.create()
    short_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=learner,
        question_count=8,
    )
    short_attempt = create_attempt(learner=learner, test_form=short_form)
    start_attempt(attempt_id=short_attempt.pk, learner=learner)

    client = _client_for(learner)
    url = reverse("assessments:full-mock-create")
    payload = {
        "exam_cycle_id": str(environment.exam_cycle.pk),
        "replace_attempt_id": str(short_attempt.pk),
        "idempotency_key": "atomic-full-mock-replacement",
    }
    response = client.post(url, payload, format="json")

    assert response.status_code == status.HTTP_201_CREATED
    assert response.data["mode"] == AssessmentForm.Mode.FULL_MOCK
    replacement = Attempt.objects.get(pk=response.data["id"])
    short_attempt.refresh_from_db()
    assert short_attempt.status == Attempt.Status.ABANDONED
    assert short_attempt.abandoned_at is not None
    assert replacement.status == Attempt.Status.NOT_STARTED
    assert replacement.test_form.mode == AssessmentForm.Mode.FULL_MOCK
    assert Attempt.objects.filter(learner=learner).count() == 2
    assert (
        OutboxEvent.objects.filter(
            deduplication_key=f"assessment.attempt.abandoned:{short_attempt.pk}"
        ).count()
        == 1
    )

    retry = client.post(url, payload, format="json")

    assert retry.status_code == status.HTTP_200_OK
    assert retry.data["id"] == response.data["id"]
    assert Attempt.objects.filter(learner=learner).count() == 2
    assert (
        OutboxEvent.objects.filter(
            deduplication_key=f"assessment.attempt.abandoned:{short_attempt.pk}"
        ).count()
        == 1
    )


def test_full_mock_replacement_rolls_back_active_attempt_when_creation_fails():
    environment = create_environment(
        total_questions=8,
        subject_count=1,
        item_count=16,
    )
    learner = Learner.objects.create()
    short_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=learner,
        question_count=8,
    )
    short_attempt = create_attempt(learner=learner, test_form=short_form)
    start_attempt(attempt_id=short_attempt.pk, learner=learner)
    short_attempt.refresh_from_db()
    current_section_id = short_attempt.current_section_id
    form_count = AssessmentForm.objects.count()

    with patch(
        "assessments.views.create_attempt",
        side_effect=FormAssemblyError("Forced replacement creation failure."),
    ):
        response = _client_for(learner).post(
            reverse("assessments:full-mock-create"),
            {
                "exam_cycle_id": str(environment.exam_cycle.pk),
                "replace_attempt_id": str(short_attempt.pk),
                "idempotency_key": "atomic-full-mock-rollback",
            },
            format="json",
        )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    short_attempt.refresh_from_db()
    assert short_attempt.status == Attempt.Status.ACTIVE
    assert short_attempt.abandoned_at is None
    assert short_attempt.current_section_id == current_section_id
    assert Attempt.objects.filter(learner=learner).count() == 1
    assert AssessmentForm.objects.count() == form_count
    assert not OutboxEvent.objects.filter(
        deduplication_key=f"assessment.attempt.abandoned:{short_attempt.pk}"
    ).exists()


def test_full_mock_replacement_quota_failure_preserves_active_short_assessment(settings):
    settings.ASSESSMENT_GUEST_FULL_MOCK_DAILY_LIMIT = 1
    settings.ASSESSMENT_GUEST_DAILY_LIMIT = 6
    environment = create_environment(
        total_questions=8,
        subject_count=1,
        item_count=16,
    )
    learner = Learner.objects.create()
    earlier_full_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.FULL_MOCK,
        learner=learner,
    )
    earlier_full_attempt = create_attempt(learner=learner, test_form=earlier_full_form)
    abandon_attempt(attempt_id=earlier_full_attempt.pk, learner=learner)
    short_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=learner,
        question_count=8,
    )
    short_attempt = create_attempt(learner=learner, test_form=short_form)
    start_attempt(attempt_id=short_attempt.pk, learner=learner)
    form_count = AssessmentForm.objects.count()

    response = _client_for(learner).post(
        reverse("assessments:full-mock-create"),
        {
            "exam_cycle_id": str(environment.exam_cycle.pk),
            "replace_attempt_id": str(short_attempt.pk),
            "idempotency_key": "atomic-full-mock-quota-preserve",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    assert response.data["error"]["code"] == "full_mock_daily_limit"
    short_attempt.refresh_from_db()
    assert short_attempt.status == Attempt.Status.ACTIVE
    assert short_attempt.abandoned_at is None
    assert AssessmentForm.objects.count() == form_count
    assert not OutboxEvent.objects.filter(
        deduplication_key=f"assessment.attempt.abandoned:{short_attempt.pk}"
    ).exists()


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
        args=[attempt.pk, current["question_token"]],
    )
    option_token_value = current["options"][0]["token"]
    missing = client.put(url, {"selected_option_token": option_token_value}, format="json")
    assert missing.status_code == status.HTTP_400_BAD_REQUEST
    mismatch = client.put(
        url,
        {"selected_option_token": option_token_value, "idempotency_key": "body-key"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="header-key",
    )
    assert mismatch.status_code == status.HTTP_400_BAD_REQUEST
    accepted = client.put(
        url,
        {"selected_option_token": option_token_value},
        format="json",
        HTTP_IDEMPOTENCY_KEY="header-key",
    )
    assert accepted.status_code == status.HTTP_200_OK
