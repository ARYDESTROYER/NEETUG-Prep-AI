from django.contrib import admin

from learning.models import (
    ForecastSnapshot,
    LearnerConceptState,
    LearningEvidence,
    MistakeEntry,
    PlanActivity,
    PlanActivityEvent,
    StagnationDecision,
    StudyPlan,
)


@admin.register(LearnerConceptState)
class LearnerConceptStateAdmin(admin.ModelAdmin):
    list_display = ("learner", "concept", "status", "evidence_count", "last_evidence_at")
    list_filter = ("status", "model_version")
    search_fields = ("concept__name",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(StudyPlan)
class StudyPlanAdmin(admin.ModelAdmin):
    list_display = ("learner", "exam_cycle", "starts_on", "ends_on", "status")
    list_filter = ("status", "exam_cycle")


admin.site.register(LearningEvidence)
admin.site.register(PlanActivity)
admin.site.register(PlanActivityEvent)
admin.site.register(StagnationDecision)
admin.site.register(MistakeEntry)
admin.site.register(ForecastSnapshot)
