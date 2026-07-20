from __future__ import annotations

import io
import json

import pytest
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.db import models

from curriculum.models import (
    ExamBlueprint,
    Subject,
    WeightageEvidenceArtifact,
    WeightageEvidenceGroupMembership,
    WeightageEvidenceObservation,
    WeightageEvidenceSource,
    WeightageProfile,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def profile() -> WeightageProfile:
    call_command("seed_neetpg_curriculum", verbosity=0)
    return WeightageProfile.objects.select_related("blueprint__exam_cycle__exam_family").get(
        code="neet-pg-2026-editorial-allocation-v1"
    )


def test_seed_loads_normalized_excluded_evidence_without_changing_profile(
    profile: WeightageProfile,
) -> None:
    sources = profile.evidence_sources.all()
    assert sources.count() == 8
    assert WeightageEvidenceObservation.objects.filter(source__profile=profile).count() == 109
    assert WeightageEvidenceArtifact.objects.filter(source__profile=profile).count() == 8
    assert (
        WeightageEvidenceGroupMembership.objects.filter(
            observation__source__profile=profile
        ).count()
        == 41
    )
    assert profile.provenance == WeightageProfile.Provenance.EDITORIAL
    assert profile.is_official is False
    assert profile.total_expected_questions == 180
    assert not sources.filter(use_status=WeightageEvidenceSource.UseStatus.INCLUDED).exists()
    assert not WeightageEvidenceObservation.objects.filter(
        source__profile=profile,
        is_included_in_profile=True,
    ).exists()

    current_official = sources.get(source_key="nbems-neet-pg-2026-bulletin-format")
    assert current_official.is_official_source is True
    assert current_official.claim_scope == WeightageEvidenceSource.ClaimScope.FORMAT_ONLY
    assert current_official.declared_question_total == 180
    assert current_official.observations.count() == 0
    assert current_official.can_inform_planning is False
    assert current_official.retrieved_artifact.artifact_sha256 == (
        "dc60d2bb5379f8cde413b02b97254703dd1a79446933575dfea323193b84fa1d"
    )
    assert current_official.retrieved_artifact.artifact_byte_size == 7_281_061

    historical = sources.get(source_key="nbe-neet-pg-2017-official-distribution")
    assert historical.is_official_source is True
    assert historical.declared_question_total == 300
    assert historical.use_status == WeightageEvidenceSource.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL
    assert historical.is_blueprint_total_compatible is False
    assert historical.observations.count() == 15
    assert historical.retrieved_artifact.artifact_sha256 == (
        "04aa7138b4faf05c9cd917aa49e19c3f83857c4c5fc484c7764a5b0397462321"
    )
    assert historical.retrieved_artifact.artifact_byte_size == 1_214_092

    excluded = sources.filter(
        use_status=WeightageEvidenceSource.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL
    )
    assert excluded.count() == 7
    assert all(source.declared_question_total in {200, 300} for source in excluded)
    secondary_artifacts = WeightageEvidenceArtifact.objects.filter(
        source__profile=profile,
        source__provenance_tier=WeightageEvidenceSource.ProvenanceTier.SECONDARY_PUBLISHER,
    )
    assert secondary_artifacts.count() == 6
    assert all(
        not artifact.artifact_sha256 and artifact.digest_unavailable_reason
        for artifact in secondary_artifacts
    )

    diginerve = sources.get(source_key="diginerve-neet-pg-subject-wise-weightage")
    assert diginerve.declared_question_total == 300
    assert diginerve.use_status == WeightageEvidenceSource.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL
    assert diginerve.observations.count() == 14
    assert (
        sum(observation.estimated_questions or 0 for observation in diginerve.observations.all())
        == 300
    )
    assert (
        WeightageEvidenceGroupMembership.objects.filter(observation__source=diginerve).count() == 7
    )
    assert "not treated as independent corroboration" in diginerve.notes


def test_seed_is_idempotent_and_fingerprints_are_stable(profile: WeightageProfile) -> None:
    source_fingerprints = dict(
        profile.evidence_sources.values_list("source_key", "evidence_fingerprint")
    )
    observation_fingerprints = set(
        WeightageEvidenceObservation.objects.filter(source__profile=profile).values_list(
            "evidence_fingerprint", flat=True
        )
    )

    output = io.StringIO()
    call_command("seed_neetpg_weightage_evidence", stdout=output)

    assert "0 source(s) and 0 observation(s) appended" in output.getvalue()
    assert source_fingerprints == dict(
        profile.evidence_sources.values_list("source_key", "evidence_fingerprint")
    )
    assert observation_fingerprints == set(
        WeightageEvidenceObservation.objects.filter(source__profile=profile).values_list(
            "evidence_fingerprint", flat=True
        )
    )


def test_secondary_source_cannot_claim_official_status(profile: WeightageProfile) -> None:
    with pytest.raises(ValidationError, match="Only current or historical primary-source tiers"):
        WeightageEvidenceSource.objects.create(
            profile=profile,
            source_key="invalid-secondary-official-claim",
            version=1,
            source_title="Secondary source",
            source_url="https://example.com/secondary",
            accessed_on=profile.created_at.date(),
            methodology="Undisclosed estimate.",
            declared_question_total=200,
            claim_scope=WeightageEvidenceSource.ClaimScope.SUBJECT_WEIGHTAGE,
            provenance_tier=WeightageEvidenceSource.ProvenanceTier.SECONDARY_PUBLISHER,
            is_official_source=True,
            confidence=WeightageEvidenceSource.Confidence.LOW,
            use_status=WeightageEvidenceSource.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL,
            exclusion_reason="Different total.",
            reviewer="test-reviewer",
        )


def test_incompatible_total_cannot_be_included(profile: WeightageProfile) -> None:
    with pytest.raises(ValidationError, match="different exam total"):
        WeightageEvidenceSource.objects.create(
            profile=profile,
            source_key="invalid-stale-inclusion",
            version=1,
            source_title="Stale allocation",
            source_url="https://example.com/stale",
            accessed_on=profile.created_at.date(),
            methodology="Historical estimate.",
            declared_question_total=200,
            claim_scope=WeightageEvidenceSource.ClaimScope.SUBJECT_WEIGHTAGE,
            provenance_tier=WeightageEvidenceSource.ProvenanceTier.SECONDARY_PUBLISHER,
            is_official_source=False,
            confidence=WeightageEvidenceSource.Confidence.LOW,
            use_status=WeightageEvidenceSource.UseStatus.INCLUDED,
            reviewer="test-reviewer",
        )


def test_excluded_source_observation_cannot_enter_profile(profile: WeightageProfile) -> None:
    source = profile.evidence_sources.get(source_key="collegedunia-neet-pg-2026-weightage")
    subject = Subject.objects.get(exam_family=profile.blueprint.exam_cycle.exam_family, code="ent")
    with pytest.raises(ValidationError, match="planning-eligible evidence"):
        WeightageEvidenceObservation.objects.create(
            source=source,
            subject=subject,
            source_subject_label="New incompatible observation",
            subject_scope=WeightageEvidenceObservation.SubjectScope.EXACT_SUBJECT,
            estimated_questions=1,
            confidence=WeightageEvidenceSource.Confidence.LOW,
            is_included_in_profile=True,
            reviewer="test-reviewer",
        )


def test_evidence_rows_are_append_only(profile: WeightageProfile) -> None:
    source = profile.evidence_sources.get(source_key="nbems-neet-pg-2026-bulletin-format")
    source.notes = "Forbidden rewrite"
    with pytest.raises(ValidationError, match="append-only"):
        source.save()
    with pytest.raises(ValidationError, match="append-only"):
        profile.evidence_sources.filter(pk=source.pk).update(notes="Forbidden bulk rewrite")
    with pytest.raises(ValidationError, match="append-only"):
        source.delete()

    observation = WeightageEvidenceObservation.objects.filter(source__profile=profile).first()
    assert observation is not None
    with pytest.raises(ValidationError, match="append-only"):
        WeightageEvidenceObservation.objects.filter(pk=observation.pk).delete()

    artifact = source.retrieved_artifact
    artifact.artifact_byte_size = 1
    with pytest.raises(ValidationError, match="append-only"):
        artifact.save()

    membership = WeightageEvidenceGroupMembership.objects.filter(
        observation__source__profile=profile
    ).first()
    assert membership is not None
    with pytest.raises(ValidationError, match="append-only"):
        membership.delete()


def test_grouped_values_are_discoverable_without_invented_subject_splits(
    profile: WeightageProfile,
) -> None:
    dermatology = profile.entries.select_related("subject").get(subject__code="dermatology").subject
    grouped_for_dermatology = WeightageEvidenceObservation.objects.filter(
        source__profile=profile,
        subject_memberships__subject=dermatology,
    ).distinct()

    assert grouped_for_dermatology.count() == 6
    assert all(
        observation.subject_scope == WeightageEvidenceObservation.SubjectScope.GROUPED_SUBJECTS
        for observation in grouped_for_dermatology
    )
    memberships = WeightageEvidenceGroupMembership.objects.filter(
        observation__in=grouped_for_dermatology,
        subject=dermatology,
    )
    assert memberships.count() == 6
    assert all(not membership.receives_numeric_allocation for membership in memberships)
    assert memberships.filter(role=WeightageEvidenceGroupMembership.Role.ALLIED).count() == 6


def test_manifest_is_bound_to_exact_target_and_profile_entries(
    profile: WeightageProfile,
) -> None:
    entry = profile.entries.get(subject__code="radiodiagnosis")
    models.QuerySet(model=type(entry)).filter(pk=entry.pk).update(is_current=False)
    with pytest.raises(CommandError, match="duplicate or non-current subject entries"):
        call_command("seed_neetpg_weightage_evidence", verbosity=0)


def test_seed_detects_out_of_band_metadata_drift(profile: WeightageProfile) -> None:
    source = profile.evidence_sources.get(source_key="pw-neet-pg-2026-subject-weightage")
    models.QuerySet(model=WeightageEvidenceSource).filter(pk=source.pk).update(
        notes="Out-of-band rewrite"
    )

    with pytest.raises(CommandError, match="Weightage evidence drift"):
        call_command("seed_neetpg_weightage_evidence", verbosity=0)


def test_report_exposes_exclusions_and_zero_planning_eligible_sources(
    profile: WeightageProfile,
) -> None:
    output = io.StringIO()
    call_command("report_neetpg_weightage_evidence", format="json", stdout=output)
    payload = json.loads(output.getvalue())

    assert payload["profile"]["code"] == profile.code
    assert payload["profile"]["is_official"] is False
    assert payload["profile"]["target_question_total"] == 180
    assert payload["summary"] == {
        "artifact_digest_unavailable_count": 6,
        "artifact_receipt_count": 8,
        "excluded_incompatible_total_source_count": 7,
        "grouped_membership_count": 41,
        "included_observation_count": 0,
        "observation_count": 109,
        "official_format_only_source_count": 1,
        "planning_eligible_source_count": 0,
        "source_count": 8,
        "use_status_counts": {
            "EXCLUDED_INCOMPATIBLE_TOTAL": 7,
            "FORMAT_ONLY": 1,
        },
        "verified_artifact_count": 2,
    }
    assert all(not source["can_inform_planning"] for source in payload["sources"])
    grouped = [
        observation
        for source in payload["sources"]
        for observation in source["observations"]
        if observation["subject_scope"]
        == WeightageEvidenceObservation.SubjectScope.GROUPED_SUBJECTS
    ]
    assert grouped
    assert all(observation["group_member_subject_codes"] for observation in grouped)
    assert all(
        not membership["receives_numeric_allocation"]
        for observation in grouped
        for membership in observation["group_memberships"]
    )


def test_no_new_weightage_profile_is_published_by_evidence_seed(
    profile: WeightageProfile,
) -> None:
    before = list(
        ExamBlueprint.objects.get(pk=profile.blueprint_id).weightage_profiles.values_list(
            "pk", flat=True
        )
    )
    call_command("seed_neetpg_weightage_evidence", verbosity=0)
    after = list(
        ExamBlueprint.objects.get(pk=profile.blueprint_id).weightage_profiles.values_list(
            "pk", flat=True
        )
    )
    assert after == before == [profile.pk]


def test_evidence_fingerprint_binds_exact_exam_cycle(profile: WeightageProfile) -> None:
    source = profile.evidence_sources.get(source_key="nbems-neet-pg-2026-bulletin-format")

    payload = source.fingerprint_payload()

    assert payload["exam_family_code"] == "neet-pg"
    assert payload["exam_cycle_code"] == "neet-pg-2026"
    assert payload["exam_cycle_version"] == profile.blueprint.exam_cycle.version


def test_planning_eligible_source_allows_explicit_observation_subset(
    profile: WeightageProfile,
) -> None:
    source = WeightageEvidenceSource.objects.create(
        profile=profile,
        source_key="future-compatible-reviewed-analysis",
        version=1,
        source_title="Future compatible reviewed analysis fixture",
        source_url="https://example.org/reviewed-analysis",
        accessed_on=profile.created_at.date(),
        methodology="Fixture with an explicit observation-selection step.",
        declared_question_total=180,
        claim_scope=WeightageEvidenceSource.ClaimScope.SUBJECT_WEIGHTAGE,
        provenance_tier=WeightageEvidenceSource.ProvenanceTier.INTERNAL_ANALYSIS,
        is_official_source=False,
        confidence=WeightageEvidenceSource.Confidence.LOW,
        use_status=WeightageEvidenceSource.UseStatus.INCLUDED,
        reviewer="test-reviewer",
    )
    subject = Subject.objects.get(
        exam_family=profile.blueprint.exam_cycle.exam_family,
        code="anatomy",
    )

    observation = WeightageEvidenceObservation.objects.create(
        source=source,
        subject=subject,
        source_subject_label="Anatomy candidate estimate",
        subject_scope=WeightageEvidenceObservation.SubjectScope.EXACT_SUBJECT,
        estimated_questions=7,
        confidence=WeightageEvidenceSource.Confidence.LOW,
        is_included_in_profile=False,
        reviewer="test-reviewer",
    )

    assert source.can_inform_planning is True
    assert observation.is_included_in_profile is False
