from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone

from accounts.models import Learner
from assessments.tests.helpers import create_environment
from curriculum.models import ExamCycle, ExamFamily
from learning.models import ActivityStatus, ActivityType, PlanActivity
from learning.services import (
    ExamConfigurationUnavailable,
    activity_is_due,
    create_gated_forecast,
    generate_study_plan,
    learner_local_date,
    next_pending_activity,
    next_scheduled_activity,
    ranked_adaptive_targets,
)

pytestmark = pytest.mark.django_db


def _cycle_without_blueprint() -> ExamCycle:
    family = ExamFamily.objects.create(
        code="neet-pg",
        name="NEET-PG configuration failure fixture",
    )
    starts_at = timezone.now() + timedelta(days=30)
    cycle = ExamCycle.objects.create(
        exam_family=family,
        code="neet-pg-missing-blueprint",
        name="Missing blueprint fixture",
        starts_at=starts_at,
        ends_at=starts_at + timedelta(hours=4),
        is_published=False,
    )
    cycle.publish()
    return cycle


def test_planner_fails_closed_without_current_published_blueprint():
    learner = Learner.objects.create()
    cycle = _cycle_without_blueprint()

    with pytest.raises(ExamConfigurationUnavailable, match="published exam blueprint"):
        generate_study_plan(learner, cycle)


def test_adaptive_targeting_returns_no_targets_without_blueprint():
    learner = Learner.objects.create()
    cycle = _cycle_without_blueprint()

    assert ranked_adaptive_targets(learner, cycle) == []


def test_forecast_remains_locked_without_blueprint_instead_of_assuming_720_marks():
    learner = Learner.objects.create()
    cycle = _cycle_without_blueprint()

    forecast = create_gated_forecast(learner, cycle)

    assert forecast.is_ready is False
    assert forecast.median_score is None
    assert "no current published exam blueprint" in forecast.confidence_note


@pytest.mark.parametrize(
    ("zone_name", "utc_hour"),
    (("Pacific/Kiritimati", 12), ("Pacific/Honolulu", 3)),
)
def test_plan_dates_and_due_gates_use_the_learner_timezone(zone_name, utc_hour):
    environment = create_environment(total_questions=1, subject_count=1)
    learner = Learner.objects.create(timezone=zone_name, daily_minutes=60)
    utc_date = (environment.exam_cycle.starts_at - timedelta(days=10)).astimezone(UTC).date()
    now = datetime.combine(utc_date, time(hour=utc_hour), tzinfo=UTC)
    expected_learning_date = now.astimezone(ZoneInfo(zone_name)).date()

    plan = generate_study_plan(learner, environment.exam_cycle, now=now)

    assert plan.starts_on == expected_learning_date
    assert plan.activities.exists()
    assert {
        learner_local_date(learner, activity.scheduled_for) for activity in plan.activities.all()
    }.issubset(
        {
            expected_learning_date + timedelta(days=offset)
            for offset in range((plan.ends_on - plan.starts_on).days + 1)
        }
    )

    future_date = expected_learning_date + timedelta(days=1)
    future_scheduled_for = timezone.make_aware(
        datetime.combine(future_date, time(hour=6)),
        ZoneInfo(zone_name),
    )
    future_activity = PlanActivity.objects.create(
        plan=plan,
        sequence=plan.activities.count() + 1,
        activity_type=ActivityType.MIXED_TEST,
        scheduled_for=future_scheduled_for,
        expected_minutes=10,
        rationale="Explicit next-day fixture for learner-local due-gate verification.",
    )
    due_before = timezone.make_aware(
        datetime.combine(expected_learning_date + timedelta(days=1), time.min),
        ZoneInfo(zone_name),
    )
    plan.activities.filter(scheduled_for__lt=due_before).update(status=ActivityStatus.COMPLETED)
    future = next_scheduled_activity(plan, after_date=expected_learning_date)

    assert next_pending_activity(plan, on_date=expected_learning_date) is None
    assert future == future_activity
    assert learner_local_date(learner, future.scheduled_for) > expected_learning_date
    assert activity_is_due(future, on_date=expected_learning_date) is False
