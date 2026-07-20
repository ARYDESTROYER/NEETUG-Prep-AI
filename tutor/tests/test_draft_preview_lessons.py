from __future__ import annotations

import json
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

import tutor.services as tutor_services
from accounts.models import Learner
from curriculum.models import Concept, ExamBlueprint
from learning.models import (
    ActivityStatus,
    ActivityType,
    PlanActivity,
    StudyPlan,
    StudyPlanStatus,
)
from learning.services import (
    EvidenceInput,
    baseline_calibration_status,
    generate_study_plan,
    record_evidence,
)
from question_bank.data.neetpg_mock_v1.catalog import (
    CATALOG_RELEASE_ID,
    MOCK_V1_QUESTIONS,
)
from question_bank.models import ItemVersion, LearningResource
from question_bank.services.content_access import (
    LOCAL_DRAFT_LESSON_CANDIDATE_KIND,
    LOCAL_DRAFT_LESSON_GROUNDING_METADATA_KEY,
    LOCAL_DRAFT_LESSON_KIND_METADATA_KEY,
    LocalDraftPreviewUnavailable,
    local_draft_preview_lesson_grounding,
)
from tutor.exceptions import TutorContentNotReady, TutorContentUnavailable
from tutor.models import TutorRun, TutorRunStatus
from tutor.schemas import CitationSchema, LessonSchema
from tutor.services import (
    DRAFT_PREVIEW_LESSON_PENDING_LEASE,
    DRAFT_PREVIEW_LESSON_PROMPT_VERSION,
    adapt_lesson,
)

pytestmark = pytest.mark.django_db


class FakeResponses:
    def __init__(self, parsed=None, error: Exception | None = None):
        self.parsed = parsed
        self.error = error
        self.calls: list[dict[str, object]] = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(
            output_parsed=self.parsed,
            usage=SimpleNamespace(input_tokens=17, output_tokens=29),
        )


class FakeClient:
    def __init__(self, parsed=None, error: Exception | None = None):
        self.responses = FakeResponses(parsed=parsed, error=error)


@pytest.fixture
def preview_lesson(settings):
    settings.DEBUG = True
    settings.LOCAL_DRAFT_PREVIEW_RELEASE = CATALOG_RELEASE_ID
    settings.AI_TUTOR_ENABLED = False
    settings.OPENAI_API_KEY = ""
    call_command("seed_neetpg_curriculum", verbosity=0)
    call_command("seed_neetpg_mock_v1", verbosity=0)

    blueprint = ExamBlueprint.objects.select_related("exam_cycle").get(code="neet-pg-2026-official")
    concept = Concept.objects.get(code=MOCK_V1_QUESTIONS[0].taxonomy.concept_code)
    learner = Learner.objects.create(
        ai_tutor_consent_at=timezone.now(),
        ai_tutor_consent_version="2026-07",
    )
    attempt_ids = (uuid4(), uuid4())
    for index in range(3):
        record_evidence(
            learner=learner,
            concept=concept,
            data=EvidenceInput(is_correct=False),
            attempt_id=attempt_ids[index % 2],
        )
    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=blueprint.exam_cycle,
        starts_on=timezone.localdate(),
        ends_on=timezone.localdate() + timedelta(days=13),
        rationale="Evidence-backed local preview lesson plan.",
    )
    activity = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.LESSON,
        subject=concept.topic.subject,
        concept=concept,
        resource=None,
        expected_minutes=20,
        rationale="Build this independently measured weak concept boundary.",
        metadata={
            "content_ready": False,
            "source_review_required": True,
            LOCAL_DRAFT_LESSON_KIND_METADATA_KEY: LOCAL_DRAFT_LESSON_CANDIDATE_KIND,
        },
    )
    return SimpleNamespace(
        learner=learner,
        plan=plan,
        activity=activity,
        concept=concept,
    )


def provision_preview_lesson(preview_lesson) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=preview_lesson.learner)
    response = client.post(reverse("next-action-provision"), {}, format="json")
    assert response.status_code == status.HTTP_200_OK
    preview_lesson.activity.refresh_from_db()
    return client


def test_exact_preview_lesson_resolver_requires_enabled_undrifted_paired_primary_items(
    preview_lesson, settings
):
    first = local_draft_preview_lesson_grounding(concept_id=preview_lesson.concept.pk)
    second = local_draft_preview_lesson_grounding(concept_id=preview_lesson.concept.pk)

    assert len(first.versions) == 2
    assert first.grounding_sha256 == second.grounding_sha256
    assert len(first.grounding_sha256) == 64
    assert {version.concept_links.get(role="PRIMARY").concept_id for version in first.versions} == {
        preview_lesson.concept.pk
    }
    assert first.snapshot()["release"] == CATALOG_RELEASE_ID
    assert first.snapshot()["label"] == "Local draft preview"
    assert first.snapshot()["unreviewed_content"] is True

    settings.LOCAL_DRAFT_PREVIEW_RELEASE = ""
    with pytest.raises(LocalDraftPreviewUnavailable, match="not enabled"):
        local_draft_preview_lesson_grounding(concept_id=preview_lesson.concept.pk)


def test_generated_plan_places_a_post_baseline_preview_weakness_on_the_lesson_path(
    preview_lesson,
):
    learner = Learner.objects.create(daily_minutes=45)
    attempt_ids = (uuid4(), uuid4())
    for index in range(3):
        record_evidence(
            learner=learner,
            concept=preview_lesson.concept,
            data=EvidenceInput(is_correct=False),
            attempt_id=attempt_ids[index % 2],
        )

    representative_concepts = {}
    for concept in (
        Concept.objects.filter(
            topic__subject__exam_family=preview_lesson.plan.exam_cycle.exam_family,
            is_current=True,
            topic__is_current=True,
            topic__subject__is_current=True,
        )
        .select_related("topic__subject")
        .order_by("topic__subject__display_order", "code")
    ):
        representative_concepts.setdefault(concept.topic.subject_id, concept)
    broad_baseline_concepts = [
        concept
        for subject_id, concept in representative_concepts.items()
        if subject_id != preview_lesson.concept.topic.subject_id
    ]
    assert len(broad_baseline_concepts) == 18
    for index in range(57):
        record_evidence(
            learner=learner,
            concept=broad_baseline_concepts[index % len(broad_baseline_concepts)],
            data=EvidenceInput(is_correct=True),
            attempt_id=attempt_ids[index % 2],
        )

    calibration = baseline_calibration_status(learner, preview_lesson.plan.exam_cycle)
    assert calibration["is_baseline_ready"] is True
    assert calibration["independent_answers"] == 60
    assert calibration["subjects_sampled"] == 19

    plan = generate_study_plan(learner, preview_lesson.plan.exam_cycle)

    assert plan.weakness_snapshot[0]["concept_id"] == str(preview_lesson.concept.pk)
    lesson = plan.activities.get(
        activity_type=ActivityType.LESSON,
        concept=preview_lesson.concept,
    )
    assert lesson.resource_id is None
    assert lesson.metadata["content_ready"] is False
    assert lesson.metadata["source_review_required"] is True
    assert (
        lesson.metadata[LOCAL_DRAFT_LESSON_KIND_METADATA_KEY] == LOCAL_DRAFT_LESSON_CANDIDATE_KIND
    )
    assert plan.activities.order_by("sequence").first() == lesson


def test_provisioned_preview_fallback_is_grounded_cached_disclosed_and_completable(
    preview_lesson,
):
    client = APIClient()
    client.force_authenticate(user=preview_lesson.learner)

    provision = client.post(reverse("next-action-provision"), {}, format="json")
    assert provision.status_code == status.HTTP_200_OK
    assert provision.data["launch_type"] == "LESSON"
    assert provision.data["launch_url"].endswith("/adapt-lesson/")
    preview_lesson.activity.refresh_from_db()
    frozen = preview_lesson.activity.metadata[LOCAL_DRAFT_LESSON_GROUNDING_METADATA_KEY]
    assert frozen["release"] == CATALOG_RELEASE_ID
    assert frozen["unreviewed_content"] is True
    assert preview_lesson.activity.metadata["provisional_content"] is True

    premature_completion = client.post(
        reverse("activity-event", args=[preview_lesson.activity.pk]),
        {
            "event_type": "COMPLETED",
            "idempotency_key": "premature-provisional-lesson-completion",
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY="premature-provisional-lesson-completion",
    )
    assert premature_completion.status_code == status.HTTP_409_CONFLICT
    preview_lesson.activity.refresh_from_db()
    assert preview_lesson.activity.status == ActivityStatus.PENDING
    assert not preview_lesson.activity.events.exists()

    grounding = local_draft_preview_lesson_grounding(concept_id=preview_lesson.concept.pk)
    result = adapt_lesson(
        learner=preview_lesson.learner,
        activity=preview_lesson.activity,
    )
    assert result.status == TutorRunStatus.FALLBACK
    assert result.payload["must_know"] == [version.explanation for version in grounding.versions]
    assert all(
        version.options.get(is_correct=True).rationale in result.payload["worked_reasoning"]
        for version in grounding.versions
    )
    assert result.payload["provisional_content"] is True
    assert result.payload["human_review_status"] == "NOT_COMPLETED"
    assert "not human-reviewed" in result.payload["evidence_note"].casefold()
    assert result.content_access == grounding.snapshot()
    assert result.citations
    assert len({citation["source_id"] for citation in result.citations}) == len(result.citations)
    assert all(citation["url"].startswith("https://") for citation in result.citations)

    replay_client = FakeClient(error=AssertionError("cached fallback reached provider"))
    replay = adapt_lesson(
        learner=preview_lesson.learner,
        activity=preview_lesson.activity,
        client=replay_client,
    )
    assert replay.run_id == result.run_id
    assert replay.payload == result.payload
    assert replay.citations == result.citations
    assert replay_client.responses.calls == []
    assert TutorRun.objects.filter(plan_activity=preview_lesson.activity).count() == 1

    api_response = client.post(
        reverse("adapt-lesson", args=[preview_lesson.activity.pk]),
        {},
        format="json",
    )
    assert api_response.status_code == status.HTTP_201_CREATED
    assert api_response.data["content_access"] == grounding.snapshot()
    assert api_response.data["content_access"]["label"] == "Local draft preview"
    assert "not human-reviewed" in str(api_response.data).casefold()

    completed = client.post(
        reverse("activity-event", args=[preview_lesson.activity.pk]),
        {
            "event_type": "COMPLETED",
            "idempotency_key": "complete-provisional-lesson",
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY="complete-provisional-lesson",
    )
    assert completed.status_code == status.HTTP_200_OK
    preview_lesson.activity.refresh_from_db()
    assert preview_lesson.activity.status == ActivityStatus.COMPLETED


def test_preview_provider_uses_both_drafts_and_canonicalizes_every_link(preview_lesson, settings):
    provision_preview_lesson(preview_lesson)
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    parsed = LessonSchema(
        title="Model lesson",
        evidence_note="Model note that omitted the mandatory warning.",
        must_know=["Model synthesis constrained to supplied drafts."],
        worked_reasoning="Model reasoning",
        common_trap="Model trap",
        retrieval_prompt="Model retrieval prompt",
        deeper_links=[
            CitationSchema(
                source_id="invented-source",
                title="Invented title",
                url="https://invented.example/lesson",
                support="Invented support",
            )
        ],
    )
    provider = FakeClient(parsed=parsed)

    result = adapt_lesson(
        learner=preview_lesson.learner,
        activity=preview_lesson.activity,
        client=provider,
    )

    assert result.status == TutorRunStatus.COMPLETED
    assert len(provider.responses.calls) == 1
    call = provider.responses.calls[0]
    assert call["instructions"] == tutor_services.DRAFT_PREVIEW_LESSON_INSTRUCTIONS
    provider_input = json.loads(str(call["input"]))
    paired = provider_input["paired_original_drafts"]
    assert len(paired) == 2
    assert all(draft["provisional_explanation"] for draft in paired)
    assert all(draft["provisional_keyed_answer"]["reasoning"] for draft in paired)
    assert all(len(draft["option_rationales"]) == 4 for draft in paired)
    assert "invented.example" not in str(result.citations)
    assert all(citation["source_id"].startswith("draft-lesson-") for citation in result.citations)
    assert result.payload["deeper_links"] == result.citations
    assert "not human-reviewed" in result.payload["evidence_note"].casefold()

    run = TutorRun.objects.get(pk=result.run_id)
    assert run.prompt_version == DRAFT_PREVIEW_LESSON_PROMPT_VERSION
    assert run.requires_editorial_review is True
    assert run.input_tokens == 17
    assert run.output_tokens == 29

    must_not_run = FakeClient(error=AssertionError("cached lesson reached provider"))
    replay = adapt_lesson(
        learner=preview_lesson.learner,
        activity=preview_lesson.activity,
        client=must_not_run,
    )
    assert replay.payload == result.payload
    assert replay.citations == result.citations
    assert must_not_run.responses.calls == []


def test_cached_preview_lesson_is_scrubbed_when_preview_is_disabled(preview_lesson, settings):
    provision_preview_lesson(preview_lesson)
    first = adapt_lesson(
        learner=preview_lesson.learner,
        activity=preview_lesson.activity,
    )
    run = TutorRun.objects.get(pk=first.run_id)
    assert run.output

    settings.LOCAL_DRAFT_PREVIEW_RELEASE = ""
    with pytest.raises(TutorContentUnavailable):
        adapt_lesson(
            learner=preview_lesson.learner,
            activity=preview_lesson.activity,
            client=FakeClient(error=AssertionError("disabled preview reached provider")),
        )
    run.refresh_from_db()
    assert run.status == TutorRunStatus.FAILED
    assert run.output == {}
    assert run.citations == []
    assert run.source_ids == []
    assert run.error_code == "content_unavailable"

    settings.LOCAL_DRAFT_PREVIEW_RELEASE = CATALOG_RELEASE_ID
    recovered = adapt_lesson(
        learner=preview_lesson.learner,
        activity=preview_lesson.activity,
    )
    assert recovered.run_id == first.run_id
    assert recovered.status == TutorRunStatus.FALLBACK
    run.refresh_from_db()
    assert run.status == TutorRunStatus.FALLBACK
    assert run.output
    assert run.citations


def test_provider_output_is_discarded_when_catalog_drifts_in_flight(
    preview_lesson, settings, monkeypatch
):
    provision_preview_lesson(preview_lesson)
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    parsed = LessonSchema(
        title="Output that must not survive",
        evidence_note="Provider-only note",
        must_know=["Provider-only content"],
        worked_reasoning="Provider-only reasoning",
        common_trap="Provider-only trap",
        retrieval_prompt="Provider-only prompt",
        deeper_links=[],
    )
    provider_calls = []

    def drift_during_provider(**kwargs):
        provider_calls.append(kwargs)
        victim = (
            ItemVersion.objects.filter(
                concept_links__concept=preview_lesson.concept,
                concept_links__role="PRIMARY",
            )
            .order_by("item__external_id")
            .first()
        )
        assert victim is not None
        victim.explanation = f"{victim.explanation} Untracked drift."
        victim.save_base(update_fields=("explanation", "updated_at"))
        return SimpleNamespace(parsed=parsed, input_tokens=3, output_tokens=5)

    monkeypatch.setattr(
        tutor_services,
        "request_structured_tutor_output",
        drift_during_provider,
    )

    with pytest.raises(TutorContentUnavailable):
        adapt_lesson(
            learner=preview_lesson.learner,
            activity=preview_lesson.activity,
        )
    assert len(provider_calls) == 1
    run = TutorRun.objects.get(plan_activity=preview_lesson.activity)
    assert run.status == TutorRunStatus.FAILED
    assert run.output == {}
    assert run.citations == []
    assert run.source_ids == []


def test_preview_lesson_requires_provision_and_remains_bound_to_the_active_next_action(
    preview_lesson,
):
    with pytest.raises(TutorContentUnavailable):
        adapt_lesson(
            learner=preview_lesson.learner,
            activity=preview_lesson.activity,
        )
    assert not TutorRun.objects.filter(plan_activity=preview_lesson.activity).exists()

    provision_preview_lesson(preview_lesson)
    preview_lesson.plan.status = StudyPlanStatus.SUPERSEDED
    preview_lesson.plan.save(update_fields=["status", "updated_at"])

    with pytest.raises(TutorContentUnavailable):
        adapt_lesson(
            learner=preview_lesson.learner,
            activity=preview_lesson.activity,
        )
    assert not TutorRun.objects.filter(plan_activity=preview_lesson.activity).exists()


def test_superseded_preview_lesson_cannot_be_completed_from_an_open_page(preview_lesson):
    client = provision_preview_lesson(preview_lesson)
    result = adapt_lesson(
        learner=preview_lesson.learner,
        activity=preview_lesson.activity,
    )
    assert result.status == TutorRunStatus.FALLBACK

    preview_lesson.plan.status = StudyPlanStatus.SUPERSEDED
    preview_lesson.plan.save(update_fields=["status", "updated_at"])
    completion = client.post(
        reverse("activity-event", args=[preview_lesson.activity.pk]),
        {
            "event_type": "COMPLETED",
            "idempotency_key": "superseded-preview-lesson-completion",
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY="superseded-preview-lesson-completion",
    )

    assert completion.status_code == status.HTTP_409_CONFLICT
    assert "active study plan" in str(completion.data)
    preview_lesson.activity.refresh_from_db()
    assert preview_lesson.activity.status == ActivityStatus.PENDING


def test_deleted_governed_resource_cannot_be_reinterpreted_as_a_preview_lesson(
    preview_lesson,
):
    source = (
        ItemVersion.objects.filter(
            concept_links__concept=preview_lesson.concept,
            concept_links__role="PRIMARY",
        )
        .first()
        .source
    )
    resource = LearningResource.objects.create(
        title="Former governed lesson",
        source=source,
        summary="Content whose lifecycle remains governed.",
    )
    preview_lesson.activity.resource = resource
    preview_lesson.activity.metadata = {
        "content_ready": True,
        "source_review_required": False,
    }
    preview_lesson.activity.save(update_fields=["resource", "metadata", "updated_at"])
    resource.delete()
    preview_lesson.activity.refresh_from_db()
    assert preview_lesson.activity.resource_id is None

    client = APIClient()
    client.force_authenticate(user=preview_lesson.learner)
    provision = client.post(reverse("next-action-provision"), {}, format="json")
    assert provision.status_code == status.HTTP_400_BAD_REQUEST
    assert "governed content lifecycle" in str(provision.data)
    with pytest.raises(TutorContentNotReady):
        adapt_lesson(
            learner=preview_lesson.learner,
            activity=preview_lesson.activity,
        )
    assert not TutorRun.objects.filter(plan_activity=preview_lesson.activity).exists()


def test_stale_pending_preview_run_is_claimed_once_and_becomes_completable(
    preview_lesson,
    monkeypatch,
):
    client = provision_preview_lesson(preview_lesson)

    with monkeypatch.context() as patcher:
        patcher.setattr(
            tutor_services,
            "_commit_draft_preview_lesson_run",
            lambda **_kwargs: (_ for _ in ()).throw(RuntimeError("interrupted persistence")),
        )
        with pytest.raises(RuntimeError, match="interrupted persistence"):
            adapt_lesson(
                learner=preview_lesson.learner,
                activity=preview_lesson.activity,
            )

    run = TutorRun.objects.get(plan_activity=preview_lesson.activity)
    assert run.status == TutorRunStatus.PENDING
    stale_owner = TutorRun.objects.get(pk=run.pk)
    stale_claim_updated_at = stale_owner.updated_at
    fresh_retry = adapt_lesson(
        learner=preview_lesson.learner,
        activity=preview_lesson.activity,
    )
    assert fresh_retry.status == TutorRunStatus.PENDING
    assert not run.output

    TutorRun.objects.filter(pk=run.pk).update(
        updated_at=timezone.now() - DRAFT_PREVIEW_LESSON_PENDING_LEASE - timedelta(seconds=1)
    )
    recovered = adapt_lesson(
        learner=preview_lesson.learner,
        activity=preview_lesson.activity,
    )
    assert recovered.run_id == str(run.pk)
    assert recovered.status == TutorRunStatus.FALLBACK
    run.refresh_from_db()
    assert run.status == TutorRunStatus.FALLBACK
    assert run.output
    assert TutorRun.objects.filter(plan_activity=preview_lesson.activity).count() == 1

    recovered_output = run.output
    stale_owner.status = TutorRunStatus.COMPLETED
    stale_owner.output = {"title": "Stale provider result that must not overwrite recovery."}
    with pytest.raises(tutor_services.DraftPreviewLessonClaimLost):
        tutor_services._commit_draft_preview_lesson_run(
            run=stale_owner,
            learner=preview_lesson.learner,
            activity=preview_lesson.activity,
            claim_updated_at=stale_claim_updated_at,
        )
    run.refresh_from_db()
    assert run.status == TutorRunStatus.FALLBACK
    assert run.output == recovered_output

    completed = client.post(
        reverse("activity-event", args=[preview_lesson.activity.pk]),
        {
            "event_type": "COMPLETED",
            "idempotency_key": "complete-recovered-provisional-lesson",
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY="complete-recovered-provisional-lesson",
    )
    assert completed.status_code == status.HTTP_200_OK


def test_stale_weak_target_cannot_launch_preview_lesson(preview_lesson):
    state = preview_lesson.learner.concept_states.get(concept=preview_lesson.concept)
    state.status = "DEPRIORITIZED"
    state.save(update_fields=["status", "updated_at"])
    client = APIClient()
    client.force_authenticate(user=preview_lesson.learner)

    provision = client.post(reverse("next-action-provision"), {}, format="json")
    assert provision.status_code == status.HTTP_400_BAD_REQUEST
    assert "no longer has enough current independent evidence" in str(provision.data)
    assert not TutorRun.objects.filter(plan_activity=preview_lesson.activity).exists()
