from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


@pytest.fixture(autouse=True)
def restore_current_migration_state():
    """Keep migration tests from leaking a historical schema to later tests."""
    yield
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())


@pytest.mark.postgresql
@pytest.mark.django_db(transaction=True)
def test_0002_backfills_existing_neetpg_2026_rows():
    executor = MigrationExecutor(connection)
    executor.migrate([("curriculum", "0001_initial")])
    old_apps = executor.loader.project_state([("curriculum", "0001_initial")]).apps

    ExamFamily = old_apps.get_model("curriculum", "ExamFamily")
    ScoringPolicy = old_apps.get_model("curriculum", "ScoringPolicy")
    ExamCycle = old_apps.get_model("curriculum", "ExamCycle")
    ExamBlueprint = old_apps.get_model("curriculum", "ExamBlueprint")

    family = ExamFamily.objects.create(code="neet-pg", name="NEET-PG")
    scoring = ScoringPolicy.objects.create(
        exam_family=family,
        code="neet-pg-2026-standard",
        name="NEET-PG 2026",
        marks_correct=Decimal("4.00"),
        marks_incorrect=Decimal("-1.00"),
        marks_unanswered=Decimal("0.00"),
        is_published=True,
    )
    cycle = ExamCycle.objects.create(
        exam_family=family,
        code="neet-pg-2026",
        name="NEET-PG 2026",
        starts_at=datetime(2026, 8, 30, 9, 0, tzinfo=ZoneInfo("Asia/Kolkata")),
        is_published=True,
    )
    ExamBlueprint.objects.create(
        exam_cycle=cycle,
        scoring_policy=scoring,
        code="neet-pg-2026-official",
        name="NEET-PG 2026 official format",
        total_questions=180,
        duration_minutes=210,
        is_published=True,
    )
    other_family = ExamFamily.objects.create(code="other-exam", name="Other exam")
    other_scoring = ScoringPolicy.objects.create(
        exam_family=other_family,
        code="other-standard",
        name="Other standard",
        marks_correct=Decimal("1.00"),
        marks_incorrect=Decimal("0.00"),
        marks_unanswered=Decimal("0.00"),
        is_published=True,
    )
    other_cycle = ExamCycle.objects.create(
        exam_family=other_family,
        code="other-2026-cycle",
        name="Other 2026 cycle",
        starts_at=datetime(2026, 9, 1, 9, 0, tzinfo=ZoneInfo("Asia/Kolkata")),
        is_published=True,
    )
    ExamBlueprint.objects.create(
        exam_cycle=other_cycle,
        scoring_policy=other_scoring,
        code="neet-pg-2026-official",
        name="Same local blueprint code in another family",
        total_questions=100,
        duration_minutes=100,
        is_published=True,
    )

    executor = MigrationExecutor(connection)
    executor.migrate([("curriculum", "0002_examblueprint_delivery_language_and_more")])
    new_apps = executor.loader.project_state(
        [("curriculum", "0002_examblueprint_delivery_language_and_more")]
    ).apps

    migrated_cycle = new_apps.get_model("curriculum", "ExamCycle").objects.get(code="neet-pg-2026")
    migrated_blueprint = new_apps.get_model("curriculum", "ExamBlueprint").objects.get(
        code="neet-pg-2026-official",
        exam_cycle__code="neet-pg-2026",
    )
    assert migrated_cycle.is_single_shift is True
    assert migrated_cycle.internship_completion_cutoff.isoformat() == "2026-09-30"
    assert "recognized MBBS" in migrated_cycle.eligibility_summary
    assert migrated_blueprint.delivery_language == "English"
    assert migrated_blueprint.options_per_question == 4
    assert migrated_blueprint.section_count_may_vary is True
    assert "clause 5.6" in migrated_blueprint.format_caveat
    assert "graduate medical education curriculum" in migrated_blueprint.syllabus_basis
    unrelated = new_apps.get_model("curriculum", "ExamBlueprint").objects.get(
        exam_cycle__code="other-2026-cycle"
    )
    assert unrelated.section_count_may_vary is False
    assert unrelated.format_caveat == ""
    assert unrelated.syllabus_basis == ""


@pytest.mark.postgresql
@pytest.mark.django_db(transaction=True)
def test_0003_backfills_one_foundation_domain_and_links_legacy_topics():
    executor = MigrationExecutor(connection)
    executor.migrate([("curriculum", "0002_examblueprint_delivery_language_and_more")])
    old_apps = executor.loader.project_state(
        [("curriculum", "0002_examblueprint_delivery_language_and_more")]
    ).apps
    ExamFamily = old_apps.get_model("curriculum", "ExamFamily")
    Subject = old_apps.get_model("curriculum", "Subject")
    Topic = old_apps.get_model("curriculum", "Topic")
    family = ExamFamily.objects.create(code="domain-backfill", name="Domain backfill")
    subject = Subject.objects.create(
        exam_family=family,
        code="legacy-subject",
        name="Legacy subject",
        source_title="Legacy taxonomy",
    )
    topic = Topic.objects.create(
        subject=subject,
        code="legacy-topic",
        name="Legacy topic",
    )

    executor = MigrationExecutor(connection)
    executor.migrate([("curriculum", "0003_add_domain_taxonomy")])
    new_apps = executor.loader.project_state([("curriculum", "0003_add_domain_taxonomy")]).apps
    Domain = new_apps.get_model("curriculum", "Domain")
    migrated_topic = new_apps.get_model("curriculum", "Topic").objects.get(pk=topic.pk)
    domain = Domain.objects.get(subject_id=subject.pk, code="legacy-subject-foundations")

    assert migrated_topic.domain_id == domain.pk
    assert domain.source_title == "Legacy taxonomy"
    assert "0003 domain backfill" in domain.source_notes
