from django.contrib import admin

from question_bank.models import (
    ContentReviewDecision,
    ContentSource,
    EditorialQueueEntry,
    ExternalCandidateAdaptation,
    ExternalCandidateAdaptationDecision,
    ExternalCandidateClassification,
    ExternalCandidateProvenance,
    ExternalDatasetRightsDecision,
    ExternalDatasetSnapshot,
    ExternalQuestionCandidate,
    Item,
    ItemCalibrationSnapshot,
    ItemConcept,
    ItemOption,
    ItemVersion,
    LearningResource,
)


class ExternalCandidateClassificationInline(admin.TabularInline):
    model = ExternalCandidateClassification
    extra = 0
    can_delete = False
    fields = (
        "classification_version",
        "source_exam_family",
        "source_exam_name",
        "source_category",
        "cognitive_type",
        "translation_method",
        "neetpg_relationship",
        "neetpg_occurrence_status",
        "classification_confidence",
    )
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


class ExternalCandidateProvenanceInline(admin.TabularInline):
    model = ExternalCandidateProvenance
    extra = 0
    can_delete = False
    show_change_link = True
    fields = (
        "snapshot",
        "source_row_id",
        "source_subject",
        "source_domain",
        "source_topic",
        "source_year",
    )
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


class LockedVersionInlineMixin:
    def has_add_permission(self, request, obj=None):
        return bool(obj is None or not (obj.content_is_locked or obj.review_has_started))

    def has_change_permission(self, request, obj=None):
        return bool(obj is None or not (obj.content_is_locked or obj.review_has_started))

    def has_delete_permission(self, request, obj=None):
        return bool(obj is None or not (obj.content_is_locked or obj.review_has_started))


class ItemOptionInline(LockedVersionInlineMixin, admin.TabularInline):
    model = ItemOption
    extra = 0
    fields = ("position", "label", "text", "is_correct", "rationale")


class ItemConceptInline(LockedVersionInlineMixin, admin.TabularInline):
    model = ItemConcept
    extra = 0
    autocomplete_fields = ("concept",)


@admin.register(ContentSource)
class ContentSourceAdmin(admin.ModelAdmin):
    list_display = (
        "external_id",
        "title",
        "provenance",
        "rights_status",
        "approval_status",
    )
    list_filter = ("provenance", "rights_status", "approval_status", "source_type")
    search_fields = ("external_id", "title", "citation")
    readonly_fields = (
        "rights_status",
        "approval_status",
        "reviewed_by",
        "reviewed_at",
        "review_target_fingerprint",
        "created_at",
        "updated_at",
    )

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj and (
            obj.review_target_fingerprint
            or obj.review_decisions.exists()
            or obj.item_versions.filter(status__in=ItemVersion.LOCKED_CONTENT_STATUSES).exists()
        ):
            fields.extend(obj.IMMUTABLE_WHEN_PUBLISHED_FIELDS)
        return tuple(dict.fromkeys(fields))


@admin.register(ExternalDatasetSnapshot)
class ExternalDatasetSnapshotAdmin(admin.ModelAdmin):
    list_display = (
        "dataset_id",
        "revision_short",
        "config",
        "split",
        "content_role",
        "rights_status",
        "candidate_count",
    )
    list_filter = ("dataset_id", "config", "split", "content_role", "rights_status")
    search_fields = ("dataset_id", "revision", "dataset_card_license_assertion")
    readonly_fields = (
        "dataset_id",
        "revision",
        "config",
        "split",
        "dataset_url",
        "dataset_card_url",
        "dataset_card_license_name",
        "dataset_card_license_url",
        "dataset_card_license_assertion",
        "adapter",
        "adapter_version",
        "language",
        "content_role",
        "manifest_hash",
        "expected_rows",
        "source_file_sha256",
        "source_file_locator",
        "normalized_file_sha256",
        "normalization_method",
        "admission_report",
        "rights_status",
        "rights_verified_by",
        "rights_verified_at",
        "rights_notes",
        "rights_provenance",
        "rights_holder",
        "rights_license_name",
        "rights_license_url",
        "rights_attribution",
        "rights_change_disclosure",
        "rights_publisher",
        "rights_source_updated_at",
        "created_at",
        "updated_at",
    )

    @admin.display(description="revision")
    def revision_short(self, obj):
        return obj.revision[:12]

    @admin.display(description="rows")
    def candidate_count(self, obj):
        return obj.candidate_provenances.count()

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ExternalQuestionCandidate)
class ExternalQuestionCandidateAdmin(admin.ModelAdmin):
    list_display = (
        "content_hash_short",
        "content_role",
        "question_kind",
        "status",
        "mapping_status",
        "mapping_confidence",
        "mapped_subject",
        "mapped_domain",
        "provenance_count",
    )
    list_filter = (
        "content_role",
        "question_kind",
        "status",
        "mapping_status",
        "language",
        "mapped_subject",
        "mapped_domain",
    )
    search_fields = (
        "content_hash",
        "stem",
        "provenances__source_row_id",
        "provenances__source_subject",
        "provenances__source_domain",
    )
    autocomplete_fields = (
        "mapped_subject",
        "mapped_domain",
        "mapped_topic",
        "mapped_concept",
        "mapped_weightage_entry",
        "promoted_version",
    )
    readonly_fields = (
        "content_role",
        "question_kind",
        "language",
        "stem",
        "options",
        "correct_labels",
        "explanation",
        "stem_fingerprint",
        "content_hash",
        "status",
        "mapped_subject",
        "mapped_domain",
        "mapped_topic",
        "mapped_concept",
        "mapped_weightage_entry",
        "mapping_status",
        "mapping_confidence",
        "mapping_method",
        "taxonomy_map_version",
        "mapping_reviewed_by",
        "mapping_reviewed_at",
        "mapping_review_notes",
        "promoted_version",
        "created_at",
        "updated_at",
    )
    inlines = (ExternalCandidateProvenanceInline,)

    @admin.display(description="content hash")
    def content_hash_short(self, obj):
        return obj.content_hash[:12]

    @admin.display(description="sources")
    def provenance_count(self, obj):
        return obj.provenances.count()

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ExternalCandidateProvenance)
class ExternalCandidateProvenanceAdmin(admin.ModelAdmin):
    list_display = (
        "snapshot",
        "source_row_id",
        "candidate",
        "source_subject",
        "source_domain",
        "source_topic",
    )
    list_filter = ("snapshot__dataset_id", "snapshot__config", "snapshot__split")
    search_fields = (
        "source_row_id",
        "source_record_hash",
        "candidate__content_hash",
        "source_subject",
        "source_domain",
        "source_topic",
    )
    readonly_fields = tuple(field.name for field in ExternalCandidateProvenance._meta.fields)
    inlines = (ExternalCandidateClassificationInline,)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ExternalCandidateClassification)
class ExternalCandidateClassificationAdmin(admin.ModelAdmin):
    list_display = (
        "provenance",
        "source_exam_family",
        "source_exam_name",
        "source_category",
        "cognitive_type",
        "translation_method",
        "neetpg_relationship",
        "neetpg_occurrence_status",
        "classification_version",
    )
    list_filter = (
        "source_exam_family",
        "source_jurisdiction",
        "original_language",
        "staged_language",
        "translation_method",
        "cognitive_type",
        "modality",
        "neetpg_relationship",
        "neetpg_occurrence_status",
        "classification_version",
    )
    search_fields = (
        "provenance__source_row_id",
        "provenance__snapshot__dataset_id",
        "source_exam_name",
        "source_authority",
        "source_question_number",
        "source_category",
        "payload_fingerprint",
    )
    readonly_fields = tuple(field.name for field in ExternalCandidateClassification._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ExternalDatasetRightsDecision)
class ExternalDatasetRightsDecisionAdmin(admin.ModelAdmin):
    list_display = ("snapshot", "decision", "reviewer", "decided_at")
    list_filter = ("decision", "provenance_basis", "decided_at")
    search_fields = ("snapshot__dataset_id", "reviewer", "idempotency_key")
    readonly_fields = tuple(field.name for field in ExternalDatasetRightsDecision._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ExternalCandidateAdaptation)
class ExternalCandidateAdaptationAdmin(admin.ModelAdmin):
    list_display = ("candidate", "revision_number", "transformation_method", "authored_by")
    list_filter = ("transformation_method", "target_language")
    search_fields = ("candidate__content_hash", "payload_hash", "authored_by")
    readonly_fields = tuple(field.name for field in ExternalCandidateAdaptation._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ExternalCandidateAdaptationDecision)
class ExternalCandidateAdaptationDecisionAdmin(admin.ModelAdmin):
    list_display = ("adaptation", "gate", "decision", "reviewer", "decided_at")
    list_filter = ("gate", "decision")
    search_fields = ("adaptation__payload_hash", "reviewer", "idempotency_key")
    readonly_fields = tuple(
        field.name for field in ExternalCandidateAdaptationDecision._meta.fields
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(LearningResource)
class LearningResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "resource_type", "approval_status", "is_active")
    list_filter = ("resource_type", "approval_status", "is_active")
    search_fields = ("title", "summary")
    autocomplete_fields = ("source", "concepts")


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ("external_id", "title", "development_only", "is_active", "created_at")
    list_filter = ("development_only", "is_active", "item_type")
    search_fields = ("external_id", "title")
    readonly_fields = ("created_at", "updated_at")

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj and (
            obj.versions.filter(review_target_fingerprint__gt="").exists()
            or ContentReviewDecision.objects.filter(item_version__item=obj).exists()
            or obj.versions.filter(status__in=ItemVersion.LOCKED_CONTENT_STATUSES).exists()
        ):
            fields.extend(obj.REVIEW_BOUND_FIELDS)
        return tuple(dict.fromkeys(fields))


@admin.register(ItemVersion)
class ItemVersionAdmin(admin.ModelAdmin):
    list_display = (
        "item",
        "version_number",
        "status",
        "is_current",
        "question_style",
        "cognitive_level",
        "difficulty",
        "medical_review_status",
        "item_writing_review_status",
    )
    list_filter = (
        "status",
        "is_current",
        "question_style",
        "cognitive_level",
        "medical_review_status",
        "item_writing_review_status",
        "source_review_status",
        "rights_review_status",
    )
    search_fields = ("item__external_id", "stem", "source_citation")
    autocomplete_fields = ("item", "source")
    inlines = (ItemOptionInline, ItemConceptInline)

    def get_readonly_fields(self, request, obj=None):
        always_readonly = (
            "status",
            "is_current",
            "external_provenance",
            "external_adaptation",
            "external_rights_decision",
            "external_rights_provenance_basis",
            "external_rights_publisher",
            "external_rights_attribution",
            "external_rights_change_disclosure",
            "external_rights_approved_scope",
            "external_rights_permits_internal_review_storage",
            "external_rights_permits_derivative_creation",
            "external_rights_permits_translation",
            "external_rights_permits_commercial_learner_delivery",
            "external_rights_permits_external_processor",
            "external_rights_source_updated_at",
            "external_rights_takedown_contact",
            "external_rights_notes",
            "external_rights_material_terms",
            "stem_fingerprint",
            "content_hash",
            "medical_review_status",
            "medical_reviewer",
            "medical_reviewed_at",
            "item_writing_review_status",
            "item_writing_reviewer",
            "item_writing_reviewed_at",
            "source_review_status",
            "source_reviewer",
            "source_reviewed_at",
            "rights_review_status",
            "rights_reviewer",
            "rights_reviewed_at",
            "review_target_fingerprint",
            "created_at",
            "updated_at",
        )
        if obj and (obj.content_is_locked or obj.review_has_started):
            return (
                *always_readonly,
                "item",
                "version_number",
                "stem",
                "explanation",
                "source",
                "source_citation",
                "evidence_citations",
                "question_style",
                "cognitive_level",
                "difficulty",
                "estimated_seconds",
                "rights_holder",
                "license_name",
                "license_url",
                "rights_notes",
            )
        return always_readonly


@admin.register(ItemOption)
class ItemOptionAdmin(admin.ModelAdmin):
    list_display = ("version", "position", "label", "is_correct")
    list_filter = ("is_correct",)
    search_fields = ("version__item__external_id", "text")
    autocomplete_fields = ("version",)

    def get_readonly_fields(self, request, obj=None):
        if obj and (obj.version.content_is_locked or obj.version.review_has_started):
            return tuple(field.name for field in ItemOption._meta.fields)
        return ("created_at", "updated_at")

    def has_delete_permission(self, request, obj=None):
        return bool(
            obj is None or not (obj.version.content_is_locked or obj.version.review_has_started)
        )


@admin.register(ItemConcept)
class ItemConceptAdmin(admin.ModelAdmin):
    list_display = ("version", "concept", "role", "weight")
    list_filter = ("role",)
    search_fields = ("version__item__external_id", "concept__code", "concept__name")
    autocomplete_fields = ("version", "concept")

    def get_readonly_fields(self, request, obj=None):
        if obj and (obj.version.content_is_locked or obj.version.review_has_started):
            return tuple(field.name for field in ItemConcept._meta.fields)
        return ("created_at", "updated_at")

    def has_delete_permission(self, request, obj=None):
        return bool(
            obj is None or not (obj.version.content_is_locked or obj.version.review_has_started)
        )


@admin.register(EditorialQueueEntry)
class EditorialQueueEntryAdmin(admin.ModelAdmin):
    list_display = (
        "report",
        "item_version",
        "report_category",
        "status",
        "adjudication_decision",
        "priority",
        "assigned_to",
        "created_at",
    )
    list_filter = ("status", "adjudication_decision", "report_category", "priority")
    search_fields = ("report__details", "item_version__item__external_id", "assigned_to")
    readonly_fields = (
        "source_event",
        "report",
        "item_version",
        "report_category",
        "adjudication_decision",
        "adjudication_key",
        "adjudicated_by",
        "adjudicated_at",
        "invalidated_evidence_count",
        "created_at",
        "updated_at",
    )


@admin.register(ContentReviewDecision)
class ContentReviewDecisionAdmin(admin.ModelAdmin):
    list_display = ("gate", "decision", "reviewer", "item_version", "source", "decided_at")
    list_filter = ("gate", "decision", "decided_at")
    search_fields = (
        "reviewer",
        "notes",
        "idempotency_key",
        "item_version__item__external_id",
        "source__external_id",
    )
    readonly_fields = (
        "item_version",
        "source",
        "gate",
        "decision",
        "reviewer",
        "notes",
        "idempotency_key",
        "request_fingerprint",
        "target_fingerprint",
        "decided_at",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ItemCalibrationSnapshot)
class ItemCalibrationSnapshotAdmin(admin.ModelAdmin):
    list_display = (
        "item_version",
        "sample_size",
        "facility",
        "difficulty_estimate",
        "discrimination",
        "calibrated_at",
    )
    list_filter = ("method", "item_status_snapshot", "source_provenance_snapshot")
    search_fields = ("item_version__item__external_id", "operator", "evidence_fingerprint")
    readonly_fields = (
        "item_version",
        "evidence_fingerprint",
        "sample_size",
        "correct_count",
        "facility",
        "difficulty_estimate",
        "discrimination",
        "method",
        "operator",
        "item_status_snapshot",
        "source_provenance_snapshot",
        "calibrated_at",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
