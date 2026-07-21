from __future__ import annotations

from datetime import timedelta
from threading import Event, Thread
from types import SimpleNamespace

import pytest
from django.db import IntegrityError, close_old_connections, transaction
from django.utils import timezone

from accounts.models import Learner
from assessments.tests.helpers import create_environment
from learning.models import ActivityType, PlanActivity, StudyPlan
from question_bank.models import LearningResource, ReviewStatus
from tutor.models import TutorRun, TutorRunMode, TutorRunStatus
from tutor.schemas import LessonSchema
from tutor.services import adapt_lesson

pytestmark = pytest.mark.django_db(transaction=True)


class BlockingResponses:
    def __init__(self, *, entered: Event, release: Event, parsed: LessonSchema):
        self.entered = entered
        self.release = release
        self.parsed = parsed
        self.calls: list[dict] = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        self.entered.set()
        if not self.release.wait(timeout=10):
            raise TimeoutError("test provider was not released")
        return SimpleNamespace(
            output_parsed=self.parsed,
            usage=SimpleNamespace(input_tokens=11, output_tokens=22),
        )


class BlockingClient:
    def __init__(self, responses: BlockingResponses):
        self.responses = responses


class MustNotRunResponses:
    def __init__(self):
        self.calls: list[dict] = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        raise AssertionError("duplicate lesson request must not invoke the provider")


class MustNotRunClient:
    def __init__(self):
        self.responses = MustNotRunResponses()


def _lesson_setup():
    environment = create_environment(total_questions=1, item_count=2, subject_count=1)
    learner = Learner.objects.create(
        ai_tutor_consent_at=timezone.now(),
        ai_tutor_consent_version="2026-07",
    )
    source = environment.items[0].source
    resource = LearningResource.objects.create(
        external_id="concurrent-reviewed-focused-lesson",
        title="Reviewed focused lesson",
        source=source,
        summary="Approved micro-lesson content.",
        url="https://approved.example/concurrent-lesson",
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
    return learner, activity


@pytest.mark.postgresql
def test_concurrent_lesson_requests_create_one_run_and_one_provider_call(settings):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    learner, activity = _lesson_setup()
    provider_entered = Event()
    release_provider = Event()
    parsed = LessonSchema(
        title="Adapted reviewed lesson",
        evidence_note="This addresses the measured gap.",
        must_know=["Approved point"],
        worked_reasoning="Approved reasoning pattern.",
        common_trap="Controlled trap.",
        retrieval_prompt="Recall the approved point.",
        deeper_links=[],
    )
    responses = BlockingResponses(
        entered=provider_entered,
        release=release_provider,
        parsed=parsed,
    )
    creator_results = []
    creator_errors: list[BaseException] = []

    def create_lesson() -> None:
        close_old_connections()
        try:
            thread_learner = Learner.objects.get(pk=learner.pk)
            thread_activity = PlanActivity.objects.select_related(
                "concept", "resource", "resource__source"
            ).get(pk=activity.pk)
            creator_results.append(
                adapt_lesson(
                    learner=thread_learner,
                    activity=thread_activity,
                    client=BlockingClient(responses),
                )
            )
        except BaseException as exc:  # pragma: no cover - asserted in the parent thread
            creator_errors.append(exc)
        finally:
            close_old_connections()

    creator = Thread(target=create_lesson, daemon=True)
    creator.start()
    assert provider_entered.wait(timeout=5)

    duplicate_client = MustNotRunClient()
    try:
        duplicate = adapt_lesson(
            learner=learner,
            activity=activity,
            client=duplicate_client,
        )
        assert duplicate.status == TutorRunStatus.PENDING
        assert duplicate.payload["must_know"] == ["Approved micro-lesson content."]
        assert "still being prepared" in duplicate.payload["worked_reasoning"]
        assert duplicate_client.responses.calls == []
    finally:
        release_provider.set()

    creator.join(timeout=10)
    assert not creator.is_alive()
    assert creator_errors == []
    assert len(creator_results) == 1
    assert creator_results[0].status == TutorRunStatus.COMPLETED
    assert len(responses.calls) == 1

    runs = TutorRun.objects.filter(plan_activity=activity)
    assert runs.count() == 1
    run = runs.get()
    assert run.request_fingerprint
    assert len(run.request_fingerprint) == 64
    assert duplicate.run_id == str(run.pk) == creator_results[0].run_id

    replay_client = MustNotRunClient()
    replay = adapt_lesson(learner=learner, activity=activity, client=replay_client)
    assert replay.run_id == str(run.pk)
    assert replay.status == TutorRunStatus.COMPLETED
    assert replay_client.responses.calls == []


def test_database_rejects_duplicate_lesson_request_fingerprints():
    learner, activity = _lesson_setup()
    fingerprint = "f" * 64
    TutorRun.objects.create(
        learner=learner,
        mode=TutorRunMode.LESSON,
        plan_activity=activity,
        input_hash="a" * 64,
        request_fingerprint=fingerprint,
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        TutorRun.objects.create(
            learner=learner,
            mode=TutorRunMode.LESSON,
            plan_activity=activity,
            input_hash="b" * 64,
            request_fingerprint=fingerprint,
        )
