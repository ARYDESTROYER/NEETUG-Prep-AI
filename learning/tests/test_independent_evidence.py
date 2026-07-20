from datetime import timedelta
from uuid import uuid4

import pytest
from django.utils import timezone

from accounts.models import Learner
from assessments.models import TestForm as AssessmentForm
from assessments.services import (
    assemble_test_form,
    complete_attempt,
    create_attempt,
    record_response,
    start_attempt,
)
from assessments.tests.helpers import create_environment
from learning.integration import process_completed_attempt
from learning.models import (
    LearnerConceptState,
    LearningEvidence,
    MistakeEntry,
    MistakeStatus,
)
from learning.services import create_gated_forecast

pytestmark = pytest.mark.django_db


def test_forecast_uses_only_requested_family_and_independent_evidence():
    requested = create_environment(total_questions=3, subject_count=1, item_count=3)
    other = create_environment(
        total_questions=3,
        subject_count=1,
        item_count=3,
        exam_family_code="fmge",
    )
    learner = Learner.objects.create()
    LearnerConceptState.objects.create(
        learner=learner,
        concept=requested.concepts[0],
        beta_alpha=101,
        beta_beta=61,
        evidence_count=160,
        unassisted_evidence_count=60,
    )
    LearnerConceptState.objects.create(
        learner=learner,
        concept=other.concepts[0],
        beta_alpha=61,
        beta_beta=1,
        evidence_count=60,
        unassisted_evidence_count=60,
    )
    now = timezone.now()
    LearningEvidence.objects.bulk_create(
        [
            LearningEvidence(
                learner=learner,
                concept=requested.concepts[0],
                is_correct=True,
                is_assisted=True,
                evidence_weight=0.25,
                occurred_at=now,
            )
            for _ in range(100)
        ]
        + [
            LearningEvidence(
                learner=learner,
                concept=requested.concepts[0],
                attempt_id_snapshot=uuid4(),
                is_correct=False,
                occurred_at=now,
            )
            for _ in range(60)
        ]
        + [
            LearningEvidence(
                learner=learner,
                concept=other.concepts[0],
                attempt_id_snapshot=uuid4(),
                is_correct=True,
                occurred_at=now,
            )
            for _ in range(60)
        ]
    )

    snapshot = create_gated_forecast(learner, requested.exam_cycle)

    assert snapshot.is_ready is True
    assert snapshot.evidence_count == 60
    assert snapshot.evidence_coverage == 1
    assert snapshot.median_score is not None
    assert snapshot.median_score < 0


def _complete_one_correct_attempt(*, learner, environment, assisted: bool):
    form = assemble_test_form(
        exam_cycle=environment.exam_cycle,
        blueprint=environment.blueprint,
        weightage_profile=environment.weightage_profile,
        mode=AssessmentForm.Mode.TARGETED,
        learner=learner,
        question_count=1,
        feature_snapshot={"assisted": assisted},
    )
    attempt = create_attempt(learner=learner, test_form=form)
    started_at = timezone.now()
    start_attempt(attempt_id=attempt.id, learner=learner, now=started_at)
    form_item = form.form_items.select_related("item_version").get()
    correct = form_item.item_version.options.get(is_correct=True)
    record_response(
        attempt_id=attempt.id,
        learner=learner,
        item_version_id=form_item.item_version_id,
        selected_option_id=correct.id,
        idempotency_key=f"correct-{attempt.id}",
        now=started_at + timedelta(seconds=5),
    )
    complete_attempt(
        attempt_id=attempt.id,
        learner=learner,
        now=started_at + timedelta(seconds=10),
    )
    process_completed_attempt(attempt)
    return attempt


def test_assisted_correct_answer_cannot_resolve_mistake_without_independent_retest():
    environment = create_environment(total_questions=1, subject_count=1, item_count=3)
    learner = Learner.objects.create()
    LearnerConceptState.objects.create(
        learner=learner,
        concept=environment.concepts[0],
        beta_alpha=10,
        beta_beta=1,
    )
    mistake = MistakeEntry.objects.create(
        learner=learner,
        item_version=environment.items[0],
        concept=environment.concepts[0],
        source_attempt_id=uuid4(),
        error_pattern="KNOWLEDGE_GAP",
        status=MistakeStatus.RETEST_DUE,
        due_at=timezone.now(),
        last_seen_at=timezone.now(),
    )

    _complete_one_correct_attempt(
        learner=learner,
        environment=environment,
        assisted=True,
    )

    mistake.refresh_from_db()
    assert mistake.status == MistakeStatus.RETEST_DUE

    _complete_one_correct_attempt(
        learner=learner,
        environment=environment,
        assisted=False,
    )

    mistake.refresh_from_db()
    assert mistake.status == MistakeStatus.RESOLVED
