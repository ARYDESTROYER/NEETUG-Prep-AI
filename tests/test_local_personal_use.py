from __future__ import annotations

import json
from copy import deepcopy
from datetime import timedelta
from io import StringIO
from types import SimpleNamespace
from uuid import uuid4

import pytest
from django.core.management import call_command
from django.db.models import Count
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

import question_bank.services.content_access as content_access
import tutor.services as tutor_services
from accounts.models import Learner
from assessments.models import AttemptAnswer
from assessments.models import TestForm as AssessmentForm
from assessments.services import (
    abandon_attempt,
    assemble_test_form,
    complete_attempt,
    create_attempt,
    open_question_thread,
    start_attempt,
)
from common.content_access import (
    LOCAL_DRAFT_PREVIEW_MODE,
    LOCAL_DRAFT_PREVIEW_NOTICE,
    LOCAL_PERSONAL_USE_MODE,
    LOCAL_PERSONAL_USE_REVIEW_STATUS,
    current_content_disclosure,
)
from config.content_preview import (
    BASE_LOCAL_DRAFT_PREVIEW_RELEASE,
    COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE,
    CORE_LOCAL_DRAFT_PREVIEW_RELEASE,
    LOCAL_PERSONAL_USE_ATTESTATION,
    local_personal_use_attestation_configuration_issues,
)
from curriculum.models import Concept, ExamBlueprint
from learning.models import ActivityType, PlanActivity, StudyPlan
from learning.services import EvidenceInput, record_evidence
from question_bank.data.neetpg_mock_v1.catalog import MOCK_V1_QUESTIONS
from question_bank.models import ContentReviewDecision, ItemConcept, ItemVersion
from question_bank.services.content_access import (
    LOCAL_DRAFT_LESSON_CANDIDATE_KIND,
    LOCAL_DRAFT_LESSON_KIND_METADATA_KEY,
    LocalDraftLessonGrounding,
    assessment_item_versions,
    current_content_access_snapshot,
    frozen_content_access,
    local_draft_preview_lesson_grounding,
    personal_use_composite_manifest_sha256,
)
from tutor.models import TutorRun, TutorRunStatus
from tutor.schemas import CitationSchema, TutorAnswerSchema
from tutor.services import answer_question

pytestmark = pytest.mark.django_db


class FakeResponses:
    def __init__(self, parsed):
        self.parsed = parsed
        self.calls: list[dict[str, object]] = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            output_parsed=self.parsed,
            usage=SimpleNamespace(input_tokens=13, output_tokens=21),
        )


class FakeClient:
    def __init__(self, parsed):
        self.responses = FakeResponses(parsed)


@pytest.fixture
def personal_catalog(settings):
    settings.DEBUG = True
    settings.ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver", "api"]
    settings.PUBLIC_BASE_URL = "http://localhost:8000"
    settings.LOCAL_DRAFT_PREVIEW_RELEASE = COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
    settings.LOCAL_PERSONAL_USE_ATTESTATION = LOCAL_PERSONAL_USE_ATTESTATION
    call_command("seed_neetpg_local_preview", stdout=StringIO(), verbosity=0)


def _completed_personal_thread():
    blueprint = ExamBlueprint.objects.select_related("exam_cycle").get(code="neet-pg-2026-official")
    learner = Learner.objects.create(
        ai_tutor_consent_at=timezone.now(),
        ai_tutor_consent_version="2026-07",
    )
    form = assemble_test_form(
        exam_cycle=blueprint.exam_cycle,
        blueprint=blueprint,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
        seed="personal-use-tutor-thread",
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
    return learner, thread


def test_personal_attestation_is_bound_to_the_exact_composite_release(settings):
    safe = {
        "attestation": LOCAL_PERSONAL_USE_ATTESTATION,
        "debug": True,
        "allowed_hosts": ("localhost", "127.0.0.1", "testserver", "api"),
        "public_base_url": "http://localhost:8000",
    }

    assert (
        local_personal_use_attestation_configuration_issues(
            release=COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE,
            **safe,
        )
        == ()
    )
    base_release_issues = local_personal_use_attestation_configuration_issues(
        release=BASE_LOCAL_DRAFT_PREVIEW_RELEASE,
        **safe,
    )
    assert base_release_issues == (
        "The personal-use clinician attestation is bound to the exact composite release "
        f"{COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE}.",
    )

    settings.DEBUG = True
    settings.ALLOWED_HOSTS = list(safe["allowed_hosts"])
    settings.PUBLIC_BASE_URL = safe["public_base_url"]
    settings.LOCAL_DRAFT_PREVIEW_RELEASE = BASE_LOCAL_DRAFT_PREVIEW_RELEASE
    settings.LOCAL_PERSONAL_USE_ATTESTATION = LOCAL_PERSONAL_USE_ATTESTATION
    disclosure = current_content_disclosure()
    assert disclosure["mode"] == LOCAL_DRAFT_PREVIEW_MODE
    assert disclosure["unreviewed_content"] is True


def test_personal_catalog_snapshot_is_exact_frozen_and_never_promoted(
    personal_catalog,
    settings,
    client,
):
    # Configuration alone is never enough to advertise the personal-use review claim.
    disclosure = current_content_disclosure()
    assert disclosure["mode"] == LOCAL_DRAFT_PREVIEW_MODE
    assert disclosure["unreviewed_content"] is True

    assert assessment_item_versions().count() == 3234
    assert ItemVersion.objects.operational().count() == 0
    assert ContentReviewDecision.objects.count() == 0

    snapshot = current_content_access_snapshot()
    assert snapshot["mode"] == LOCAL_PERSONAL_USE_MODE
    assert snapshot["unreviewed_content"] is False
    assert snapshot["human_review_status"] == LOCAL_PERSONAL_USE_REVIEW_STATUS
    assert snapshot["clinical_review_status"] == LOCAL_PERSONAL_USE_REVIEW_STATUS
    assert snapshot["label"] == "Reviewed by independent clinicians"
    assert snapshot["scope"] == "CLOSED_PERSONAL_USE"
    assert snapshot["formal_release_status"] == "NOT_COMPLETED"
    assert snapshot["release"] == COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
    assert snapshot["manifest_sha256"] == personal_use_composite_manifest_sha256()
    assert [catalog["release"] for catalog in snapshot["catalogs"]] == [
        "2026-V2",
        "2026-S1",
        "2026-C1",
        "2026-I1",
    ]
    assert [catalog["expected_items"] for catalog in snapshot["catalogs"]] == [
        360,
        150,
        2700,
        24,
    ]

    cycle_response = client.get(reverse("curriculum:current-exam-cycle"))
    assert cycle_response.status_code == status.HTTP_200_OK
    assert cycle_response.data["content_access"] == snapshot

    legacy_draft_snapshot = {
        "mode": LOCAL_DRAFT_PREVIEW_MODE,
        "label": "Local draft preview",
        "unreviewed_content": True,
        "notice": LOCAL_DRAFT_PREVIEW_NOTICE,
        "human_review_status": "NOT_COMPLETED",
        "release": snapshot["release"],
        "catalog_version": snapshot["catalog_version"],
        "manifest_sha256": snapshot["manifest_sha256"],
        "catalogs": snapshot["catalogs"],
    }
    assert (
        frozen_content_access(
            SimpleNamespace(assembly_policy={"content_access": legacy_draft_snapshot})
        )
        == snapshot
    )

    frozen_form = SimpleNamespace(assembly_policy={"content_access": snapshot})
    settings.LOCAL_DRAFT_PREVIEW_RELEASE = ""
    settings.LOCAL_PERSONAL_USE_ATTESTATION = ""
    assert frozen_content_access(frozen_form) == snapshot

    malformed = deepcopy(snapshot)
    malformed["manifest_sha256"] = "0" * 64
    conservative = frozen_content_access(
        SimpleNamespace(assembly_policy={"content_access": malformed})
    )
    assert conservative == {
        "mode": LOCAL_DRAFT_PREVIEW_MODE,
        "label": "Local draft preview",
        "unreviewed_content": True,
        "notice": LOCAL_DRAFT_PREVIEW_NOTICE,
        "human_review_status": "NOT_COMPLETED",
    }

    response = client.get(reverse("readiness"))
    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.json()["operational_content"] is False


def test_personal_3234_catalog_exhausted_exact_target_uses_fresh_transfer_fallback(
    personal_catalog,
):
    blueprint = ExamBlueprint.objects.select_related("exam_cycle").get(code="neet-pg-2026-official")
    target_row = (
        assessment_item_versions()
        .filter(
            concept_links__role=ItemConcept.Role.PRIMARY,
            concept_links__concept__topic__domain__isnull=False,
        )
        .values("concept_links__concept_id")
        .annotate(item_count=Count("pk", distinct=True))
        .filter(item_count__gte=2)
        .order_by("concept_links__concept_id")
        .first()
    )
    assert target_row is not None
    target = Concept.objects.select_related("topic__subject").get(
        pk=target_row["concept_links__concept_id"]
    )
    exact_count = int(target_row["item_count"])
    exact_form = assemble_test_form(
        exam_cycle=blueprint.exam_cycle,
        blueprint=blueprint,
        mode=AssessmentForm.Mode.TARGETED,
        question_count=exact_count,
        weak_subject_ids=[target.topic.subject_id],
        target_concept_ids=[target.pk],
        feature_snapshot={"mistake_retest": True},
    )
    learner = Learner.objects.create()
    attempt = create_attempt(learner=learner, test_form=exact_form)
    start_attempt(attempt_id=attempt.pk, learner=learner)
    section_states = {
        state.section_id: state for state in attempt.section_states.select_related("section")
    }
    AttemptAnswer.objects.bulk_create(
        [
            AttemptAnswer(
                attempt=attempt,
                attempt_section=section_states[form_item.section_id],
                form_item=form_item,
                first_seen_at=timezone.now(),
                is_correct=False,
            )
            for form_item in exact_form.form_items.select_related("section")
        ]
    )
    abandon_attempt(attempt_id=attempt.pk, learner=learner)

    transfer_form = assemble_test_form(
        exam_cycle=blueprint.exam_cycle,
        blueprint=blueprint,
        mode=AssessmentForm.Mode.TARGETED,
        learner=learner,
        question_count=8,
        weak_subject_ids=[target.topic.subject_id],
        target_concept_ids=[target.pk],
    )

    assert assessment_item_versions().count() == 3234
    assert transfer_form.total_items == 8
    assert transfer_form.assembly_policy["fresh_target_candidate_count"] == 0
    assert transfer_form.assembly_policy["realized_target_concept_count"] == 0
    assert transfer_form.assembly_policy["immediate_repeat_count"] == 0
    assert transfer_form.assembly_policy["fresh_items_only"] is True
    assert set(transfer_form.assembly_policy["curation_tier_counts"]).issubset(
        {
            "RELATED_DOMAIN_TRANSFER",
            "WEAK_SUBJECT_TRANSFER",
            "MIXED_SENTINEL_SURPRISE",
        }
    )
    assert all(
        form_item.selection_metadata["primary_concept_id"] != str(target.pk)
        for form_item in transfer_form.form_items.all()
    )


def test_personal_attestation_does_not_relabel_the_legacy_510_composite(
    settings,
):
    settings.DEBUG = True
    settings.ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver", "api"]
    settings.PUBLIC_BASE_URL = "http://localhost:8000"
    settings.LOCAL_DRAFT_PREVIEW_RELEASE = COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
    settings.LOCAL_PERSONAL_USE_ATTESTATION = LOCAL_PERSONAL_USE_ATTESTATION
    legacy_identity = content_access._release_identity_snapshot(CORE_LOCAL_DRAFT_PREVIEW_RELEASE)
    legacy_draft = {
        "mode": LOCAL_DRAFT_PREVIEW_MODE,
        "label": "Local draft preview",
        "unreviewed_content": True,
        "notice": LOCAL_DRAFT_PREVIEW_NOTICE,
        "human_review_status": "NOT_COMPLETED",
    } | legacy_identity

    frozen = frozen_content_access(
        SimpleNamespace(assembly_policy={"content_access": legacy_draft})
    )

    assert frozen["mode"] == LOCAL_DRAFT_PREVIEW_MODE
    assert frozen["unreviewed_content"] is True
    assert frozen["release"] == CORE_LOCAL_DRAFT_PREVIEW_RELEASE
    assert frozen["human_review_status"] == "NOT_COMPLETED"


def test_personal_question_tutor_uses_attested_prompt_and_evidence_branch(
    personal_catalog,
    settings,
):
    settings.AI_TUTOR_ENABLED = True
    settings.OPENAI_API_KEY = "test-only-key"
    learner, thread = _completed_personal_thread()
    expected_access = frozen_content_access(thread.attempt.test_form)
    assert expected_access["mode"] == LOCAL_PERSONAL_USE_MODE
    assert expected_access["manifest_sha256"] == personal_use_composite_manifest_sha256()
    parsed = TutorAnswerSchema(
        answer="The supplied clinician-reviewed key is supported by the attached evidence.",
        misconception_or_gap="Differentiate the tested alternatives.",
        prerequisite="Review the primary concept.",
        next_check="Use a fresh personal-use item.",
        citations=[
            CitationSchema(
                source_id="personal-evidence-1",
                title="Model-invented title",
                url="https://unapproved.example",
                support="Model-invented support",
            )
        ],
        answer_key_dispute=False,
    )
    provider = FakeClient(parsed)

    result = answer_question(
        learner=learner,
        thread=thread,
        learner_question="Why is this the answer?",
        client=provider,
    )

    assert result.status == TutorRunStatus.COMPLETED
    assert result.content_access["mode"] == LOCAL_PERSONAL_USE_MODE
    assert result.content_access["unreviewed_content"] is False
    assert result.content_access["human_review_status"] == LOCAL_PERSONAL_USE_REVIEW_STATUS
    assert result.content_access["clinical_review_status"] == LOCAL_PERSONAL_USE_REVIEW_STATUS
    assert result.content_access["scope"] == "CLOSED_PERSONAL_USE"
    assert result.content_access["formal_release_status"] == "NOT_COMPLETED"
    assert len(result.citations) == 1
    assert result.citations[0]["source_id"] == "personal-evidence-1"
    assert result.citations[0]["url"].startswith("https://")
    run = TutorRun.objects.get(pk=result.run_id)
    assert run.prompt_version == tutor_services.PERSONAL_USE_PROMPT_VERSION
    assert run.source_ids == ["personal-evidence-1"]

    call = provider.responses.calls[0]
    assert call["instructions"] == tutor_services.PERSONAL_USE_QUESTION_INSTRUCTIONS
    provider_payload = json.loads(str(call["input"]))
    assert provider_payload["content_access"] == result.content_access
    assert "clinician_reviewed_rationale" in provider_payload
    assert "reviewed_rationale" not in provider_payload
    assert "rationale" not in provider_payload
    assert all("is_clinician_reviewed_key" in option for option in provider_payload["options"])
    assert all("is_reviewed_key" not in option for option in provider_payload["options"])
    assert provider_payload["sources"] == result.citations
    assert "internal_reviewer_note" not in str(call["input"])


def test_personal_lesson_claim_requires_the_exact_composite_grounding(settings):
    settings.DEBUG = True
    settings.ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver", "api"]
    settings.PUBLIC_BASE_URL = "http://localhost:8000"
    settings.LOCAL_DRAFT_PREVIEW_RELEASE = COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
    settings.LOCAL_PERSONAL_USE_ATTESTATION = LOCAL_PERSONAL_USE_ATTESTATION

    base_only = LocalDraftLessonGrounding(
        versions=(),
        concept_code="base-only",
        grounding_sha256="0" * 64,
    ).snapshot()

    assert base_only["label"] == "Local draft preview"
    assert "grounding_question_review_status" not in base_only
    assert "lesson_review_status" not in base_only


def test_personal_questions_produce_a_still_provisional_ai_lesson(
    personal_catalog,
    settings,
):
    settings.AI_TUTOR_ENABLED = False
    settings.OPENAI_API_KEY = ""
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
        rationale="Evidence-backed personal-use lesson test.",
    )
    activity = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.LESSON,
        subject=concept.topic.subject,
        concept=concept,
        expected_minutes=20,
        rationale="Teach this independently measured weak concept.",
        metadata={
            "content_ready": False,
            "source_review_required": True,
            LOCAL_DRAFT_LESSON_KIND_METADATA_KEY: LOCAL_DRAFT_LESSON_CANDIDATE_KIND,
        },
    )
    api_client = APIClient()
    api_client.force_authenticate(user=learner)
    provision = api_client.post(reverse("next-action-provision"), {}, format="json")
    assert provision.status_code == status.HTTP_200_OK
    activity.refresh_from_db()

    grounding = local_draft_preview_lesson_grounding(concept_id=concept.pk)
    grounding_snapshot = grounding.snapshot()
    assert grounding_snapshot["mode"] == LOCAL_DRAFT_PREVIEW_MODE
    assert grounding_snapshot["label"] == "Provisional AI-generated lesson"
    assert grounding_snapshot["unreviewed_content"] is True
    assert grounding_snapshot["human_review_status"] == "NOT_COMPLETED"
    assert (
        grounding_snapshot["grounding_question_review_status"] == LOCAL_PERSONAL_USE_REVIEW_STATUS
    )
    assert grounding_snapshot["lesson_review_status"] == "NOT_INDEPENDENTLY_REVIEWED"

    result = tutor_services.adapt_lesson(learner=learner, activity=activity)

    assert result.status == TutorRunStatus.FALLBACK
    assert result.content_access == grounding_snapshot
    assert result.payload["provisional_content"] is True
    assert result.payload["human_review_status"] == "NOT_COMPLETED"
    assert result.payload["lesson_review_status"] == "NOT_INDEPENDENTLY_REVIEWED"
    assert "not human-reviewed" in result.payload["title"].casefold()
    assert tutor_services.PERSONAL_USE_DRAFT_LESSON_NOTICE in result.payload["evidence_note"]
    run = TutorRun.objects.get(pk=result.run_id)
    assert run.prompt_version == tutor_services.PERSONAL_USE_DRAFT_LESSON_PROMPT_VERSION
