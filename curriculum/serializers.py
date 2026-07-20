from __future__ import annotations

from django.utils import timezone
from rest_framework import serializers

from common.content_access import local_draft_preview_disclosure
from curriculum.models import (
    BlueprintSection,
    ExamBlueprint,
    ExamCycle,
    ExamFamily,
    ScoringPolicy,
    Subject,
    WeightageEntry,
    WeightageProfile,
)


class ExamFamilySummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamFamily
        fields = ("id", "code", "name", "governing_body", "version")


class ExamCycleSerializer(serializers.ModelSerializer):
    exam_family = ExamFamilySummarySerializer(read_only=True)
    server_time = serializers.SerializerMethodField()
    seconds_until_start = serializers.SerializerMethodField()
    countdown_seconds = serializers.SerializerMethodField()
    countdown_state = serializers.SerializerMethodField()
    countdown = serializers.SerializerMethodField()
    content_access = serializers.SerializerMethodField()

    class Meta:
        model = ExamCycle
        fields = (
            "id",
            "code",
            "name",
            "exam_family",
            "starts_at",
            "ends_at",
            "is_single_shift",
            "eligibility_summary",
            "internship_completion_cutoff",
            "status",
            "countdown_state",
            "seconds_until_start",
            "countdown_seconds",
            "countdown",
            "content_access",
            "server_time",
            "version",
            "source_title",
            "source_url",
            "source_published_at",
            "source_verified_at",
            "source_notes",
        )

    def _server_time(self):
        return self.context.get("server_time") or timezone.now()

    def get_server_time(self, obj: ExamCycle) -> str:
        return timezone.localtime(self._server_time()).isoformat()

    def get_seconds_until_start(self, obj: ExamCycle) -> int:
        return obj.seconds_until_start(self._server_time())

    def get_countdown_seconds(self, obj: ExamCycle) -> int:
        return self.get_seconds_until_start(obj)

    def get_countdown_state(self, obj: ExamCycle) -> str:
        return obj.temporal_state_at(self._server_time())

    def get_countdown(self, obj: ExamCycle) -> dict:
        return {
            "state": self.get_countdown_state(obj),
            "seconds_remaining": self.get_seconds_until_start(obj),
            "starts_at": timezone.localtime(obj.starts_at).isoformat(),
        }

    def get_content_access(self, obj: ExamCycle) -> dict:
        from question_bank.services.content_access import (
            LocalDraftPreviewUnavailable,
            current_content_access_snapshot,
        )

        try:
            return current_content_access_snapshot()
        except LocalDraftPreviewUnavailable:
            return local_draft_preview_disclosure()


class ScoringPolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = ScoringPolicy
        fields = (
            "id",
            "code",
            "name",
            "marks_correct",
            "marks_incorrect",
            "marks_unanswered",
            "version",
            "source_title",
            "source_url",
        )


class BlueprintSectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlueprintSection
        fields = (
            "id",
            "code",
            "name",
            "position",
            "question_count",
            "duration_minutes",
            "is_time_locked",
            "version",
        )


class SubjectSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = ("id", "code", "name", "display_order", "version")


class WeightageEntrySerializer(serializers.ModelSerializer):
    subject = SubjectSummarySerializer(read_only=True)

    class Meta:
        model = WeightageEntry
        fields = (
            "id",
            "subject",
            "expected_questions",
            "expected_marks",
            "confidence",
            "minimum_coverage_questions",
            "version",
        )


class WeightageProfileSerializer(serializers.ModelSerializer):
    entries = WeightageEntrySerializer(many=True, read_only=True)
    total_expected_questions = serializers.IntegerField(read_only=True)
    total_expected_marks = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True,
    )
    matches_blueprint_total = serializers.BooleanField(read_only=True)

    class Meta:
        model = WeightageProfile
        fields = (
            "id",
            "code",
            "name",
            "provenance",
            "is_official",
            "confidence",
            "methodology",
            "disclaimer",
            "version",
            "source_title",
            "source_url",
            "total_expected_questions",
            "total_expected_marks",
            "matches_blueprint_total",
            "entries",
        )


class ExamBlueprintSerializer(serializers.ModelSerializer):
    scoring_policy = ScoringPolicySerializer(read_only=True)
    sections = BlueprintSectionSerializer(many=True, read_only=True)
    maximum_marks = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    section_question_total = serializers.IntegerField(read_only=True)
    section_duration_total = serializers.IntegerField(read_only=True)
    sections_match_blueprint = serializers.BooleanField(read_only=True)
    weightage_profiles = serializers.SerializerMethodField()
    exam_cycle = ExamCycleSerializer(read_only=True)
    server_time = serializers.SerializerMethodField()

    class Meta:
        model = ExamBlueprint
        fields = (
            "id",
            "code",
            "name",
            "exam_cycle",
            "scoring_policy",
            "total_questions",
            "duration_minutes",
            "delivery_language",
            "options_per_question",
            "syllabus_basis",
            "section_count_may_vary",
            "format_caveat",
            "maximum_marks",
            "sections",
            "section_question_total",
            "section_duration_total",
            "sections_match_blueprint",
            "weightage_profiles",
            "version",
            "source_title",
            "source_url",
            "source_published_at",
            "source_verified_at",
            "source_notes",
            "server_time",
        )

    def get_weightage_profiles(self, obj: ExamBlueprint) -> list[dict]:
        profiles = obj.weightage_profiles.filter(is_current=True, is_published=True)
        return list(WeightageProfileSerializer(profiles, many=True).data)

    def get_server_time(self, obj: ExamBlueprint) -> str:
        server_time = self.context.get("server_time") or timezone.now()
        return timezone.localtime(server_time).isoformat()
