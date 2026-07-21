from datetime import timedelta
from decimal import Decimal
from unittest.mock import PropertyMock, patch
from uuid import UUID, uuid4

import pytest
from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from hypothesis import assume, given
from hypothesis import strategies as st

from accounts.models import Learner
from assessments.citations import learner_citation_display, learner_evidence_citation_display
from assessments.exceptions import (
    AssessmentNotFound,
    FormAssemblyError,
    FullMockFreshnessError,
    IdempotencyConflict,
    InvalidAttemptState,
    ResponseMutationLimitReached,
    SectionLocked,
)
from assessments.item_context import (
    SelectionReason,
    build_source_snapshot,
    learner_selection_rationale,
    learner_source_display,
)
from assessments.limits import lock_and_check_assessment_creation
from assessments.models import (
    Attempt,
    AttemptAnswer,
    FormItem,
    FormSection,
    OutboxEvent,
    ResponseEvent,
)
from assessments.models import TestForm as AssessmentForm
from assessments.opaque_tokens import question_token
from assessments.services import (
    abandon_attempt,
    assemble_test_form,
    calculate_score,
    complete_attempt,
    complete_section,
    create_attempt,
    get_attempt_review,
    get_current_item,
    open_question_thread,
    record_response,
    start_attempt,
)
from assessments.services.assembly import _valid_item
from assessments.services.delivery import _score_attempt
from assessments.tests.helpers import create_environment, create_operational_items
from curriculum.models import (
    BlueprintSection,
    Concept,
    Domain,
    ExamBlueprint,
    ScoringPolicy,
    Topic,
    WeightageProfile,
)
from question_bank.models import ItemConcept, ItemVersion

pytestmark = pytest.mark.django_db


def test_assembly_item_gate_requires_complete_answer_and_option_reasoning():
    create_environment(total_questions=1, subject_count=1, item_count=1)
    item = (
        ItemVersion.objects.operational()
        .prefetch_related("options", "concept_links__concept__topic__subject")
        .get(item__external_id__startswith="item-")
    )
    options = list(item.options.all())

    assert _valid_item(item) is True

    original_explanation = item.explanation
    item.explanation = " "
    assert _valid_item(item) is False
    item.explanation = original_explanation

    original_rationale = options[0].rationale
    options[0].rationale = " "
    assert _valid_item(item) is False
    options[0].rationale = original_rationale

    original_text = options[1].text
    options[1].text = options[0].text.upper()
    assert _valid_item(item) is False
    options[1].text = original_text

    options[0].is_correct = False
    assert _valid_item(item) is False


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


def _record_form_as_seen(
    *,
    learner: Learner,
    form: AssessmentForm,
    is_correct: bool | None = None,
) -> Attempt:
    attempt = create_attempt(learner=learner, test_form=form)
    start_attempt(attempt_id=attempt.pk, learner=learner)
    section_states = {
        state.section_id: state for state in attempt.section_states.select_related("section")
    }
    shown_at = timezone.now()
    AttemptAnswer.objects.bulk_create(
        [
            AttemptAnswer(
                attempt=attempt,
                attempt_section=section_states[form_item.section_id],
                form_item=form_item,
                first_seen_at=shown_at,
                is_correct=is_correct,
            )
            for form_item in form.form_items.select_related("section")
        ]
    )
    abandon_attempt(attempt_id=attempt.pk, learner=learner)
    return attempt


@pytest.mark.postgresql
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


def test_question_thread_locks_completed_attempt_before_governed_content():
    environment, learner, form, attempt = _assembled_attempt(total_questions=1)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)
    complete_attempt(
        attempt_id=attempt.pk,
        learner=learner,
        now=started_at + timedelta(seconds=5),
    )
    item_version = environment.items[0]

    with patch.object(
        Attempt.objects,
        "select_for_update",
        wraps=Attempt.objects.select_for_update,
    ) as lock_mock:
        thread = open_question_thread(
            attempt_id=attempt.pk,
            learner=learner,
            item_version_id=item_version.pk,
        )

    lock_mock.assert_called_once_with(of=("self",))
    assert thread.attempt_id == attempt.pk
    assert thread.form_item.test_form_id == form.pk


def test_creation_guard_reports_in_flight_attempt_while_holding_learner_lock():
    _environment, learner, _form, attempt = _assembled_attempt(total_questions=1)

    with (
        transaction.atomic(),
        patch.object(
            Learner.objects,
            "select_for_update",
            wraps=Learner.objects.select_for_update,
        ) as learner_lock,
    ):
        locked_learner, existing, in_flight = lock_and_check_assessment_creation(
            learner=learner,
            mode=AssessmentForm.Mode.PATHFINDER,
        )

    learner_lock.assert_called_once_with()
    assert locked_learner.pk == learner.pk
    assert existing is None
    assert in_flight == attempt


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


def test_full_mock_navigation_preserves_answer_flag_and_unanswered_state():
    environment = create_environment(
        total_questions=5,
        section_counts=[3, 2],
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
    first_section_items = list(
        form.form_items.filter(section__position=1)
        .select_related("item_version")
        .order_by("position")
    )

    third = get_current_item(
        attempt_id=attempt.pk,
        learner=learner,
        position=3,
        now=started_at + timedelta(seconds=1),
    )
    assert third.form_item == first_section_items[2]
    selected_option = third.form_item.item_version.options.order_by("position").first()
    assert selected_option is not None
    record_response(
        attempt_id=attempt.pk,
        learner=learner,
        item_version_id=third.form_item.item_version_id,
        selected_option_id=selected_option.pk,
        review_flag=True,
        idempotency_key="navigation-flagged-answer",
        now=started_at + timedelta(seconds=2),
    )
    record_response(
        attempt_id=attempt.pk,
        learner=learner,
        item_version_id=first_section_items[0].item_version_id,
        omitted=True,
        idempotency_key="navigation-omitted-answer",
        now=started_at + timedelta(seconds=3),
    )

    second = get_current_item(
        attempt_id=attempt.pk,
        learner=learner,
        position=2,
        now=started_at + timedelta(seconds=4),
    )
    assert second.form_item == first_section_items[1]
    assert second.answer.state == AttemptAnswer.State.UNANSWERED
    assert second.answered_count == 2
    assert [entry.state for entry in second.navigation] == [
        AttemptAnswer.State.OMITTED,
        AttemptAnswer.State.UNANSWERED,
        AttemptAnswer.State.ANSWERED,
    ]
    assert [entry.review_flag for entry in second.navigation] == [False, False, True]

    flagged = get_current_item(
        attempt_id=attempt.pk,
        learner=learner,
        question_token=question_token(
            attempt_id=attempt.pk,
            form_item_id=first_section_items[2].pk,
        ),
        now=started_at + timedelta(seconds=5),
    )
    assert flagged.form_item == first_section_items[2]
    assert flagged.answer.state == AttemptAnswer.State.ANSWERED
    assert flagged.answer.review_flag is True
    assert flagged.answer.selected_option_id == selected_option.pk


def test_full_mock_navigation_cannot_open_future_or_expired_sections():
    environment = create_environment(
        total_questions=4,
        section_counts=[2, 2],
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
    first_item = form.form_items.get(section__position=1, position=1)
    future_item = form.form_items.get(section__position=2, position=1)
    first_token = question_token(attempt_id=attempt.pk, form_item_id=first_item.pk)
    future_token = question_token(attempt_id=attempt.pk, form_item_id=future_item.pk)

    with pytest.raises(InvalidAttemptState, match="not both"):
        get_current_item(
            attempt_id=attempt.pk,
            learner=learner,
            question_token=first_token,
            position=1,
            now=started_at + timedelta(seconds=20),
        )
    with pytest.raises(AssessmentNotFound, match="Question not found"):
        get_current_item(
            attempt_id=attempt.pk,
            learner=learner,
            position=0,
            now=started_at + timedelta(seconds=20),
        )
    with pytest.raises(AssessmentNotFound, match="Question not found"):
        get_current_item(
            attempt_id=attempt.pk,
            learner=learner,
            position=99,
            now=started_at + timedelta(seconds=20),
        )
    with pytest.raises(SectionLocked, match="active section"):
        get_current_item(
            attempt_id=attempt.pk,
            learner=learner,
            question_token=future_token,
            now=started_at + timedelta(seconds=30),
        )
    with pytest.raises(SectionLocked, match="active section"):
        get_current_item(
            attempt_id=attempt.pk,
            learner=learner,
            question_token=first_token,
            now=started_at + timedelta(seconds=61),
        )

    current = get_current_item(
        attempt_id=attempt.pk,
        learner=learner,
        position=1,
        now=started_at + timedelta(seconds=61),
    )
    assert current.form_item == future_item
    assert current.section_state.section.position == 2
    with pytest.raises(SectionLocked, match="No section"):
        get_current_item(
            attempt_id=attempt.pk,
            learner=learner,
            position=1,
            now=started_at + timedelta(seconds=121),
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


def test_item_freshness_is_independent_for_two_learners():
    environment = create_environment(total_questions=8, subject_count=1, item_count=8)
    first_learner = Learner.objects.create()
    second_learner = Learner.objects.create()
    first_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=first_learner,
        question_count=8,
    )
    _record_form_as_seen(learner=first_learner, form=first_form)

    second_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.PATHFINDER,
        learner=second_learner,
        question_count=8,
    )

    assert set(second_form.form_items.values_list("item_version_id", flat=True)) == set(
        first_form.form_items.values_list("item_version_id", flat=True)
    )
    assert second_form.assembly_policy["fresh_items_only"] is True
    assert second_form.assembly_policy["contains_exposed_items"] is False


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
    assert all(item["correct_option_token"] for item in review)
    assert all(item["explanation"] and item["source_citation"] for item in review)
    assert all(item["evidence_citations"] == [] for item in review)
    assert all(item["question_style"] == ItemVersion.QuestionStyle.DIRECT for item in review)
    assert all(
        item["cognitive_level"] == ItemVersion.CognitiveLevel.UNDERSTANDING for item in review
    )
    assert all(item["primary_concept"]["topic"]["code"] for item in review)
    assert all(item["primary_concept"]["domain"] is None for item in review)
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


def test_response_history_cap_allows_normal_changes_and_preserves_last_idempotent_retry(settings):
    settings.ASSESSMENT_RESPONSE_EVENTS_PER_ITEM_LIMIT = 3
    _environment, learner, form, attempt = _assembled_attempt(total_questions=1)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)
    form_item = form.form_items.select_related("item_version").get()
    options = list(form_item.item_version.options.order_by("position"))
    events = []
    for index, option in enumerate((options[0], options[1], options[0]), start=1):
        events.append(
            record_response(
                attempt_id=attempt.pk,
                learner=learner,
                item_version_id=form_item.item_version_id,
                selected_option_id=option.pk,
                idempotency_key=f"bounded-change-{index}",
                now=started_at + timedelta(seconds=5 + index),
            )
        )

    with pytest.raises(ResponseMutationLimitReached, match="response-change limit"):
        record_response(
            attempt_id=attempt.pk,
            learner=learner,
            item_version_id=form_item.item_version_id,
            selected_option_id=options[1].pk,
            idempotency_key="bounded-change-4",
            now=started_at + timedelta(seconds=10),
        )
    retry = record_response(
        attempt_id=attempt.pk,
        learner=learner,
        item_version_id=form_item.item_version_id,
        selected_option_id=options[0].pk,
        idempotency_key="bounded-change-3",
        now=started_at + timedelta(seconds=20),
    )

    assert retry.pk == events[-1].pk
    assert ResponseEvent.objects.filter(attempt=attempt, form_item=form_item).count() == 3
    answer = AttemptAnswer.objects.get(attempt=attempt, form_item=form_item)
    assert answer.answer_change_count == 2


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


def test_full_mock_realizes_every_frozen_subject_allocation_exactly():
    environment = create_environment(
        total_questions=10,
        subject_count=2,
        item_count=20,
        subject_expected_questions=[7, 3],
        minimum_coverage_questions=3,
    )

    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.FULL_MOCK,
    )

    realized = form.assembly_policy["realized_subject_counts"]
    assert realized == {
        str(environment.subjects[0].pk): 7,
        str(environment.subjects[1].pk): 3,
    }


def test_full_mock_maximizes_distinct_primary_concepts_before_using_parallel_items():
    environment = create_environment(
        total_questions=4,
        subject_count=1,
        item_count=4,
    )
    topic = environment.concepts[0].topic
    parallel_concepts = [
        Concept.objects.create(
            topic=topic,
            code=f"parallel-full-mock-{index}-{uuid4().hex}",
            name=f"Parallel full-mock target {index}",
        )
        for index in range(1, 4)
    ]
    create_operational_items(concepts=parallel_concepts, count=6)

    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.FULL_MOCK,
    )

    selected_concepts = {
        form_item.item_version.concept_links.get(role=ItemConcept.Role.PRIMARY).concept_id
        for form_item in form.form_items.select_related("item_version")
    }
    assert selected_concepts == {
        environment.concepts[0].pk,
        *(concept.pk for concept in parallel_concepts),
    }


def test_full_mock_fresh_pool_requires_one_distinct_primary_concept_per_quota_slot():
    environment = create_environment(
        total_questions=4,
        subject_count=1,
        item_count=0,
    )
    topic = environment.concepts[0].topic
    parallel_concepts = [
        Concept.objects.create(
            topic=topic,
            code=f"fresh-full-mock-target-{index}-{uuid4().hex}",
            name=f"Fresh full-mock target {index}",
        )
        for index in range(1, 4)
    ]
    all_concepts = [environment.concepts[0], *parallel_concepts]
    create_operational_items(concepts=all_concepts, count=8)
    learner = Learner.objects.create()

    exhausted_concept = environment.concepts[0]
    targeted_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        learner=None,
        question_count=2,
        weak_subject_ids=[environment.subjects[0].pk],
        target_concept_ids=[exhausted_concept.pk],
        feature_snapshot={"mistake_retest": True},
    )
    attempt = create_attempt(learner=learner, test_form=targeted_form)
    start_attempt(attempt_id=attempt.pk, learner=learner)
    section_states = {
        state.section_id: state for state in attempt.section_states.select_related("section")
    }
    shown_at = timezone.now()
    AttemptAnswer.objects.bulk_create(
        [
            AttemptAnswer(
                attempt=attempt,
                attempt_section=section_states[form_item.section_id],
                form_item=form_item,
                first_seen_at=shown_at,
            )
            for form_item in targeted_form.form_items.select_related("section")
        ]
    )
    abandon_attempt(attempt_id=attempt.pk, learner=learner)

    with pytest.raises(FullMockFreshnessError, match="3 distinct primary concepts"):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=environment.blueprint,
            weightage_profile=environment.weightage_profile,
            mode=AssessmentForm.Mode.FULL_MOCK,
            learner=learner,
        )

    disclosed_reuse_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.FULL_MOCK,
        learner=None,
    )
    assert (
        disclosed_reuse_form.form_items.values("item_version__concept_links__concept_id")
        .distinct()
        .count()
        == 4
    )


def test_full_mock_fails_closed_without_a_published_weightage_profile():
    environment = create_environment(total_questions=4, subject_count=1, item_count=4)
    environment.weightage_profile.is_published = False
    environment.weightage_profile.save_base(update_fields=("is_published", "updated_at"))

    with pytest.raises(
        FormAssemblyError,
        match="requires a current published weightage profile",
    ):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=environment.blueprint,
            weightage_profile=None,
            mode=AssessmentForm.Mode.FULL_MOCK,
        )


def test_full_mock_fails_closed_when_a_subject_minimum_floor_is_impossible():
    environment = create_environment(
        total_questions=10,
        subject_count=2,
        item_count=10,
        minimum_coverage_questions=3,
    )
    first_subject_item_ids = list(
        ItemConcept.objects.filter(
            role=ItemConcept.Role.PRIMARY,
            concept__topic__subject=environment.subjects[0],
        ).values_list("version_id", flat=True)
    )
    ItemVersion.objects.filter(pk__in=first_subject_item_ids[:4]).update(
        status=ItemVersion.Status.RETIRED,
        is_current=False,
    )
    create_operational_items(concepts=[environment.concepts[1]], count=4)

    with pytest.raises(
        FormAssemblyError,
        match="subject minimum-coverage floors",
    ):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=environment.blueprint,
            weightage_profile=environment.weightage_profile,
            mode=AssessmentForm.Mode.FULL_MOCK,
        )

    assert not AssessmentForm.objects.exists()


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
    for form_item in form.form_items.all():
        metadata = form_item.selection_metadata
        rationale = metadata["selection_rationale"]
        if metadata["subject_id"] == str(weak_subject.pk):
            assert rationale["code"] == SelectionReason.WEAK_SUBJECT_FOCUS
        else:
            assert rationale["code"] == SelectionReason.SENTINEL_COVERAGE
        assert rationale["weightage"]["expected_questions"] >= 1
        assert rationale["weightage"]["total_questions"] == 20
        assert rationale["weightage"]["is_official"] is False
        assert "not an official NBEMS allocation" in rationale["weightage"]["basis_label"]
        assert metadata["source_snapshot"] == {
            "kind": "ORIGINAL_MOCK",
            "label": "Original mock question",
            "title": "Original clinician-authored fixture source",
            "publisher": None,
            "publication_year": None,
            "official_exam_question": False,
        }


def test_targeted_concept_assembly_caps_exact_exposure_and_adds_subject_transfer():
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
    assert primary_concept_ids == {target_concept.pk, environment.concepts[0].pk}
    assert form.assembly_policy["target_concept_ids"] == [str(target_concept.pk)]
    assert form.assembly_policy["realized_target_concept_count"] == 2
    assert form.assembly_policy["curation_tier_counts"] == {
        "EXACT_FRESH_WEAKNESS": 2,
        "WEAK_SUBJECT_TRANSFER": 1,
    }
    assert {
        item.selection_metadata["selection_rationale"]["code"] for item in form.form_items.all()
    } == {SelectionReason.WEAK_CONCEPT_RETEST, SelectionReason.WEAK_SUBJECT_TRANSFER}


def test_targeted_concept_assembly_prioritizes_concept_and_preserves_nonweak_sentinel():
    environment = create_environment(total_questions=10, subject_count=2, item_count=40)
    learner = Learner.objects.create()
    weak_subject = environment.subjects[0]
    target_concept = environment.concepts[0]

    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        learner=learner,
        question_count=10,
        weak_subject_ids=[weak_subject.pk],
        target_concept_ids=[target_concept.pk],
    )

    form_items = list(form.form_items.all())
    targeted = [
        item
        for item in form_items
        if item.selection_metadata["primary_concept_id"] == str(target_concept.pk)
    ]
    sentinels = [
        item for item in form_items if item.selection_metadata["subject_id"] != str(weak_subject.pk)
    ]
    assert len(targeted) == 3
    assert len(sentinels) == 7
    assert form.assembly_policy["targeting_strategy"] == "exact_weakness_then_transfer_and_surprise"
    assert form.assembly_policy["realized_target_concept_count"] == 3
    assert {item.selection_metadata["selection_rationale"]["code"] for item in targeted} == {
        SelectionReason.WEAK_CONCEPT_RETEST
    }
    assert {item.selection_metadata["selection_rationale"]["code"] for item in sentinels} == {
        SelectionReason.SURPRISE_COVERAGE
    }


def test_multiple_target_concepts_receive_a_fair_frozen_quota():
    environment = create_environment(total_questions=20, subject_count=2, item_count=40)
    weak_topic = environment.concepts[0].topic
    additional_targets = [
        Concept.objects.create(
            topic=weak_topic,
            code=f"fair-target-{index}-{uuid4().hex}",
            name=f"Fair target {index}",
        )
        for index in range(2)
    ]
    for concept in additional_targets:
        create_operational_items(concepts=[concept], count=10)
    target_concepts = [environment.concepts[0], *additional_targets]

    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        question_count=20,
        weak_subject_ids=[environment.subjects[0].pk],
        target_concept_ids=[concept.pk for concept in target_concepts],
    )

    realized = form.assembly_policy["realized_target_concept_counts"]
    assert form.assembly_policy["version"] == "adaptive-transfer-v4"
    assert form.assembly_policy["target_minimum_per_concept"] == 4
    assert sum(realized.values()) == 14
    assert all(realized[str(concept.pk)] >= 4 for concept in target_concepts)


def test_shared_subject_targets_fetch_a_bounded_pool_per_concept_before_fair_selection():
    environment = create_environment(total_questions=20, subject_count=2, item_count=0)
    first_target = environment.concepts[0]
    second_target = Concept.objects.create(
        topic=first_target.topic,
        code=f"clustered-target-{uuid4().hex}",
        name="Clustered target",
    )
    create_operational_items(
        concepts=[first_target],
        count=20,
        version_ids=[UUID(int=index + 1) for index in range(20)],
    )
    create_operational_items(
        concepts=[environment.concepts[1]],
        count=20,
        version_ids=[UUID(int=100 + index) for index in range(20)],
    )
    create_operational_items(
        concepts=[second_target],
        count=20,
        version_ids=[UUID(int=(2**128) - index - 1) for index in range(20)],
    )

    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        question_count=20,
        weak_subject_ids=[environment.subjects[0].pk],
        target_concept_ids=[first_target.pk, second_target.pk],
    )

    target_ids = [str(first_target.pk), str(second_target.pk)]
    per_target_limit = form.assembly_policy["candidate_limits"][str(environment.subjects[0].pk)]
    assert form.assembly_policy["target_candidate_limits"] == {
        target_id: per_target_limit for target_id in sorted(target_ids)
    }
    assert form.assembly_policy["target_candidate_counts"] == {
        target_id: 20 for target_id in sorted(target_ids)
    }
    assert form.assembly_policy["target_minimum_per_concept"] == 7
    assert form.assembly_policy["realized_target_concept_counts"] == {
        target_id: 7 for target_id in sorted(target_ids)
    }


def test_multiple_target_concepts_fail_closed_when_one_quota_is_underfilled():
    environment = create_environment(total_questions=20, subject_count=2, item_count=40)
    weak_topic = environment.concepts[0].topic
    sufficient_target = Concept.objects.create(
        topic=weak_topic,
        code=f"sufficient-target-{uuid4().hex}",
        name="Sufficient target",
    )
    underfilled_target = Concept.objects.create(
        topic=weak_topic,
        code=f"underfilled-target-{uuid4().hex}",
        name="Underfilled target",
    )
    create_operational_items(concepts=[sufficient_target], count=20)
    create_operational_items(concepts=[underfilled_target], count=3)

    with pytest.raises(
        FormAssemblyError,
        match="Each selected target concept requires at least 4 fresh operational items",
    ):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=environment.blueprint,
            weightage_profile=environment.weightage_profile,
            mode=AssessmentForm.Mode.TARGETED,
            question_count=20,
            weak_subject_ids=[environment.subjects[0].pk],
            target_concept_ids=[
                environment.concepts[0].pk,
                sufficient_target.pk,
                underfilled_target.pk,
            ],
        )


def test_secondary_target_links_cannot_pollute_bounded_primary_target_candidates():
    environment = create_environment(
        total_questions=4,
        subject_count=2,
        item_count=0,
    )
    target_concept = environment.concepts[0]
    other_primary = Concept.objects.create(
        topic=target_concept.topic,
        code=f"other-primary-{uuid4().hex}",
        name="Other primary concept",
    )
    false_target_items = create_operational_items(
        concepts=[other_primary],
        count=20,
        version_ids=[UUID(int=index + 1) for index in range(20)],
        secondary_concepts=[target_concept],
    )
    create_operational_items(
        concepts=[environment.concepts[1]],
        count=4,
        version_ids=[UUID(int=100 + index) for index in range(4)],
    )
    create_operational_items(
        concepts=[target_concept],
        count=4,
        version_ids=[UUID(int=(2**128) - index - 1) for index in range(4)],
    )

    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        question_count=4,
        weak_subject_ids=[environment.subjects[0].pk],
        target_concept_ids=[target_concept.pk],
    )

    assert form.assembly_policy["target_candidate_count"] == 4
    assert form.assembly_policy["realized_target_concept_count"] == 3
    assert not form.form_items.filter(item_version__in=false_target_items).exists()


def test_short_targeted_form_still_reserves_a_sentinel_when_available():
    environment = create_environment(total_questions=2, subject_count=2, item_count=10)
    target_concept = environment.concepts[0]

    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        question_count=2,
        weak_subject_ids=[environment.subjects[0].pk],
        target_concept_ids=[target_concept.pk],
    )

    assert form.assembly_policy["realized_target_concept_count"] == 1
    assert form.assembly_policy["realized_subject_counts"] == {
        str(environment.subjects[0].pk): 1,
        str(environment.subjects[1].pk): 1,
    }


def test_concept_targeting_fails_closed_instead_of_backfilling_focus_with_other_concepts():
    environment = create_environment(total_questions=8, subject_count=2, item_count=8)
    target_concept = environment.concepts[0]
    broader_weak_concept = Concept.objects.create(
        topic=target_concept.topic,
        code=f"broader-{uuid4().hex}",
        name="Other concept in the same weak subject",
    )
    create_operational_items(concepts=[broader_weak_concept], count=4)

    with pytest.raises(
        FormAssemblyError,
        match="Only 4 fresh operational items match the selected target concepts; 6 are required",
    ):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=environment.blueprint,
            weightage_profile=environment.weightage_profile,
            mode=AssessmentForm.Mode.TARGETED,
            question_count=8,
            weak_subject_ids=[environment.subjects[0].pk],
            target_concept_ids=[target_concept.pk],
        )


def test_mistake_retest_caps_exact_concept_and_preserves_surprise_coverage():
    environment = create_environment(total_questions=4, subject_count=2, item_count=20)
    learner = Learner.objects.create()
    target_concept = environment.concepts[0]

    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        learner=learner,
        question_count=4,
        weak_subject_ids=[environment.subjects[0].pk],
        target_concept_ids=[target_concept.pk],
        feature_snapshot={"mistake_retest": True},
    )

    assert form.assembly_policy["targeting_strategy"] == "exact_weakness_then_transfer_and_surprise"
    assert form.assembly_policy["realized_target_concept_count"] == 2
    assert form.assembly_policy["curation_tier_counts"] == {
        "EXACT_FRESH_WEAKNESS": 2,
        "MIXED_SENTINEL_SURPRISE": 2,
    }
    assert {
        item.selection_metadata["selection_rationale"]["code"] for item in form.form_items.all()
    } == {SelectionReason.MISTAKE_RETEST, SelectionReason.SURPRISE_COVERAGE}


def test_deprioritized_concept_sentinel_has_a_distinct_truthful_reason():
    environment = create_environment(total_questions=4, subject_count=2, item_count=20)
    target_concept = environment.concepts[0]

    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        question_count=4,
        weak_subject_ids=[environment.subjects[0].pk],
        target_concept_ids=[target_concept.pk],
        feature_snapshot={"deprioritized_sentinel": True},
    )

    target_reasons = {
        item.selection_metadata["selection_rationale"]["code"]
        for item in form.form_items.all()
        if item.selection_metadata["primary_concept_id"] == str(target_concept.pk)
    }
    outside_reasons = {
        item.selection_metadata["selection_rationale"]["code"]
        for item in form.form_items.all()
        if item.selection_metadata["subject_id"] != str(environment.subjects[0].pk)
    }
    assert target_reasons == {SelectionReason.DEPRIORITIZED_CONCEPT_SENTINEL}
    assert outside_reasons == {SelectionReason.SENTINEL_COVERAGE}


@pytest.mark.parametrize(
    ("mode", "expected_reason"),
    [
        (AssessmentForm.Mode.PATHFINDER, SelectionReason.DIAGNOSTIC_BREADTH),
        (AssessmentForm.Mode.TARGETED, SelectionReason.ASSESSMENT_BLUEPRINT),
        (AssessmentForm.Mode.MIXED, SelectionReason.ROUTINE_STRENGTH_CHECK),
        (AssessmentForm.Mode.FULL_MOCK, SelectionReason.FULL_MOCK_BLUEPRINT),
    ],
)
def test_assembly_persists_a_learner_safe_reason_for_every_mode(mode, expected_reason):
    environment = create_environment(total_questions=2, subject_count=2, item_count=2)
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=mode,
        question_count=None if mode == AssessmentForm.Mode.FULL_MOCK else 2,
    )

    for item in form.form_items.all():
        rationale = item.selection_metadata["selection_rationale"]
        source = item.selection_metadata["source_snapshot"]
        assert rationale["code"] == expected_reason
        assert rationale["label"]
        assert rationale["detail"]
        assert rationale["subject"]["name"]
        assert rationale["concept"]["name"]
        assert source["kind"] == "ORIGINAL_MOCK"
        assert source["label"] == "Original mock question"
        assert source["title"] == "Original clinician-authored fixture source"
        assert source["official_exam_question"] is False


def test_source_display_never_infers_an_official_exam_question_claim_from_a_title():
    snapshot = build_source_snapshot(
        provenance="PUBLIC_DOMAIN",
        title="NEET-PG 2025 paper",
        publisher="Government publisher",
        publication_year=2025,
    )

    assert snapshot["kind"] == "PUBLIC_DOMAIN_SOURCE"
    assert snapshot["label"] == "Public-domain source"
    assert snapshot["official_exam_question"] is False


def test_learner_citations_strip_internal_ids_unknown_fields_and_unsafe_urls():
    canonical_source_id = str(uuid4())

    displayed = learner_citation_display(
        [
            {
                "source_id": canonical_source_id,
                "title": "  Reviewed   source  ",
                "url": "javascript:alert(1)",
                "support": "  Supports   the reviewed key. ",
                "internal_note": "never release this",
            }
        ]
    )

    assert displayed == [
        {
            "title": "Reviewed source",
            "url": "",
            "support": "Supports the reviewed key.",
        }
    ]
    assert canonical_source_id not in str(displayed)


def test_learner_evidence_citations_release_only_normalized_review_fields():
    displayed = learner_evidence_citation_display(
        [
            {
                "title": "  Guideline  ",
                "publisher": "  Public agency ",
                "url": "https://example.org/guideline",
                "locator": "  Recommendation 3  ",
                "evidence_date": "2026-01-01",
                "verified_on": "2026-07-14",
                "reviewer_id": "internal-identity",
            }
        ]
    )

    assert displayed == [
        {
            "title": "Guideline",
            "publisher": "Public agency",
            "url": "https://example.org/guideline",
            "locator": "Recommendation 3",
            "evidence_date": "2026-01-01",
            "verified_on": "2026-07-14",
        }
    ]
    assert "reviewer_id" not in str(displayed)


def test_legacy_form_item_without_context_snapshots_gets_safe_explicit_fallbacks():
    _environment, _learner, form, _attempt = _assembled_attempt(total_questions=1)
    form_item = form.form_items.select_related("item_version__source").get()
    form_item.selection_metadata = {"policy_version": "legacy"}

    rationale = learner_selection_rationale(form_item)
    active_source = learner_source_display(form_item)
    reviewed_source = learner_source_display(form_item, include_details=True)

    assert rationale == {
        "code": SelectionReason.ASSESSMENT_BLUEPRINT,
        "label": "Assessment blueprint coverage",
        "detail": "Included to satisfy this assessment's frozen coverage blueprint.",
        "subject": None,
        "concept": None,
        "weightage": None,
    }
    assert active_source["kind"] == "ORIGINAL_MOCK"
    assert active_source["official_exam_question"] is False
    assert "citation" not in active_source
    assert "url" not in active_source
    assert reviewed_source["citation"] == "Internal original item-writing record."


def test_targeted_concept_assembly_uses_fresh_pool_without_dead_ending():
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

    second_form = assemble_test_form(**assembly_kwargs)

    assert first_form.total_items == 1
    assert second_form.total_items == 1
    assert (
        first_form.form_items.get().item_version_id != second_form.form_items.get().item_version_id
    )
    assert second_form.assembly_policy["fresh_items_only"] is True

    _record_form_as_seen(learner=learner, form=second_form)
    cooldown_form = assemble_test_form(**assembly_kwargs)

    assert cooldown_form.total_items == 1
    assert cooldown_form.assembly_policy["fresh_items_only"] is False
    assert cooldown_form.assembly_policy["immediate_repeat_count"] == 0
    assert cooldown_form.assembly_policy["curation_tier_counts"] == {"SPACED_CATALOG_REVISIT": 1}
    assert (
        cooldown_form.form_items.get().selection_metadata["selection_rationale"]["code"]
        == SelectionReason.SPACED_CATALOG_REVISIT
    )
    assert (
        "weakness-focused and transfer questions"
        in (cooldown_form.form_items.get().selection_metadata["selection_rationale"]["detail"])
    )


def test_exhausted_exact_concept_pool_transfers_to_domain_subject_and_surprise_coverage():
    environment = create_environment(total_questions=6, subject_count=2, item_count=0)
    weak_subject = environment.subjects[0]
    domain = Domain.objects.create(
        subject=weak_subject,
        code=f"transfer-domain-{uuid4().hex}",
        name="Transfer domain",
    )
    domain_topic = Topic.objects.create(
        subject=weak_subject,
        domain=domain,
        code=f"transfer-topic-{uuid4().hex}",
        name="Transfer topic",
    )
    target = Concept.objects.create(
        topic=domain_topic,
        code=f"exhausted-target-{uuid4().hex}",
        name="Exhausted exact target",
    )
    domain_transfer = Concept.objects.create(
        topic=domain_topic,
        code=f"domain-transfer-{uuid4().hex}",
        name="Related domain transfer",
    )
    create_operational_items(concepts=[target], count=2)
    create_operational_items(concepts=[domain_transfer], count=2)
    create_operational_items(concepts=[environment.concepts[0]], count=2)
    create_operational_items(concepts=[environment.concepts[1]], count=2)
    learner = Learner.objects.create()
    exact_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        question_count=2,
        weak_subject_ids=[weak_subject.pk],
        target_concept_ids=[target.pk],
        feature_snapshot={"mistake_retest": True},
    )
    _record_form_as_seen(learner=learner, form=exact_form, is_correct=False)

    transferred_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        learner=learner,
        question_count=6,
        weak_subject_ids=[weak_subject.pk],
        target_concept_ids=[target.pk],
    )

    assert transferred_form.total_items == 6
    assert transferred_form.assembly_policy["realized_target_concept_count"] == 0
    assert transferred_form.assembly_policy["immediate_repeat_count"] == 0
    assert transferred_form.assembly_policy["curation_tier_counts"] == {
        "MIXED_SENTINEL_SURPRISE": 2,
        "RELATED_DOMAIN_TRANSFER": 2,
        "WEAK_SUBJECT_TRANSFER": 2,
    }
    assert {
        item.selection_metadata["selection_rationale"]["code"]
        for item in transferred_form.form_items.all()
    } == {
        SelectionReason.RELATED_DOMAIN_TRANSFER,
        SelectionReason.WEAK_SUBJECT_TRANSFER,
        SelectionReason.SURPRISE_COVERAGE,
    }


def test_recurring_wrong_answers_reduce_exact_concept_exposure_to_one_transfer_check():
    environment = create_environment(total_questions=8, subject_count=2, item_count=0)
    target = environment.concepts[0]
    subject_transfer = Concept.objects.create(
        topic=target.topic,
        code=f"recurring-wrong-transfer-{uuid4().hex}",
        name="Recurring wrong transfer",
    )
    create_operational_items(concepts=[target], count=5)
    create_operational_items(concepts=[subject_transfer], count=5)
    create_operational_items(concepts=[environment.concepts[1]], count=5)
    learner = Learner.objects.create()
    wrong_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        question_count=3,
        weak_subject_ids=[environment.subjects[0].pk],
        target_concept_ids=[target.pk],
        feature_snapshot={"mistake_retest": True},
    )
    _record_form_as_seen(learner=learner, form=wrong_form, is_correct=False)

    adaptive_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        learner=learner,
        question_count=8,
        weak_subject_ids=[environment.subjects[0].pk],
        target_concept_ids=[target.pk],
    )

    assert adaptive_form.assembly_policy["recurring_wrong_counts"] == {str(target.pk): 3}
    assert adaptive_form.assembly_policy["realized_target_concept_count"] == 1
    assert adaptive_form.assembly_policy["curation_tier_counts"] == {
        "EXACT_FRESH_WEAKNESS": 1,
        "MIXED_SENTINEL_SURPRISE": 5,
        "WEAK_SUBJECT_TRANSFER": 2,
    }


def test_generic_assessment_reuses_immediate_items_only_when_catalog_is_exhausted():
    environment = create_environment(total_questions=2, subject_count=2, item_count=2)
    learner = Learner.objects.create()
    first_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=2,
    )
    _record_form_as_seen(learner=learner, form=first_form)

    fallback_form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=2,
    )

    assert fallback_form.total_items == 2
    assert fallback_form.assembly_policy["fresh_items_only"] is False
    assert fallback_form.assembly_policy["contains_exposed_items"] is True
    assert fallback_form.assembly_policy["immediate_repeat_count"] == 2
    assert fallback_form.assembly_policy["curation_tier_counts"] == {"SPACED_CATALOG_REVISIT": 2}
    assert {
        item.selection_metadata["selection_rationale"]["code"]
        for item in fallback_form.form_items.all()
    } == {SelectionReason.SPACED_CATALOG_REVISIT}
    generic_revisit_details = {
        item.selection_metadata["selection_rationale"]["detail"]
        for item in fallback_form.form_items.all()
    }
    assert all("fresh eligible question" in detail for detail in generic_revisit_details)
    assert all("transfer" not in detail for detail in generic_revisit_details)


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
    other_environment = create_environment(
        total_questions=1,
        subject_count=1,
        item_count=1,
        exam_family_code="fmge",
    )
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


def test_weak_subject_focus_must_be_current_and_within_the_exam_family_without_concepts():
    environment = create_environment(total_questions=2, subject_count=2, item_count=2)
    other_environment = create_environment(
        total_questions=1,
        subject_count=1,
        item_count=1,
        exam_family_code="fmge",
    )

    with pytest.raises(FormAssemblyError, match="weak subjects must be current"):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=environment.blueprint,
            weightage_profile=environment.weightage_profile,
            mode=AssessmentForm.Mode.TARGETED,
            question_count=1,
            weak_subject_ids=[other_environment.subjects[0].pk],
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


def test_published_form_querysets_close_bulk_mutation_and_upsert_backdoors():
    environment = create_environment(total_questions=1, item_count=2)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
    )
    create_attempt(learner=learner, test_form=form)
    section = form.sections.get()
    form_item = form.form_items.get()
    alternate_item = next(
        item for item in environment.items if item.pk != form_item.item_version_id
    )
    original_title = form.title
    original_section_name = section.name
    original_item_version_id = form_item.item_version_id
    original_selection_metadata = form_item.selection_metadata

    assert AssessmentForm._meta.base_manager_name == "objects"
    assert FormSection._meta.base_manager_name == "objects"
    assert FormItem._meta.base_manager_name == "objects"
    with pytest.raises(ValidationError, match="immutable"):
        AssessmentForm._base_manager.filter(pk=form.pk).update(title="Base-manager mutation")
    with pytest.raises(ValidationError, match="immutable"):
        FormSection._base_manager.filter(pk=section.pk).update(name="Base-manager mutation")
    with pytest.raises(ValidationError, match="immutable"):
        FormItem._base_manager.filter(pk=form_item.pk).update(
            selection_metadata={"base_manager_tampered": True}
        )
    with pytest.raises(ValidationError, match="immutable"):
        AssessmentForm.objects.filter(pk=form.pk).update(title="Queryset mutation")
    form.title = "Bulk mutation"
    with pytest.raises(ValidationError, match="immutable"):
        AssessmentForm.objects.bulk_update([form], ["title"])
    with pytest.raises(ValidationError, match="immutable"):
        AssessmentForm.objects.filter(pk=form.pk).delete()
    with pytest.raises(ValidationError, match="upserts are forbidden"):
        AssessmentForm.objects.bulk_create(
            [AssessmentForm(id=form.pk)],
            update_conflicts=True,
            update_fields=["title"],
            unique_fields=["id"],
        )

    with pytest.raises(ValidationError, match="immutable"):
        FormSection.objects.filter(pk=section.pk).update(name="Queryset mutation")
    section.name = "Bulk mutation"
    with pytest.raises(ValidationError, match="immutable"):
        FormSection.objects.bulk_update([section], ["name"])
    with pytest.raises(ValidationError, match="immutable"):
        FormSection.objects.bulk_create(
            [
                FormSection(
                    test_form=form,
                    code="forbidden-section",
                    name="Forbidden section",
                    position=2,
                    duration_seconds=60,
                    item_count=1,
                )
            ]
        )
    with pytest.raises(ValidationError, match="immutable"):
        FormSection.objects.filter(pk=section.pk).delete()

    with pytest.raises(ValidationError, match="immutable"):
        FormItem.objects.filter(pk=form_item.pk).update(
            item_version=alternate_item,
            selection_metadata={"tampered": True},
        )
    form_item.item_version = alternate_item
    form_item.selection_metadata = {"tampered": True}
    with pytest.raises(ValidationError, match="immutable"):
        FormItem.objects.bulk_update(
            [form_item],
            ["item_version", "selection_metadata"],
        )
    with pytest.raises(ValidationError, match="immutable"):
        FormItem.objects.bulk_create(
            [
                FormItem(
                    test_form=form,
                    section=section,
                    item_version=alternate_item,
                    position=2,
                    global_position=2,
                    frozen_option_order=[
                        str(option_id)
                        for option_id in alternate_item.options.order_by("position").values_list(
                            "pk", flat=True
                        )
                    ],
                    selection_metadata={"tampered": True},
                )
            ]
        )
    with pytest.raises(ValidationError, match="upserts are forbidden"):
        FormItem.objects.bulk_create(
            [FormItem(id=form_item.pk, test_form=form, section=section)],
            update_conflicts=True,
            update_fields=["selection_metadata"],
            unique_fields=["id"],
        )
    with pytest.raises(ValidationError, match="immutable"):
        FormItem.objects.filter(pk=form_item.pk).delete()

    mutable_draft = AssessmentForm.objects.create(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        title="Mutable reassignment target",
        duration_seconds=60,
        total_items=1,
        blueprint_snapshot={},
        weightage_snapshot={},
        scoring_policy_snapshot={},
        assembly_policy={},
    )
    mutable_section = FormSection.objects.create(
        test_form=mutable_draft,
        code="mutable-target",
        name="Mutable target",
        position=1,
        duration_seconds=60,
        item_count=1,
    )
    section.test_form = mutable_draft
    with pytest.raises(ValidationError, match="immutable"):
        section.save(update_fields=["test_form", "updated_at"])
    form_item.test_form = mutable_draft
    form_item.section = mutable_section
    with pytest.raises(ValidationError, match="immutable"):
        form_item.save(update_fields=["test_form", "section", "updated_at"])

    form.refresh_from_db()
    section.refresh_from_db()
    form_item.refresh_from_db()
    assert form.title == original_title
    assert section.name == original_section_name
    assert form_item.item_version_id == original_item_version_id
    assert form_item.selection_metadata == original_selection_metadata


def test_draft_form_becomes_queryset_immutable_as_soon_as_an_attempt_references_it():
    environment = create_environment(total_questions=1, item_count=1)
    draft = AssessmentForm.objects.create(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        title="Used draft fixture",
        duration_seconds=60,
        total_items=1,
        blueprint_snapshot={},
        weightage_snapshot={},
        scoring_policy_snapshot={},
        assembly_policy={},
    )
    section = FormSection.objects.create(
        test_form=draft,
        blueprint_section=environment.blueprint_sections[0],
        code="used-draft-section",
        name="Used draft section",
        position=1,
        duration_seconds=60,
        item_count=1,
    )
    item_version = environment.items[0]
    form_item = FormItem.objects.create(
        test_form=draft,
        section=section,
        item_version=item_version,
        position=1,
        global_position=1,
        frozen_option_order=list(
            map(
                str,
                item_version.options.order_by("position").values_list("pk", flat=True),
            )
        ),
        selection_metadata={},
    )
    Attempt.objects.create(learner=Learner.objects.create(), test_form=draft)

    draft.title = "Forbidden instance mutation"
    with pytest.raises(ValidationError, match="immutable"):
        draft.save()
    section.name = "Forbidden instance mutation"
    with pytest.raises(ValidationError, match="immutable"):
        section.save()
    form_item.selection_metadata = {"tampered": True}
    with pytest.raises(ValidationError, match="immutable"):
        form_item.save()
    with pytest.raises(ValidationError, match="immutable"):
        AssessmentForm.objects.filter(pk=draft.pk).update(title="Forbidden")
    with pytest.raises(ValidationError, match="immutable"):
        FormSection.objects.filter(pk=section.pk).update(name="Forbidden")
    with pytest.raises(ValidationError, match="immutable"):
        FormItem.objects.filter(pk=form_item.pk).update(selection_metadata={"tampered": True})
    with pytest.raises(ValidationError, match="immutable"):
        FormItem.objects.bulk_create(
            [
                FormItem(
                    test_form=draft,
                    section=section,
                    item_version=item_version,
                    position=2,
                    global_position=2,
                    frozen_option_order=form_item.frozen_option_order,
                )
            ]
        )


def test_assembly_rejects_unpublished_or_incoherent_configuration_and_short_pool():
    environment = create_environment(total_questions=3, item_count=3)
    learner = Learner.objects.create()

    unpublished_scoring = ScoringPolicy.objects.create(
        exam_family=environment.exam_family,
        code="unpublished-scoring-fixture",
        name="Unpublished scoring fixture",
        marks_correct=Decimal("4.00"),
        marks_incorrect=Decimal("-1.00"),
        marks_unanswered=Decimal("0.00"),
        is_current=False,
        is_published=False,
    )
    scoring_draft_blueprint = ExamBlueprint.objects.create(
        exam_cycle=environment.exam_cycle,
        scoring_policy=unpublished_scoring,
        code="unpublished-scoring-blueprint",
        name="Unpublished scoring blueprint fixture",
        total_questions=environment.blueprint.total_questions,
        duration_minutes=environment.blueprint.duration_minutes,
        is_current=False,
        is_published=False,
    )
    for section in environment.blueprint.sections.order_by("position"):
        BlueprintSection.objects.create(
            blueprint=scoring_draft_blueprint,
            code=section.code,
            name=section.name,
            position=section.position,
            question_count=section.question_count,
            duration_minutes=section.duration_minutes,
            is_time_locked=section.is_time_locked,
        )
    scoring_draft_blueprint.publish()
    with pytest.raises(FormAssemblyError, match="scoring policy"):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=scoring_draft_blueprint,
            mode=AssessmentForm.Mode.MIXED,
            learner=learner,
            question_count=1,
        )

    unpublished_profile = WeightageProfile.objects.create(
        blueprint=environment.blueprint,
        code="unpublished-weightage-fixture",
        name="Unpublished weightage fixture",
        provenance=WeightageProfile.Provenance.EDITORIAL,
        confidence=WeightageProfile.Confidence.LOW,
        disclaimer="Unpublished editorial test fixture.",
        is_current=False,
        is_published=False,
    )
    with pytest.raises(FormAssemblyError, match="weightage profiles"):
        assemble_test_form(
            exam_cycle=environment.exam_cycle,
            blueprint=environment.blueprint,
            weightage_profile=unpublished_profile,
            mode=AssessmentForm.Mode.MIXED,
            learner=learner,
            question_count=1,
        )

    catalog_limited = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=4,
    )
    assert catalog_limited.total_items == 3
    assert catalog_limited.assembly_policy["catalog_limited_question_count"] is True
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
