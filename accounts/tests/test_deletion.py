from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.models import Learner
from accounts.services import delete_learner_data
from assessments.models import Attempt, ResponseEvent
from assessments.models import TestForm as AssessmentForm
from assessments.services import (
    assemble_test_form,
    create_attempt,
    record_response,
    start_attempt,
)
from assessments.tests.helpers import create_environment

pytestmark = pytest.mark.django_db


def test_learner_erasure_removes_append_only_response_events_before_cascade():
    environment = create_environment(total_questions=1, subject_count=1, item_count=1)
    learner = Learner.objects.create()
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.MIXED,
        learner=learner,
        question_count=1,
    )
    attempt = create_attempt(learner=learner, test_form=form)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.pk, learner=learner, now=started_at)
    form_item = form.form_items.select_related("item_version").get()
    correct_option = form_item.item_version.options.get(is_correct=True)
    record_response(
        attempt_id=attempt.pk,
        learner=learner,
        item_version_id=form_item.item_version_id,
        selected_option_id=correct_option.pk,
        idempotency_key="privacy-erasure-response",
        now=started_at + timedelta(seconds=5),
    )

    assert ResponseEvent.objects.filter(learner=learner).count() == 1

    result = delete_learner_data(learner_id=learner.pk)

    assert result.learner_id == str(learner.pk)
    assert not Learner.objects.filter(pk=learner.pk).exists()
    assert not Attempt.objects.filter(pk=attempt.pk).exists()
    assert not ResponseEvent.objects.filter(learner_id=learner.pk).exists()
