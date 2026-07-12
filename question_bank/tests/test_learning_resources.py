import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from assessments.tests.helpers import create_environment
from question_bank.models import LearningResource, ReviewStatus

pytestmark = pytest.mark.django_db


def test_only_reviewed_versioned_resources_are_operational_and_approved_content_is_immutable():
    environment = create_environment(total_questions=1, item_count=1, subject_count=1)
    resource = LearningResource.objects.create(
        external_id="reviewed-resource",
        version_number=1,
        title="Reviewed resource",
        source=environment.items[0].source,
        url="https://approved.example/resource",
        summary="Clinician-reviewed lesson summary.",
        approval_status=ReviewStatus.APPROVED,
        reviewed_by="medical-editor",
        reviewed_at=timezone.now(),
    )
    resource.concepts.add(environment.concepts[0])

    assert resource.is_approved_for_use is True
    assert LearningResource.objects.operational().get() == resource
    assert len(resource.content_hash) == 64

    resource.summary = "Silently modified after approval."
    with pytest.raises(ValidationError, match="immutable"):
        resource.save()
