from datetime import timedelta
from decimal import Decimal
from unittest.mock import PropertyMock, patch
from uuid import uuid4

import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from hypothesis import assume, given
from hypothesis import strategies as st

from accounts.models import Learner
from assessments.exceptions import (
    FormAssemblyError,
    IdempotencyConflict,
    InvalidAttemptState,
    SectionLocked,
)
from assessments.models import Attempt, AttemptAnswer, OutboxEvent, ResponseEvent
from assessments.models import TestForm as AssessmentForm
from assessments.services import (
    abandon_attempt,
    assemble_test_form,
    calculate_score,
    complete_attempt,
    complete_section,
    create_attempt,
    get_attempt_review,
    get_current_item,
    record_response,
    start_attempt,
)
from assessments.services.delivery import _score_attempt
from assessments.tests.helpers import create_environment, create_operational_items
from curriculum.models import Concept

pytestmark = pytest.mark.django_db


def _assembled_attempt(*, total_questions: int = 3):
    environment = create_environment(total_questions=total_questions)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=total_questions,
    )
    attempt = create_attempt(learner=learner, test_form=form)
    return environment, learner, form, attempt


def test_attempt_lock_targets_only_attempt_row_and_avoids_nullable_section_join():
    _environment, learner, _form, attempt = _assembled_attempt(total_questions=1)

    with (
        patch.object(
            Attempt.objects,
            "select_for_update",
            wraps=Attempt.objects.select_for_update,
        ) as lock_mock,
        CaptureQueriesContext(connection) as captured,
    ):
        start_attempt(attempt_id=attempt.pk, learner=learner)

    lock_mock.assert_called_once_with(of=("self",))
    attempt_selects = [
        query["sql"]
        for query in captured.captured_queries
        if 'FROM "assessments_attempt"' in query["sql"]
    ]
    assert attempt_selects
    assert all('LEFT OUTER JOIN "assessments_formsection"' not in sql for sql in attempt_selects)


def test_missing_active_section_deadline_fails_with_domain_error():
    _environment, learner, _form, attempt = _assembled_attempt(total_questions=1)
    start_attempt(attempt_id=attempt.pk, learner=learner)
    active_state = attempt.section_states.get()
    active_state.deadline_at = None

    with (
        patch(
            "assessments.services.delivery._ordered_section_states",
            return_value=[active_state],
        ),
        pytest.raises(InvalidAttemptState, match="missing its deadline"),
    ):
        get_current_item(attempt_id=attempt.pk, learner=learner)


def test_current_delivery_uses_the_exact_server_time_for_its_deadline_calculation():
    _environment, learner, form, attempt = _assembled_attempt(total_questions=1)
    started_at = timezone.now()
    current_time = started_at + timedelta(seconds=7, microseconds=321_000)
    start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)

    delivery = get_current_item(
        attempt_id=attempt.pk,
        learner=learner,
        now=current_time,
    )

    assert delivery.server_time == current_time
    assert delivery.section_state.deadline_at == started_at + timedelta(
        seconds=form.duration_seconds
    )
    assert delivery.remaining_seconds == int(
        (delivery.section_state.deadline_at - delivery.server_time).total_seconds()
    )


def test_scoring_rejects_missing_attempt_timing_metadata():
    _environment, learner, _form, attempt = _assembled_attempt(total_questions=1)
    start_attempt(attempt_id=attempt.pk, learner=learner)
    attempt.started_at = None
    attempt.completed_at = timezone.now()

    with pytest.raises(InvalidAttemptState, match="missing its timing metadata"):
        _score_attempt(attempt)


def test_answered_response_requires_a_selected_option_at_service_boundary():
    _environment, learner, form, attempt = _assembled_attempt(total_questions=1)
    start_attempt(attempt_id=attempt.pk, learner=learner)
    form_item = form.form_items.get()

    with pytest.raises(InvalidAttemptState, match="Select an option"):
        record_response(
            attempt_id=attempt.pk,
            learner=learner,
            item_version_id=form_item.item_version_id,
            selected_option_id=None,
            omitted=False,
            idempotency_key="missing-option",
        )


def test_answer_projection_validation_rejects_missing_selected_option_relation():
    _environment, learner, form, attempt = _assembled_attempt(total_questions=1)
    start_attempt(attempt_id=attempt.pk, learner=learner)
    answer = AttemptAnswer(
        attempt=attempt,
        attempt_section=attempt.section_states.get(),
        form_item=form.form_items.get(),
        state=AttemptAnswer.State.ANSWERED,
    )
    answer.selected_option_id = uuid4()

    with (
        patch.object(
            AttemptAnswer,
            "selected_option",
            new_callable=PropertyMock,
            return_value=None,
        ),
        pytest.raises(ValidationError, match="Option belongs to another item"),
    ):
        answer.clean()


def test_never_started_abandoned_form_does_not_consume_item_freshness():
    environment = create_environment(total_questions=8, subject_count=1, item_count=8)
    learner = Learner.objects.create()
    first_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=learner,
        question_count=8,
    )
    attempt = create_attempt(learner=learner, test_form=first_form)
    abandon_attempt(attempt_id=attempt.pk, learner=learner)

    second_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=learner,
        question_count=8,
    )

    first_ids = set(first_form.form_items.values_list("item_version_id", flat=True))
    second_ids = set(second_form.form_items.values_list("item_version_id", flat=True))
    assert second_ids == first_ids
    assert second_form.assembly_policy["freshness_basis"] == "first_seen_item_versions"


def test_shown_item_is_excluded_but_unseen_form_items_remain_reusable():
    environment = create_environment(total_questions=8, subject_count=1, item_count=9)
    learner = Learner.objects.create()
    first_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=learner,
        question_count=8,
    )
    attempt = create_attempt(learner=learner, test_form=first_form)
    start_attempt(attempt_id=attempt.pk, learner=learner)
    shown_item_id = get_current_item(
        attempt_id=attempt.pk,
        learner=learner,
    ).form_item.item_version_id
    abandon_attempt(attempt_id=attempt.pk, learner=learner)

    second_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=learner,
        question_count=8,
    )

    second_ids = set(second_form.form_items.values_list("item_version_id", flat=True))
    assert shown_item_id not in second_ids
    assert len(second_ids) == 8


def test_scoring_exactly_handles_correct_wrong_and_omitted_and_emits_outbox():
    _environment, learner, form, attempt = _assembled_attempt(total_questions=3)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)
    assert (
        start_attempt(
            attempt_id=attempt.pk,
            learner=learner,
            now=started_at + timedelta(seconds=1),
        ).status
        == "ACTIVE"
    )
    form_items = list(
        form.form_items.select_related("item_version").prefetch_related("item_version__options")
    )
    correct = form_items[0].item_version.options.get(is_correct=True)
    wrong = form_items[1].item_version.options.filter(is_correct=False).first()
    record_response(
        attempt_id=attempt.pk,
        learner=learner,
        item_version_id=form_items[0].item_version_id,
        selected_option_id=correct.pk,
        idempotency_key="correct-answer",
        latency_ms=50_000,
        confidence=5,
        now=started_at + timedelta(seconds=10),
    )
    record_response(
        attempt_id=attempt.pk,
        learner=learner,
        item_version_id=form_items[1].item_version_id,
        selected_option_id=wrong.pk,
        idempotency_key="wrong-answer",
        latency_ms=80_000,
        confidence=2,
        now=started_at + timedelta(seconds=20),
    )
    record_response(
        attempt_id=attempt.pk,
        learner=learner,
        item_version_id=form_items[2].item_version_id,
        omitted=True,
        idempotency_key="omitted-answer",
        latency_ms=10_000,
        review_flag=True,
        now=started_at + timedelta(seconds=25),
    )

    result = complete_attempt(
        attempt_id=attempt.pk,
        learner=learner,
        now=started_at + timedelta(seconds=30),
    )

    assert result.score == Decimal("3.00")
    assert result.maximum_score == Decimal("12.00")
    assert (result.correct_count, result.incorrect_count, result.omitted_count) == (1, 1, 1)
    assert result.negative_marks == Decimal("1.00")
    assert sum(subject["total"] for subject in result.summary["subjects"]) == 3
    assert sum(concept["total"] for concept in result.summary["concepts"]) == 3
    assert result.summary["pacing"]["total_time_ms"] == 0
    assert AttemptAnswer.objects.filter(attempt=attempt, is_correct=True).count() == 1
    assert AttemptAnswer.objects.filter(attempt=attempt, is_correct=False).count() == 1
    assert AttemptAnswer.objects.filter(attempt=attempt).count() == 3

    outbox = OutboxEvent.objects.get(deduplication_key=f"assessment.attempt.completed:{attempt.pk}")
    assert outbox.topic == "assessment.attempt.completed"
    assert outbox.payload["result_id"] == str(result.pk)
    assert complete_attempt(attempt_id=attempt.pk, learner=learner).pk == result.pk
    assert OutboxEvent.objects.filter(topic="assessment.attempt.completed").count() == 1
    result.score = Decimal("999")
    with pytest.raises(ValidationError, match="immutable"):
        result.save()
    with pytest.raises(ValidationError, match="immutable"):
        result.delete()

    review = get_attempt_review(attempt_id=attempt.pk, learner=learner)
    assert len(review) == 3
    assert {item["outcome"] for item in review} == {"CORRECT", "INCORRECT", "OMITTED"}
    assert all(item["correct_option_id"] for item in review)
    assert all(item["explanation"] and item["source_citation"] for item in review)
    completed_retry = start_attempt(attempt_id=attempt.pk, learner=learner)
    assert completed_retry.pk == attempt.pk
    assert completed_retry.status == Attempt.Status.COMPLETED
    assert completed_retry.completed_at == result.attempt.completed_at


def test_response_idempotency_is_stable_and_rejects_key_reuse_with_new_payload():
    _environment, learner, form, attempt = _assembled_attempt(total_questions=1)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)
    form_item = form.form_items.select_related("item_version").get()
    options = list(form_item.item_version.options.all())
    first = record_response(
        attempt_id=attempt.pk,
        learner=learner,
        item_version_id=form_item.item_version_id,
        selected_option_id=options[0].pk,
        idempotency_key="stable-key",
        review_flag=True,
        now=started_at + timedelta(seconds=5),
    )
    retry = record_response(
        attempt_id=attempt.pk,
        learner=learner,
        item_version_id=form_item.item_version_id,
        selected_option_id=options[0].pk,
        idempotency_key="stable-key",
        review_flag=True,
        now=started_at + timedelta(minutes=5),
    )
    assert retry.pk == first.pk
    assert ResponseEvent.objects.filter(attempt=attempt).count() == 1
    with pytest.raises(ValidationError, match="append-only"):
        first.save()
    with pytest.raises(ValidationError, match="append-only"):
        first.delete()

    with pytest.raises(IdempotencyConflict):
        record_response(
            attempt_id=attempt.pk,
            learner=learner,
            item_version_id=form_item.item_version_id,
            selected_option_id=options[1].pk,
            idempotency_key="stable-key",
            review_flag=True,
        )


def test_late_write_is_rejected_after_server_section_lock():
    _environment, learner, form, attempt = _assembled_attempt(total_questions=1)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)
    form_item = form.form_items.select_related("item_version").get()
    option = form_item.item_version.options.get(is_correct=True)
    with pytest.raises(SectionLocked):
        record_response(
            attempt_id=attempt.pk,
            learner=learner,
            item_version_id=form_item.item_version_id,
            selected_option_id=option.pk,
            idempotency_key="too-late",
            now=started_at + timedelta(seconds=form.duration_seconds + 1),
        )
    assert not ResponseEvent.objects.filter(attempt=attempt).exists()


def test_full_mock_obeys_five_by_thirty_six_authentic_shape():
    environment = create_environment(
        total_questions=180,
        section_counts=[36, 36, 36, 36, 36],
        section_minutes=[42, 42, 42, 42, 42],
        subject_count=3,
        item_count=180,
    )
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.FULL_MOCK,
        learner=learner,
    )
    assert form.total_items == 180
    assert form.duration_seconds == 210 * 60
    assert form.form_items.count() == 180
    assert list(form.sections.values_list("item_count", "duration_seconds")) == [
        (36, 42 * 60),
        (36, 42 * 60),
        (36, 42 * 60),
        (36, 42 * 60),
        (36, 42 * 60),
    ]
    assert form.blueprint_snapshot["authentic_neet_pg_2026_shape"] is True
    assert all(len(item.frozen_option_order) == 4 for item in form.form_items.all())


def test_full_mock_rejects_early_advance_and_completion_but_locks_by_deadline():
    environment = create_environment(
        total_questions=2,
        section_counts=[1, 1],
        section_minutes=[1, 1],
        subject_count=1,
    )
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.FULL_MOCK,
        learner=learner,
    )
    attempt = create_attempt(learner=learner, test_form=form)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)
    first_section = form.sections.order_by("position").first()

    with pytest.raises(InvalidAttemptState, match="cannot be advanced early"):
        complete_section(
            attempt_id=attempt.pk,
            learner=learner,
            section_id=first_section.pk,
            now=started_at + timedelta(seconds=30),
        )
    with pytest.raises(InvalidAttemptState, match="every timed section"):
        complete_attempt(
            attempt_id=attempt.pk,
            learner=learner,
            now=started_at + timedelta(seconds=30),
        )

    result = complete_attempt(
        attempt_id=attempt.pk,
        learner=learner,
        now=started_at + timedelta(seconds=121),
    )
    assert result.omitted_count == 2
    assert attempt.answers.filter(state=AttemptAnswer.State.OMITTED).count() == 2
    assert attempt.section_states.filter(status="LOCKED").count() == 2


def test_targeted_assembly_reserves_most_items_for_weak_subject_and_keeps_sentinels():
    environment = create_environment(
        total_questions=20,
        subject_count=2,
        item_count=40,
    )
    learner = Learner.objects.create()
    weak_subject = environment.subjects[0]
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        learner=learner,
        question_count=10,
        weak_subject_ids=[weak_subject.pk],
    )
    subject_ids = [item.selection_metadata["subject_id"] for item in form.form_items.all()]
    assert subject_ids.count(str(weak_subject.pk)) >= 7
    assert any(subject_id != str(weak_subject.pk) for subject_id in subject_ids)


def test_targeted_concept_assembly_contains_only_requested_primary_concept():
    environment = create_environment(total_questions=3, subject_count=1, item_count=3)
    learner = Learner.objects.create()
    target_concept = Concept.objects.create(
        topic=environment.concepts[0].topic,
        code=f"target-{uuid4().hex}",
        name="Exact mistake retest concept",
    )
    create_operational_items(concepts=[target_concept], count=3)

    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        learner=learner,
        question_count=3,
        weak_subject_ids=[environment.subjects[0].pk],
        target_concept_ids=[target_concept.pk],
    )

    primary_concept_ids = {
        item.item_version.concept_links.get(role="PRIMARY").concept_id
        for item in form.form_items.select_related("item_version")
    }
    assert primary_concept_ids == {target_concept.pk}
    assert form.assembly_policy["target_concept_ids"] == [str(target_concept.pk)]
    assert {item.selection_metadata["primary_concept_id"] for item in form.form_items.all()} == {
        str(target_concept.pk)
    }


def test_targeted_concept_assembly_fails_closed_when_fresh_pool_is_insufficient():
    environment = create_environment(total_questions=2, subject_count=1, item_count=2)
    learner = Learner.objects.create()
    concept = environment.concepts[0]
    assembly_kwargs = {
        "exam_cycle": environment.exam_cycle,
        "blueprint": environment.blueprint,
        "weightage_profile": environment.weightage_profile,
        "mode": AssessmentForm.Mode.TARGETED,
        "learner": learner,
        "question_count": 2,
        "weak_subject_ids": [environment.subjects[0].pk],
        "target_concept_ids": [concept.pk],
    }
    first_form = assemble_test_form(**assembly_kwargs)
    attempt = create_attempt(learner=learner, test_form=first_form)
    start_attempt(attempt_id=attempt.pk, learner=learner)
    get_current_item(attempt_id=attempt.pk, learner=learner)
    abandon_attempt(attempt_id=attempt.pk, learner=learner)

    with pytest.raises(FormAssemblyError, match="Only 1 fresh operational items"):
        assemble_test_form(**assembly_kwargs)


def test_target_concept_assembly_validates_mode_scope_and_bounds():
    environment = create_environment(total_questions=2, subject_count=2, item_count=2)
    target_concept = environment.concepts[0]
    common_kwargs = {
        "exam_cycle": environment.exam_cycle,
        "blueprint": environment.blueprint,
        "weightage_profile": environment.weightage_profile,
        "question_count": 1,
        "weak_subject_ids": [environment.subjects[0].pk],
    }

    with pytest.raises(FormAssemblyError, match="only be used for targeted forms"):
        assemble_test_form(
            **common_kwargs,
            mode=AssessmentForm.Mode.MIXED,
            target_concept_ids=[target_concept.pk],
        )
    with pytest.raises(FormAssemblyError, match="At most 50"):
        assemble_test_form(
            **common_kwargs,
            mode=AssessmentForm.Mode.TARGETED,
            target_concept_ids=[target_concept.pk] * 51,
        )
    with pytest.raises(FormAssemblyError, match="valid UUIDs"):
        assemble_test_form(
            **common_kwargs,
            mode=AssessmentForm.Mode.TARGETED,
            target_concept_ids=["not-a-uuid"],
        )


def test_target_concepts_must_be_current_and_within_exam_family_weak_subjects():
    environment = create_environment(total_questions=2, subject_count=2, item_count=2)
    other_environment = create_environment(total_questions=1, subject_count=1, item_count=1)
    common_kwargs = {
        "exam_cycle": environment.exam_cycle,
        "blueprint": environment.blueprint,
        "weightage_profile": environment.weightage_profile,
        "mode": AssessmentForm.Mode.TARGETED,
        "question_count": 1,
    }

    with pytest.raises(FormAssemblyError, match="fall within the selected weak subjects"):
        assemble_test_form(
            **common_kwargs,
            weak_subject_ids=[environment.subjects[0].pk],
            target_concept_ids=[environment.concepts[1].pk],
        )
    with pytest.raises(FormAssemblyError, match="weak subjects must be current"):
        assemble_test_form(
            **common_kwargs,
            weak_subject_ids=[other_environment.subjects[0].pk],
            target_concept_ids=[other_environment.concepts[0].pk],
        )

    stale_concept = environment.concepts[0]
    stale_concept.is_current = False
    stale_concept.save(update_fields=("is_current", "updated_at"))
    with pytest.raises(FormAssemblyError, match="Target concepts must be current"):
        assemble_test_form(
            **common_kwargs,
            weak_subject_ids=[environment.subjects[0].pk],
            target_concept_ids=[stale_concept.pk],
        )


def test_published_form_and_membership_are_immutable():
    _environment, _learner, form, _attempt = _assembled_attempt(total_questions=1)
    form.title = "Mutated title"
    with pytest.raises(ValidationError, match="immutable"):
        form.save()
    form_item = form.form_items.first()
    form_item.global_position = 2
    with pytest.raises(ValidationError, match="immutable"):
        form_item.save()


def test_assembly_rejects_unpublished_or_incoherent_configuration_and_short_pool():
    environment = create_environment(total_questions=3, item_count=3)
    learner = Learner.objects.create()

    environment.scoring_policy.is_published = False
    environment.scoring_policy.save(update_fields=("is_published", "updated_at"))
    with pytest.raises(FormAssemblyError, match="scoring policy"):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=environment.blueprint,
            mode=AssessmentForm.Mode.MIXED,
            learner=learner,
            question_count=1,
        )
    environment.scoring_policy.is_published = True
    environment.scoring_policy.save(update_fields=("is_published", "updated_at"))

    environment.weightage_profile.is_published = False
    environment.weightage_profile.save(update_fields=("is_published", "updated_at"))
    with pytest.raises(FormAssemblyError, match="weightage profiles"):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=environment.blueprint,
            weightage_profile=environment.weightage_profile,
            mode=AssessmentForm.Mode.MIXED,
            learner=learner,
            question_count=1,
        )
    environment.weightage_profile.is_published = True
    environment.weightage_profile.save(update_fields=("is_published", "updated_at"))

    with pytest.raises(FormAssemblyError, match="fresh operational items"):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=environment.blueprint,
            weightage_profile=environment.weightage_profile,
            mode=AssessmentForm.Mode.MIXED,
            learner=learner,
            question_count=4,
        )
    with pytest.raises(FormAssemblyError, match="exact question count"):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=environment.blueprint,
            weightage_profile=environment.weightage_profile,
            mode=AssessmentForm.Mode.FULL_MOCK,
            learner=learner,
            question_count=2,
        )
    with pytest.raises(FormAssemblyError, match="valid UUIDs"):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=environment.blueprint,
            weightage_profile=environment.weightage_profile,
            mode=AssessmentForm.Mode.MIXED,
            learner=learner,
            question_count=1,
            weak_subject_ids=["not-a-uuid"],
        )


@given(
    correct=st.integers(min_value=0, max_value=180),
    incorrect=st.integers(min_value=0, max_value=180),
)
def test_neet_scoring_property_is_bounded(correct: int, incorrect: int):
    assume(correct + incorrect <= 180)
    omitted = 180 - correct - incorrect
    score = calculate_score(
        correct=correct,
        incorrect=incorrect,
        omitted=omitted,
        marks_correct=Decimal("4"),
        marks_incorrect=Decimal("-1"),
        marks_unanswered=Decimal("0"),
    )
    assert Decimal("-180") <= score <= Decimal("720")
    assert score == Decimal(4 * correct - incorrect)


def test_score_counts_cannot_be_negative():
    with pytest.raises(ValueError, match="cannot be negative"):
        calculate_score(
            correct=-1,
            incorrect=0,
            omitted=1,
            marks_correct=Decimal("4"),
            marks_incorrect=Decimal("-1"),
            marks_unanswered=Decimal("0"),
        )
