import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import Learner
from assessments.tests.helpers import create_environment
from learning.models import ForecastSnapshot
from learning.services import preparedness_progress


def _forecast(**overrides):
    defaults = {
        "is_ready": False,
        "evidence_count": 0,
        "evidence_coverage": 0.0,
        "lower_80": None,
        "median_score": None,
        "upper_80": None,
        "calibration": {
            "status": "NO_ELIGIBLE_FULL_MOCKS",
            "eligible_mock_count": 0,
        },
    }
    defaults.update(overrides)
    return ForecastSnapshot(**defaults)


def test_preparedness_requires_a_positive_target_without_discarding_evidence():
    summary = preparedness_progress(
        Learner(target_score=None),
        _forecast(evidence_count=30, evidence_coverage=0.3),
    )

    assert summary["state"] == "TARGET_REQUIRED"
    assert summary["metric"] == "TARGET_REQUIRED"
    assert summary["progress_percent"] == 0
    assert summary["evidence"]["gate_progress"] == 0.5
    assert "current evidence remains saved" in summary["detail"]


def test_locked_preparedness_uses_the_leading_real_evidence_gate():
    concept_path = preparedness_progress(
        Learner(target_score=600),
        _forecast(evidence_count=30, evidence_coverage=0.3),
    )
    mock_path = preparedness_progress(
        Learner(target_score=600),
        _forecast(
            calibration={
                "status": "LIMITED_FULL_MOCK_SAMPLE",
                "eligible_mock_count": 2,
            }
        ),
    )

    assert concept_path["state"] == "EARLY_BASELINE"
    assert concept_path["metric"] == "EVIDENCE_READINESS"
    assert concept_path["progress_percent"] == 10
    assert concept_path["evidence"]["leading_path"] == "CONCEPT_EVIDENCE"
    assert "not a score estimate" in concept_path["detail"]
    assert mock_path["progress_percent"] == 13.3
    assert mock_path["evidence"]["leading_path"] == "FULL_MOCKS"
    assert "2/3 eligible full mocks" in mock_path["detail"]

    gate_complete_but_locked = preparedness_progress(
        Learner(target_score=600),
        _forecast(evidence_count=60, evidence_coverage=0.6),
    )
    assert gate_complete_but_locked["evidence"]["gate_progress"] == 1
    assert gate_complete_but_locked["progress_percent"] == 20
    assert "first 20%" in gate_complete_but_locked["disclosure"]
    assert "remaining 80%" in gate_complete_but_locked["disclosure"]


@pytest.mark.parametrize(
    ("lower_80", "upper_80", "expected_state", "expected_percent"),
    [
        (300, 500, "PROVISIONAL_BELOW_TARGET", 60),
        (420, 620, "TARGET_WITHIN_RANGE", 76),
        (610, 680, "CONSERVATIVE_TARGET_REACHED", 100),
    ],
)
def test_ready_preparedness_uses_conservative_range_edge_against_target(
    lower_80,
    upper_80,
    expected_state,
    expected_percent,
):
    summary = preparedness_progress(
        Learner(target_score=600),
        _forecast(
            is_ready=True,
            evidence_count=90,
            evidence_coverage=0.75,
            lower_80=lower_80,
            median_score=(lower_80 + upper_80) / 2,
            upper_80=upper_80,
            calibration={"status": "EARLY_FULL_MOCK_SIGNAL", "eligible_mock_count": 3},
        ),
    )

    assert summary["state"] == expected_state
    assert summary["metric"] == "EVIDENCE_AND_CONSERVATIVE_SCORE"
    assert summary["progress_percent"] == expected_percent
    assert "lower edge" in summary["detail"]
    assert "not a probability" in summary["disclosure"]


def test_forecast_unlock_cannot_reduce_the_reserved_baseline_segment():
    locked = preparedness_progress(
        Learner(target_score=600),
        _forecast(evidence_count=60, evidence_coverage=0.6),
    )
    unlocked = preparedness_progress(
        Learner(target_score=600),
        _forecast(
            is_ready=True,
            evidence_count=60,
            evidence_coverage=0.6,
            lower_80=0,
            median_score=120,
            upper_80=240,
            calibration={"status": "EARLY_FULL_MOCK_SIGNAL", "eligible_mock_count": 3},
        ),
    )

    assert locked["progress_percent"] == 20
    assert unlocked["progress_percent"] == 20


@pytest.mark.django_db
def test_progress_api_exposes_preparedness_contract_for_global_learner_bar():
    environment = create_environment(total_questions=180, subject_count=1, item_count=1)
    learner = Learner.objects.create(target_score=600)
    client = APIClient()
    client.force_authenticate(user=learner)

    response = client.get(reverse("progress"))
    lightweight_response = client.get(reverse("preparedness"))

    assert response.status_code == 200
    expected = preparedness_progress(
        learner,
        ForecastSnapshot.objects.filter(
            learner=learner,
            exam_cycle=environment.exam_cycle,
        ).first(),
    )
    assert response.data["preparedness"] == expected
    assert lightweight_response.status_code == 200
    assert lightweight_response.data == expected
    assert response.data["preparedness"]["state"] == "BASELINE_LOCKED"
    assert response.data["preparedness"]["target_score"] == 600
