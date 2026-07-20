from typing import Any, ClassVar

from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db import transaction

from curriculum.models import (
    BlueprintSection,
    Concept,
    ConceptEdge,
    Domain,
    ExamBlueprint,
    ExamCycle,
    ExamFamily,
    ScoringPolicy,
    Subject,
    Topic,
    WeightageEntry,
    WeightageEvidenceArtifact,
    WeightageEvidenceGroupMembership,
    WeightageEvidenceObservation,
    WeightageEvidenceSource,
    WeightageProfile,
)


class SourceVersionAdmin(admin.ModelAdmin):
    readonly_fields: ClassVar[tuple[Any, ...]] = ("id", "created_at", "updated_at")
    list_filter: ClassVar[tuple[Any, ...]] = ("is_current", "version")


class GovernedConfigurationAdmin(SourceVersionAdmin):
    """View published rows and expose only explicit lifecycle transitions."""

    actions = ("publish_selected", "promote_selected_to_current", "retire_selected_current")

    def get_actions(self, request):
        actions = super().get_actions(request)
        if not self.model.HAS_DIRECT_PUBLICATION:
            actions.pop("publish_selected", None)
        return actions

    def get_readonly_fields(self, request, obj=None):
        readonly = set(super().get_readonly_fields(request, obj))
        readonly.add("is_current")
        if any(field.name == "is_published" for field in self.model._meta.fields):
            readonly.add("is_published")
        if obj is not None and obj.configuration_is_published():
            readonly.update(field.name for field in self.model._meta.fields)
        return tuple(sorted(readonly))

    def has_change_permission(self, request, obj=None):
        if obj is not None and obj.configuration_is_published():
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.configuration_is_published():
            return False
        return super().has_delete_permission(request, obj)

    @admin.action(description="Publish selected validated draft versions")
    def publish_selected(self, request, queryset):
        published = 0
        try:
            with transaction.atomic():
                for obj in queryset.order_by("pk"):
                    obj.publish()
                    published += 1
        except ValidationError as exc:
            self.message_user(request, "; ".join(exc.messages), level=messages.ERROR)
            return
        self.message_user(request, f"Published {published} curriculum version(s).")

    @admin.action(description="Promote exactly one selected version to current")
    def promote_selected_to_current(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(
                request,
                "Select exactly one version for atomic current-pointer promotion.",
                level=messages.ERROR,
            )
            return
        try:
            queryset.get().promote_to_current()
        except ValidationError as exc:
            self.message_user(request, "; ".join(exc.messages), level=messages.ERROR)
            return
        self.message_user(request, "Promoted the selected curriculum version.")

    @admin.action(description="Retire current pointer on selected versions")
    def retire_selected_current(self, request, queryset):
        retired = 0
        with transaction.atomic():
            for obj in queryset.order_by("pk"):
                obj.retire_current()
                retired += 1
        self.message_user(request, f"Retired {retired} current pointer(s).")


@admin.register(ExamFamily)
class ExamFamilyAdmin(SourceVersionAdmin):
    list_display = ("code", "name", "governing_body", "version", "is_current")
    search_fields = ("code", "name", "governing_body")


@admin.register(ScoringPolicy)
class ScoringPolicyAdmin(GovernedConfigurationAdmin):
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

    def get_readonly_fields(self, request, obj=None):
        if obj is not None and obj.is_published:
            return tuple(field.name for field in self.model._meta.fields)
        return super().get_readonly_fields(request, obj)

    def has_add_permission(self, request, obj=None):
        if obj is not None and obj.is_published:
            return False
        return super().has_add_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.is_published:
            return False
        return super().has_delete_permission(request, obj)


@admin.register(ExamCycle)
class ExamCycleAdmin(GovernedConfigurationAdmin):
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
class ExamBlueprintAdmin(GovernedConfigurationAdmin):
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
class BlueprintSectionAdmin(GovernedConfigurationAdmin):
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
    list_display = (
        "name",
        "code",
        "subject",
        "domain",
        "display_order",
        "version",
        "is_active",
    )
    list_filter = (*SourceVersionAdmin.list_filter, "is_active")
    search_fields = ("name", "code", "subject__name")
    raw_id_fields = ("subject", "domain")


@admin.register(Domain)
class DomainAdmin(SourceVersionAdmin):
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

    def get_readonly_fields(self, request, obj=None):
        if obj is not None and obj.is_published:
            return tuple(field.name for field in self.model._meta.fields)
        return super().get_readonly_fields(request, obj)

    def has_add_permission(self, request, obj=None):
        if obj is not None and obj.is_published:
            return False
        return super().has_add_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.is_published:
            return False
        return super().has_delete_permission(request, obj)


@admin.register(WeightageProfile)
class WeightageProfileAdmin(GovernedConfigurationAdmin):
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
class WeightageEntryAdmin(GovernedConfigurationAdmin):
    list_display = (
        "profile",
        "subject",
        "expected_questions",
        "expected_marks",
        "confidence",
        "minimum_coverage_questions",
    )
    raw_id_fields = ("profile", "subject")
    search_fields = ("profile__name", "profile__code", "subject__name", "subject__code")
    readonly_fields = (*SourceVersionAdmin.readonly_fields, "expected_marks")


class AppendOnlyEvidenceAdmin(admin.ModelAdmin):
    readonly_fields: ClassVar[tuple[Any, ...]] = ("id", "created_at", "updated_at")

    def get_readonly_fields(self, request, obj=None):
        if obj is not None:
            return tuple(field.name for field in self.model._meta.fields)
        return super().get_readonly_fields(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(WeightageEvidenceSource)
class WeightageEvidenceSourceAdmin(AppendOnlyEvidenceAdmin):
    list_display = (
        "source_key",
        "version",
        "profile",
        "claim_scope",
        "provenance_tier",
        "declared_question_total",
        "use_status",
    )
    list_filter = ("claim_scope", "provenance_tier", "confidence", "use_status")
    search_fields = ("source_key", "source_title", "profile__code")
    raw_id_fields = ("profile", "supersedes")


@admin.register(WeightageEvidenceObservation)
class WeightageEvidenceObservationAdmin(AppendOnlyEvidenceAdmin):
    list_display = (
        "source",
        "subject",
        "subject_scope",
        "estimated_questions",
        "minimum_questions",
        "maximum_questions",
        "is_included_in_profile",
    )
    list_filter = ("subject_scope", "confidence", "is_included_in_profile")
    search_fields = ("source__source_key", "source_subject_label", "subject__name")
    raw_id_fields = ("source", "subject")


@admin.register(WeightageEvidenceArtifact)
class WeightageEvidenceArtifactAdmin(AppendOnlyEvidenceAdmin):
    list_display = (
        "source",
        "retrieved_on",
        "artifact_sha256",
        "artifact_byte_size",
        "artifact_locator",
    )
    search_fields = ("source__source_key", "artifact_sha256", "artifact_locator")
    raw_id_fields = ("source",)


@admin.register(WeightageEvidenceGroupMembership)
class WeightageEvidenceGroupMembershipAdmin(AppendOnlyEvidenceAdmin):
    list_display = (
        "observation",
        "subject",
        "role",
        "receives_numeric_allocation",
    )
    list_filter = ("role", "receives_numeric_allocation")
    search_fields = (
        "observation__source__source_key",
        "observation__source_subject_label",
        "subject__name",
    )
    raw_id_fields = ("observation", "subject")
