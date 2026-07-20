from django.contrib import admin

from assessments.models import (
    Attempt,
    AttemptAnswer,
    AttemptResult,
    AttemptSection,
    FormItem,
    FormSection,
    ItemReport,
    OutboxEvent,
    QuestionMessage,
    QuestionThread,
    ResponseEvent,
    TestForm,
)


@admin.register(TestForm)
class TestFormAdmin(admin.ModelAdmin):
    list_display = ("title", "mode", "status", "exam_cycle", "total_items", "published_at")
    list_filter = ("mode", "status", "exam_cycle")
    search_fields = ("title", "id")
    readonly_fields = (
        "blueprint_snapshot",
        "weightage_snapshot",
        "scoring_policy_snapshot",
        "assembly_policy",
        "feature_snapshot",
        "published_at",
        "created_at",
        "updated_at",
    )


@admin.register(FormSection)
class FormSectionAdmin(admin.ModelAdmin):
    list_display = ("test_form", "code", "position", "item_count", "duration_seconds")
    list_filter = ("is_time_locked",)
    list_select_related = ("test_form",)


@admin.register(FormItem)
class FormItemAdmin(admin.ModelAdmin):
    list_display = ("test_form", "global_position", "section", "item_version")
    list_select_related = ("test_form", "section", "item_version")
    search_fields = ("test_form__title", "item_version__item__external_id")
    readonly_fields = ("frozen_option_order", "selection_metadata", "created_at", "updated_at")


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ("id", "learner", "test_form", "status", "started_at", "completed_at")
    list_filter = ("status", "test_form__mode")
    list_select_related = ("learner", "test_form")
    search_fields = ("id", "learner__id")
    readonly_fields = ("created_at", "updated_at")


@admin.register(AttemptSection)
class AttemptSectionAdmin(admin.ModelAdmin):
    list_display = ("attempt", "section", "status", "started_at", "deadline_at", "locked_at")
    list_filter = ("status",)
    list_select_related = ("attempt", "section")
    readonly_fields = ("created_at", "updated_at")


@admin.register(AttemptAnswer)
class AttemptAnswerAdmin(admin.ModelAdmin):
    list_display = ("attempt", "form_item", "state", "is_correct", "awarded_points")
    list_filter = ("state", "is_correct", "review_flag")
    list_select_related = ("attempt", "form_item", "selected_option")
    readonly_fields = ("created_at", "updated_at")


@admin.register(ResponseEvent)
class ResponseEventAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "attempt",
        "form_item",
        "response_state",
        "server_received_at",
        "idempotency_key",
    )
    list_filter = ("response_state", "review_flag")
    list_select_related = ("attempt", "form_item", "learner")
    search_fields = ("id", "attempt__id", "idempotency_key")

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


@admin.register(AttemptResult)
class AttemptResultAdmin(admin.ModelAdmin):
    list_display = ("attempt", "score", "maximum_score", "scored_at")
    list_select_related = ("attempt",)
    readonly_fields = (
        "attempt",
        "score",
        "maximum_score",
        "correct_count",
        "incorrect_count",
        "omitted_count",
        "negative_marks",
        "duration_seconds",
        "summary",
        "scoring_policy_snapshot",
        "scored_at",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


@admin.register(ItemReport)
class ItemReportAdmin(admin.ModelAdmin):
    list_display = ("id", "learner", "form_item", "category", "status", "created_at")
    list_filter = ("category", "status")
    search_fields = ("id", "details", "attempt__id")
    readonly_fields = ("learner", "attempt", "form_item", "category", "details", "created_at")


@admin.register(QuestionThread)
class QuestionThreadAdmin(admin.ModelAdmin):
    list_display = ("id", "learner", "attempt", "form_item", "status", "created_at")
    list_filter = ("status",)
    list_select_related = ("learner", "attempt", "form_item")


@admin.register(QuestionMessage)
class QuestionMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "thread", "role", "status", "created_at")
    list_filter = ("role", "status")
    list_select_related = ("thread",)
    readonly_fields = ("thread", "role", "content", "citations", "model_metadata", "created_at")


@admin.register(OutboxEvent)
class OutboxEventAdmin(admin.ModelAdmin):
    list_display = (
        "topic",
        "aggregate_id",
        "available_at",
        "processed_at",
        "dead_lettered_at",
        "processing_attempts",
    )
    list_filter = ("topic", "processed_at", "dead_lettered_at")
    search_fields = ("deduplication_key", "aggregate_id")
    readonly_fields = (
        "topic",
        "aggregate_type",
        "aggregate_id",
        "deduplication_key",
        "payload",
        "available_at",
        "processed_at",
        "dead_lettered_at",
        "processing_attempts",
        "last_error",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
