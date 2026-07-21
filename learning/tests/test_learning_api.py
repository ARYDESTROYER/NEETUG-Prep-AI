import json
from datetime import timedelta
from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import Learner
from assessments.models import Attempt
from assessments.models import TestForm as AssessmentForm
from assessments.services import (
    assemble_test_form,
    complete_attempt,
    create_attempt,
    get_current_item,
    record_response,
    start_attempt,
)
from assessments.tests.helpers import create_environment
from curriculum.models import (
    BlueprintSection,
    ExamBlueprint,
    ExamCycle,
    ExamFamily,
    WeightageEntry,
    WeightageProfile,
)
from learning.models import (
    ActivityStatus,
    ActivityType,
    ForecastSnapshot,
    LearnerConceptState,
    LearningEvidence,
    MasteryStatus,
    MistakeEntry,
    MistakeStatus,
    PlanActivity,
    StagnationAction,
    StagnationDecision,
    StudyPlan,
    StudyPlanStatus,
)
from learning.services import generate_study_plan, ranked_adaptive_targets
from learning.tasks import process_assessment_outbox
from question_bank.models import (
    ContentReviewDecision,
    Item,
    ItemVersion,
    ReviewStatus,
)
from question_bank.services.review import review_content_source

pytestmark = pytest.mark.django_db


def client_for(learner: Learner) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=learner)
    return client


@pytest.mark.parametrize("url_name", ["next-action", "preparedness"])
def test_cycle_dependent_learner_endpoints_return_stable_setup_error(url_name):
    learner = Learner.objects.create(daily_minutes=45)

    response = client_for(learner).get(reverse(url_name))

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.data == {
        "error": {
            "status": status.HTTP_503_SERVICE_UNAVAILABLE,
            "code": "exam_cycle_not_configured",
            "detail": {"detail": "No exam cycle is configured."},
        }
    }


def test_minimal_home_plan_progress_and_activity_lifecycle_api():
    environment = create_environment(total_questions=3, item_count=5, subject_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    client = client_for(learner)

    plan_response = client.get(reverse("current-plan"))

    assert plan_response.status_code == status.HTTP_200_OK
    assert plan_response.data["status"] == StudyPlanStatus.ACTIVE
    assert plan_response.data["activities"][0]["activity_type"] == "PATHFINDER"
    assert plan_response.data["calibration"]["phase"] == "PATHFINDER"
    assert plan_response.data["calibration"]["independent_answers"] == 0
    assert len(plan_response.data["calibration"]["subjects"]) == 3
    assert plan_response.data["calibration"]["weightage"]["is_official"] is False
    capacity = plan_response.data["calibration"]["personalization_capacity"]
    assert capacity["status"] == "THRESHOLD_UNREACHABLE"
    assert capacity["minimum_distinct_items_per_concept"] == 3
    assert capacity["concepts_with_sufficient_catalog_items"] == 0
    assert capacity["maximum_catalog_items_per_concept"] == 2
    plan = StudyPlan.objects.get(id=plan_response.data["id"])

    next_response = client.get(reverse("next-action"))
    assert next_response.status_code == status.HTTP_200_OK
    assert next_response.data["next"]["activity_type"] == "PATHFINDER"
    assert next_response.data["calibration"] == plan_response.data["calibration"]
    assert next_response.data["full_mock"]["always_available"] is True
    assert next_response.data["countdown"]["exam_cycle_id"] == str(environment.exam_cycle.id)

    assert client.get(reverse("weaknesses")).data == []
    assert client.get(reverse("mistake-notebook")).data == []
    forecast = client.get(reverse("forecast"))
    assert forecast.status_code == status.HTTP_200_OK
    assert forecast.data["is_ready"] is False
    progress = client.get(reverse("progress"))
    assert progress.status_code == status.HTTP_200_OK
    assert progress.data["evidence"]["completed_tests"] == 0
    assert progress.data["full_mock_always_available"] is True
    assert progress.data["weightage"]["provenance"] == "EDITORIAL"
    assert client.get(reverse("strategy-decisions")).data == []

    activity = plan.activities.get()
    activity.activity_type = ActivityType.STRATEGY_ADVISORY
    activity.save(update_fields=["activity_type", "updated_at"])
    activity_url = reverse("activity-event", args=[activity.id])
    started = client.post(
        activity_url,
        {"event_type": "STARTED", "idempotency_key": "advisory-start"},
        format="json",
    )
    assert started.status_code == status.HTTP_200_OK
    assert started.data["status"] == ActivityStatus.IN_PROGRESS
    completed = client.post(
        activity_url,
        {
            "event_type": "COMPLETED",
            "idempotency_key": "advisory-complete",
            "payload": {"source": "test"},
        },
        format="json",
    )
    assert completed.status_code == status.HTTP_200_OK
    assert completed.data["status"] == ActivityStatus.COMPLETED
    assert completed.data["completed_at"] is not None

    replacement = client.post(reverse("current-plan"), {}, format="json")
    assert replacement.status_code == status.HTTP_201_CREATED
    plan.refresh_from_db()
    assert plan.status == StudyPlanStatus.SUPERSEDED
    skipped = client.post(
        reverse("next-action-skip"),
        {
            "reason": "Not available now",
            "idempotency_key": "minimal-lifecycle-skip",
        },
        format="json",
    )
    assert skipped.status_code == status.HTTP_200_OK
    assert PlanActivity.objects.get(id=skipped.data["skipped"]).status == ActivityStatus.SKIPPED


def test_progress_returns_latest_24_ready_forecasts_in_chronological_order():
    environment = create_environment(total_questions=3, item_count=5, subject_count=3)
    learner = Learner.objects.create()
    start = timezone.now() - timedelta(days=2)
    ForecastSnapshot.objects.bulk_create(
        [
            ForecastSnapshot(
                learner=learner,
                exam_cycle=environment.exam_cycle,
                is_ready=True,
                median_score=float(index),
                lower_80=float(index - 1),
                upper_80=float(index + 1),
                evidence_coverage=0.8,
                evidence_count=20,
                confidence_note="Test snapshot.",
                as_of=start + timedelta(minutes=index),
            )
            for index in range(27)
        ]
    )

    response = client_for(learner).get(reverse("progress"))

    assert response.status_code == status.HTTP_200_OK
    history = response.data["forecast_history"]
    assert len(history) == 24
    assert [row["median_score"] for row in history] == [float(index) for index in range(3, 27)]


def test_next_action_waits_for_future_work_without_claiming_plan_completion():
    create_environment(total_questions=3, item_count=5, subject_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    client = client_for(learner)
    plan_response = client.get(reverse("current-plan"))
    plan = StudyPlan.objects.get(pk=plan_response.data["id"])
    activity = plan.activities.get()
    tomorrow = timezone.now() + timezone.timedelta(days=1)
    activity.scheduled_for = tomorrow
    activity.save(update_fields=["scheduled_for", "updated_at"])
    form_count = AssessmentForm.objects.count()

    next_response = client.get(reverse("next-action"))
    provision = client.post(reverse("next-action-provision"), {}, format="json")
    skip = client.post(
        reverse("next-action-skip"),
        {"idempotency_key": "future-work-skip"},
        format="json",
    )

    assert next_response.status_code == status.HTTP_200_OK
    assert next_response.data["next"] is None
    assert next_response.data["next_scheduled"]["id"] == str(activity.pk)
    assert next_response.data["plan_complete"] is False
    assert timezone.localdate(tomorrow).isoformat() in next_response.data["why_this_next"]
    assert provision.status_code == status.HTTP_400_BAD_REQUEST
    assert skip.status_code == status.HTTP_400_BAD_REQUEST
    assert "No plan activity is due today" in str(provision.data)
    assert "No plan activity is due today" in str(skip.data)
    activity.refresh_from_db()
    assert activity.status == ActivityStatus.PENDING
    assert not Attempt.objects.filter(learner=learner).exists()
    assert AssessmentForm.objects.count() == form_count


def test_next_action_refreshes_an_exhausted_active_plan():
    create_environment(total_questions=3, item_count=5, subject_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    client = client_for(learner)
    original_response = client.get(reverse("current-plan"))
    original = StudyPlan.objects.get(pk=original_response.data["id"])
    original.activities.update(status=ActivityStatus.COMPLETED, completed_at=timezone.now())

    response = client.get(reverse("next-action"))

    assert response.status_code == status.HTTP_200_OK
    assert response.data["next"]["activity_type"] == ActivityType.PATHFINDER
    assert response.data["plan_complete"] is False
    original.refresh_from_db()
    assert original.status == StudyPlanStatus.SUPERSEDED


def test_current_plan_refreshes_pending_work_from_an_obsolete_planner_policy():
    create_environment(total_questions=3, item_count=5, subject_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    client = client_for(learner)
    original_response = client.get(reverse("current-plan"))
    original = StudyPlan.objects.get(pk=original_response.data["id"])
    original.policy_version = "planner-v1"
    original.save(update_fields=["policy_version", "updated_at"])
    obsolete_activity = original.activities.get()
    obsolete_activity.activity_type = ActivityType.MIXED_TEST
    obsolete_activity.rationale = "Obsolete pending work must not survive a policy change."
    obsolete_activity.scheduled_for = timezone.now() + timezone.timedelta(days=6)
    obsolete_activity.save(
        update_fields=["activity_type", "rationale", "scheduled_for", "updated_at"]
    )

    response = client.get(reverse("current-plan"))

    assert response.status_code == status.HTTP_200_OK
    assert response.data["id"] != str(original.pk)
    assert response.data["policy_version"] == "planner-v4-review-rotation"
    assert response.data["activities"][0]["activity_type"] == ActivityType.PATHFINDER
    assert len(response.data["activities"]) == 1
    assert "Obsolete pending work" not in str(response.data)
    original.refresh_from_db()
    assert original.status == StudyPlanStatus.SUPERSEDED


def test_resource_less_lesson_provisioning_fails_closed():
    create_environment(total_questions=3, item_count=5, subject_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    client = client_for(learner)
    plan_response = client.get(reverse("current-plan"))
    plan = StudyPlan.objects.get(pk=plan_response.data["id"])
    activity = plan.activities.get()
    activity.activity_type = ActivityType.LESSON
    activity.resource = None
    activity.save(update_fields=["activity_type", "resource", "updated_at"])

    response = client.post(reverse("next-action-provision"), {}, format="json")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "blocked until a reviewed learning resource" in str(response.data)
    activity.refresh_from_db()
    assert activity.status == ActivityStatus.PENDING
    assert not activity.events.exists()
    assert not Attempt.objects.filter(learner=learner).exists()


def test_skip_response_distinguishes_future_work_from_a_completed_plan():
    create_environment(total_questions=3, item_count=5, subject_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    client = client_for(learner)
    plan_response = client.get(reverse("current-plan"))
    plan = StudyPlan.objects.get(pk=plan_response.data["id"])
    future = PlanActivity.objects.create(
        plan=plan,
        sequence=2,
        scheduled_for=timezone.now() + timezone.timedelta(days=1),
        activity_type=ActivityType.STRATEGY_ADVISORY,
        expected_minutes=3,
        rationale="Review tomorrow's plan adjustment.",
    )

    response = client.post(
        reverse("next-action-skip"),
        {
            "reason": "Use the later activity instead.",
            "idempotency_key": "future-response-skip",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.data["next"] is None
    assert response.data["next_scheduled"]["id"] == str(future.pk)
    assert response.data["plan_complete"] is False


def test_mistake_notebook_redacts_withdrawn_content_but_preserves_progress_metadata():
    environment = create_environment(total_questions=1, item_count=1, subject_count=1)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
        seed="mistake-withdrawal",
    )
    attempt = create_attempt(learner=learner, test_form=form)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)
    delivery = get_current_item(attempt_id=attempt.pk, learner=learner)
    item_version = delivery.form_item.item_version
    wrong_option = item_version.options.filter(is_correct=False).first()
    record_response(
        attempt_id=attempt.pk,
        learner=learner,
        item_version_id=item_version.pk,
        selected_option_id=wrong_option.pk,
        idempotency_key="mistake-withdrawal-wrong-answer",
        now=started_at + timezone.timedelta(seconds=2),
    )
    complete_attempt(
        attempt_id=attempt.pk,
        learner=learner,
        now=started_at + timezone.timedelta(seconds=5),
    )
    assert process_assessment_outbox() == {"seen": 1, "processed": 1, "failed": 0}
    mistake = MistakeEntry.objects.get(learner=learner)
    evidence_count = LearningEvidence.objects.filter(learner=learner).count()
    client = client_for(learner)

    before = client.get(reverse("mistake-notebook"))
    assert before.status_code == status.HTTP_200_OK
    before_item = before.data[0]
    assert before_item["item_stem"] == item_version.stem
    assert before_item["content_available"] is True
    assert before_item["why_asked"]["code"] == "ROUTINE_STRENGTH_CHECK"
    assert before_item["why_asked"]["label"] == "Routine subject strength check"
    assert before_item["why_asked"]["detail"]
    assert before_item["source"] == {
        "kind": "ORIGINAL_MOCK",
        "label": "Original mock question",
        "official_exam_question": False,
        "title": "Original clinician-authored fixture source",
        "publisher": None,
        "publication_year": None,
        "citation": "Internal original item-writing record.",
        "url": None,
    }
    assert {"item_version", "concept", "source_attempt_id"}.isdisjoint(before_item)
    serialized_before = json.dumps(before.data, default=str)
    assert str(item_version.pk) not in serialized_before
    assert str(delivery.form_item.pk) not in serialized_before
    assert str(item_version.source_id) not in serialized_before

    ItemVersion.objects.filter(pk=item_version.pk).update(
        status=ItemVersion.Status.RETIRED,
        is_current=False,
    )
    Item.objects.filter(pk=item_version.item_id).update(is_active=False)
    retired = client.get(reverse("mistake-notebook"))
    assert retired.status_code == status.HTTP_200_OK
    assert retired.data[0]["item_stem"] == item_version.stem
    assert retired.data[0]["content_available"] is True
    assert retired.data[0]["why_asked"]["label"] == "Routine subject strength check"
    assert retired.data[0]["source"]["label"] == "Original mock question"

    MistakeEntry.objects.filter(pk=mistake.pk).update(source_attempt_id=uuid4())
    unbound = client.get(reverse("mistake-notebook"))
    assert unbound.status_code == status.HTTP_200_OK
    assert unbound.data[0]["item_stem"] is None
    assert unbound.data[0]["content_available"] is False
    assert unbound.data[0]["why_asked"] is None
    assert unbound.data[0]["source"] is None
    MistakeEntry.objects.filter(pk=mistake.pk).update(source_attempt_id=attempt.pk)

    review_content_source(
        source_id=item_version.source_id,
        gate=ContentReviewDecision.Gate.SOURCE_RIGHTS,
        decision=ReviewStatus.REJECTED,
        reviewer="Revocation reviewer",
        notes="Withdraw this source from learner-facing historical content.",
        idempotency_key="mistake-notebook-source-rights-rejection",
    )
    after = client.get(reverse("mistake-notebook"))

    assert after.status_code == status.HTTP_200_OK
    assert len(after.data) == 1
    assert after.data[0]["id"] == str(mistake.pk)
    assert after.data[0]["item_stem"] is None
    assert after.data[0]["content_available"] is False
    assert after.data[0]["why_asked"] is None
    assert after.data[0]["source"] is None
    assert {"item_version", "concept", "source_attempt_id"}.isdisjoint(after.data[0])
    serialized_after = json.dumps(after.data, default=str)
    assert item_version.stem not in serialized_after
    assert item_version.source.title not in serialized_after
    assert item_version.source_citation not in serialized_after
    assert str(item_version.pk) not in serialized_after
    assert str(delivery.form_item.pk) not in serialized_after
    assert str(item_version.source_id) not in serialized_after
    assert after.data[0]["error_pattern"] == mistake.error_pattern
    assert MistakeEntry.objects.filter(pk=mistake.pk).exists()
    assert LearningEvidence.objects.filter(learner=learner).count() == evidence_count


def test_current_plan_ignores_an_earlier_current_cycle_from_another_exam_family():
    environment = create_environment(total_questions=3, item_count=3, subject_count=1)
    other_family = ExamFamily.objects.create(
        code=f"neet-ug-{environment.exam_family.pk}",
        name="NEET-UG",
    )
    other_start = timezone.now() + timezone.timedelta(days=1)
    other_cycle = ExamCycle.objects.create(
        exam_family=other_family,
        code=f"neet-ug-cycle-{environment.exam_family.pk}",
        name="NEET-UG test cycle",
        starts_at=other_start,
        ends_at=other_start + timezone.timedelta(hours=4),
        is_published=False,
    )
    other_cycle.publish()
    learner = Learner.objects.create()

    response = client_for(learner).get(reverse("current-plan"))

    assert response.status_code == status.HTTP_200_OK
    assert str(response.data["exam_cycle"]) == str(environment.exam_cycle.pk)
    assert not StudyPlan.objects.filter(learner=learner, exam_cycle=other_cycle).exists()


def test_current_plan_and_next_action_roll_over_to_the_new_current_neet_pg_cycle():
    environment = create_environment(total_questions=3, item_count=3, subject_count=1)
    learner = Learner.objects.create()
    client = client_for(learner)
    original = client.get(reverse("current-plan"))
    assert original.status_code == status.HTTP_200_OK
    original_plan = StudyPlan.objects.get(pk=original.data["id"])

    environment.exam_cycle.retire_current()
    new_start = timezone.now() + timezone.timedelta(days=60)
    new_cycle = ExamCycle.objects.create(
        exam_family=environment.exam_family,
        code=f"{environment.exam_cycle.code}-rollover",
        name="NEET-PG rollover test cycle",
        starts_at=new_start,
        ends_at=new_start + timezone.timedelta(hours=4),
        is_current=False,
        is_published=False,
    )
    new_cycle.publish()
    new_blueprint = ExamBlueprint.objects.create(
        exam_cycle=new_cycle,
        scoring_policy=environment.scoring_policy,
        code=f"{environment.blueprint.code}-rollover",
        name="NEET-PG rollover blueprint",
        total_questions=environment.blueprint.total_questions,
        duration_minutes=environment.blueprint.duration_minutes,
        is_published=False,
    )
    for section in environment.blueprint.sections.order_by("position"):
        BlueprintSection.objects.create(
            blueprint=new_blueprint,
            code=section.code,
            name=section.name,
            position=section.position,
            question_count=section.question_count,
            duration_minutes=section.duration_minutes,
            is_time_locked=section.is_time_locked,
        )
    new_blueprint.publish()
    new_profile = WeightageProfile.objects.create(
        blueprint=new_blueprint,
        code="rollover-editorial-profile",
        name="Rollover editorial profile",
        provenance=WeightageProfile.Provenance.EDITORIAL,
        confidence=WeightageProfile.Confidence.LOW,
        disclaimer="Editorial test rollover profile.",
        is_published=False,
    )
    for entry in environment.weightage_profile.entries.select_related("subject"):
        WeightageEntry.objects.create(
            profile=new_profile,
            subject=entry.subject,
            expected_questions=entry.expected_questions,
            confidence=entry.confidence,
            minimum_coverage_questions=entry.minimum_coverage_questions,
        )
    new_profile.publish()
    new_cycle.promote_to_current()

    current = client.get(reverse("current-plan"))
    next_action = client.get(reverse("next-action"))

    assert current.status_code == status.HTTP_200_OK
    assert str(current.data["exam_cycle"]) == str(new_cycle.pk)
    assert current.data["id"] != original.data["id"]
    assert next_action.status_code == status.HTTP_200_OK
    assert next_action.data["countdown"]["exam_cycle_id"] == str(new_cycle.pk)
    original_plan.refresh_from_db()
    assert original_plan.status == StudyPlanStatus.SUPERSEDED


def test_learner_can_override_a_reversible_strategy_advisory():
    environment = create_environment(total_questions=3, item_count=3, subject_count=1)
    learner = Learner.objects.create()
    decision = StagnationDecision.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        subject=environment.subjects[0],
        concept=environment.concepts[0],
        action=StagnationAction.DEPRIORITIZE,
        days_observed=11,
        evidence_count=14,
        distinct_attempt_count=4,
        baseline_mastery=0.5,
        current_mastery=0.3,
        mastery_gain=-0.2,
        expected_questions=3,
        expected_marks=12,
        rationale="Low-return intensive study after sufficient evidence.",
    )
    client = client_for(learner)

    response = client.post(
        reverse("strategy-decision-override", args=[decision.id]),
        {"reason": "I want to continue this topic."},
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK
    decision.refresh_from_db()
    assert decision.user_overridden is True
    assert decision.override_reason == "I want to continue this topic."


def test_next_action_provision_is_server_curated_and_idempotently_linked_to_plan():
    create_environment(total_questions=8, item_count=10, subject_count=3)
    learner = Learner.objects.create()
    client = client_for(learner)
    client.get(reverse("current-plan"))

    first = client.post(reverse("next-action-provision"), {}, format="json")
    second = client.post(reverse("next-action-provision"), {}, format="json")

    assert first.status_code == status.HTTP_201_CREATED
    assert first.data["attempt"]["mode"] == "PATHFINDER"
    assert first.data["attempt"]["total_items"] == 8
    assert first.data["activity"]["test_form"]
    assert first.data["activity"]["status"] == ActivityStatus.IN_PROGRESS
    assert second.status_code == status.HTTP_200_OK
    assert second.data["reused_provision"] is True
    assert second.data["attempt"]["id"] == first.data["attempt"]["id"]
    assert client.get(reverse("next-action")).data["next"]["id"] == first.data["activity"]["id"]

    attempt = Attempt.objects.get(id=first.data["attempt"]["id"])
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.id, learner=learner, now=started_at)
    complete_attempt(attempt_id=attempt.id, learner=learner, now=started_at)
    assert process_assessment_outbox()["processed"] == 1
    activity = PlanActivity.objects.get(id=first.data["activity"]["id"])
    assert activity.status == ActivityStatus.COMPLETED
    assert activity.events.filter(event_type="ASSESSMENT_COMPLETED").exists()


def test_server_curated_next_action_skips_short_cooldown_after_completed_attempt():
    environment = create_environment(total_questions=8, item_count=18, subject_count=3)
    learner = Learner.objects.create()
    prior_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=learner,
        question_count=8,
    )
    prior_attempt = create_attempt(learner=learner, test_form=prior_form)
    completed_at = timezone.now()
    start_attempt(attempt_id=prior_attempt.pk, learner=learner, now=completed_at)
    complete_attempt(
        attempt_id=prior_attempt.pk,
        learner=learner,
        now=completed_at + timedelta(seconds=1),
    )
    client = client_for(learner)
    client.get(reverse("current-plan"))

    provisioned = client.post(reverse("next-action-provision"), {}, format="json")

    assert provisioned.status_code == status.HTTP_201_CREATED
    assert provisioned.data["attempt"]["mode"] == AssessmentForm.Mode.PATHFINDER
    assert Attempt.objects.filter(learner=learner).count() == 2


def test_learning_provision_counts_abandoned_direct_attempts_in_daily_storage_limit(settings):
    settings.ASSESSMENT_GUEST_CREATION_COOLDOWN_SECONDS = 0
    settings.ASSESSMENT_GUEST_DAILY_LIMIT = 1
    environment = create_environment(total_questions=8, item_count=10, subject_count=3)
    learner = Learner.objects.create()
    prior_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=learner,
        question_count=8,
    )
    prior_attempt = create_attempt(learner=learner, test_form=prior_form)
    prior_attempt.status = Attempt.Status.ABANDONED
    prior_attempt.abandoned_at = timezone.now()
    prior_attempt.save(update_fields=["status", "abandoned_at", "updated_at"])
    client = client_for(learner)
    client.get(reverse("current-plan"))
    form_count = AssessmentForm.objects.count()

    rejected = client.post(reverse("next-action-provision"), {}, format="json")

    assert rejected.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    assert rejected.data["error"]["code"] == "assessment_daily_limit"
    assert rejected.data["error"]["detail"]["retry_after_seconds"] > 0
    assert Attempt.objects.filter(learner=learner).count() == 1
    assert AssessmentForm.objects.count() == form_count


def test_ranked_adaptive_targets_use_independent_evidence_and_editorial_weightage():
    environment = create_environment(
        total_questions=5,
        item_count=15,
        subject_count=3,
        subject_expected_questions=[3, 1, 1],
    )
    learner = Learner.objects.create()
    for concept in environment.concepts:
        LearnerConceptState.objects.create(learner=learner, concept=concept)
    first_attempts = [uuid4(), uuid4()]
    second_attempts = [uuid4(), uuid4()]
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=environment.concepts[0],
                attempt_id_snapshot=first_attempts[index % 2],
                is_correct=False,
                occurred_at=timezone.now(),
            )
            for index in range(3)
        ]
        + [
            LearningEvidence(
                learner=learner,
                concept=environment.concepts[1],
                attempt_id_snapshot=second_attempts[index % 2],
                is_correct=False,
                occurred_at=timezone.now(),
            )
            for index in range(8)
        ]
        + [
            LearningEvidence(
                learner=learner,
                concept=environment.concepts[2],
                is_correct=False,
                is_assisted=True,
                occurred_at=timezone.now(),
            )
            for _ in range(8)
        ]
    )

    targets = ranked_adaptive_targets(learner, environment.exam_cycle, limit=5)

    assert [target.subject_id for target in targets] == [
        environment.subjects[0].pk,
        environment.subjects[1].pk,
    ]
    assert targets[0].expected_questions == 3
    assert targets[0].priority_score > targets[1].priority_score
    assert all(target.evidence_count > 0 for target in targets)


def test_ranked_targets_exclude_deprioritized_states_and_active_decisions():
    environment = create_environment(total_questions=4, item_count=12, subject_count=2)
    learner = Learner.objects.create()
    first_state = LearnerConceptState.objects.create(
        learner=learner,
        concept=environment.concepts[0],
        status=MasteryStatus.DEPRIORITIZED,
    )
    LearnerConceptState.objects.create(
        learner=learner,
        concept=environment.concepts[1],
        status=MasteryStatus.ACTIVE_REMEDIATION,
    )
    attempt_ids = [uuid4(), uuid4()]
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=concept,
                attempt_id_snapshot=attempt_ids[index % 2],
                is_correct=False,
                occurred_at=timezone.now(),
            )
            for concept in environment.concepts
            for index in range(3)
        ]
    )
    StagnationDecision.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        subject=environment.subjects[1],
        concept=environment.concepts[1],
        action=StagnationAction.DEPRIORITIZE,
        days_observed=10,
        evidence_count=12,
        distinct_attempt_count=3,
        baseline_mastery=0.5,
        current_mastery=0.3,
        mastery_gain=-0.2,
        expected_questions=2,
        expected_marks=8,
        rationale="Sentinel-only decision.",
    )

    assert ranked_adaptive_targets(learner, environment.exam_cycle, limit=5) == []
    assert first_state.status == MasteryStatus.DEPRIORITIZED


def test_concept_plan_activity_provisions_targeted_items_and_nonweak_sentinels():
    environment = create_environment(total_questions=8, item_count=40, subject_count=2)
    learner = Learner.objects.create()
    LearnerConceptState.objects.create(learner=learner, concept=environment.concepts[0])
    attempt_ids = [uuid4(), uuid4()]
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=environment.concepts[0],
                attempt_id_snapshot=attempt_ids[index % 2],
                is_correct=False,
                occurred_at=timezone.now(),
            )
            for index in range(3)
        ]
    )
    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        starts_on=timezone.localdate(),
        ends_on=timezone.localdate() + timezone.timedelta(days=7),
        target_minutes_per_day=45,
        rationale="Target the current evidenced gap.",
    )
    activity = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.TARGETED_TEST,
        subject=environment.subjects[0],
        concept=environment.concepts[0],
        expected_minutes=12,
        rationale="Check transfer in the weak concept.",
    )

    response = client_for(learner).post(reverse("next-action-provision"), {}, format="json")

    assert response.status_code == status.HTTP_201_CREATED
    activity.refresh_from_db()
    form = activity.test_form
    assert form is not None
    assert form.assembly_policy["target_concept_ids"] == [str(environment.concepts[0].pk)]
    assert form.assembly_policy["targeting_strategy"] == "exact_weakness_then_transfer_and_surprise"
    assert form.assembly_policy["realized_target_concept_count"] == 3
    assert form.feature_snapshot["plan_activity_type"] == ActivityType.TARGETED_TEST
    assert form.feature_snapshot["selection_basis"] == (
        "independent_evidence_and_editorial_weightage"
    )
    assert form.feature_snapshot["target_revalidation"] == ("eligible_independent_weakness")
    reason_counts = {
        reason: sum(
            item.selection_metadata["selection_rationale"]["code"] == reason
            for item in form.form_items.all()
        )
        for reason in ("WEAK_CONCEPT_RETEST", "SURPRISE_COVERAGE")
    }
    assert reason_counts == {"WEAK_CONCEPT_RETEST": 3, "SURPRISE_COVERAGE": 5}


def test_concept_plan_activity_without_defensible_evidence_falls_back_to_neutral():
    environment = create_environment(total_questions=8, item_count=40, subject_count=2)
    learner = Learner.objects.create()
    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        starts_on=timezone.localdate(),
        ends_on=timezone.localdate() + timezone.timedelta(days=7),
        target_minutes_per_day=45,
        rationale="Legacy activity awaiting target revalidation.",
    )
    activity = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.TARGETED_TEST,
        subject=environment.subjects[0],
        concept=environment.concepts[0],
        expected_minutes=12,
        rationale="A stale weak-area claim must not pass provisioning.",
    )

    response = client_for(learner).post(reverse("next-action-provision"), {}, format="json")

    assert response.status_code == status.HTTP_201_CREATED
    activity.refresh_from_db()
    form = activity.test_form
    assert form is not None
    assert form.assembly_policy["target_concept_ids"] == []
    assert form.assembly_policy["weak_subject_ids"] == []
    assert form.feature_snapshot["target_revalidation"] == (
        "fallback_neutral_insufficient_evidence"
    )
    assert {
        item.selection_metadata["selection_rationale"]["code"] for item in form.form_items.all()
    } == {"ASSESSMENT_BLUEPRINT"}


def test_evidenced_concept_with_limited_exact_capacity_keeps_transfer_targeting():
    environment = create_environment(total_questions=8, item_count=8, subject_count=2)
    learner = Learner.objects.create()
    LearnerConceptState.objects.create(learner=learner, concept=environment.concepts[0])
    attempt_ids = [uuid4(), uuid4()]
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=environment.concepts[0],
                attempt_id_snapshot=attempt_ids[index % 2],
                is_correct=False,
                occurred_at=timezone.now(),
            )
            for index in range(3)
        ]
    )
    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        starts_on=timezone.localdate(),
        ends_on=timezone.localdate() + timezone.timedelta(days=7),
        target_minutes_per_day=45,
        rationale="Retest only when the fresh catalog can realize the request.",
    )
    activity = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.TARGETED_TEST,
        subject=environment.subjects[0],
        concept=environment.concepts[0],
        expected_minutes=12,
        rationale="Capacity-limited exact-concept fixture.",
    )

    response = client_for(learner).post(reverse("next-action-provision"), {}, format="json")

    assert response.status_code == status.HTTP_201_CREATED
    activity.refresh_from_db()
    form = activity.test_form
    assert form is not None
    assert form.assembly_policy["target_concept_ids"] == [str(environment.concepts[0].pk)]
    assert form.assembly_policy["weak_subject_ids"] == [str(environment.subjects[0].pk)]
    assert form.feature_snapshot["target_revalidation"] == "eligible_independent_weakness"
    assert form.feature_snapshot["target_capacity"] == {
        "status": "READY_EXACT_FOCUS",
        "is_sufficient": True,
        "requested_concept_ids": [str(environment.concepts[0].pk)],
        "question_count": 8,
        "target_focus_required": 3,
        "target_minimum_per_concept": 1,
        "fresh_target_item_count": 4,
        "fresh_transfer_item_count": 0,
        "fresh_sentinel_item_count": 4,
        "fresh_item_counts": {str(environment.concepts[0].pk): 4},
        "recurring_wrong_counts": {str(environment.concepts[0].pk): 0},
        "freshness_basis": "first_seen_item_versions",
    }
    assert {
        item.selection_metadata["selection_rationale"]["code"] for item in form.form_items.all()
    } == {"WEAK_CONCEPT_RETEST", "SURPRISE_COVERAGE"}


def test_explicit_sentinel_can_target_a_deprioritized_concept_without_generic_weak_claim():
    environment = create_environment(total_questions=4, item_count=20, subject_count=2)
    learner = Learner.objects.create()
    LearnerConceptState.objects.create(
        learner=learner,
        concept=environment.concepts[0],
        status=MasteryStatus.DEPRIORITIZED,
    )
    decision = StagnationDecision.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        subject=environment.subjects[0],
        concept=environment.concepts[0],
        action=StagnationAction.DEPRIORITIZE,
        days_observed=10,
        evidence_count=12,
        distinct_attempt_count=3,
        baseline_mastery=0.5,
        current_mastery=0.3,
        mastery_gain=-0.2,
        expected_questions=1,
        expected_marks=4,
        rationale="Keep this concept on sentinel-only coverage.",
    )
    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        starts_on=timezone.localdate(),
        ends_on=timezone.localdate() + timezone.timedelta(days=7),
        target_minutes_per_day=45,
        rationale="Sentinel-only plan.",
    )
    activity = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.SENTINEL_TEST,
        subject=environment.subjects[0],
        concept=environment.concepts[0],
        expected_minutes=8,
        rationale="Monitor a deprioritized concept without restoring intensive study.",
        metadata={"stagnation_decision_id": str(decision.pk)},
    )

    response = client_for(learner).post(reverse("next-action-provision"), {}, format="json")

    assert response.status_code == status.HTTP_201_CREATED
    activity.refresh_from_db()
    form = activity.test_form
    assert form is not None
    assert form.assembly_policy["target_concept_ids"] == [str(environment.concepts[0].pk)]
    assert form.feature_snapshot["target_revalidation"] == ("explicit_deprioritized_sentinel")
    target_reasons = {
        item.selection_metadata["selection_rationale"]["code"]
        for item in form.form_items.all()
        if item.selection_metadata["primary_concept_id"] == str(environment.concepts[0].pk)
    }
    assert target_reasons == {"DEPRIORITIZED_CONCEPT_SENTINEL"}


def test_stale_or_overridden_sentinel_falls_back_to_neutral_blueprint_coverage():
    environment = create_environment(total_questions=4, item_count=20, subject_count=2)
    learner = Learner.objects.create()
    decision = StagnationDecision.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        subject=environment.subjects[0],
        concept=environment.concepts[0],
        action=StagnationAction.DEPRIORITIZE,
        days_observed=10,
        evidence_count=12,
        distinct_attempt_count=3,
        baseline_mastery=0.5,
        current_mastery=0.3,
        mastery_gain=-0.2,
        expected_questions=1,
        expected_marks=4,
        rationale="This decision was overridden before provisioning.",
        user_overridden=True,
    )
    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        starts_on=timezone.localdate(),
        ends_on=timezone.localdate() + timezone.timedelta(days=7),
        target_minutes_per_day=45,
        rationale="Stale sentinel fixture.",
    )
    activity = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.SENTINEL_TEST,
        subject=environment.subjects[0],
        concept=environment.concepts[0],
        expected_minutes=8,
        rationale="A stale sentinel must be revalidated.",
        metadata={"stagnation_decision_id": str(decision.pk)},
    )

    response = client_for(learner).post(reverse("next-action-provision"), {}, format="json")

    assert response.status_code == status.HTTP_201_CREATED
    activity.refresh_from_db()
    form = activity.test_form
    assert form is not None
    assert form.assembly_policy["target_concept_ids"] == []
    assert form.feature_snapshot["target_revalidation"] == "fallback_neutral_stale_sentinel"
    assert {
        item.selection_metadata["selection_rationale"]["code"] for item in form.form_items.all()
    } == {"ASSESSMENT_BLUEPRINT"}


def test_due_mistake_next_action_uses_the_largest_available_exact_fresh_retest():
    environment = create_environment(total_questions=6, item_count=3, subject_count=1)
    learner = Learner.objects.create()
    plan = StudyPlan.objects.create(
        learner=learner,
        exam_cycle=environment.exam_cycle,
        starts_on=timezone.localdate(),
        ends_on=timezone.localdate() + timezone.timedelta(days=7),
        target_minutes_per_day=45,
        rationale="Retest the due mistake.",
    )
    activity = PlanActivity.objects.create(
        plan=plan,
        sequence=1,
        scheduled_for=timezone.now(),
        activity_type=ActivityType.DUE_REVIEW,
        subject=environment.subjects[0],
        concept=environment.concepts[0],
        expected_minutes=8,
        rationale="Use fresh items to check the earlier error.",
        metadata={"mistake_retest": True, "mistake_entry_ids": ["fixture-mistake"]},
    )

    response = client_for(learner).post(reverse("next-action-provision"), {}, format="json")

    assert response.status_code == status.HTTP_201_CREATED
    activity.refresh_from_db()
    form = activity.test_form
    assert form is not None
    assert form.total_items == 2
    assert form.assembly_policy["targeting_strategy"] == "exact_weakness_then_transfer_and_surprise"
    assert form.assembly_policy["realized_target_concept_count"] == 2
    assert {
        item.selection_metadata["selection_rationale"]["code"] for item in form.form_items.all()
    } == {"MISTAKE_RETEST"}


def test_next_action_content_failure_uses_a_structured_safe_error_envelope():
    create_environment(total_questions=8, item_count=10, subject_count=3)
    ItemVersion.objects.filter(status=ItemVersion.Status.OPERATIONAL).update(
        status=ItemVersion.Status.RETIRED,
        is_current=False,
    )
    learner = Learner.objects.create()
    client = client_for(learner)
    client.get(reverse("current-plan"))

    response = client.post(reverse("next-action-provision"), {}, format="json")

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert set(response.data) == {"error"}
    assert set(response.data["error"]) == {"status", "code", "detail"}
    assert set(response.data["error"]["detail"]) == {"detail"}
    assert "eligible operational item" in response.data["error"]["detail"]["detail"]


def test_abandoning_a_curated_assessment_advances_the_visible_plan():
    create_environment(total_questions=8, item_count=10, subject_count=3)
    learner = Learner.objects.create()
    client = client_for(learner)
    client.get(reverse("current-plan"))
    provisioned = client.post(reverse("next-action-provision"), {}, format="json")
    activity_id = provisioned.data["activity"]["id"]
    attempt_id = provisioned.data["attempt"]["id"]

    abandoned = client.post(
        reverse("assessments:assessment-abandon", args=[attempt_id]), {}, format="json"
    )

    assert abandoned.status_code == status.HTTP_200_OK
    assert process_assessment_outbox() == {"seen": 1, "processed": 1, "failed": 0}
    activity = PlanActivity.objects.get(id=activity_id)
    assert activity.status == ActivityStatus.SKIPPED
    assert activity.events.filter(event_type="ASSESSMENT_ABANDONED").exists()


def test_manual_regeneration_reuses_plan_while_a_curated_attempt_is_in_flight():
    create_environment(total_questions=8, item_count=10, subject_count=3)
    learner = Learner.objects.create()
    client = client_for(learner)
    original = client.get(reverse("current-plan")).data
    provisioned = client.post(reverse("next-action-provision"), {}, format="json")

    regenerated = client.post(reverse("current-plan"), {}, format="json")

    assert provisioned.status_code == status.HTTP_201_CREATED
    assert regenerated.status_code == status.HTTP_200_OK
    assert regenerated.data["id"] == original["id"]
    assert regenerated.data["activities"][0]["status"] == ActivityStatus.IN_PROGRESS
    assert StudyPlan.objects.filter(learner=learner, status=StudyPlanStatus.ACTIVE).count() == 1
    assert Attempt.objects.filter(
        learner=learner,
        test_form_id=provisioned.data["activity"]["test_form"],
        status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
    ).exists()


def test_weakness_order_and_progress_disclose_independent_measurement_denominators():
    environment = create_environment(total_questions=3, item_count=3, subject_count=3)
    learner = Learner.objects.create()
    first_state = LearnerConceptState.objects.create(
        learner=learner,
        concept=environment.concepts[0],
        beta_alpha=100,
        beta_beta=1,
        evidence_count=4,
    )
    second_state = LearnerConceptState.objects.create(
        learner=learner,
        concept=environment.concepts[1],
        beta_alpha=1,
        beta_beta=100,
        evidence_count=1,
    )
    assisted_only_state = LearnerConceptState.objects.create(
        learner=learner,
        concept=environment.concepts[2],
        beta_alpha=10,
        beta_beta=1,
        evidence_count=10,
    )
    weakness_attempt_ids = [uuid4(), uuid4()]
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=first_state.concept,
                attempt_id_snapshot=weakness_attempt_ids[index % 2],
                is_correct=False,
                occurred_at=timezone.now(),
            )
            for index in range(4)
        ]
        + [
            LearningEvidence(
                learner=learner,
                concept=second_state.concept,
                is_correct=True,
                occurred_at=timezone.now(),
            )
        ]
        + [
            LearningEvidence(
                learner=learner,
                concept=assisted_only_state.concept,
                is_correct=True,
                is_assisted=True,
                evidence_weight=0.25,
                occurred_at=timezone.now(),
            )
            for _ in range(10)
        ]
    )
    client = client_for(learner)

    weaknesses = client.get(reverse("weaknesses"))
    progress = client.get(reverse("progress"))

    assert weaknesses.status_code == status.HTTP_200_OK
    assert len(weaknesses.data) == 1
    assert weaknesses.data[0]["concept"] == environment.concepts[0].id
    assert weaknesses.data[0]["assisted_inclusive_mastery_mean"] > 0.9
    assert weaknesses.data[0]["measurement_basis"] == "valid_unassisted_attempted_answers"
    evidence = progress.data["evidence"]
    assert evidence["subject_count_measured"] == 2
    assert evidence["subject_count_total"] == 3
    assert evidence["concept_count_measured"] == 2
    assert evidence["concept_count_total"] == 3
    assert "unassisted" in evidence["measurement_disclosure"]
    assert all(row["total_concepts"] == 1 for row in evidence["subject_progress"])
    assert sum(row["mastery"] is None for row in evidence["subject_progress"]) == 1


def test_mistake_retest_is_learner_scoped_fresh_bounded_and_idempotently_provisioned(settings):
    settings.ASSESSMENT_GUEST_CREATION_COOLDOWN_SECONDS = 0
    environment = create_environment(total_questions=4, item_count=10, subject_count=1)
    owner = Learner.objects.create()
    source_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        mode=AssessmentForm.Mode.TARGETED,
        learner=owner,
        question_count=1,
    )
    source_attempt = create_attempt(learner=owner, test_form=source_form)
    start_attempt(attempt_id=source_attempt.pk, learner=owner)
    delivery = get_current_item(attempt_id=source_attempt.pk, learner=owner)
    complete_attempt(attempt_id=source_attempt.pk, learner=owner)
    mistake = MistakeEntry.objects.create(
        learner=owner,
        item_version=delivery.form_item.item_version,
        concept=environment.concepts[0],
        source_attempt_id=source_attempt.pk,
        error_pattern="KNOWLEDGE_GAP",
        status=MistakeStatus.RETEST_DUE,
        due_at=timezone.now(),
        last_seen_at=timezone.now(),
    )
    plan = generate_study_plan(owner, environment.exam_cycle)
    retest_url = reverse("mistake-retest-provision", args=[mistake.pk])

    intruder = Learner.objects.create()
    denied = client_for(intruder).post(retest_url, {}, format="json")
    assert denied.status_code == status.HTTP_404_NOT_FOUND
    assert Attempt.objects.filter(learner=intruder).count() == 0

    owner_client = client_for(owner)
    first = owner_client.post(retest_url, {}, format="json")
    second = owner_client.post(retest_url, {}, format="json")

    assert first.status_code == status.HTTP_201_CREATED
    assert second.status_code == status.HTTP_200_OK
    assert second.data["reused_provision"] is True
    assert second.data["attempt"]["id"] == first.data["attempt"]["id"]
    assert first.data["attempt"]["mode"] == AssessmentForm.Mode.TARGETED
    assert 1 <= first.data["retest"]["actual_question_count"] <= 4
    assert first.data["retest"]["maximum_question_count"] == 4
    assert first.data["retest"]["fresh_items_only"] is True
    assert first.data["retest"]["source_item_repeated"] is False
    assert first.data["retest"]["exact_concept_targeting"] is True
    assert first.data["retest"]["assisted"] is False
    assert first.data["retest"]["manual_mastery_override"] is False
    retest_attempt = Attempt.objects.get(pk=first.data["attempt"]["id"])
    assert not retest_attempt.test_form.form_items.filter(
        item_version=mistake.item_version
    ).exists()
    primary_concept_ids = {
        form_item.item_version.concept_links.get(role="PRIMARY").concept_id
        for form_item in retest_attempt.test_form.form_items.select_related("item_version")
    }
    assert primary_concept_ids == {mistake.concept_id}
    assert LearnerConceptState.objects.filter(learner=owner).count() == 0
    linked_activity = plan.activities.get(metadata__mistake_retest=True)
    linked_activity.refresh_from_db()
    assert linked_activity.status == ActivityStatus.IN_PROGRESS
    assert linked_activity.test_form_id == retest_attempt.test_form_id
    assert linked_activity.events.filter(event_type="MISTAKE_RETEST_PROVISIONED").exists()
