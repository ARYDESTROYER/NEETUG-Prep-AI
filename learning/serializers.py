from typing import Any

from rest_framework import serializers

from assessments.item_context import learner_selection_rationale, learner_source_display
from learning.activity_events import (
    MAX_ACTIVITY_EVENT_IDEMPOTENCY_KEY_LENGTH,
    PUBLIC_ACTIVITY_EVENT_TYPES,
    ActivityEventValidationError,
    validate_activity_event_payload,
)
from learning.behavior import plan_behavior_snapshot
from learning.models import (
    ForecastSnapshot,
    LearnerConceptState,
    MistakeEntry,
    PlanActivity,
    StagnationDecision,
    StudyPlan,
)
from learning.services import (
    IndependentEvidenceSummary,
    baseline_calibration_status,
    independent_evidence_summary,
)


class ActivityEventInputSerializer(serializers.Serializer):
    event_type = serializers.ChoiceField(choices=sorted(PUBLIC_ACTIVITY_EVENT_TYPES))
    idempotency_key = serializers.CharField(
        max_length=MAX_ACTIVITY_EVENT_IDEMPOTENCY_KEY_LENGTH,
        required=False,
        allow_blank=True,
    )
    payload = serializers.JSONField(required=False, default=dict)

    def validate_payload(self, value):
        try:
            return validate_activity_event_payload(value)
        except ActivityEventValidationError as exc:
            raise serializers.ValidationError(str(exc)) from exc


class NextActionSkipInputSerializer(serializers.Serializer):
    reason = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True,
        default="Not now",
    )
    idempotency_key = serializers.CharField(
        max_length=MAX_ACTIVITY_EVENT_IDEMPOTENCY_KEY_LENGTH,
        required=False,
        allow_blank=True,
    )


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
    calibration = serializers.SerializerMethodField()
    behavior = serializers.SerializerMethodField()

    def get_calibration(self, obj) -> dict[str, Any]:
        return baseline_calibration_status(obj.learner, obj.exam_cycle)

    def get_behavior(self, obj) -> dict[str, Any]:
        return plan_behavior_snapshot(obj)

    class Meta:
        model = StudyPlan
        fields = [
            "id",
            "exam_cycle",
            "starts_on",
            "ends_on",
            "status",
            "target_minutes_per_day",
            "calibration",
            "behavior",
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
    item_stem = serializers.SerializerMethodField()
    content_available = serializers.SerializerMethodField()
    why_asked = serializers.SerializerMethodField()
    source: Any = serializers.SerializerMethodField()

    def _eligible_version(self, obj):
        return self.context.get("eligible_item_versions", {}).get(obj.item_version_id)

    def _source_form_item(self, obj):
        return self.context.get("source_form_items", {}).get(obj.pk)

    def _content_context(self, obj):
        version = self._eligible_version(obj)
        form_item = self._source_form_item(obj)
        if version is None or form_item is None or form_item.item_version_id != version.pk:
            return None
        return form_item

    def get_item_stem(self, obj) -> str | None:
        version = self._eligible_version(obj)
        return version.stem if self._content_context(obj) is not None else None

    def get_content_available(self, obj) -> bool:
        return self._content_context(obj) is not None

    def get_why_asked(self, obj) -> dict[str, Any] | None:
        form_item = self._content_context(obj)
        if form_item is None:
            return None
        return learner_selection_rationale(form_item, include_details=True)

    def get_source(self, obj) -> dict[str, Any] | None:
        form_item = self._content_context(obj)
        if form_item is None:
            return None
        return learner_source_display(form_item, include_details=True)

    class Meta:
        model = MistakeEntry
        fields = [
            "id",
            "item_stem",
            "content_available",
            "concept_name",
            "why_asked",
            "source",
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


class PreparednessEvidenceSerializer(serializers.Serializer):
    independent_answers = serializers.IntegerField(min_value=0)
    independent_answers_required = serializers.IntegerField(min_value=1)
    concept_coverage = serializers.FloatField(min_value=0, max_value=1)
    concept_coverage_required = serializers.FloatField(min_value=0, max_value=1)
    eligible_full_mocks = serializers.IntegerField(min_value=0)
    eligible_full_mocks_required = serializers.IntegerField(min_value=1)
    gate_progress = serializers.FloatField(min_value=0, max_value=1)
    leading_path = serializers.ChoiceField(choices=("CONCEPT_EVIDENCE", "FULL_MOCKS"))


class PreparednessEstimateSerializer(serializers.Serializer):
    lower_80 = serializers.FloatField(allow_null=True)
    median_score = serializers.FloatField(allow_null=True)
    upper_80 = serializers.FloatField(allow_null=True)
    interval_label = serializers.CharField()


class PreparednessProgressSerializer(serializers.Serializer):
    state = serializers.ChoiceField(
        choices=(
            "TARGET_REQUIRED",
            "BASELINE_LOCKED",
            "EARLY_BASELINE",
            "PROVISIONAL_BELOW_TARGET",
            "TARGET_WITHIN_RANGE",
            "CONSERVATIVE_TARGET_REACHED",
        )
    )
    metric = serializers.ChoiceField(
        choices=(
            "TARGET_REQUIRED",
            "EVIDENCE_READINESS",
            "EVIDENCE_AND_CONSERVATIVE_SCORE",
        )
    )
    progress_percent = serializers.FloatField(min_value=0, max_value=100)
    target_score = serializers.IntegerField(min_value=1, max_value=720, allow_null=True)
    label = serializers.CharField()
    detail = serializers.CharField()
    evidence = PreparednessEvidenceSerializer()
    estimate = PreparednessEstimateSerializer(allow_null=True)
    calibration_status = serializers.CharField()
    disclosure = serializers.CharField()
