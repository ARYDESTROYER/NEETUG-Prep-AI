from django.contrib import admin

from accounts.models import Learner, LearnerIdentityTransition, LearnerSession


@admin.register(Learner)
class LearnerAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "timezone", "daily_minutes", "target_score", "created_at")
    list_filter = ("timezone", "created_at")
    raw_id_fields = ("user",)
    readonly_fields = ("id", "created_at", "updated_at")
    search_fields = ("id", "user__email", "user__username")


@admin.register(LearnerSession)
class LearnerSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "learner", "kind", "expires_at", "revoked_at", "last_used_at")
    list_filter = ("kind", "revoked_at", "expires_at")
    raw_id_fields = ("learner",)
    readonly_fields = ("id", "token_hash", "created_at", "updated_at", "last_used_at")
    search_fields = ("id", "learner__id", "token_hash")


@admin.register(LearnerIdentityTransition)
class LearnerIdentityTransitionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "kind",
        "canonical_learner_id_snapshot",
        "retired_learner_id_snapshot",
        "request_session_id_snapshot",
        "created_at",
    )
    list_filter = ("kind", "created_at")
    readonly_fields = (
        "id",
        "kind",
        "canonical_learner_id_snapshot",
        "retired_learner_id_snapshot",
        "request_session_id_snapshot",
        "created_at",
        "updated_at",
    )
    search_fields = (
        "id",
        "canonical_learner_id_snapshot",
        "retired_learner_id_snapshot",
        "request_session_id_snapshot",
    )

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
