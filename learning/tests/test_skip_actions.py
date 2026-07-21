from __future__ import annotations

from threading import Event, Thread
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.db import IntegrityError, close_old_connections, connection, transaction
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import Learner
from assessments.models import Attempt
from assessments.models import TestForm as AssessmentForm
from assessments.services import assemble_test_form, create_attempt, start_attempt
from assessments.tests.helpers import create_environment
from curriculum.models import ExamCycle, ExamFamily
from learning.models import (
    ActivityStatus,
    ActivityType,
    NextActionSkipRequest,
    PlanActivity,
    StudyPlan,
)
from learning.skip_actions import skip_next_action

pytestmark = pytest.mark.django_db


def _client(learner: Learner) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=learner)
    return client


@pytest.fixture
def due_plan() -> tuple[Learner, StudyPlan, PlanActivity, PlanActivity]:
    suffix = uuid4().hex[:12]
    family = ExamFamily.objects.create(code=f"skip-{suffix}", name="Skip test family")
    starts_at = timezone.now() + timezone.timedelta(days=30)
    cycle = ExamCycle.objects.create(
        exam_family=family,
        code=f"skip-cycle-{suffix}",
        name="Skip test cycle",
        starts_at=starts_at,
        ends_at=starts_at + timezone.timedelta(hours=4),
        is_published=False,
    )
    cycle.publish()
    learner = Learner.objects.create()
    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=cycle,
        starts_on=timezone.localdate(),
        ends_on=timezone.localdate() + timezone.timedelta(days=7),
        rationale="Exercise the skip state machine.",
    )
    first = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.STRATEGY_ADVISORY,
        expected_minutes=5,
        rationale="First due action.",
    )
    second = PlanActivity.objects.create(
        plan=plan,
        sequence=2,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.STRATEGY_ADVISORY,
        expected_minutes=5,
        rationale="Second due action.",
    )
    return learner, plan, first, second


def _provisioned_activity(
    *,
    link_form: bool = True,
) -> tuple[Learner, StudyPlan, PlanActivity, AssessmentForm]:
    environment = create_environment(total_questions=1, item_count=2, subject_count=1)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
        seed=f"skip-attempt-{uuid4().hex}",
    )
    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        starts_on=timezone.localdate(),
        ends_on=timezone.localdate() + timezone.timedelta(days=7),
        rationale="Exercise provision/skip serialization.",
    )
    activity = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.TARGETED_TEST,
        status=ActivityStatus.IN_PROGRESS if link_form else ActivityStatus.PENDING,
        test_form=form if link_form else None,
        expected_minutes=5,
        rationale="Targeted assessment action.",
    )
    return learner, plan, activity, form


def test_skip_api_requires_one_bounded_consistent_idempotency_key(due_plan):
    learner, _plan, first, second = due_plan
    client = _client(learner)
    url = reverse("next-action-skip")

    missing = client.post(url, {"reason": "Later"}, format="json")
    mismatched = client.post(
        url,
        {"reason": "Later", "idempotency_key": "body-key"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="header-key",
    )
    oversized = client.post(
        url,
        {"reason": "Later"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="x" * 65,
    )

    assert missing.status_code == status.HTTP_400_BAD_REQUEST
    assert mismatched.status_code == status.HTTP_400_BAD_REQUEST
    assert oversized.status_code == status.HTTP_400_BAD_REQUEST
    first.refresh_from_db()
    second.refresh_from_db()
    assert first.status == ActivityStatus.PENDING
    assert second.status == ActivityStatus.PENDING
    assert NextActionSkipRequest.objects.count() == 0


def test_exact_skip_replay_cannot_skip_the_following_activity(due_plan):
    learner, _plan, first, second = due_plan
    client = _client(learner)
    url = reverse("next-action-skip")
    payload = {
        "reason": "Pause this action",
        "idempotency_key": "skip-exact-replay",
    }

    created = client.post(
        url,
        payload,
        format="json",
        HTTP_IDEMPOTENCY_KEY="skip-exact-replay",
    )
    replay = client.post(
        url,
        payload,
        format="json",
        HTTP_IDEMPOTENCY_KEY="skip-exact-replay",
    )

    first.refresh_from_db()
    second.refresh_from_db()
    assert created.status_code == status.HTTP_200_OK
    assert replay.status_code == status.HTTP_200_OK
    assert replay["Idempotent-Replayed"] == "true"
    assert created.data == replay.data
    assert created.data["skipped"] == str(first.pk)
    assert created.data["next"]["id"] == str(second.pk)
    assert first.status == ActivityStatus.SKIPPED
    assert second.status == ActivityStatus.PENDING
    assert (
        first.events.filter(
            event_type="SKIPPED",
            idempotency_key="skip-exact-replay",
        ).count()
        == 1
    )
    assert (
        NextActionSkipRequest.objects.filter(
            learner=learner,
            idempotency_key="skip-exact-replay",
        ).count()
        == 1
    )


def test_skip_key_reuse_with_a_different_reason_conflicts(due_plan):
    learner, _plan, first, second = due_plan
    client = _client(learner)
    url = reverse("next-action-skip")

    accepted = client.post(
        url,
        {"reason": "Pause this", "idempotency_key": "skip-key-reuse"},
        format="json",
    )
    conflict = client.post(
        url,
        {"reason": "A different reason", "idempotency_key": "skip-key-reuse"},
        format="json",
    )

    first.refresh_from_db()
    second.refresh_from_db()
    assert accepted.status_code == status.HTTP_200_OK
    assert conflict.status_code == status.HTTP_409_CONFLICT
    assert first.status == ActivityStatus.SKIPPED
    assert second.status == ActivityStatus.PENDING
    assert NextActionSkipRequest.objects.count() == 1


def test_skip_locks_and_abandons_a_linked_not_started_attempt():
    learner, _plan, activity, form = _provisioned_activity()
    attempt = create_attempt(learner=learner, test_form=form)

    with (
        patch.object(
            StudyPlan.objects,
            "select_for_update",
            wraps=StudyPlan.objects.select_for_update,
        ) as plan_lock,
        patch.object(
            Attempt.objects,
            "select_for_update",
            wraps=Attempt.objects.select_for_update,
        ) as attempt_lock,
    ):
        response = _client(learner).post(
            reverse("next-action-skip"),
            {
                "reason": "Not ready for this assessment",
                "idempotency_key": "skip-provisioned-not-started",
            },
            format="json",
        )

    activity.refresh_from_db()
    attempt.refresh_from_db()
    assert response.status_code == status.HTTP_200_OK
    plan_lock.assert_called_once_with(of=("self",))
    attempt_lock.assert_called_once_with(of=("self",))
    assert activity.status == ActivityStatus.SKIPPED
    assert attempt.status == Attempt.Status.ABANDONED
    assert attempt.abandoned_at is not None
    assert attempt.current_section_id is None
    assert not Attempt.objects.filter(
        learner=learner,
        test_form=form,
        status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
    ).exists()


def test_skip_rejects_a_linked_active_attempt_without_partial_mutation():
    learner, _plan, activity, form = _provisioned_activity()
    attempt = create_attempt(learner=learner, test_form=form)
    start_attempt(attempt_id=attempt.pk, learner=learner)

    response = _client(learner).post(
        reverse("next-action-skip"),
        {
            "reason": "Try to bypass the active attempt",
            "idempotency_key": "skip-active-attempt",
        },
        format="json",
    )

    activity.refresh_from_db()
    attempt.refresh_from_db()
    assert response.status_code == status.HTTP_409_CONFLICT
    assert activity.status == ActivityStatus.IN_PROGRESS
    assert attempt.status == Attempt.Status.ACTIVE
    assert not activity.events.filter(event_type="SKIPPED").exists()
    assert not NextActionSkipRequest.objects.filter(learner=learner).exists()


def test_database_uniqueness_is_the_final_skip_idempotency_guard(due_plan):
    learner, _plan, first, _second = due_plan
    values = {
        "learner": learner,
        "activity": first,
        "idempotency_key": "database-skip-guard",
        "request_fingerprint": "f" * 64,
        "response_snapshot": {"plan_complete": False},
    }
    NextActionSkipRequest.objects.create(**values)

    with pytest.raises(IntegrityError), transaction.atomic():
        NextActionSkipRequest.objects.create(**values)

    assert (
        NextActionSkipRequest.objects.filter(
            learner=learner,
            idempotency_key="database-skip-guard",
        ).count()
        == 1
    )


@pytest.mark.postgresql
@pytest.mark.django_db(transaction=True)
def test_skip_waits_for_provisioning_and_cannot_leave_its_attempt_live():
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL row locks are required for this concurrency proof.")

    learner, plan, activity, form = _provisioned_activity(link_form=False)
    provisioning_has_plan_lock = Event()
    allow_provisioning = Event()
    skip_started = Event()
    skip_finished = Event()
    provisioned_attempt_ids: list[str] = []
    skip_results = []
    errors: list[BaseException] = []

    def provision() -> None:
        close_old_connections()
        try:
            with transaction.atomic():
                StudyPlan.objects.select_for_update(of=("self",)).get(pk=plan.pk)
                provisioning_has_plan_lock.set()
                if not allow_provisioning.wait(timeout=10):
                    raise TimeoutError("test provisioning was not released")
                thread_learner = Learner.objects.get(pk=learner.pk)
                attempt = create_attempt(learner=thread_learner, test_form=form)
                PlanActivity.objects.filter(pk=activity.pk).update(
                    test_form=form,
                    status=ActivityStatus.IN_PROGRESS,
                    updated_at=timezone.now(),
                )
                provisioned_attempt_ids.append(str(attempt.pk))
        except BaseException as exc:  # pragma: no cover - asserted in parent thread
            errors.append(exc)
        finally:
            close_old_connections()

    def skip() -> None:
        close_old_connections()
        try:
            thread_learner = Learner.objects.get(pk=learner.pk)
            skip_started.set()
            skip_results.append(
                skip_next_action(
                    learner=thread_learner,
                    reason="Serialize after provisioning",
                    idempotency_key="provision-skip-race",
                )
            )
        except BaseException as exc:  # pragma: no cover - asserted in parent thread
            errors.append(exc)
        finally:
            skip_finished.set()
            close_old_connections()

    provision_thread = Thread(target=provision, daemon=True)
    skip_thread = Thread(target=skip, daemon=True)
    provision_thread.start()
    assert provisioning_has_plan_lock.wait(timeout=5)
    skip_thread.start()
    assert skip_started.wait(timeout=5)
    assert not skip_finished.wait(timeout=0.25)
    allow_provisioning.set()
    provision_thread.join(timeout=10)
    skip_thread.join(timeout=10)

    assert not provision_thread.is_alive()
    assert not skip_thread.is_alive()
    assert errors == []
    assert len(provisioned_attempt_ids) == 1
    assert len(skip_results) == 1
    activity.refresh_from_db()
    attempt = Attempt.objects.get(pk=provisioned_attempt_ids[0])
    assert activity.status == ActivityStatus.SKIPPED
    assert attempt.status == Attempt.Status.ABANDONED
    assert not Attempt.objects.filter(
        learner=learner,
        test_form=form,
        status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
    ).exists()
