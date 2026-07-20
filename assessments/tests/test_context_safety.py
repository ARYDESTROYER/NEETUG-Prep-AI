from types import SimpleNamespace

import pytest

from assessments.citations import learner_citation_display
from assessments.item_context import (
    SelectionReason,
    build_selection_rationale_snapshot,
    build_source_snapshot,
    learner_selection_rationale,
    learner_source_display,
)


def test_citation_projection_rejects_invalid_containers_and_sanitizes_each_entry():
    assert learner_citation_display(None) == []

    displayed = learner_citation_display(
        [
            "not a citation",
            {
                "title": None,
                "url": " https://example.test/reviewed-source ",
                "support": "  reviewed   support  ",
                "source_id": "internal-id-must-not-cross-the-api",
            },
            {
                "title": "   ",
                "url": "http:///missing-host",
                "support": None,
            },
        ]
    )

    assert displayed == [
        {
            "title": "Reviewed source",
            "url": "https://example.test/reviewed-source",
            "support": "reviewed support",
        },
        {"title": "Reviewed source", "url": "", "support": ""},
    ]
    assert "source_id" not in str(displayed)


def test_citation_projection_caps_count_and_text_lengths():
    displayed = learner_citation_display(
        [
            {
                "title": "t" * 600,
                "url": f"https://example.test/{index}",
                "support": "s" * 2_100,
            }
            for index in range(25)
        ]
    )

    assert len(displayed) == 20
    assert len(displayed[0]["title"]) == 500
    assert len(displayed[0]["support"]) == 2_000
    assert displayed[-1]["url"] == "https://example.test/19"


@pytest.mark.parametrize(
    ("mode", "weak_subjects", "targets", "features", "expected"),
    [
        (
            "TARGETED",
            {"subject-1"},
            set(),
            {"assisted": True},
            SelectionReason.GUIDED_REMEDIATION,
        ),
        (
            "MIXED",
            {"subject-1"},
            set(),
            {},
            SelectionReason.WEAK_SUBJECT_CHECK,
        ),
        (
            "UNRECOGNIZED_MODE",
            set(),
            set(),
            {},
            SelectionReason.ASSESSMENT_BLUEPRINT,
        ),
    ],
)
def test_selection_snapshot_explains_additional_policy_paths(
    mode,
    weak_subjects,
    targets,
    features,
    expected,
):
    snapshot = build_selection_rationale_snapshot(
        mode=mode,
        subject_id="subject-1",
        subject_name="Medicine",
        concept_id="concept-1",
        concept_name="Acid-base interpretation",
        weak_subject_ids=weak_subjects,
        target_concept_ids=targets,
        feature_snapshot=features,
        weightage=None,
    )

    assert snapshot["code"] == expected
    assert snapshot["label"]
    assert "Medicine" in snapshot["detail"] or expected == SelectionReason.ASSESSMENT_BLUEPRINT
    assert snapshot["weightage"] is None


def test_learner_rationale_rejects_incomplete_targets_and_invalid_weightage():
    form_item = SimpleNamespace(
        selection_metadata={
            "selection_rationale": {
                "code": SelectionReason.WEAK_CONCEPT_RETEST,
                "subject": {"id": "subject-1", "name": ""},
                "concept": {"id": "", "name": "Hidden concept"},
                "weightage": {
                    "expected_questions": 0,
                    "total_questions": 180,
                    "provenance": "INTERNAL",
                    "is_official": False,
                },
            }
        }
    )

    displayed = learner_selection_rationale(form_item, include_details=True)

    assert displayed["code"] == SelectionReason.WEAK_CONCEPT_RETEST
    assert displayed["subject"] is None
    assert displayed["concept"] is None
    assert displayed["weightage"] is None
    assert "this concept" in displayed["detail"]


def test_learner_rationale_downgrades_inconsistent_official_weightage_claim():
    form_item = SimpleNamespace(
        selection_metadata={
            "selection_rationale": {
                "code": SelectionReason.ROUTINE_STRENGTH_CHECK,
                "detail": "  Frozen   editorial rationale. ",
                "subject": {"id": "subject-1", "name": "Medicine"},
                "concept": {"id": "concept-1", "name": "Cardiology"},
                "weightage": {
                    "profile_name": "Editorial NEET-PG estimate",
                    "expected_questions": 20,
                    "total_questions": 180,
                    "provenance": "INTERNAL",
                    "is_official": True,
                    "confidence": "LOW",
                    "entry_confidence": "LOW",
                    "basis_label": "",
                    "disclaimer": "Not an official NBEMS allocation.",
                },
            }
        }
    )

    displayed = learner_selection_rationale(form_item, include_details=True)

    assert displayed["detail"] == "Frozen editorial rationale."
    assert displayed["concept"] == {"id": "concept-1", "name": "Cardiology"}
    assert displayed["weightage"]["is_official"] is False
    assert displayed["weightage"]["basis_label"] == (
        "Editorial estimate, not an official NBEMS allocation"
    )


def test_source_projection_uses_conservative_fallbacks_for_malformed_legacy_metadata():
    source = SimpleNamespace(
        provenance="UNREVIEWED_CUSTOM_VALUE",
        title="  Reviewed   fallback source ",
        publisher="  Clinical   publisher ",
        publication_year=2024,
        url="https://example.test/source",
    )
    form_item = SimpleNamespace(
        selection_metadata="legacy-non-object-metadata",
        item_version=SimpleNamespace(
            source=source,
            source_citation="  Internal   reviewed citation. ",
        ),
    )

    displayed = learner_source_display(form_item, include_details=True)

    assert displayed == {
        "kind": "REVIEWED_SOURCE",
        "label": "Reviewed question source",
        "official_exam_question": False,
        "title": "Reviewed fallback source",
        "publisher": "Clinical publisher",
        "publication_year": 2024,
        "citation": "Internal reviewed citation.",
        "url": "https://example.test/source",
    }


def test_source_snapshot_bounds_non_text_fields_without_claiming_official_exam_status():
    snapshot = build_source_snapshot(
        provenance="UNKNOWN",
        title=None,
        publisher=None,
        publication_year=None,
    )

    assert snapshot == {
        "kind": "REVIEWED_SOURCE",
        "label": "Reviewed question source",
        "title": "Reviewed source record",
        "publisher": None,
        "publication_year": None,
        "official_exam_question": False,
    }
