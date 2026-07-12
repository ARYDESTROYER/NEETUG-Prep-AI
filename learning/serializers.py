from rest_framework import serializers

from learning.models import (
    ForecastSnapshot,
    LearnerConceptState,
    MistakeEntry,
    PlanActivity,
    StagnationDecision,
    StudyPlan,
)
from learning.services import IndependentEvidenceSummary, independent_evidence_summary


class ConceptStateSerializer(serializers.ModelSerializer):
    concept_name = serializers.CharField(source="concept.name", read_only=True)
    subject_name = serializers.CharField(source="concept.topic.subject.name", read_only=True)
    mastery_mean = serializers.SerializerMethodField()
    mastery_variance = serializers.SerializerMethodField()
    mastery_gain = serializers.SerializerMethodField()
    assisted_inclusive_mastery_mean = serializers.FloatField(source="mastery_mean", read_only=True)
    independent_evidence_count = serializers.SerializerMethodField()
    measurement_basis = serializers.SerializerMethodField()

    def _summary(self, obj) -> IndependentEvidenceSummary:
        summary = self.context.get("independent_summaries", {}).get(obj.concept_id)
        return summary or independent_evidence_summary(obj.learner, obj.concept)

    def get_mastery_mean(self, obj) -> float:
        return self._summary(obj).mastery_mean

    def get_mastery_variance(self, obj) -> float:
        return self._summary(obj).mastery_variance

    def get_mastery_gain(self, obj) -> float:
        return self._summary(obj).mastery_mean - obj.baseline_mastery

    def get_independent_evidence_count(self, obj) -> int:
        return self._summary(obj).evidence_count

    def get_measurement_basis(self, obj) -> str:
        return "valid_unassisted_attempted_answers"

    class Meta:
        model = LearnerConceptState
        fields = [
            "id",
            "concept",
            "concept_name",
            "subject_name",
            "mastery_mean",
            "mastery_variance",
            "mastery_gain",
            "assisted_inclusive_mastery_mean",
            "evidence_count",
            "independent_evidence_count",
            "measurement_basis",
            "unassisted_evidence_count",
            "distinct_attempt_count",
            "status",
            "priority_started_at",
            "last_evidence_at",
            "model_version",
        ]


class PlanActivitySerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    concept_name = serializers.CharField(source="concept.name", read_only=True)

    class Meta:
        model = PlanActivity
        fields = [
            "id",
            "sequence",
            "scheduled_for",
            "activity_type",
            "status",
            "subject",
            "subject_name",
            "concept",
            "concept_name",
            "resource",
            "test_form",
            "expected_minutes",
            "rationale",
            "metadata",
            "completed_at",
        ]


class StudyPlanSerializer(serializers.ModelSerializer):
    activities = PlanActivitySerializer(many=True, read_only=True)

    class Meta:
        model = StudyPlan
        fields = [
            "id",
            "exam_cycle",
            "starts_on",
            "ends_on",
            "status",
            "target_minutes_per_day",
            "weakness_snapshot",
            "rationale",
            "policy_version",
            "generated_at",
            "activities",
        ]


class StagnationDecisionSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    concept_name = serializers.CharField(source="concept.name", read_only=True)

    class Meta:
        model = StagnationDecision
        fields = "__all__"
        read_only_fields = [field.name for field in StagnationDecision._meta.fields]


class MistakeEntrySerializer(serializers.ModelSerializer):
    concept_name = serializers.CharField(source="concept.name", read_only=True)
    item_stem = serializers.CharField(source="item_version.stem", read_only=True)

    class Meta:
        model = MistakeEntry
        fields = [
            "id",
            "item_version",
            "item_stem",
            "concept",
            "concept_name",
            "source_attempt_id",
            "error_pattern",
            "status",
            "occurrence_count",
            "due_at",
            "last_seen_at",
        ]


class ForecastSnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = ForecastSnapshot
        fields = "__all__"
        read_only_fields = [field.name for field in ForecastSnapshot._meta.fields]
