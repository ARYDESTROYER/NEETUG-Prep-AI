from __future__ import annotations

from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from assessments.tests.helpers import create_environment
from question_bank.models import LearningResource, ReviewStatus
from question_bank.services.reporting import content_readiness_report

pytestmark = pytest.mark.django_db


def _approved_resource(*, environment, concept_index: int) -> LearningResource:
    resource = LearningResource.objects.create(
        external_id=f"readiness-resource-{concept_index}",
        title=f"Reviewed resource {concept_index}",
        source=environment.items[0].source,
        summary="Clinician-reviewed readiness fixture.",
        approval_status=ReviewStatus.APPROVED,
        reviewed_by="medical-editor@example.test",
        reviewed_at=timezone.now(),
    )
    resource.concepts.add(environment.concepts[concept_index])
    return resource


def test_readiness_reports_weighted_item_and_resource_deficits_without_content():
    environment = create_environment(total_questions=2, subject_count=2, item_count=2)
    _approved_resource(environment=environment, concept_index=0)

    report = content_readiness_report(exam_cycle=environment.exam_cycle)

    assert report["configuration_available"] is True
    assert report["full_mock_count_ready"] is True
    assert report["subject_coverage_ready"] is True
    assert report["resource_coverage_ready"] is False
    assert report["content_serving_ready"] is False
    assert report["psychometric_launch_ready"] is None
    assert len(report["subjects"]) == 2
    assert sum(row["operational_items"] for row in report["subjects"]) == 2
    assert {row["approved_learning_resources"] for row in report["subjects"]} == {0, 1}
    serialized = str(report).casefold()
    assert "stem" not in serialized
    assert "is_correct" not in serialized
    assert "option" not in serialized
    assert "explanation" not in serialized


def test_readiness_becomes_true_only_after_every_weighted_subject_has_a_resource():
    environment = create_environment(total_questions=2, subject_count=2, item_count=2)
    _approved_resource(environment=environment, concept_index=0)
    _approved_resource(environment=environment, concept_index=1)

    report = content_readiness_report(exam_cycle=environment.exam_cycle)

    assert report["resource_coverage_ready"] is True
    assert report["content_serving_ready"] is True
    assert report["psychometric_launch_ready"] is None
    assert report["reasons"] == []


def test_readiness_command_can_fail_ci_when_governed_content_is_not_ready():
    output = StringIO()

    with pytest.raises(CommandError, match="not satisfied"):
        call_command("report_content_readiness", fail_not_ready=True, stdout=output)

    assert '"content_serving_ready": false' in output.getvalue()
