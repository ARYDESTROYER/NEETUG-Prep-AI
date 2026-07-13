from __future__ import annotations

import copy
from decimal import Decimal
from io import StringIO

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command

from accounts.models import Learner
from assessments.models import TestForm as AssessmentForm
from assessments.services import (
    assemble_test_form,
    complete_attempt,
    create_attempt,
    record_response,
    start_attempt,
)
from assessments.tests.helpers import AssessmentEnvironment, create_environment
from question_bank.data.sample_catalog import sample_records
from question_bank.models import ItemCalibrationSnapshot, ItemVersion
from question_bank.services.calibration import calibrate_item_version
from question_bank.services.importer import import_records

pytestmark = pytest.mark.django_db


def _completed_response(environment: AssessmentEnvironment, *, correct: bool | None) -> ItemVersion:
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
    start_attempt(attempt_id=attempt.pk, learner=learner)
    form_item = form.form_items.select_related("item_version").get()
    options = form_item.item_version.options
    if correct is None:
        record_response(
            attempt_id=attempt.pk,
            learner=learner,
            item_version_id=form_item.item_version_id,
            omitted=True,
            idempotency_key=f"response-{attempt.pk}",
        )
    else:
        option = (
            options.get(is_correct=True) if correct else options.filter(is_correct=False).first()
        )
        assert option is not None
        record_response(
            attempt_id=attempt.pk,
            learner=learner,
            item_version_id=form_item.item_version_id,
            selected_option_id=option.pk,
            idempotency_key=f"response-{attempt.pk}",
        )
    complete_attempt(attempt_id=attempt.pk, learner=learner)
    return form_item.item_version


def test_calibration_is_evidence_idempotent_and_never_changes_serving_status():
    environment = create_environment(total_questions=1, subject_count=1, item_count=1)
    version = _completed_response(environment, correct=True)
    _completed_response(environment, correct=False)

    dry_run = calibrate_item_version(
        item_version=version,
        min_responses=2,
        operator="psychometrics@example.test",
        dry_run=True,
    )
    assert dry_run.status == "WOULD_CALIBRATE"
    assert dry_run.facility == Decimal("0.50000")
    assert ItemCalibrationSnapshot.objects.count() == 0

    first = calibrate_item_version(
        item_version=version,
        min_responses=2,
        operator="psychometrics@example.test",
    )
    retry = calibrate_item_version(
        item_version=version,
        min_responses=2,
        operator="psychometrics@example.test",
    )

    version.refresh_from_db()
    assert first.status == "CALIBRATED"
    assert first.facility == Decimal("0.50000")
    assert first.difficulty_estimate == Decimal("0.50000")
    assert retry.status == "UNCHANGED"
    assert retry.snapshot_id == first.snapshot_id
    assert version.status == ItemVersion.Status.OPERATIONAL
    assert version.is_current is True
    assert ItemCalibrationSnapshot.objects.count() == 1


def test_new_response_evidence_creates_a_new_immutable_recalibration_snapshot():
    environment = create_environment(total_questions=1, subject_count=1, item_count=1)
    version = _completed_response(environment, correct=True)
    _completed_response(environment, correct=False)
    first = calibrate_item_version(
        item_version=version,
        min_responses=2,
        operator="psychometrics@example.test",
    )
    _completed_response(environment, correct=True)

    second = calibrate_item_version(
        item_version=version,
        min_responses=2,
        operator="psychometrics@example.test",
    )

    assert second.status == "CALIBRATED"
    assert second.snapshot_id != first.snapshot_id
    assert second.sample_size == 3
    assert second.facility == Decimal("0.66667")
    assert ItemCalibrationSnapshot.objects.count() == 2
    snapshot = ItemCalibrationSnapshot.objects.get(pk=first.snapshot_id)
    snapshot.operator = "rewritten"
    with pytest.raises(ValidationError, match="immutable"):
        snapshot.save()
    with pytest.raises(ValidationError, match="immutable"):
        snapshot.delete()


def test_exposed_omissions_reduce_facility_but_never_shown_rows_are_excluded():
    environment = create_environment(total_questions=1, subject_count=1, item_count=1)
    version = _completed_response(environment, correct=True)
    _completed_response(environment, correct=None)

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
    start_attempt(attempt_id=attempt.pk, learner=learner)
    complete_attempt(attempt_id=attempt.pk, learner=learner)

    result = calibrate_item_version(
        item_version=version,
        min_responses=2,
        operator="psychometrics@example.test",
    )

    assert result.status == "CALIBRATED"
    assert result.sample_size == 2
    assert result.facility == Decimal("0.50000")


def test_synthetic_draft_is_skipped_and_never_auto_promoted(seeded_curriculum):
    record = copy.deepcopy(next(sample_records()))
    record["development_only"] = True
    record["development_label"] = "SYNTHETIC DEVELOPMENT FIXTURE"
    record["source"]["provenance"] = "SYNTHETIC_DEVELOPMENT"
    assert import_records([record]).created == 1
    version = ItemVersion.objects.get()

    result = calibrate_item_version(
        item_version=version,
        min_responses=1,
        operator="psychometrics@example.test",
    )

    version.refresh_from_db()
    assert result.status == "SKIPPED"
    assert version.status == ItemVersion.Status.DRAFT
    assert version.is_current is False
    assert ItemCalibrationSnapshot.objects.count() == 0

    output = StringIO()
    call_command(
        "calibrate_question_bank",
        item_version_ids=[str(version.pk)],
        min_responses=1,
        operator="psychometrics@example.test",
        stdout=output,
    )
    version.refresh_from_db()
    assert '"status": "SKIPPED"' in output.getvalue()
    assert version.status == ItemVersion.Status.DRAFT
    assert version.is_current is False


def test_calibration_command_dry_run_reports_without_writes():
    environment = create_environment(total_questions=1, subject_count=1, item_count=1)
    version = _completed_response(environment, correct=True)
    output = StringIO()

    call_command(
        "calibrate_question_bank",
        item_version_ids=[str(version.pk)],
        min_responses=1,
        operator="psychometrics@example.test",
        dry_run=True,
        stdout=output,
    )

    assert '"dry_run": true' in output.getvalue()
    assert '"status": "WOULD_CALIBRATE"' in output.getvalue()
    assert ItemCalibrationSnapshot.objects.count() == 0
