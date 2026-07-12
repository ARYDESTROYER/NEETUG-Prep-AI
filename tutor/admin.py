from django.contrib import admin

from tutor.models import TutorFeedback, TutorRun


@admin.register(TutorRun)
class TutorRunAdmin(admin.ModelAdmin):
    list_display = ("learner", "mode", "status", "model", "created_at")
    list_filter = ("mode", "status", "prompt_version", "model")
    readonly_fields = (
        "learner",
        "mode",
        "question_thread",
        "plan_activity",
        "status",
        "provider",
        "model",
        "prompt_version",
        "input_hash",
        "output",
        "citations",
        "source_ids",
        "requires_editorial_review",
        "error_code",
        "latency_ms",
        "input_tokens",
        "output_tokens",
        "created_at",
        "updated_at",
    )


admin.site.register(TutorFeedback)
