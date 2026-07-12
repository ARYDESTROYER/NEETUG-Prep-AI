from django.contrib import admin

from curriculum.models import (
    BlueprintSection,
    Concept,
    ConceptEdge,
    ExamBlueprint,
    ExamCycle,
    ExamFamily,
    ScoringPolicy,
    Subject,
    Topic,
    WeightageEntry,
    WeightageProfile,
)


class SourceVersionAdmin(admin.ModelAdmin):
    readonly_fields = ("id", "created_at", "updated_at")
    list_filter = ("is_current", "version")


@admin.register(ExamFamily)
class ExamFamilyAdmin(SourceVersionAdmin):
    list_display = ("code", "name", "governing_body", "version", "is_current")
    search_fields = ("code", "name", "governing_body")


@admin.register(ScoringPolicy)
class ScoringPolicyAdmin(SourceVersionAdmin):
    list_display = (
        "code",
        "exam_family",
        "marks_correct",
        "marks_incorrect",
        "marks_unanswered",
        "version",
        "is_published",
    )
    list_filter = (*SourceVersionAdmin.list_filter, "is_published")
    raw_id_fields = ("exam_family",)


class BlueprintSectionInline(admin.TabularInline):
    model = BlueprintSection
    extra = 0


@admin.register(ExamCycle)
class ExamCycleAdmin(SourceVersionAdmin):
    list_display = (
        "code",
        "name",
        "starts_at",
        "is_single_shift",
        "status",
        "is_current",
        "is_published",
    )
    list_filter = (*SourceVersionAdmin.list_filter, "status", "is_single_shift", "is_published")
    raw_id_fields = ("exam_family",)


@admin.register(ExamBlueprint)
class ExamBlueprintAdmin(SourceVersionAdmin):
    list_display = (
        "code",
        "exam_cycle",
        "total_questions",
        "duration_minutes",
        "delivery_language",
        "section_count_may_vary",
        "version",
        "is_current",
        "is_published",
    )
    list_filter = (*SourceVersionAdmin.list_filter, "is_published")
    raw_id_fields = ("exam_cycle", "scoring_policy")
    inlines = (BlueprintSectionInline,)


@admin.register(BlueprintSection)
class BlueprintSectionAdmin(SourceVersionAdmin):
    list_display = (
        "blueprint",
        "code",
        "position",
        "question_count",
        "duration_minutes",
        "is_time_locked",
    )
    raw_id_fields = ("blueprint",)


@admin.register(Subject)
class SubjectAdmin(SourceVersionAdmin):
    list_display = ("name", "code", "exam_family", "display_order", "version", "is_active")
    list_filter = (*SourceVersionAdmin.list_filter, "is_active")
    search_fields = ("name", "code")
    raw_id_fields = ("exam_family",)


@admin.register(Topic)
class TopicAdmin(SourceVersionAdmin):
    list_display = ("name", "code", "subject", "display_order", "version", "is_active")
    list_filter = (*SourceVersionAdmin.list_filter, "is_active")
    search_fields = ("name", "code", "subject__name")
    raw_id_fields = ("subject",)


@admin.register(Concept)
class ConceptAdmin(SourceVersionAdmin):
    list_display = ("name", "code", "topic", "display_order", "version", "is_active")
    list_filter = (*SourceVersionAdmin.list_filter, "is_active")
    search_fields = ("name", "code", "topic__name", "topic__subject__name")
    raw_id_fields = ("topic",)


@admin.register(ConceptEdge)
class ConceptEdgeAdmin(SourceVersionAdmin):
    list_display = ("from_concept", "to_concept", "relation", "strength", "version")
    list_filter = (*SourceVersionAdmin.list_filter, "relation")
    raw_id_fields = ("from_concept", "to_concept")


class WeightageEntryInline(admin.TabularInline):
    model = WeightageEntry
    extra = 0
    readonly_fields = ("expected_marks",)


@admin.register(WeightageProfile)
class WeightageProfileAdmin(SourceVersionAdmin):
    list_display = (
        "name",
        "blueprint",
        "provenance",
        "is_official",
        "confidence",
        "version",
        "is_published",
    )
    list_filter = (
        *SourceVersionAdmin.list_filter,
        "provenance",
        "is_official",
        "confidence",
        "is_published",
    )
    raw_id_fields = ("blueprint",)
    inlines = (WeightageEntryInline,)


@admin.register(WeightageEntry)
class WeightageEntryAdmin(SourceVersionAdmin):
    list_display = (
        "profile",
        "subject",
        "expected_questions",
        "expected_marks",
        "confidence",
        "minimum_coverage_questions",
    )
    raw_id_fields = ("profile", "subject")
    readonly_fields = (*SourceVersionAdmin.readonly_fields, "expected_marks")
