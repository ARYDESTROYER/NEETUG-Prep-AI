from django.contrib import admin

from question_bank.models import (
    ContentReviewDecision,
    ContentSource,
    EditorialQueueEntry,
    Item,
    ItemCalibrationSnapshot,
    ItemConcept,
    ItemOption,
    ItemVersion,
    LearningResource,
)


class LockedVersionInlineMixin:
    def has_add_permission(self, request, obj=None):
        return bool(obj is None or not obj.content_is_locked)

    def has_change_permission(self, request, obj=None):
        return bool(obj is None or not obj.content_is_locked)

    def has_delete_permission(self, request, obj=None):
        return bool(obj is None or not obj.content_is_locked)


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
    readonly_fields = ("created_at", "updated_at")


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


@admin.register(ItemVersion)
class ItemVersionAdmin(admin.ModelAdmin):
    list_display = (
        "item",
        "version_number",
        "status",
        "is_current",
        "difficulty",
        "medical_review_status",
        "item_writing_review_status",
    )
    list_filter = (
        "status",
        "is_current",
        "medical_review_status",
        "item_writing_review_status",
        "source_review_status",
        "rights_review_status",
    )
    search_fields = ("item__external_id", "stem", "source_citation")
    autocomplete_fields = ("item", "source")
    inlines = (ItemOptionInline, ItemConceptInline)

    def get_readonly_fields(self, request, obj=None):
        always_readonly = ("stem_fingerprint", "content_hash", "created_at", "updated_at")
        if obj and obj.content_is_locked:
            return (
                *always_readonly,
                "item",
                "version_number",
                "stem",
                "explanation",
                "source",
                "source_citation",
                "difficulty",
                "estimated_seconds",
                "rights_holder",
                "license_name",
                "license_url",
                "rights_notes",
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
            )
        return always_readonly


@admin.register(ItemOption)
class ItemOptionAdmin(admin.ModelAdmin):
    list_display = ("version", "position", "label", "is_correct")
    list_filter = ("is_correct",)
    search_fields = ("version__item__external_id", "text")
    autocomplete_fields = ("version",)


@admin.register(ItemConcept)
class ItemConceptAdmin(admin.ModelAdmin):
    list_display = ("version", "concept", "role", "weight")
    list_filter = ("role",)
    search_fields = ("version__item__external_id", "concept__code", "concept__name")
    autocomplete_fields = ("version", "concept")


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
