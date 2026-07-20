import time
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone
from freezegun import freeze_time
from freezegun.api import FrozenDateTimeFactory
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework.throttling import SimpleRateThrottle

from assessments.models import Attempt, AttemptAnswer
from assessments.opaque_tokens import option_token, resolve_question_token
from assessments.tests.helpers import create_environment
from curriculum.models import Concept
from learning.models import LearningEvidence
from learning.tasks import process_assessment_outbox

pytestmark = pytest.mark.django_db


def _record_average_student_answers(
    attempt: Attempt,
    *,
    correct_count: int,
    incorrect_count: int,
    omitted_count: int,
) -> None:
    """Project a deterministic student response sheet without bypassing scoring."""

    assert correct_count + incorrect_count + omitted_count == 180
    answered_at = timezone.now()
    section_states = {
        state.section_id: state for state in attempt.section_states.select_related("section")
    }
    form_items = list(
        attempt.test_form.form_items.select_related("section", "item_version")
        .prefetch_related("item_version__options")
        .order_by("global_position")
    )
    assert len(form_items) == 180

    existing_answers = {
        answer.form_item_id: answer for answer in AttemptAnswer.objects.filter(attempt=attempt)
    }
    new_answers = []
    for index, form_item in enumerate(form_items):
        options = list(form_item.item_version.options.all())
        correct_option = next(option for option in options if option.is_correct)
        wrong_option = next(option for option in options if not option.is_correct)
        if index < correct_count:
            state = AttemptAnswer.State.ANSWERED
            selected_option = correct_option
            confidence = 3
        elif index < correct_count + incorrect_count:
            state = AttemptAnswer.State.ANSWERED
            selected_option = wrong_option
            confidence = 3
        else:
            state = AttemptAnswer.State.OMITTED
            selected_option = None
            confidence = 2

        values = {
            "state": state,
            "selected_option": selected_option,
            "first_seen_at": answered_at,
            "answered_at": answered_at,
            "confidence": confidence,
            "total_time_ms": 60_000,
            "last_latency_ms": 60_000,
        }
        existing = existing_answers.get(form_item.pk)
        if existing is not None:
            for field, value in values.items():
                setattr(existing, field, value)
            existing.save(update_fields=(*values.keys(), "updated_at"))
            continue
        new_answers.append(
            AttemptAnswer(
                attempt=attempt,
                attempt_section=section_states[form_item.section_id],
                form_item=form_item,
                **values,
            )
        )
    AttemptAnswer.objects.bulk_create(new_answers)


def _take_full_mock(
    client: APIClient,
    *,
    freezer: FrozenDateTimeFactory,
    exam_cycle_id,
    mock_number: int,
    correct_count: int,
    incorrect_count: int,
    omitted_count: int,
) -> tuple[dict, dict, dict]:
    """Take one authentic five-section mock through learner-facing endpoints."""

    before = client.get(reverse("next-action"))
    assert before.status_code == status.HTTP_200_OK
    assert before.data["full_mock"] == {
        "always_available": True,
        "duration_minutes": 210,
        "create_url": "/api/v1/assessments/full-mock/",
        "fresh_form_required_for_comparable_score": True,
    }

    created = client.post(
        reverse("assessments:full-mock-create"),
        {
            "exam_cycle_id": str(exam_cycle_id),
            "idempotency_key": f"student-full-mock-{mock_number}",
        },
        format="json",
    )
    assert created.status_code == status.HTTP_201_CREATED
    assert created.data["mode"] == "FULL_MOCK"
    assert created.data["total_items"] == 180
    assert created.data["duration_seconds"] == 210 * 60
    assert created.data["fresh_items_only"] is True
    assert created.data["score_comparability"] == "fresh"
    attempt_id = created.data["id"]

    started = client.post(
        reverse("assessments:assessment-start", args=[attempt_id]),
        {},
        format="json",
    )
    assert started.status_code == status.HTTP_200_OK
    assert started.data["status"] == Attempt.Status.ACTIVE

    first_item = client.get(reverse("assessments:current-item", args=[attempt_id]))
    assert first_item.status_code == status.HTTP_200_OK
    assert first_item.data["section"]["position"] == 1
    assert first_item.data["section"]["total_sections"] == 5
    assert first_item.data["why_asked"]["code"] == "FULL_MOCK_BLUEPRINT"
    assert "is_correct" not in first_item.json()

    attempt = Attempt.objects.select_related("test_form").get(pk=attempt_id)
    first_form_item = resolve_question_token(
        attempt=attempt,
        token=first_item.data["question_token"],
    )
    first_correct_option = first_form_item.item_version.options.get(is_correct=True)
    first_answer = client.put(
        reverse(
            "assessments:response-update",
            args=[attempt_id, first_item.data["question_token"]],
        ),
        {
            "selected_option_token": option_token(
                attempt_id=attempt.pk,
                form_item_id=first_form_item.pk,
                option_id=first_correct_option.pk,
            ),
            "confidence": 3,
            "latency_ms": 60_000,
            "idempotency_key": f"student-full-mock-{mock_number}-answer-1",
        },
        format="json",
    )
    assert first_answer.status_code == status.HTTP_200_OK
    assert "is_correct" not in first_answer.data

    # The first response proves the public answer contract. The remaining response
    # sheet is projected in bulk so this long-range simulation stays fast; section
    # locking, completion, deterministic scoring, review, and learning still use
    # their normal public APIs and worker boundary.
    _record_average_student_answers(
        attempt,
        correct_count=correct_count,
        incorrect_count=incorrect_count,
        omitted_count=omitted_count,
    )

    for section_state in attempt.section_states.select_related("section").order_by(
        "section__position"
    ):
        # A real NEET-PG full mock cannot move to the next section before 42 minutes.
        timezone_now = timezone.now()
        assert section_state.section.duration_seconds == 42 * 60
        freezer.move_to(timezone_now + timedelta(minutes=42))
        locked = client.post(
            reverse(
                "assessments:section-complete",
                args=[attempt_id, section_state.section_id],
            ),
            {},
            format="json",
        )
        assert locked.status_code == status.HTTP_200_OK
        assert locked.data["status"] == "LOCKED"

    completed = client.post(
        reverse("assessments:assessment-complete", args=[attempt_id]),
        {},
        format="json",
    )
    assert completed.status_code == status.HTTP_200_OK
    expected_score = correct_count * 4 - incorrect_count
    assert Decimal(str(completed.data["score"])) == Decimal(expected_score)
    assert Decimal(str(completed.data["maximum_score"])) == Decimal(720)
    assert completed.data["correct_count"] == correct_count
    assert completed.data["incorrect_count"] == incorrect_count
    assert completed.data["omitted_count"] == omitted_count
    assert Decimal(str(completed.data["negative_marks"])) == Decimal(incorrect_count)

    assert process_assessment_outbox() == {"seen": 1, "processed": 1, "failed": 0}
    assert LearningEvidence.objects.filter(attempt_id_snapshot=attempt_id).count() == 180

    saved_result = client.get(reverse("assessments:assessment-result", args=[attempt_id]))
    review = client.get(reverse("assessments:assessment-review", args=[attempt_id]))
    assert saved_result.status_code == status.HTTP_200_OK
    assert saved_result.data == completed.data
    assert review.status_code == status.HTTP_200_OK
    assert len(review.data["items"]) == 180

    forecast = client.get(reverse("forecast"))
    preparedness = client.get(reverse("preparedness"))
    progress = client.get(reverse("progress"))
    assert forecast.status_code == status.HTTP_200_OK
    assert preparedness.status_code == status.HTTP_200_OK
    assert progress.status_code == status.HTTP_200_OK
    assert progress.data["full_mock_always_available"] is True
    assert client.get(reverse("next-action")).data["full_mock"]["always_available"] is True
    return forecast.data, preparedness.data, progress.data


def test_average_student_three_full_mock_forecast_journey(settings, monkeypatch):
    """Simulate an improving but imperfect learner from 18 July to 1 August."""

    settings.AI_TUTOR_ENABLED = False
    settings.OPENAI_API_KEY = ""
    settings.ASSESSMENT_GUEST_FULL_MOCK_DAILY_LIMIT = 1
    settings.ASSESSMENT_GUEST_DAILY_LIMIT = 6

    with freeze_time("2026-07-18T03:30:00Z") as freezer:
        # DRF stores ``time.time`` as a class attribute. Freezegun replaces it with
        # a Python function, so preserve its intended static-call behavior.
        monkeypatch.setattr(SimpleRateThrottle, "timer", staticmethod(time.time))
        environment = create_environment(
            total_questions=180,
            section_counts=[36, 36, 36, 36, 36],
            section_minutes=[42, 42, 42, 42, 42],
            subject_count=3,
            item_count=540,
        )
        # Keep the fixture representative of a wide curriculum. Only three concepts
        # are sampled by these forms, so the forecast must use the explicit full-mock
        # gate instead of pretending a tiny three-concept catalogue is broad coverage.
        for subject in environment.subjects:
            for index in range(19):
                Concept.objects.create(
                    topic=environment.concepts[environment.subjects.index(subject)].topic,
                    code=f"unmeasured-{index}-{uuid4().hex}",
                    name=f"Unmeasured concept {subject.name} {index + 1}",
                )

        client = APIClient()
        created_student = client.post(
            reverse("accounts:anonymous"),
            {
                "daily_minutes": 45,
                "target_score": 600,
                "onboarding_metadata": {"entry": "student-simulation"},
            },
            format="json",
        )
        assert created_student.status_code == status.HTTP_201_CREATED
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {created_student.data['token']}")

        initial_forecast = client.get(reverse("forecast"))
        initial_preparedness = client.get(reverse("preparedness"))
        assert initial_forecast.data["is_ready"] is False
        assert initial_forecast.data["calibration"]["status"] == ("NO_ELIGIBLE_FULL_MOCKS")
        assert initial_preparedness.data["state"] == "BASELINE_LOCKED"
        assert initial_preparedness.data["progress_percent"] == 0
        assert "first 20%" in initial_preparedness.data["disclosure"]
        assert "not a probability" in initial_preparedness.data["disclosure"]

        first_forecast, first_preparedness, first_progress = _take_full_mock(
            client,
            freezer=freezer,
            exam_cycle_id=environment.exam_cycle.pk,
            mock_number=1,
            correct_count=105,
            incorrect_count=55,
            omitted_count=20,
        )
        assert first_forecast["is_ready"] is False
        assert first_forecast["median_score"] is None
        assert first_forecast["calibration"]["status"] == "SINGLE_FULL_MOCK"
        assert first_forecast["calibration"]["latest_observed_score"] == 365
        assert first_forecast["calibration"]["can_inform_forecast"] is False
        assert "three are required" in first_forecast["confidence_note"]
        assert first_preparedness["state"] == "EARLY_BASELINE"
        assert first_preparedness["evidence"]["leading_path"] == "FULL_MOCKS"
        assert first_preparedness["progress_percent"] == 6.7
        assert first_progress["evidence"]["completed_tests"] == 1

        freezer.move_to("2026-07-25T03:30:00Z")
        second_forecast, second_preparedness, second_progress = _take_full_mock(
            client,
            freezer=freezer,
            exam_cycle_id=environment.exam_cycle.pk,
            mock_number=2,
            correct_count=120,
            incorrect_count=45,
            omitted_count=15,
        )
        assert second_forecast["is_ready"] is False
        assert second_forecast["median_score"] is None
        assert second_forecast["calibration"]["status"] == "LIMITED_FULL_MOCK_SAMPLE"
        assert second_forecast["calibration"]["latest_observed_score"] == 435
        assert second_forecast["calibration"]["can_inform_forecast"] is False
        assert "three are required" in second_forecast["confidence_note"]
        assert second_preparedness["state"] == "EARLY_BASELINE"
        assert second_preparedness["evidence"]["leading_path"] == "FULL_MOCKS"
        assert second_preparedness["progress_percent"] == 13.3
        assert second_progress["evidence"]["completed_tests"] == 2

        freezer.move_to("2026-08-01T03:30:00Z")
        third_forecast, third_preparedness, third_progress = _take_full_mock(
            client,
            freezer=freezer,
            exam_cycle_id=environment.exam_cycle.pk,
            mock_number=3,
            correct_count=132,
            incorrect_count=36,
            omitted_count=12,
        )
        assert third_forecast["is_ready"] is True
        assert third_forecast["calibration"]["status"] == "EARLY_FULL_MOCK_SIGNAL"
        assert third_forecast["calibration"]["eligible_mock_count"] == 3
        assert third_forecast["calibration"]["latest_observed_score"] == 492
        assert third_forecast["calibration"]["can_inform_forecast"] is True
        assert third_forecast["calibration"]["forecast_role"] == ("DIRECT_FULL_MOCK_ESTIMATE")
        assert third_forecast["median_score"] == 444.25
        assert third_forecast["lower_80"] == 350.65
        assert third_forecast["upper_80"] == 537.85
        assert "not an official score" in third_forecast["confidence_note"]
        assert "population-level psychometric calibration" in (third_forecast["confidence_note"])

        assert third_preparedness["state"] == "PROVISIONAL_BELOW_TARGET"
        assert third_preparedness["metric"] == "EVIDENCE_AND_CONSERVATIVE_SCORE"
        assert third_preparedness["calibration_status"] == "EARLY_FULL_MOCK_SIGNAL"
        assert third_preparedness["progress_percent"] == 66.8
        assert third_preparedness["estimate"] == {
            "lower_80": third_forecast["lower_80"],
            "median_score": third_forecast["median_score"],
            "upper_80": third_forecast["upper_80"],
            "interval_label": "80% internal range",
        }
        assert "lower edge" in third_preparedness["detail"]
        assert "not a probability" in third_preparedness["disclosure"]
        assert third_progress["evidence"]["completed_tests"] == 3
        assert third_progress["forecast_history"][-1]["full_mock_calibration"] == {
            "status": "EARLY_FULL_MOCK_SIGNAL",
            "eligible_mock_count": 3,
            "latest_observed_score": 492.0,
        }
