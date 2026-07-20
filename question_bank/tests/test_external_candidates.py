from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db.models.query import QuerySet
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

import question_bank.models as question_bank_models
from accounts.models import Learner
from assessments.models import TestForm
from assessments.services import assemble_test_form, complete_attempt, create_attempt, start_attempt
from curriculum.models import Concept, Subject, WeightageEntry
from question_bank.models import (
    ContentReviewDecision,
    ContentSource,
    ExternalCandidateAdaptation,
    ExternalCandidateAdaptationDecision,
    ExternalCandidateProvenance,
    ExternalDatasetRightsDecision,
    ExternalDatasetSnapshot,
    ExternalQuestionCandidate,
    Item,
    ItemConcept,
    ItemOption,
    ItemVersion,
    external_candidate_content_hash,
    stem_fingerprint,
)
from question_bank.services.external_candidates import (
    ALLOWED_DATASETS,
    COLLEGEDUNIA_BLOCKED_DATASET_ID,
    PREPP_NEETPG_2025_BLOCKED_DATASET_ID,
    ExternalCandidateImportError,
    blocked_dataset_manifest,
    blocked_dataset_manifests,
    collegedunia_blocked_question_origin,
    create_candidate_adaptation,
    mark_mapping_human_reviewed,
    promote_candidate_to_governed_draft,
    record_adaptation_decision,
    record_dataset_rights_review,
    resolve_allowed_partition,
    stage_external_records,
)
from question_bank.services.importer import import_records
from question_bank.services.review import review_content_source, review_item_version
from question_bank.services.validation import create_revision, promote_to_operational

pytestmark = pytest.mark.django_db


def _privileged_fixture_insert(instance):
    """Create immutable external fixture state without exposing an app capability."""

    if isinstance(instance, ExternalQuestionCandidate):
        instance.stem_fingerprint = stem_fingerprint(instance.stem)
        instance.content_hash = external_candidate_content_hash(
            stem=instance.stem,
            options=instance.options,
            correct_labels=instance.correct_labels,
            explanation=instance.explanation,
            question_kind=instance.question_kind,
            language=instance.language,
            content_role=instance.content_role,
        )
    instance.save_base(force_insert=True)
    return instance


def careqa_row(*, row_id: str = "care-1", question: str = "Which receptor is blocked?") -> dict:
    return {
        "exam_id": 101,
        "question": question,
        "op1": "Alpha one",
        "op2": "Beta one",
        "op3": "Dopamine two",
        "op4": "Muscarinic one",
        "cop": 2,
        "year": 2024,
        "category": "Pharmacology",
        "unique_id": row_id,
    }


def stage_careqa(rows, **kwargs):
    dataset = ALLOWED_DATASETS["HPAI-BSC/CareQA"]
    return stage_external_records(
        rows,
        dataset_id=dataset.dataset_id,
        revision=dataset.revision,
        config="CareQA_en",
        split="test",
        **kwargs,
    )


@pytest.fixture
def governed_external_case(seeded_curriculum, monkeypatch):
    dataset = ALLOWED_DATASETS["HPAI-BSC/CareQA"]
    partition = replace(
        dataset.partitions[0],
        expected_rows=1,
        expected_source_file_sha256="d" * 64,
        expected_normalized_file_sha256="d" * 64,
    )
    monkeypatch.setitem(
        ALLOWED_DATASETS,
        dataset.dataset_id,
        replace(dataset, partitions=(partition,)),
    )
    subject = Subject.objects.get(code="pharmacology")
    concept = Concept.objects.get(
        topic__subject=subject,
        code="general-pharmacology-broad-review",
    )
    weightage = WeightageEntry.objects.get(
        subject=subject,
        is_current=True,
        profile__blueprint__exam_cycle__is_current=True,
    )
    snapshot = _privileged_fixture_insert(
        ExternalDatasetSnapshot(
            dataset_id=dataset.dataset_id,
            revision=dataset.revision,
            config="CareQA_en",
            split="test",
            dataset_url="https://example.org/dataset/revision",
            dataset_card_url="https://example.org/dataset",
            dataset_card_license_name="CC BY 4.0",
            dataset_card_license_url="https://creativecommons.org/licenses/by/4.0/",
            dataset_card_license_assertion="Fixture card assertion only.",
            adapter="careqa",
            adapter_version="external-candidates-v1",
            language="en",
            content_role=ExternalDatasetSnapshot.ContentRole.ASSESSMENT_CANDIDATE,
            manifest_hash="b" * 64,
            expected_rows=1,
            source_file_sha256="d" * 64,
            source_file_locator="https://example.org/source.json",
            normalized_file_sha256="d" * 64,
            normalization_method="identity-json-v1",
        )
    )

    def make_candidate(index: int):
        candidate = ExternalQuestionCandidate(
            content_role=ExternalDatasetSnapshot.ContentRole.ASSESSMENT_CANDIDATE,
            question_kind=ExternalQuestionCandidate.QuestionKind.SINGLE_BEST_ANSWER,
            language="en",
            stem=f"Which source fixture option is correct in case {index}?",
            options=[{"label": label, "text": f"Source {label} case {index}"} for label in "ABCD"],
            correct_labels=["B"],
            explanation="",
            mapped_subject=subject,
            mapped_domain=concept.topic.domain,
            mapped_topic=concept.topic,
            mapped_concept=concept,
            mapped_weightage_entry=weightage,
            mapping_status=ExternalQuestionCandidate.MappingStatus.HUMAN_REVIEWED,
            mapping_confidence=Decimal("1.000"),
            mapping_method="human-editorial-review",
            taxonomy_map_version="fixture-map-v1",
            mapping_reviewed_by="Taxonomy editor",
            mapping_reviewed_at=timezone.now(),
            mapping_review_notes="Fixture mapping review.",
        )
        candidate.full_clean(exclude=("content_hash", "stem_fingerprint"))
        _privileged_fixture_insert(candidate)
        provenance = _privileged_fixture_insert(
            ExternalCandidateProvenance(
                snapshot=snapshot,
                candidate=candidate,
                source_row_id=f"fixture-row-{index}",
                source_row_index=index - 1,
                source_record_hash=hashlib.sha256(f"source-{index}".encode()).hexdigest(),
                source_year="2024",
                source_url=f"https://example.org/source/{index}",
            )
        )
        return candidate, provenance

    def adapt(
        candidate,
        provenance,
        index: int,
        *,
        approve: bool = True,
        transformation_method: str = "RATIONALE",
    ):
        payload = {
            "stem": f"Which reviewed adapted option is correct in case {index}?",
            "options": [
                {
                    "label": label,
                    "text": f"Adapted {label} case {index}",
                    "rationale": f"Rationale {label}.",
                }
                for label in "ABCD"
            ],
            "correct_label": "B",
            "explanation": "Reviewed clinical explanation.",
            "option_lineage": {label: label for label in "ABCD"},
            "evidence_citations": [
                {
                    "title": "Reviewed clinical guideline",
                    "url": "https://example.org/guideline",
                }
            ],
        }
        adaptation = create_candidate_adaptation(
            candidate=candidate,
            provenance=provenance,
            payload=payload,
            authored_by="Author",
            transformation_method=transformation_method,
            transformation_version=f"fixture-v{index}",
            transformation_notes="Reviewed rationale transformation with preserved key.",
            idempotency_key=f"case-adaptation-{index}",
        )
        if approve:
            record_adaptation_decision(
                adaptation=adaptation,
                gate="EDITOR",
                decision="APPROVED",
                reviewer="Editor",
                notes="Adaptation and lineage checked.",
                idempotency_key=f"case-editor-{index}",
            )
            record_adaptation_decision(
                adaptation=adaptation,
                gate="INDEPENDENT",
                decision="APPROVED",
                reviewer="Clinician",
                notes="Key, explanation, and evidence checked.",
                idempotency_key=f"case-clinical-{index}",
            )
            candidate.refresh_from_db()
        return adaptation, payload

    def approve_rights(*, key: str = "case-rights", expires_at=None, **overrides):
        values = {
            "snapshot": snapshot,
            "decision": "APPROVED",
            "reviewer": "Rights counsel",
            "notes": "Fixture source chain and reuse terms reviewed.",
            "idempotency_key": key,
            "provenance_basis": "OPEN_LICENSE",
            "rights_holder": "Fixture rights holder",
            "license_name": "CC BY 4.0",
            "license_url": "https://creativecommons.org/licenses/by/4.0/",
            "publisher": "Fixture publisher",
            "attribution": "Spanish FSE / CareQA — translated and adapted",
            "change_disclosure": ("English translation and local rationale adaptation disclosed"),
            "approved_scope": "One fixture assessment adaptation",
            "permits_internal_review_storage": True,
            "permits_derivative_creation": True,
            "permits_translation": True,
            "permits_commercial_learner_delivery": True,
            "permits_external_processor": False,
            "expires_at": expires_at,
            "source_updated_at": date(2024, 1, 1),
            "takedown_contact": "rights@example.org",
        }
        values.update(overrides)
        return record_dataset_rights_review(**values)

    def approve_governed_version(version):
        for gate, reviewer in (
            ("SOURCE_EDITORIAL", "source-editor@example.test"),
            ("SOURCE_RIGHTS", "rights-counsel@example.test"),
        ):
            review_content_source(
                source_id=version.source_id,
                gate=gate,
                decision="APPROVED",
                reviewer=reviewer,
                notes=f"Evidence for {gate} checked.",
                idempotency_key=f"external-source:{version.source_id}:{gate}",
            )
        for gate, reviewer in (
            ("MEDICAL", "clinician@example.test"),
            ("ITEM_WRITING", "item-editor@example.test"),
            ("ITEM_SOURCE", "citation-editor@example.test"),
            ("ITEM_RIGHTS", "rights-counsel@example.test"),
        ):
            review_item_version(
                item_version_id=version.pk,
                gate=gate,
                decision="APPROVED",
                reviewer=reviewer,
                notes=f"Evidence for {gate} checked.",
                idempotency_key=f"external-item:{version.pk}:{gate}",
            )
        version.refresh_from_db()

    candidate, provenance = make_candidate(1)
    approve_rights()
    adaptation, payload = adapt(candidate, provenance, 1)
    return SimpleNamespace(
        dataset=dataset,
        snapshot=snapshot,
        subject=subject,
        concept=concept,
        weightage=weightage,
        candidate=candidate,
        provenance=provenance,
        adaptation=adaptation,
        payload=payload,
        make_candidate=make_candidate,
        adapt=adapt,
        approve_rights=approve_rights,
        approve_governed_version=approve_governed_version,
    )


def _publish_external_case(case):
    version = promote_candidate_to_governed_draft(
        candidate=case.candidate,
        provenance=case.provenance,
        adaptation=case.adaptation,
    )
    case.approve_governed_version(version)
    return promote_to_operational(version)


def test_rights_capabilities_default_false_and_bind_idempotency(governed_external_case):
    case = governed_external_case
    denied = {
        "permits_internal_review_storage": False,
        "permits_derivative_creation": False,
        "permits_translation": False,
        "permits_commercial_learner_delivery": False,
        "permits_external_processor": False,
    }
    case.approve_rights(key="case-rights-all-capabilities-denied", **denied)
    count = case.snapshot.rights_decisions.count()
    case.approve_rights(key="case-rights-all-capabilities-denied", **denied)
    latest = case.snapshot.rights_decisions.order_by("-decided_at", "-created_at", "-pk").first()

    assert latest is not None
    assert case.snapshot.rights_decisions.count() == count
    for field in denied:
        assert getattr(latest, field) is False

    with pytest.raises(ExternalCandidateImportError, match="different decision"):
        case.approve_rights(
            key="case-rights-all-capabilities-denied",
            **{**denied, "permits_external_processor": True},
        )


def test_rejected_rights_cannot_grant_a_capability(governed_external_case):
    case = governed_external_case
    before = case.snapshot.rights_decisions.count()

    with pytest.raises(ExternalCandidateImportError, match="cannot grant capabilities"):
        record_dataset_rights_review(
            snapshot=case.snapshot,
            decision=ContentSource.RightsStatus.REJECTED,
            reviewer="Rights counsel",
            notes="Rejected terms must remain fail closed.",
            idempotency_key="case-rejected-with-capability",
            permits_internal_review_storage=True,
        )

    assert case.snapshot.rights_decisions.count() == before


def test_rights_capabilities_require_literal_booleans(governed_external_case):
    case = governed_external_case

    with pytest.raises(ExternalCandidateImportError, match="explicit booleans"):
        case.approve_rights(
            key="case-rights-non-boolean-capability",
            permits_derivative_creation="yes",
        )


def test_adaptation_requires_explicit_derivative_capability(governed_external_case):
    case = governed_external_case
    case.approve_rights(
        key="case-rights-no-derivatives",
        permits_derivative_creation=False,
    )

    with pytest.raises(ExternalCandidateImportError, match="derivative creation"):
        case.adapt(case.candidate, case.provenance, 2, approve=False)

    assert case.candidate.adaptations.count() == 1


@pytest.mark.parametrize("method", ("TRANSLATION", "COMBINED"))
def test_translation_adaptation_requires_translation_capability(
    governed_external_case,
    method,
):
    case = governed_external_case
    case.approve_rights(
        key=f"case-rights-no-translation-{method.lower()}",
        permits_translation=False,
    )

    with pytest.raises(ExternalCandidateImportError, match="permit translation"):
        case.adapt(
            case.candidate,
            case.provenance,
            2,
            approve=False,
            transformation_method=method,
        )

    assert case.candidate.adaptations.count() == 1


def test_rationale_adaptation_does_not_infer_translation_capability(
    governed_external_case,
):
    case = governed_external_case
    case.approve_rights(
        key="case-rights-rationale-without-translation",
        permits_translation=False,
    )

    adaptation, _ = case.adapt(case.candidate, case.provenance, 2, approve=False)

    assert adaptation.transformation_method == "RATIONALE"
    assert adaptation.revision_number == 2


def test_external_draft_promotion_requires_commercial_delivery_capability(
    governed_external_case,
):
    case = governed_external_case
    case.approve_rights(
        key="case-rights-no-commercial-delivery",
        permits_commercial_learner_delivery=False,
    )

    with pytest.raises(ExternalCandidateImportError, match="commercial learner delivery"):
        promote_candidate_to_governed_draft(
            candidate=case.candidate,
            provenance=case.provenance,
            adaptation=case.adaptation,
        )

    assert Item.objects.count() == 0


def test_external_draft_freezes_exact_rights_capabilities(governed_external_case):
    case = governed_external_case
    version = promote_candidate_to_governed_draft(
        candidate=case.candidate,
        provenance=case.provenance,
        adaptation=case.adaptation,
    )
    expected = {
        "permits_internal_review_storage": True,
        "permits_derivative_creation": True,
        "permits_translation": True,
        "permits_commercial_learner_delivery": True,
        "permits_external_processor": False,
    }

    for field, value in expected.items():
        assert getattr(version.external_rights_decision, field) is value
        assert getattr(version, f"external_rights_{field}") is value
        assert version.external_rights_material_terms[field] is value


def test_completed_review_fails_closed_after_external_dataset_rights_rejection(
    governed_external_case,
):
    case = governed_external_case
    version = _publish_external_case(case)
    learner = Learner.objects.create()
    profile = case.weightage.profile
    form = assemble_test_form(
        exam_cycle=profile.blueprint.exam_cycle,
        blueprint=profile.blueprint,
        weightage_profile=profile,
        mode=TestForm.Mode.TARGETED,
        learner=learner,
        weak_subject_ids=[case.subject.pk],
        target_concept_ids=[case.concept.pk],
        question_count=1,
    )
    attempt = create_attempt(learner=learner, test_form=form)
    start_attempt(attempt_id=attempt.pk, learner=learner)
    complete_attempt(attempt_id=attempt.pk, learner=learner)
    client = APIClient()
    client.force_authenticate(user=learner)
    review_url = reverse("assessments:assessment-review", args=[attempt.pk])
    result_url = reverse("assessments:assessment-result", args=[attempt.pk])

    assert client.get(review_url).status_code == status.HTTP_200_OK
    record_dataset_rights_review(
        snapshot=case.snapshot,
        decision=ContentSource.RightsStatus.REJECTED,
        reviewer="Rights counsel",
        notes="The external source rights were withdrawn.",
        idempotency_key="completed-review-external-rights-rejected",
    )
    review = client.get(review_url)

    assert review.status_code == status.HTTP_409_CONFLICT
    assert review.data == {
        "error": {
            "status": status.HTTP_409_CONFLICT,
            "code": "assessment_review_unavailable",
            "detail": {"detail": "Question review content is no longer available."},
        }
    }
    serialized = json.dumps(review.data)
    assert version.stem not in serialized
    assert version.explanation not in serialized
    assert version.source_citation not in serialized
    assert client.get(result_url).status_code == status.HTTP_200_OK


@pytest.mark.parametrize(
    "model",
    (
        ExternalDatasetSnapshot,
        ExternalQuestionCandidate,
        ExternalCandidateProvenance,
        ExternalDatasetRightsDecision,
        ExternalCandidateAdaptation,
        ExternalCandidateAdaptationDecision,
    ),
)
def test_external_governance_default_managers_are_read_only(model):
    message = "explicit service workflow"
    forged = model()

    with pytest.raises(ValidationError, match=message):
        model.objects.create()
    with pytest.raises(ValidationError, match=message):
        model.objects.get_or_create(pk="00000000-0000-0000-0000-000000000001")
    with pytest.raises(ValidationError, match=message):
        model.objects.update_or_create(pk="00000000-0000-0000-0000-000000000001")
    with pytest.raises(ValidationError, match=message):
        model.objects.none().update()
    with pytest.raises(ValidationError, match=message):
        model.objects.bulk_update([forged], ["updated_at"])
    with pytest.raises(ValidationError, match=message):
        model.objects.bulk_create([forged])
    with pytest.raises(ValidationError, match=message):
        model.objects.none().delete()
    with pytest.raises(ValidationError):
        forged.save()
    with pytest.raises(ValidationError):
        forged.delete()


@pytest.mark.parametrize(
    "model",
    (
        ContentSource,
        Item,
        ItemVersion,
        ItemOption,
        ItemConcept,
        ContentReviewDecision,
        ExternalDatasetSnapshot,
        ExternalQuestionCandidate,
        ExternalCandidateProvenance,
        ExternalDatasetRightsDecision,
        ExternalCandidateAdaptation,
        ExternalCandidateAdaptationDecision,
    ),
)
def test_every_governed_model_has_a_mutation_blocking_base_manager(model):
    assert model._meta.base_manager_name == "governed_base"
    assert model._base_manager.name == "governed_base"
    forged = model()

    with pytest.raises(ValidationError, match="explicit service workflow"):
        model._base_manager.none().update(updated_at=timezone.now())
    with pytest.raises(ValidationError, match="explicit service workflow"):
        model._base_manager.bulk_update([forged], ["updated_at"])
    with pytest.raises(ValidationError, match="explicit service workflow"):
        model._base_manager.bulk_create([forged])
    with pytest.raises(ValidationError, match="explicit service workflow"):
        model._base_manager.none().delete()


def test_external_governance_exposes_no_reusable_write_capability():
    assert not hasattr(question_bank_models, "_EXTERNAL_GOVERNANCE_SERVICE_TOKEN")
    assert not hasattr(ExternalDatasetSnapshot.objects, "governed_create")
    assert not hasattr(ExternalQuestionCandidate.objects, "governed_bulk_create")

    forged_snapshot = ExternalDatasetSnapshot()
    with pytest.raises(ValidationError):
        forged_snapshot.save(
            _external_governance_service_token=object(),
            _allow_rights_projection_update=True,
        )
    with pytest.raises(ValidationError):
        ExternalDatasetRightsDecision().save(
            _external_governance_service_token=object(),
        )


def test_ordinary_saves_cannot_forge_external_mapping_promotion_or_rights(
    governed_external_case,
):
    case = governed_external_case
    version = promote_candidate_to_governed_draft(
        candidate=case.candidate,
        provenance=case.provenance,
        adaptation=case.adaptation,
    )
    case.candidate.refresh_from_db()
    original_mapping = case.candidate.mapped_concept_id
    case.candidate.mapped_concept = None
    case.candidate.promoted_version = None
    case.candidate.status = ExternalQuestionCandidate.Status.QUARANTINED

    with pytest.raises(ValidationError, match="staging/editorial services"):
        case.candidate.save()

    case.candidate.refresh_from_db()
    assert case.candidate.mapped_concept_id == original_mapping
    assert case.candidate.promoted_version == version
    assert case.candidate.status == ExternalQuestionCandidate.Status.PROMOTED

    case.snapshot.refresh_from_db()
    original_holder = case.snapshot.rights_holder
    case.snapshot.rights_holder = "Forged replacement holder"
    case.snapshot.rights_status = ContentSource.RightsStatus.REJECTED
    with pytest.raises(ValidationError, match="staging/rights services"):
        case.snapshot.save(_allow_rights_projection_update=True)

    case.snapshot.refresh_from_db()
    assert case.snapshot.rights_holder == original_holder
    assert case.snapshot.rights_status == ContentSource.RightsStatus.APPROVED


def test_staging_is_quarantined_mapped_weighted_and_never_operational(seeded_curriculum):
    result = stage_careqa([careqa_row()])

    assert result.processed == 1
    assert result.candidates_created == 1
    assert result.provenances_created == 1
    assert result.partially_mapped == 1
    snapshot = ExternalDatasetSnapshot.objects.get()
    assert snapshot.revision == ALLOWED_DATASETS["HPAI-BSC/CareQA"].revision
    assert snapshot.rights_status == ContentSource.RightsStatus.PENDING
    assert "asserts Apache-2.0" in snapshot.dataset_card_license_assertion
    assert snapshot.rights_verified_at is None
    candidate = ExternalQuestionCandidate.objects.get()
    assert candidate.status == ExternalQuestionCandidate.Status.QUARANTINED
    assert candidate.mapping_status == ExternalQuestionCandidate.MappingStatus.PARTIAL
    assert candidate.mapped_subject.code == "pharmacology"
    assert candidate.mapped_domain.code == "general-pharmacology"
    assert candidate.mapped_topic is None
    assert candidate.mapped_concept is None
    assert candidate.mapped_weightage_entry.expected_questions == 12
    assert candidate.mapped_weightage_entry.profile.is_official is False
    assert candidate.mapped_weightage_entry.profile.confidence == "LOW"
    assert candidate.provenances.get().source_year == "2024"
    assert ItemVersion.objects.operational().count() == 0


def test_source_identity_is_idempotent_and_content_deduplicates_across_rows(seeded_curriculum):
    source_rows = [careqa_row(), careqa_row(row_id="care-2")]
    first = stage_careqa(source_rows)
    second = stage_careqa(source_rows)

    assert first.candidates_created == 1
    assert first.deduplicated == 1
    assert second.skipped == 2
    assert ExternalQuestionCandidate.objects.count() == 1
    assert ExternalCandidateProvenance.objects.count() == 2


@pytest.mark.parametrize("batch_size", [1, 500])
def test_duplicate_content_with_conflicting_taxonomies_never_chooses_by_input_order(
    seeded_curriculum, batch_size
):
    pharmacology = careqa_row(row_id="care-pharmacology")
    cardiology = careqa_row(row_id="care-cardiology")
    cardiology["category"] = "Cardiology"

    result = stage_careqa([pharmacology, cardiology], batch_size=batch_size)

    assert result.candidates_created == 1
    candidate = ExternalQuestionCandidate.objects.get()
    assert candidate.provenances.count() == 2
    assert candidate.mapping_status == ExternalQuestionCandidate.MappingStatus.NEEDS_REVIEW
    assert candidate.mapping_method == "conflicting-source-taxonomy-v1"
    assert candidate.mapped_subject is None
    assert candidate.mapped_domain is None
    assert candidate.mapped_weightage_entry is None


def test_same_pinned_row_identity_with_changed_content_is_a_hard_conflict(seeded_curriculum):
    stage_careqa([careqa_row()])

    result = stage_careqa([careqa_row(question="Changed upstream content")])

    assert result.failed == 1
    assert result.source_identity_conflicts == 1
    assert "new dataset revision" in result.errors[0]["error"]
    assert ExternalQuestionCandidate.objects.count() == 1
    assert ExternalCandidateProvenance.objects.count() == 1


def test_dry_run_reports_full_actions_and_rolls_back(seeded_curriculum):
    result = stage_careqa(
        [careqa_row(), careqa_row(row_id="care-2")],
        dry_run=True,
        batch_size=1,
    )

    assert result.dry_run is True
    assert result.processed == 2
    assert result.candidates_created == 1
    assert result.deduplicated == 1
    assert ExternalDatasetSnapshot.objects.count() == 0
    assert ExternalQuestionCandidate.objects.count() == 0


def test_mediqal_five_option_item_is_preserved_but_not_promotion_ready(seeded_curriculum):
    dataset = ALLOWED_DATASETS["ANR-MALADES/MediQAl"]
    row = {
        "id": "mediqal-1",
        "clinical_case": None,
        "question": "Question française",
        "answer_a": "A",
        "answer_b": "B",
        "answer_c": "C",
        "answer_d": "D",
        "answer_e": "E",
        "correct_answers": "C",
        "task": "QCU",
        "medical_subject": "Cardiology",
        "question_type": "Reasoning",
    }

    result = stage_external_records(
        [row],
        dataset_id=dataset.dataset_id,
        revision=dataset.revision,
        config="mcqu",
        split="train",
    )

    assert result.candidates_created == 1
    candidate = ExternalQuestionCandidate.objects.get()
    assert len(candidate.options) == 5
    assert candidate.correct_labels == ["C"]
    assert candidate.mapped_subject.code == "general-medicine"
    assert candidate.mapped_domain.code == "cardiology"
    assert "adaptation" in candidate.provenances.get().answer_caveat


@pytest.mark.parametrize(
    ("option_b", "option_e", "expected_error"),
    [
        ("B", "", "blank options"),
        ("  same answer  ", "E", "normalized-duplicate options"),
    ],
)
def test_ambiguous_source_options_cannot_be_laundered_through_adaptation(
    seeded_curriculum,
    option_b,
    option_e,
    expected_error,
):
    dataset = ALLOWED_DATASETS["ANR-MALADES/MediQAl"]
    row = {
        "id": "mediqal-ambiguous",
        "clinical_case": None,
        "question": "Question source requiring review",
        "answer_a": "Same Answer" if "duplicate" in expected_error else "A",
        "answer_b": option_b,
        "answer_c": "C",
        "answer_d": "D",
        "answer_e": option_e,
        "correct_answers": "C",
        "task": "QCU",
        "medical_subject": "Cardiology",
        "question_type": "Reasoning",
    }
    stage_external_records(
        [row],
        dataset_id=dataset.dataset_id,
        revision=dataset.revision,
        config="mcqu",
        split="train",
    )
    candidate = ExternalQuestionCandidate.objects.get()
    subject = Subject.objects.get(code="general-medicine")
    concept = Concept.objects.get(
        topic__subject=subject,
        code="cardiology-broad-review",
    )
    candidate = mark_mapping_human_reviewed(
        candidate=candidate,
        concept=concept,
        reviewer="Taxonomy editor",
        notes="Fixture mapping review.",
    )

    with pytest.raises(ExternalCandidateImportError, match=expected_error):
        create_candidate_adaptation(
            candidate=candidate,
            provenance=candidate.provenances.get(),
            payload={
                "stem": "Reviewed derivative stem",
                "options": [
                    {
                        "label": label,
                        "text": f"Adapted {label}",
                        "rationale": f"Rationale {label}.",
                    }
                    for label in "ABCD"
                ],
                "correct_label": "C",
                "explanation": "Reviewed explanation.",
                "option_lineage": {label: label for label in "ABCD"},
                "evidence_citations": [
                    {
                        "title": "Reviewed clinical guideline",
                        "url": "https://example.org/guideline",
                    }
                ],
            },
            authored_by="Author",
            transformation_method="COMBINED",
            transformation_version="fixture-v1",
            transformation_notes="Fixture transformation notes.",
            idempotency_key=f"ambiguous-{expected_error}",
        )


def test_medquad_admits_only_answer_present_canonical_learning_pairs(seeded_curriculum):
    dataset = ALLOWED_DATASETS["abachaa/MedQuAD"]
    row = {
        "document_id": "doc-1",
        "document_source": "GARD",
        "document_url": "https://example.gov/condition/one",
        "category": "Disorders",
        "umls_cui": "C0000001",
        "umls_semantic_types": "T047",
        "umls_semantic_group": "Disorders",
        "question_id": "doc-1-q1",
        "question_focus": "condition one",
        "question_type": "information",
        "question": "What is condition one?",
        "answer": "A reviewed source answer.",
    }

    result = stage_external_records(
        [row],
        dataset_id=dataset.dataset_id,
        revision=dataset.revision,
        config="canonical-xml",
        split="answer-present",
    )

    assert result.candidates_created == 1
    candidate = ExternalQuestionCandidate.objects.get()
    provenance = candidate.provenances.get()
    assert candidate.content_role == ExternalDatasetSnapshot.ContentRole.LEARNING_SOURCE
    assert candidate.question_kind == ExternalQuestionCandidate.QuestionKind.QA_PAIR
    assert provenance.source_url == "https://example.gov/condition/one"
    assert "learning source only" in provenance.answer_caveat

    row["question_id"] = "doc-1-q2"
    row["answer"] = ""
    rejected = stage_external_records(
        [row],
        dataset_id=dataset.dataset_id,
        revision=dataset.revision,
        config="canonical-xml",
        split="answer-present",
    )
    assert rejected.failed == 1
    assert "answer-present" in rejected.errors[0]["error"]


def test_headqa_adapter_preserves_source_exam_identity_and_variable_options(seeded_curriculum):
    dataset = ALLOWED_DATASETS["EleutherAI/headqa"]
    row = {
        "name": "MIR exam",
        "year": "2021",
        "category": "Medicine",
        "qid": 44,
        "qtext": "Choose the best answer.",
        "ra": 3,
        "answers": [
            {"aid": 1, "atext": "One"},
            {"aid": 2, "atext": "Two"},
            {"aid": 3, "atext": "Three"},
            {"aid": 4, "atext": "Four"},
        ],
    }

    result = stage_external_records(
        [row],
        dataset_id=dataset.dataset_id,
        revision=dataset.revision,
        config="en",
        split="train",
    )

    assert result.candidates_created == 1
    provenance = ExternalCandidateProvenance.objects.get()
    assert provenance.source_row_id == "MIR exam:2021:44"
    assert provenance.source_year == "2021"
    assert provenance.candidate.correct_labels == ["C"]


def test_headqa_image_dependent_rows_fail_closed(seeded_curriculum):
    dataset = ALLOWED_DATASETS["EleutherAI/headqa"]
    row = {
        "name": "MIR exam",
        "year": "2021",
        "category": "Medicine",
        "qid": 45,
        "qtext": "Interpret the image before answering.",
        "image": "missing-image.png",
        "ra": 1,
        "answers": [
            {"aid": 1, "atext": "One"},
            {"aid": 2, "atext": "Two"},
        ],
    }

    result = stage_external_records(
        [row],
        dataset_id=dataset.dataset_id,
        revision=dataset.revision,
        config="en",
        split="train",
    )

    assert result.failed == 1
    assert "image-dependent" in result.errors[0]["error"]
    assert ExternalQuestionCandidate.objects.count() == 0


def test_approved_adaptations_promote_exact_lineage_only_to_drafts(seeded_curriculum, monkeypatch):
    dataset = ALLOWED_DATASETS["HPAI-BSC/CareQA"]
    partition = replace(
        dataset.partitions[0],
        expected_rows=2,
        expected_source_file_sha256="d" * 64,
        expected_normalized_file_sha256="d" * 64,
    )
    monkeypatch.setitem(
        ALLOWED_DATASETS, dataset.dataset_id, replace(dataset, partitions=(partition,))
    )
    subject = Subject.objects.get(code="pharmacology")
    concept = Concept.objects.get(
        topic__subject=subject,
        code="general-pharmacology-broad-review",
    )
    domain = concept.topic.domain
    weightage = WeightageEntry.objects.get(
        subject=subject,
        is_current=True,
        profile__blueprint__exam_cycle__is_current=True,
    )
    now = timezone.now()
    snapshot = _privileged_fixture_insert(
        ExternalDatasetSnapshot(
            dataset_id=dataset.dataset_id,
            revision=dataset.revision,
            config="CareQA_en",
            split="test",
            dataset_url="https://example.org/dataset/revision",
            dataset_card_url="https://example.org/dataset",
            dataset_card_license_name="CC BY 4.0",
            dataset_card_license_url="https://creativecommons.org/licenses/by/4.0/",
            dataset_card_license_assertion="Fixture card assertion only.",
            adapter="careqa",
            adapter_version="external-candidates-v1",
            language="en",
            content_role=ExternalDatasetSnapshot.ContentRole.ASSESSMENT_CANDIDATE,
            manifest_hash="b" * 64,
            expected_rows=2,
            source_file_sha256="d" * 64,
            source_file_locator="https://example.org/source.json",
            normalized_file_sha256="d" * 64,
            normalization_method="identity-json-v1",
        )
    )

    def make_candidate(index: int):
        candidate = ExternalQuestionCandidate(
            content_role=ExternalDatasetSnapshot.ContentRole.ASSESSMENT_CANDIDATE,
            question_kind=ExternalQuestionCandidate.QuestionKind.SINGLE_BEST_ANSWER,
            language="en",
            stem=f"Which source fixture option is correct {index}?",
            options=[
                {"label": "A", "text": f"One {index}"},
                {"label": "B", "text": f"Two {index}"},
                {"label": "C", "text": f"Three {index}"},
                {"label": "D", "text": f"Four {index}"},
            ],
            correct_labels=["B"],
            explanation="",
            mapped_subject=subject,
            mapped_domain=domain,
            mapped_topic=concept.topic,
            mapped_concept=concept,
            mapped_weightage_entry=weightage,
            mapping_status=ExternalQuestionCandidate.MappingStatus.HUMAN_REVIEWED,
            mapping_confidence=Decimal("1.000"),
            mapping_method="human-editorial-review",
            taxonomy_map_version="fixture-map-v1",
            mapping_reviewed_by="Taxonomy editor",
            mapping_reviewed_at=now,
            mapping_review_notes="Fixture mapping review.",
        )
        candidate.full_clean(exclude=("content_hash", "stem_fingerprint"))
        _privileged_fixture_insert(candidate)
        provenance = _privileged_fixture_insert(
            ExternalCandidateProvenance(
                snapshot=snapshot,
                candidate=candidate,
                source_row_id=f"fixture-row-{index}",
                source_row_index=index - 1,
                source_record_hash=str(index) * 64,
                source_year="2024",
                source_url=f"https://example.org/source/{index}",
            )
        )
        return candidate, provenance

    def adapt_candidate(candidate, provenance, index: int):
        adaptation_payload = {
            "stem": f"Which reviewed adapted option is correct {index}?",
            "options": [
                {
                    "label": label,
                    "text": f"Adapted {label} {index}",
                    "rationale": f"Rationale {label}.",
                }
                for label in "ABCD"
            ],
            "correct_label": "B",
            "explanation": "Reviewed clinical explanation.",
            "option_lineage": {label: label for label in "ABCD"},
            "evidence_citations": [
                {
                    "title": "Reviewed clinical guideline",
                    "url": "https://example.org/guideline",
                }
            ],
        }
        adaptation = create_candidate_adaptation(
            candidate=candidate,
            provenance=provenance,
            payload=adaptation_payload,
            authored_by="Author",
            transformation_method="RATIONALE",
            transformation_version="fixture-v1",
            transformation_notes="Authored reviewed rationales without changing the source key.",
            idempotency_key=f"fixture-{index}-adaptation",
        )
        retry = create_candidate_adaptation(
            candidate=candidate,
            provenance=provenance,
            payload=adaptation_payload,
            authored_by="Author",
            transformation_method="RATIONALE",
            transformation_version="fixture-v1",
            transformation_notes="Authored reviewed rationales without changing the source key.",
            idempotency_key=f"fixture-{index}-adaptation",
        )
        assert retry.pk == adaptation.pk
        record_adaptation_decision(
            adaptation=adaptation,
            gate="EDITOR",
            decision="APPROVED",
            reviewer="Editor",
            notes="Adaptation and lineage checked.",
            idempotency_key=f"fixture-{index}-editor",
        )
        record_adaptation_decision(
            adaptation=adaptation,
            gate="INDEPENDENT",
            decision="APPROVED",
            reviewer="Clinician",
            notes="Key, explanation, and evidence checked.",
            idempotency_key=f"fixture-{index}-clinical",
        )
        candidate.refresh_from_db()
        return adaptation

    candidate, provenance = make_candidate(1)
    second_candidate, second_provenance = make_candidate(2)
    record_dataset_rights_review(
        snapshot=snapshot,
        decision="APPROVED",
        reviewer="Rights counsel",
        notes="Fixture source chain and reuse terms reviewed.",
        idempotency_key="fixture-rights-approved",
        provenance_basis="OPEN_LICENSE",
        rights_holder="Fixture rights holder",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        publisher="Fixture publisher",
        attribution="Spanish FSE / CareQA — translated and adapted",
        change_disclosure="English translation and local rationale adaptation disclosed",
        approved_scope="Two fixture assessment adaptations",
        permits_internal_review_storage=True,
        permits_derivative_creation=True,
        permits_translation=True,
        permits_commercial_learner_delivery=True,
        permits_external_processor=False,
        source_updated_at=date(2024, 1, 1),
        takedown_contact="rights@example.org",
    )
    adaptation = adapt_candidate(candidate, provenance, 1)
    second_adaptation = adapt_candidate(second_candidate, second_provenance, 2)
    version = promote_candidate_to_governed_draft(
        candidate=candidate,
        provenance=provenance,
        adaptation=adaptation,
    )
    retry_version = promote_candidate_to_governed_draft(
        candidate=candidate,
        provenance=provenance,
        adaptation=adaptation,
    )
    second_version = promote_candidate_to_governed_draft(
        candidate=second_candidate,
        provenance=second_provenance,
        adaptation=second_adaptation,
    )
    candidate.refresh_from_db()
    assert candidate.status == ExternalQuestionCandidate.Status.PROMOTED
    assert candidate.promoted_version == version
    assert retry_version.pk == version.pk
    assert version.status == ItemVersion.Status.DRAFT
    assert version.is_current is False
    assert version.medical_review_status == "PENDING"
    assert version.external_provenance == provenance
    assert version.external_adaptation == adaptation
    assert "row fixture-row-1" in version.source_citation
    assert "row fixture-row-1" not in version.source.citation
    assert ItemVersion.objects.operational().count() == 0
    assert second_version.source_id == version.source_id
    assert second_version.external_provenance == second_provenance
    assert "row fixture-row-2" in second_version.source_citation
    assert ContentSource.objects.filter(external_id__startswith="EXTSRC-").count() == 1

    # Simulate a legacy/privileged serving row; the normal manager intentionally
    # forbids manufacturing an operational pointer without governed promotion.
    QuerySet(model=ItemVersion, using="default").filter(pk=version.pk).update(
        status=ItemVersion.Status.OPERATIONAL,
        is_current=True,
    )
    record_dataset_rights_review(
        snapshot=snapshot,
        decision=ContentSource.RightsStatus.REJECTED,
        reviewer="Rights counsel",
        notes="Fixture rights were withdrawn.",
        idempotency_key="fixture-rights-rejected",
    )
    version.refresh_from_db()
    assert version.status == ItemVersion.Status.QUARANTINED
    assert version.is_current is False
    assert ItemVersion.objects.operational().count() == 0

    with pytest.raises(ValidationError, match="external dataset snapshot"):
        promote_to_operational(version)


def test_same_material_rights_renewal_keeps_reviewed_content_operational(
    governed_external_case,
):
    case = governed_external_case
    version = promote_candidate_to_governed_draft(
        candidate=case.candidate,
        provenance=case.provenance,
        adaptation=case.adaptation,
    )
    case.approve_governed_version(version)
    operational = promote_to_operational(version)

    renewed = case.approve_rights(
        key="case-rights-date-only-renewal",
        expires_at=timezone.localdate() + timedelta(days=365),
        recheck_at=timezone.localdate() + timedelta(days=90),
    )

    operational.refresh_from_db()
    assert renewed.rights_decisions.count() == 2
    assert operational.status == ItemVersion.Status.OPERATIONAL
    assert operational.is_current is True
    assert list(ItemVersion.objects.operational()) == [operational]
    assert list(ItemVersion.objects.historical_review_eligible()) == [operational]


def test_each_material_rights_change_requarantines_linked_content(
    governed_external_case,
):
    case = governed_external_case
    version = promote_candidate_to_governed_draft(
        candidate=case.candidate,
        provenance=case.provenance,
        adaptation=case.adaptation,
    )
    case.approve_governed_version(version)
    promote_to_operational(version)
    current_terms = {
        "provenance_basis": "OPEN_LICENSE",
        "rights_holder": "Fixture rights holder",
        "license_name": "CC BY 4.0",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "publisher": "Fixture publisher",
        "attribution": "Spanish FSE / CareQA — translated and adapted",
        "change_disclosure": ("English translation and local rationale adaptation disclosed"),
        "approved_scope": "One fixture assessment adaptation",
        "permits_internal_review_storage": True,
        "permits_derivative_creation": True,
        "permits_translation": True,
        "permits_commercial_learner_delivery": True,
        "permits_external_processor": False,
        "source_updated_at": date(2024, 1, 1),
        "takedown_contact": "rights@example.org",
        "notes": "Fixture source chain and reuse terms reviewed.",
    }
    material_changes = (
        ("provenance_basis", "LICENSED"),
        ("rights_holder", "Renewed fixture rights holder"),
        ("license_name", "Renewed fixture license"),
        ("license_url", "https://example.org/renewed-license"),
        ("publisher", "Renewed fixture publisher"),
        ("attribution", "Renewed fixture attribution"),
        ("change_disclosure", "Renewed adaptation disclosure"),
        ("approved_scope", "Renewed fixture assessment scope"),
        ("permits_internal_review_storage", False),
        ("permits_derivative_creation", False),
        ("permits_translation", False),
        ("permits_commercial_learner_delivery", False),
        ("permits_external_processor", True),
        ("source_updated_at", date(2025, 2, 1)),
        ("takedown_contact", "renewed-rights@example.org"),
        ("notes", "Renewed source-visible rights notes."),
    )

    for index, (field, changed_value) in enumerate(material_changes, start=1):
        # Simulate a privileged/raw-database reactivation before each renewal.  The
        # governed service must independently quarantine every material-term drift.
        QuerySet(model=ItemVersion, using="default").filter(pk=version.pk).update(
            status=ItemVersion.Status.OPERATIONAL,
            is_current=True,
        )
        current_terms[field] = changed_value
        record_dataset_rights_review(
            snapshot=case.snapshot,
            decision=ContentSource.RightsStatus.APPROVED,
            reviewer="Rights counsel",
            idempotency_key=f"case-rights-material-change-{index}",
            **current_terms,
        )

        version.refresh_from_db()
        assert version.status == ItemVersion.Status.QUARANTINED, field
        assert version.is_current is False, field
        assert ItemVersion.objects.historical_review_eligible().count() == 0, field
        latest = case.snapshot.rights_decisions.order_by(
            "-decided_at", "-created_at", "-pk"
        ).first()
        assert latest is not None
        assert getattr(latest, field) == changed_value


@pytest.mark.parametrize(
    ("field", "tampered_value"),
    (
        ("provenance_basis", "LICENSED"),
        ("rights_holder", "Tampered holder"),
        ("license_name", "Tampered license"),
        ("license_url", "https://example.org/tampered-license"),
        ("publisher", "Tampered publisher"),
        ("attribution", "Tampered attribution"),
        ("change_disclosure", "Tampered change disclosure"),
        ("approved_scope", "Tampered approved scope"),
        ("permits_internal_review_storage", False),
        ("permits_derivative_creation", False),
        ("permits_translation", False),
        ("permits_commercial_learner_delivery", False),
        ("permits_external_processor", True),
        ("source_updated_at", date(2026, 1, 1)),
        ("takedown_contact", "tampered-rights@example.org"),
        ("notes", "Tampered source-visible rights notes"),
    ),
)
def test_operational_pool_rejects_each_latest_material_rights_field_tamper(
    governed_external_case,
    field,
    tampered_value,
):
    case = governed_external_case
    version = _publish_external_case(case)
    latest = case.snapshot.rights_decisions.order_by("-decided_at", "-created_at", "-pk").first()
    assert latest is not None

    QuerySet(model=ExternalDatasetRightsDecision, using="default").filter(pk=latest.pk).update(
        **{field: tampered_value}
    )

    assert version.status == ItemVersion.Status.OPERATIONAL
    assert ItemVersion.objects.operational().count() == 0


@pytest.mark.parametrize(
    ("field", "tampered_value"),
    (
        ("rights_provenance", "LICENSED"),
        ("rights_holder", "Tampered snapshot holder"),
        ("rights_license_name", "Tampered snapshot license"),
        ("rights_license_url", "https://example.org/tampered-snapshot-license"),
        ("rights_publisher", "Tampered snapshot publisher"),
        ("rights_attribution", "Tampered snapshot attribution"),
        ("rights_change_disclosure", "Tampered snapshot disclosure"),
        ("rights_source_updated_at", date(2026, 2, 1)),
        ("rights_notes", "Tampered snapshot rights notes"),
    ),
)
def test_operational_pool_rejects_each_snapshot_material_projection_tamper(
    governed_external_case,
    field,
    tampered_value,
):
    case = governed_external_case
    _publish_external_case(case)

    QuerySet(model=ExternalDatasetSnapshot, using="default").filter(pk=case.snapshot.pk).update(
        **{field: tampered_value}
    )

    assert ItemVersion.objects.operational().count() == 0


@pytest.mark.parametrize(
    ("field", "tampered_value"),
    (
        ("external_rights_provenance_basis", "LICENSED"),
        ("rights_holder", "Tampered frozen holder"),
        ("license_name", "Tampered frozen license"),
        ("license_url", "https://example.org/tampered-frozen-license"),
        ("external_rights_publisher", "Tampered frozen publisher"),
        ("external_rights_attribution", "Tampered frozen attribution"),
        ("external_rights_change_disclosure", "Tampered frozen disclosure"),
        ("external_rights_approved_scope", "Tampered frozen scope"),
        ("external_rights_permits_internal_review_storage", False),
        ("external_rights_permits_derivative_creation", False),
        ("external_rights_permits_translation", False),
        ("external_rights_permits_commercial_learner_delivery", False),
        ("external_rights_permits_external_processor", True),
        ("external_rights_source_updated_at", date(2026, 3, 1)),
        ("external_rights_takedown_contact", "tampered-frozen@example.org"),
        ("external_rights_notes", "Tampered frozen notes"),
    ),
)
def test_operational_pool_rejects_each_frozen_material_field_tamper(
    governed_external_case,
    field,
    tampered_value,
):
    case = governed_external_case
    version = _publish_external_case(case)

    QuerySet(model=ItemVersion, using="default").filter(pk=version.pk).update(
        **{field: tampered_value}
    )

    assert ItemVersion.objects.operational().count() == 0


def test_operational_pool_rejects_coordinated_decision_and_snapshot_tamper(
    governed_external_case,
):
    case = governed_external_case
    _publish_external_case(case)
    latest = case.snapshot.rights_decisions.order_by("-decided_at", "-created_at", "-pk").first()
    assert latest is not None
    changed = {
        "provenance_basis": "LICENSED",
        "rights_holder": "Coordinated holder",
        "license_name": "Coordinated license",
        "license_url": "https://example.org/coordinated-license",
        "publisher": "Coordinated publisher",
        "attribution": "Coordinated attribution",
        "change_disclosure": "Coordinated disclosure",
        "approved_scope": "Coordinated scope",
        "source_updated_at": date(2026, 4, 1),
        "takedown_contact": "coordinated@example.org",
        "notes": "Coordinated rights notes",
    }
    QuerySet(model=ExternalDatasetRightsDecision, using="default").filter(pk=latest.pk).update(
        **changed
    )
    QuerySet(model=ExternalDatasetSnapshot, using="default").filter(pk=case.snapshot.pk).update(
        rights_provenance=changed["provenance_basis"],
        rights_holder=changed["rights_holder"],
        rights_license_name=changed["license_name"],
        rights_license_url=changed["license_url"],
        rights_publisher=changed["publisher"],
        rights_attribution=changed["attribution"],
        rights_change_disclosure=changed["change_disclosure"],
        rights_source_updated_at=changed["source_updated_at"],
        rights_notes=changed["notes"],
    )

    assert ItemVersion.objects.operational().count() == 0


def test_canonical_material_binding_detects_frozen_field_tamper_without_rebinding(
    governed_external_case,
):
    case = governed_external_case
    version = _publish_external_case(case)
    latest = case.snapshot.rights_decisions.order_by("-decided_at", "-created_at", "-pk").first()
    assert latest is not None

    QuerySet(model=ExternalDatasetRightsDecision, using="default").filter(pk=latest.pk).update(
        approved_scope="Coordinated tampered scope"
    )
    QuerySet(model=ItemVersion, using="default").filter(pk=version.pk).update(
        external_rights_approved_scope="Coordinated tampered scope"
    )

    assert version.external_rights_material_terms["approved_scope"] != (
        "Coordinated tampered scope"
    )
    assert ItemVersion.objects.operational().count() == 0


@pytest.mark.parametrize(
    ("field", "tampered_value"),
    (
        ("approved_scope", "Tampered canonical-only scope"),
        ("permits_internal_review_storage", False),
        ("permits_derivative_creation", False),
        ("permits_translation", False),
        ("permits_commercial_learner_delivery", False),
        ("permits_external_processor", True),
    ),
)
def test_operational_pool_rejects_canonical_material_payload_tamper(
    governed_external_case,
    field,
    tampered_value,
):
    case = governed_external_case
    version = _publish_external_case(case)
    tampered = dict(version.external_rights_material_terms)
    tampered[field] = tampered_value

    QuerySet(model=ItemVersion, using="default").filter(pk=version.pk).update(
        external_rights_material_terms=tampered
    )

    assert ItemVersion.objects.operational().count() == 0


def test_legacy_external_binding_blanks_fail_closed(governed_external_case):
    case = governed_external_case
    version = _publish_external_case(case)

    QuerySet(model=ItemVersion, using="default").filter(pk=version.pk).update(
        external_rights_decision=None,
        external_rights_provenance_basis="",
        external_rights_publisher="",
        external_rights_attribution="",
        external_rights_change_disclosure="",
        external_rights_approved_scope="",
        external_rights_permits_internal_review_storage=False,
        external_rights_permits_derivative_creation=False,
        external_rights_permits_translation=False,
        external_rights_permits_commercial_learner_delivery=False,
        external_rights_permits_external_processor=False,
        external_rights_source_updated_at=None,
        external_rights_takedown_contact="",
        external_rights_notes="",
        external_rights_material_terms={},
    )

    assert ItemVersion.objects.operational().count() == 0


def test_expired_latest_rights_decision_blocks_external_promotion(governed_external_case):
    case = governed_external_case
    case.approve_rights(
        key="case-rights-expired",
        expires_at=timezone.localdate() - timedelta(days=1),
    )

    with pytest.raises(ExternalCandidateImportError, match="expired"):
        promote_candidate_to_governed_draft(
            candidate=case.candidate,
            provenance=case.provenance,
            adaptation=case.adaptation,
        )

    assert Item.objects.count() == 0
    assert ContentSource.objects.count() == 0


def test_wrong_candidate_provenance_chain_blocks_external_promotion(governed_external_case):
    case = governed_external_case
    _, wrong_provenance = case.make_candidate(2)

    with pytest.raises(ExternalCandidateImportError, match="does not belong"):
        promote_candidate_to_governed_draft(
            candidate=case.candidate,
            provenance=wrong_provenance,
            adaptation=case.adaptation,
        )

    assert Item.objects.count() == 0


def test_nonlatest_adaptation_revision_cannot_be_promoted(governed_external_case):
    case = governed_external_case
    latest, _ = case.adapt(case.candidate, case.provenance, 2)

    with pytest.raises(ExternalCandidateImportError, match="latest adaptation"):
        promote_candidate_to_governed_draft(
            candidate=case.candidate,
            provenance=case.provenance,
            adaptation=case.adaptation,
        )

    assert latest.revision_number == 2
    assert Item.objects.count() == 0


def test_adaptation_idempotency_key_conflict_is_rejected(governed_external_case):
    case = governed_external_case

    with pytest.raises(ExternalCandidateImportError, match="different request"):
        create_candidate_adaptation(
            candidate=case.candidate,
            provenance=case.provenance,
            payload=case.payload,
            authored_by="Author",
            transformation_method="RATIONALE",
            transformation_version="fixture-v1",
            transformation_notes="A conflicting transformation description.",
            idempotency_key="case-adaptation-1",
        )

    assert case.candidate.adaptations.count() == 1


@pytest.mark.parametrize("drift", ["concept", "weightage"])
def test_mapping_or_weightage_drift_after_adaptation_blocks_promotion(
    governed_external_case,
    drift,
):
    case = governed_external_case
    if drift == "concept":
        different_concept = Concept.objects.get(
            topic__subject=case.subject,
            code="pharmacology-core-foundations",
        )
        QuerySet(model=ExternalQuestionCandidate, using="default").filter(
            pk=case.candidate.pk
        ).update(
            mapped_concept=different_concept,
            mapped_topic=different_concept.topic,
            mapped_domain=different_concept.topic.domain,
        )
    else:
        different_weightage = WeightageEntry.objects.get(
            subject__code="anatomy",
            is_current=True,
            profile__blueprint__exam_cycle__is_current=True,
        )
        QuerySet(model=ExternalQuestionCandidate, using="default").filter(
            pk=case.candidate.pk
        ).update(
            mapped_weightage_entry=different_weightage,
        )

    with pytest.raises(ExternalCandidateImportError, match="taxonomy/weightage snapshot"):
        promote_candidate_to_governed_draft(
            candidate=case.candidate,
            provenance=case.provenance,
            adaptation=case.adaptation,
        )

    assert Item.objects.count() == 0


def test_stale_adaptation_decision_hash_blocks_operational_promotion(governed_external_case):
    case = governed_external_case
    version = promote_candidate_to_governed_draft(
        candidate=case.candidate,
        provenance=case.provenance,
        adaptation=case.adaptation,
    )
    case.approve_governed_version(version)
    QuerySet(model=ExternalCandidateAdaptationDecision, using="default").filter(
        adaptation=case.adaptation,
        gate=ExternalCandidateAdaptationDecision.Gate.INDEPENDENT,
    ).update(content_hash_snapshot="0" * 64)

    with pytest.raises(ValidationError, match="incomplete or stale"):
        promote_to_operational(version)

    version.refresh_from_db()
    assert version.status != ItemVersion.Status.OPERATIONAL
    assert ItemVersion.objects.operational().count() == 0


@pytest.mark.parametrize(
    "tamper",
    ["decision-hash", "expired-rights", "mapping", "provenance"],
)
def test_operational_queryset_rechecks_complete_external_chain(
    governed_external_case,
    tamper,
):
    case = governed_external_case
    version = promote_candidate_to_governed_draft(
        candidate=case.candidate,
        provenance=case.provenance,
        adaptation=case.adaptation,
    )
    case.approve_governed_version(version)
    operational = promote_to_operational(version)
    assert list(ItemVersion.objects.operational()) == [operational]
    assert list(ItemVersion.objects.historical_review_eligible()) == [operational]

    if tamper == "decision-hash":
        QuerySet(model=ExternalCandidateAdaptationDecision, using="default").filter(
            adaptation=case.adaptation,
            gate=ExternalCandidateAdaptationDecision.Gate.INDEPENDENT,
        ).update(content_hash_snapshot="0" * 64)
    elif tamper == "expired-rights":
        case.approve_rights(
            key="case-rights-expired-after-publish",
            expires_at=timezone.localdate() - timedelta(days=1),
        )
    elif tamper == "mapping":
        different_concept = Concept.objects.get(
            topic__subject=case.subject,
            code="pharmacology-core-foundations",
        )
        QuerySet(model=ExternalQuestionCandidate, using="default").filter(
            pk=case.candidate.pk
        ).update(
            mapped_concept=different_concept,
            mapped_topic=different_concept.topic,
            mapped_domain=different_concept.topic.domain,
        )
    else:
        _, wrong_provenance = case.make_candidate(2)
        # Deliberately bypass the practical ORM guard to verify the serving query's
        # independent lineage defense against privileged/raw-database tampering.
        QuerySet(model=ItemVersion, using="default").filter(pk=version.pk).update(
            external_provenance=wrong_provenance,
        )

    assert ItemVersion.objects.operational().count() == 0
    assert ItemVersion.objects.historical_review_eligible().count() == 0


def test_mid_promotion_failure_rolls_back_source_item_and_lineage(
    governed_external_case,
    monkeypatch,
):
    case = governed_external_case
    before = (ContentSource.objects.count(), Item.objects.count(), ItemVersion.objects.count())
    original_save = ItemVersion.save

    def fail_when_attaching_external_lineage(version, *args, **kwargs):
        update_fields = set(kwargs.get("update_fields") or ())
        if "external_provenance" in update_fields:
            raise RuntimeError("injected lineage persistence failure")
        return original_save(version, *args, **kwargs)

    monkeypatch.setattr(ItemVersion, "save", fail_when_attaching_external_lineage)

    with pytest.raises(RuntimeError, match="injected lineage"):
        promote_candidate_to_governed_draft(
            candidate=case.candidate,
            provenance=case.provenance,
            adaptation=case.adaptation,
        )

    assert (
        ContentSource.objects.count(),
        Item.objects.count(),
        ItemVersion.objects.count(),
    ) == before
    case.candidate.refresh_from_db()
    assert case.candidate.status == ExternalQuestionCandidate.Status.READY_FOR_PROMOTION
    assert case.candidate.promoted_version is None


def test_generic_revision_and_import_cannot_launder_external_lineage(governed_external_case):
    case = governed_external_case
    version = promote_candidate_to_governed_draft(
        candidate=case.candidate,
        provenance=case.provenance,
        adaptation=case.adaptation,
    )

    with pytest.raises(ValidationError, match="reviewed external adaptation"):
        create_revision(version, stem="A generic revision must not be allowed.")

    result = import_records(
        [
            {
                "external_id": version.item.external_id,
                "options": [
                    {"label": label, "text": label, "is_correct": label == "A"} for label in "ABCD"
                ],
                "concepts": [],
            }
        ]
    )
    assert result.failed == 1
    assert "governed adaptation workflow" in result.errors[0]["error"]
    assert version.item.versions.count() == 1


def test_rights_approval_requires_complete_pinned_artifact(seeded_curriculum):
    stage_careqa([careqa_row()])
    snapshot = ExternalDatasetSnapshot.objects.get()

    with pytest.raises(ExternalCandidateImportError, match="artifact/conversion"):
        record_dataset_rights_review(
            snapshot=snapshot,
            decision="APPROVED",
            reviewer="Rights counsel",
            notes="Should fail before legal metadata checks.",
            idempotency_key="incomplete-rights",
        )


def test_allowlist_rejects_unreviewed_dataset_and_revision():
    careqa = ALLOWED_DATASETS["HPAI-BSC/CareQA"]
    with pytest.raises(ExternalCandidateImportError, match="not allowlisted"):
        resolve_allowed_partition("openlifescienceai/medmcqa", "0" * 40, "default", "train")
    with pytest.raises(ExternalCandidateImportError, match="not the reviewed pinned revision"):
        resolve_allowed_partition(careqa.dataset_id, "0" * 40, "CareQA_en", "test")
    assert blocked_dataset_manifest()["question_text_stored"] is False


def test_collegedunia_question_papers_are_metadata_only_and_not_allowlisted():
    manifest = next(
        value
        for value in blocked_dataset_manifests()
        if value["dataset_id"] == COLLEGEDUNIA_BLOCKED_DATASET_ID
    )
    expected_pdf_urls = (
        "https://image-static.collegedunia.com/public/image/"
        "NEET_PG_2025_Question_Paper_886678516337d30b4b692e892fd5518e.pdf",
        "https://image-static.collegedunia.com/public/image/"
        "NEET_PG_2025_Question_Paper_with_Solutions_09c31bd65a76f1c0be512c73a96b2270.pdf",
        "https://image-static.collegedunia.com/public/image/"
        "neet-pg-2024-question-paper-shift-1questions-1782119242.pdf",
        "https://assets.collegedunia.com/public/image/"
        "neet_pg_2023_1a48116a27c17169dfb5d22c9c7bc28e.pdf",
        "https://assets.collegedunia.com/public/image/"
        "NEET_PG_2022_PYQs_Copy_1__f2f2a6afb699668744e5d0833140f608.pdf",
        "https://image-static.collegedunia.com/public/image/"
        "neet-pg-2021-question-paper-with-solutions-pdfquestions-1782204962.pdf",
        "https://image-static.collegedunia.com/public/image/"
        "neet-pg-2020-question-paper-with-answer-key-pdfs-january-5questions-1782211415.pdf",
        "https://image-static.collegedunia.com/public/image/"
        "neet-pg-2019-question-paperquestions-1782215440.pdf",
        "https://image-static.collegedunia.com/public/image/"
        "1782220287_neet-pg-anatomy-embryology-pharyngeal-arches-and-neural-crest-"
        "derivatives_questions.pdf",
        "https://image-static.collegedunia.com/public/image/1782276679_neet-pg-2017_questions.pdf",
        "https://images.collegedunia.com/public/college_data/images/entrance/sample_paper/"
        "1642238047NEET%20PG%202016.pdf",
        "https://assets.collegedunia.com/public/college_data/images/entrance/sample_paper/"
        "1642238046NEET%20PG%202016%20Answer%20Key-converted.pdf",
        "https://image-static.collegedunia.com/public/image/1782282868_neet-pg-2014_questions.pdf",
        "https://image-static.collegedunia.com/public/image/1782285163_neet-pg-2013_questions.pdf",
        "https://image-static.collegedunia.com/public/image/1782287601_neet-pg-2012_questions.pdf",
        "https://image-static.collegedunia.com/public/image/1782306651_neet-pg-2011_questions.pdf",
        "https://image-static.collegedunia.com/public/image/1782322618_neet-pg-2010_questions.pdf",
    )

    assert manifest["landing_url"] == "https://collegedunia.com/exams/neet-pg/question-paper"
    assert manifest["usage_policy_url"] == "https://collegedunia.com/website-usage-policy"
    assert manifest["audit_date"] == "2026-07-13"
    assert manifest["reviewed_pdf_urls"] == expected_pdf_urls
    assert manifest["question_text_stored"] is False
    assert manifest["answer_keys_stored"] is False
    assert manifest["network_fetch_permitted"] is False
    assert set(manifest).isdisjoint(
        {"question", "stem", "options", "answer", "answer_key", "explanation"}
    )
    assert COLLEGEDUNIA_BLOCKED_DATASET_ID not in ALLOWED_DATASETS


@pytest.mark.parametrize(
    "reference",
    [
        COLLEGEDUNIA_BLOCKED_DATASET_ID,
        "https://collegedunia.com/exams/neet-pg/question-paper",
        "https://www.collegedunia.com/exams/neet-pg/question-paper-2024?from=test",
        "https://collegedunia.com/news/e-501-neet-pg-2025-question-paper",
        "https://image-static.collegedunia.com/public/image/"
        "NEET_PG_2025_Question_Paper_886678516337d30b4b692e892fd5518e.pdf?download=1",
        "https://assets.collegedunia.com/public/image/"
        "neet_pg_2023_1a48116a27c17169dfb5d22c9c7bc28e.pdf",
        "https://images.collegedunia.com/public/college_data/images/entrance/sample_paper/"
        "1642238047NEET%20PG%202016.pdf?download=1",
        "https://assets.collegedunia.com/public/college_data/images/entrance/sample_paper/"
        "1642238046NEET%20PG%202016%20Answer%20Key-converted.pdf",
        "https://questions.collegedunia.com/exams/neet-pg/individual-solution/42",
    ],
)
def test_collegedunia_question_origin_matcher_blocks_reviewed_origin_paths(reference):
    assert collegedunia_blocked_question_origin(reference) is not None


def test_collegedunia_policy_and_weightage_pages_are_not_question_origins():
    assert (
        collegedunia_blocked_question_origin("https://collegedunia.com/website-usage-policy")
        is None
    )
    assert (
        collegedunia_blocked_question_origin(
            "https://collegedunia.com/exams/neet-pg/chapter-wise-weightage"
        )
        is None
    )


def test_collegedunia_external_stage_fails_before_iterating_any_rows():
    iterated = False

    def records():
        nonlocal iterated
        iterated = True
        raise AssertionError("A blocked source row must never be read")
        yield {}

    with pytest.raises(ExternalCandidateImportError, match="explicitly blocked"):
        stage_external_records(
            records(),
            dataset_id=COLLEGEDUNIA_BLOCKED_DATASET_ID,
            revision="0" * 40,
            config="default",
            split="test",
        )

    assert iterated is False


def test_user_supplied_prepp_2025_pair_is_metadata_only_and_not_allowlisted():
    manifest = next(
        value
        for value in blocked_dataset_manifests()
        if value["dataset_id"] == PREPP_NEETPG_2025_BLOCKED_DATASET_ID
    )

    assert manifest == {
        "dataset_id": "prepp/neet-pg-2025-memory-based-paper-pair",
        "status": "BLOCKED_NO_TEXT_INGESTION",
        "reason": (
            "The supplied NEET-PG 2025 question-paper and answer-key pair is classified as "
            "memory-based recalled content, not an authenticated NBEMS release or reuse grant."
        ),
        "source_label": "Prepp NEET-PG 2025 memory-based question-paper/answer-key pair",
        "source_classification": "MEMORY_BASED_RECALLED_NEET_PG_CONTENT",
        "audit_date": "2026-07-18",
        "declared_question_count": 200,
        "artifacts": (
            {
                "role": "question_paper",
                "filename": "neet-pg-2025-question-paper-pdf-aug-03-2025-1781083284.pdf",
                "sha256": ("a0cd38d096c60db9edec89bcdee76c1b5f03577a48b667892faa111efe201cff"),
                "byte_count": 2_531_625,
                "page_count": 80,
            },
            {
                "role": "answer_key",
                "filename": "neet-pg-2025-answer-key-pdf-aug-03-2025-1781083495.pdf",
                "sha256": ("f94be3005356a3796578cd6992d2d011251f4d49d91b00a84577b71afc867614"),
                "byte_count": 543_234,
                "page_count": 8,
            },
        ),
        "question_text_stored": False,
        "answer_keys_stored": False,
        "images_stored": False,
        "network_fetch_permitted": False,
        "learner_serving_permitted": False,
    }
    assert PREPP_NEETPG_2025_BLOCKED_DATASET_ID not in ALLOWED_DATASETS
    assert set(manifest).isdisjoint(
        {"question", "stem", "options", "answer", "answer_key", "explanation", "image"}
    )
    assert all("/" not in artifact["filename"] for artifact in manifest["artifacts"])


def test_user_supplied_prepp_2025_pair_fails_before_iterating_any_rows():
    iterated = False

    def records():
        nonlocal iterated
        iterated = True
        raise AssertionError("A blocked source row must never be read")
        yield {}

    with pytest.raises(ExternalCandidateImportError, match="explicitly blocked"):
        stage_external_records(
            records(),
            dataset_id=PREPP_NEETPG_2025_BLOCKED_DATASET_ID,
            revision="0" * 40,
            config="default",
            split="test",
        )

    assert iterated is False


def test_local_import_and_safe_report_commands(seeded_curriculum, tmp_path, capsys, monkeypatch):
    dataset = ALLOWED_DATASETS["HPAI-BSC/CareQA"]
    path = tmp_path / "careqa.json"
    path.write_text(json.dumps([careqa_row()]), encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    partition = replace(
        dataset.partitions[0],
        expected_source_file_sha256=digest,
        expected_normalized_file_sha256=digest,
    )
    monkeypatch.setitem(
        ALLOWED_DATASETS, dataset.dataset_id, replace(dataset, partitions=(partition,))
    )

    call_command(
        "import_external_candidates",
        path,
        dataset=dataset.dataset_id,
        revision=dataset.revision,
        config="CareQA_en",
        split="test",
        allow_count_mismatch=True,
        verbosity=0,
    )
    import_output = capsys.readouterr().out
    assert '"candidates_created": 1' in import_output
    snapshot = ExternalDatasetSnapshot.objects.get()
    assert snapshot.source_file_sha256 == digest
    assert snapshot.source_file_locator == path.resolve().as_uri()

    call_command("report_external_candidates", verbosity=0)
    report_output = capsys.readouterr().out
    assert '"question_text_stored": false' in report_output
    assert "Which receptor is blocked?" not in report_output
    assert '"governed_operational": 0' in report_output


def test_import_command_fails_closed_on_invalid_rows(seeded_curriculum, tmp_path):
    dataset = ALLOWED_DATASETS["HPAI-BSC/CareQA"]
    path = tmp_path / "invalid.json"
    invalid = careqa_row()
    invalid["cop"] = 9
    path.write_text(json.dumps([invalid]), encoding="utf-8")

    with pytest.raises(CommandError, match="CareQA 'cop'"):
        call_command(
            "import_external_candidates",
            path,
            dataset=dataset.dataset_id,
            revision=dataset.revision,
            config="CareQA_en",
            split="test",
            allow_count_mismatch=True,
            verbosity=0,
        )

    assert ExternalQuestionCandidate.objects.count() == 0
