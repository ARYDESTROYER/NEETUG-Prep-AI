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
    start_attempt,
)
from assessments.tests.helpers import create_environment
from curriculum.models import ExamCycle, ExamFamily
from learning.models import (
    ActivityStatus,
    LearnerConceptState,
    LearningEvidence,
    MistakeEntry,
    MistakeStatus,
    PlanActivity,
    StagnationAction,
    StagnationDecision,
    StudyPlan,
    StudyPlanStatus,
)
from learning.services import generate_study_plan
from learning.tasks import process_assessment_outbox
from question_bank.models import ItemVersion

pytestmark = pytest.mark.django_db


def client_for(learner: Learner) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=learner)
    return client


def test_minimal_home_plan_progress_and_activity_lifecycle_api():
    environment = create_environment(total_questions=3, item_count=5, subject_count=3)
    learner = Learner.objects.create(daily_minutes=45)
    client = client_for(learner)

    plan_response = client.get(reverse("current-plan"))

    assert plan_response.status_code == status.HTTP_200_OK
    assert plan_response.data["status"] == StudyPlanStatus.ACTIVE
    assert plan_response.data["activities"][0]["activity_type"] == "PATHFINDER"
    plan = StudyPlan.objects.get(id=plan_response.data["id"])

    next_response = client.get(reverse("next-action"))
    assert next_response.status_code == status.HTTP_200_OK
    assert next_response.data["next"]["activity_type"] == "PATHFINDER"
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
    activity_url = reverse("activity-event", args=[activity.id])
    started = client.post(activity_url, {"event_type": "STARTED"}, format="json")
    assert started.status_code == status.HTTP_200_OK
    assert started.data["status"] == ActivityStatus.IN_PROGRESS
    completed = client.post(
        activity_url,
        {"event_type": "COMPLETED", "payload": {"source": "test"}},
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
        {"reason": "Not available now"},
        format="json",
    )
    assert skipped.status_code == status.HTTP_200_OK
    assert PlanActivity.objects.get(id=skipped.data["skipped"]).status == ActivityStatus.SKIPPED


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
        is_published=True,
    )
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

    environment.exam_cycle.is_current = False
    environment.exam_cycle.save(update_fields=["is_current", "updated_at"])
    new_start = timezone.now() + timezone.timedelta(days=60)
    new_cycle = ExamCycle.objects.create(
        exam_family=environment.exam_family,
        code=f"{environment.exam_cycle.code}-rollover",
        name="NEET-PG rollover test cycle",
        starts_at=new_start,
        ends_at=new_start + timezone.timedelta(hours=4),
        is_published=True,
    )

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


def test_next_action_content_failure_uses_a_structured_safe_error_envelope():
    create_environment(total_questions=8, item_count=10, subject_count=3)
    ItemVersion.objects.filter(status=ItemVersion.Status.OPERATIONAL).update(
        status=ItemVersion.Status.MEDICAL_REVIEW,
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
    assert "fresh operational items" in response.data["error"]["detail"]["detail"]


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
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=first_state.concept,
                is_correct=False,
                occurred_at=timezone.now(),
            )
            for _ in range(4)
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
    assert weaknesses.data[0]["concept"] == environment.concepts[0].id
    assert weaknesses.data[0]["mastery_mean"] < weaknesses.data[1]["mastery_mean"]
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


def test_mistake_retest_is_learner_scoped_fresh_bounded_and_idempotently_provisioned():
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
