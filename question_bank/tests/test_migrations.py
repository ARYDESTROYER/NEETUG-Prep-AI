import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone


@pytest.mark.postgresql
@pytest.mark.django_db(transaction=True)
def test_0012_declares_guarded_base_managers_in_historical_state():
    executor = MigrationExecutor(connection)
    leaf_nodes = executor.loader.graph.leaf_nodes()
    target = ("question_bank", "0012_freeze_external_rights_and_guard_base_managers")
    try:
        executor.migrate([target])
        apps = executor.loader.project_state([target]).apps
        governed_models = (
            "ContentSource",
            "Item",
            "ItemVersion",
            "ItemOption",
            "ItemConcept",
            "ContentReviewDecision",
            "ExternalDatasetSnapshot",
            "ExternalQuestionCandidate",
            "ExternalCandidateProvenance",
            "ExternalDatasetRightsDecision",
            "ExternalCandidateAdaptation",
            "ExternalCandidateAdaptationDecision",
        )

        for model_name in governed_models:
            model = apps.get_model("question_bank", model_name)
            assert model._meta.base_manager_name == "governed_base"
            assert model._base_manager.name == "governed_base"
            with pytest.raises(ValidationError, match="explicit service workflow"):
                model._base_manager.none().update()
            with pytest.raises(ValidationError, match="explicit service workflow"):
                model._base_manager.bulk_create([model()])
            with pytest.raises(ValidationError, match="explicit service workflow"):
                model._base_manager.none().delete()
    finally:
        # Reload the recorder state after the historical migration. Reusing the
        # original executor leaves its applied-migration cache stale and can
        # silently strand this worker at 0012 for every later test.
        MigrationExecutor(connection).migrate(leaf_nodes)


@pytest.mark.postgresql
@pytest.mark.django_db(transaction=True)
def test_0013_adds_fail_closed_rights_capability_defaults():
    executor = MigrationExecutor(connection)
    leaf_nodes = executor.loader.graph.leaf_nodes()
    target = ("question_bank", "0013_external_rights_capabilities")
    capability_fields = (
        "permits_internal_review_storage",
        "permits_derivative_creation",
        "permits_translation",
        "permits_commercial_learner_delivery",
        "permits_external_processor",
    )
    try:
        executor.migrate([target])
        apps = executor.loader.project_state([target]).apps
        decision = apps.get_model("question_bank", "ExternalDatasetRightsDecision")
        item_version = apps.get_model("question_bank", "ItemVersion")

        for field_name in capability_fields:
            field = decision._meta.get_field(field_name)
            assert field.has_default()
            assert field.get_default() is False

            frozen = item_version._meta.get_field(f"external_rights_{field_name}")
            assert frozen.has_default()
            assert frozen.get_default() is False
            assert frozen.editable is False
    finally:
        MigrationExecutor(connection).migrate(leaf_nodes)


@pytest.mark.postgresql
@pytest.mark.django_db(transaction=True)
def test_0014_adds_guarded_append_only_external_source_classification():
    executor = MigrationExecutor(connection)
    leaf_nodes = executor.loader.graph.leaf_nodes()
    target = ("question_bank", "0014_external_candidate_classification")
    try:
        executor.migrate([target])
        apps = executor.loader.project_state([target]).apps
        classification = apps.get_model("question_bank", "ExternalCandidateClassification")

        assert classification._meta.base_manager_name == "governed_base"
        assert classification._base_manager.name == "governed_base"
        assert classification._meta.get_field("provenance").remote_field.on_delete
        assert classification._meta.get_field("payload_fingerprint").unique is True
        assert {constraint.name for constraint in classification._meta.constraints} >= {
            "qb_external_classification_version_unique",
            "qb_external_classification_confidence_range",
            "qb_external_classification_translation_coherent",
            "qb_external_classification_neetpg_coherent",
        }
        with pytest.raises(ValidationError, match="explicit service workflow"):
            classification._base_manager.bulk_create([classification()])
        with pytest.raises(ValidationError, match="explicit service workflow"):
            classification._base_manager.none().update()
        with pytest.raises(ValidationError, match="explicit service workflow"):
            classification._base_manager.none().delete()
    finally:
        MigrationExecutor(connection).migrate(leaf_nodes)


@pytest.mark.postgresql
@pytest.mark.django_db(transaction=True)
def test_0018_quarantines_pre_v2_review_or_serving_state_but_preserves_pending_drafts():
    executor = MigrationExecutor(connection)
    leaf_nodes = executor.loader.graph.leaf_nodes()
    before = ("question_bank", "0015_external_classification_authoritative_coherence")
    target = ("question_bank", "0018_quarantine_pre_v2_reviewed_items")
    try:
        executor.migrate([before])
        old_apps = executor.loader.project_state([before]).apps
        content_source = old_apps.get_model("question_bank", "ContentSource")
        item = old_apps.get_model("question_bank", "Item")
        item_version = old_apps.get_model("question_bank", "ItemVersion")
        review_decision = old_apps.get_model("question_bank", "ContentReviewDecision")

        source = content_source.objects.create(
            external_id="migration-v2-source",
            title="Pre-v2 original source",
            source_type="INTERNAL",
            provenance="ORIGINAL",
            citation="Pre-v2 internal item-writing record.",
            rights_holder="Migration fixture",
            license_name="Internal original content",
        )

        def make_version(label, *, status="DRAFT", is_current=False, fingerprint=""):
            record = item.objects.create(
                external_id=f"migration-v2-{label}",
                title=f"Migration v2 {label}",
            )
            return item_version.objects.create(
                item=record,
                version_number=1,
                status=status,
                is_current=is_current,
                stem=f"Pre-v2 authored question for {label} with sufficient detail.",
                stem_fingerprint=label.ljust(64, "0")[:64],
                explanation=f"Pre-v2 authored explanation for {label}.",
                source=source,
                source_citation="Pre-v2 internal item-writing record.",
                rights_holder="Migration fixture",
                license_name="Internal original content",
                review_target_fingerprint=fingerprint,
            )

        reviewed = make_version("reviewed", fingerprint="a" * 64)
        serving = make_version("serving", status="OPERATIONAL", is_current=True)
        pending = make_version("pending")
        decided_at = timezone.now()
        decision = review_decision.objects.create(
            item_version=reviewed,
            gate="MEDICAL",
            decision="APPROVED",
            reviewer="legacy-reviewer@example.test",
            notes="A pre-v2 clinical review decision.",
            idempotency_key="migration-v2-reviewed-medical",
            request_fingerprint="b" * 64,
            target_fingerprint="a" * 64,
            decided_at=decided_at,
        )

        # Reload the recorder after the historical migration; the original executor's applied
        # migration cache still reflects the database state from before the rollback to 0015.
        executor = MigrationExecutor(connection)
        executor.migrate([target])
        new_apps = executor.loader.project_state([target]).apps
        migrated_version = new_apps.get_model("question_bank", "ItemVersion")
        migrated_decision = new_apps.get_model("question_bank", "ContentReviewDecision")

        reviewed_after = migrated_version.objects.get(pk=reviewed.pk)
        serving_after = migrated_version.objects.get(pk=serving.pk)
        pending_after = migrated_version.objects.get(pk=pending.pk)
        assert (reviewed_after.status, reviewed_after.is_current) == ("QUARANTINED", False)
        assert (serving_after.status, serving_after.is_current) == ("QUARANTINED", False)
        assert (pending_after.status, pending_after.is_current) == ("DRAFT", False)
        assert reviewed_after.review_target_fingerprint == "a" * 64
        assert pending_after.review_target_fingerprint == ""
        assert pending_after.question_style == "DIRECT"
        assert pending_after.cognitive_level == "UNDERSTANDING"
        assert pending_after.evidence_citations == []

        decision_after = migrated_decision.objects.get(pk=decision.pk)
        assert decision_after.target_fingerprint == "a" * 64
        assert decision_after.reviewer == "legacy-reviewer@example.test"
        assert decision_after.decided_at == decided_at
    finally:
        MigrationExecutor(connection).migrate(leaf_nodes)
