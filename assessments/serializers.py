from __future__ import annotations

from typing import Any

from django.urls import reverse
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from assessments.models import (
    Attempt,
    AttemptResult,
    ItemReport,
    QuestionMessage,
    QuestionThread,
    ResponseEvent,
    TestForm,
)
from assessments.services.delivery import CurrentDelivery


class AssessmentCreateSerializer(serializers.Serializer):
    idempotency_key = serializers.CharField(max_length=128, required=False, allow_blank=True)
    exam_cycle_id = serializers.UUIDField()
    blueprint_id = serializers.UUIDField(required=False)
    weightage_profile_id = serializers.UUIDField(required=False)
    mode = serializers.ChoiceField(choices=TestForm.Mode.choices)
    question_count = serializers.IntegerField(min_value=1, max_value=180, required=False)
    weak_subject_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        default=list,
        max_length=50,
    )
    title = serializers.CharField(max_length=255, allow_blank=True, required=False, default="")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        attrs = super().validate(attrs)
        if attrs.get("weak_subject_ids"):
            raise serializers.ValidationError(
                {"weak_subject_ids": "Weak subjects are derived by the server-owned learner model."}
            )
        fixed_counts = {
            TestForm.Mode.PATHFINDER: 8,
            TestForm.Mode.TARGETED: 20,
            TestForm.Mode.MIXED: 40,
        }
        mode = attrs["mode"]
        requested = attrs.get("question_count")
        if mode in fixed_counts and requested not in {None, fixed_counts[mode]}:
            raise serializers.ValidationError(
                {"question_count": f"{mode} assessments use exactly {fixed_counts[mode]} items."}
            )
        if mode == TestForm.Mode.FULL_MOCK and requested is not None:
            raise serializers.ValidationError(
                {"question_count": "Full mocks use the published blueprint total."}
            )
        attrs["question_count"] = fixed_counts.get(mode)
        return attrs


class FullMockCreateSerializer(serializers.Serializer):
    exam_cycle_id = serializers.UUIDField(required=False)
    idempotency_key = serializers.CharField(max_length=128, required=False, allow_blank=True)


class SectionCompleteSerializer(serializers.Serializer):
    section_id = serializers.UUIDField(read_only=True)
    status = serializers.CharField(read_only=True)
    locked_at = serializers.DateTimeField(read_only=True)


class AssessmentReviewSerializer(serializers.Serializer):
    attempt_id = serializers.UUIDField(read_only=True)
    items = serializers.ListField(child=serializers.DictField(), read_only=True)


class AttemptSerializer(serializers.ModelSerializer):
    mode = serializers.CharField(source="test_form.mode", read_only=True)
    title = serializers.CharField(source="test_form.title", read_only=True)
    total_items = serializers.IntegerField(source="test_form.total_items", read_only=True)
    duration_seconds = serializers.IntegerField(source="test_form.duration_seconds", read_only=True)
    exam_cycle_id = serializers.UUIDField(source="test_form.exam_cycle_id", read_only=True)
    current_section_id = serializers.UUIDField(read_only=True, allow_null=True)
    fresh_items_only = serializers.SerializerMethodField()
    score_comparability = serializers.SerializerMethodField()

    def get_fresh_items_only(self, obj: Attempt) -> bool:
        return bool(obj.test_form.assembly_policy.get("fresh_items_only", False))

    def get_score_comparability(self, obj: Attempt) -> str:
        return str(obj.test_form.feature_snapshot.get("score_comparability", "fresh"))

    class Meta:
        model = Attempt
        fields = (
            "id",
            "status",
            "mode",
            "title",
            "total_items",
            "duration_seconds",
            "exam_cycle_id",
            "current_section_id",
            "fresh_items_only",
            "score_comparability",
            "started_at",
            "completed_at",
            "abandoned_at",
            "created_at",
        )
        read_only_fields = fields


class AssessmentHistoryQuerySerializer(serializers.Serializer):
    limit = serializers.IntegerField(min_value=1, max_value=50, default=20)
    offset = serializers.IntegerField(min_value=0, max_value=10_000, default=0)

    def to_internal_value(self, data: Any) -> dict[str, Any]:
        unknown = sorted(set(data.keys()) - {"limit", "offset"})
        if unknown:
            raise serializers.ValidationError(
                {"query_parameters": f"Unsupported parameter(s): {', '.join(unknown)}."}
            )
        return super().to_internal_value(data)


class AssessmentHistoryScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = AttemptResult
        fields = (
            "score",
            "maximum_score",
            "correct_count",
            "incorrect_count",
            "omitted_count",
            "negative_marks",
            "duration_seconds",
            "scored_at",
        )
        read_only_fields = fields


class AssessmentResumeSerializer(serializers.Serializer):
    start_url = serializers.CharField(read_only=True)
    current_item_url = serializers.CharField(read_only=True)
    abandon_url = serializers.CharField(read_only=True)


class AssessmentHistoryItemSerializer(serializers.ModelSerializer):
    status = serializers.CharField(read_only=True)
    mode = serializers.CharField(source="test_form.mode", read_only=True)
    title = serializers.CharField(source="test_form.title", read_only=True)
    total_items = serializers.IntegerField(source="test_form.total_items", read_only=True)
    duration_seconds = serializers.IntegerField(source="test_form.duration_seconds", read_only=True)
    exam_cycle_id = serializers.UUIDField(source="test_form.exam_cycle_id", read_only=True)
    score = serializers.SerializerMethodField()
    resume = serializers.SerializerMethodField()

    @extend_schema_field(AssessmentHistoryScoreSerializer(allow_null=True))
    def get_score(self, obj: Attempt) -> dict[str, Any] | None:
        if obj.status != Attempt.Status.COMPLETED:
            return None
        try:
            result = obj.result
        except AttemptResult.DoesNotExist:
            return None
        return dict(AssessmentHistoryScoreSerializer(result).data)

    @extend_schema_field(AssessmentResumeSerializer(allow_null=True))
    def get_resume(self, obj: Attempt) -> dict[str, str] | None:
        if obj.status not in {Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE}:
            return None
        return {
            "start_url": reverse("assessments:assessment-start", args=[obj.pk]),
            "current_item_url": reverse("assessments:current-item", args=[obj.pk]),
            "abandon_url": reverse("assessments:assessment-abandon", args=[obj.pk]),
        }

    class Meta:
        model = Attempt
        fields = (
            "id",
            "status",
            "mode",
            "title",
            "total_items",
            "duration_seconds",
            "exam_cycle_id",
            "created_at",
            "started_at",
            "completed_at",
            "abandoned_at",
            "score",
            "resume",
        )
        read_only_fields = fields


class AssessmentHistoryPageSerializer(serializers.Serializer):
    limit = serializers.IntegerField(read_only=True)
    offset = serializers.IntegerField(read_only=True)
    next_offset = serializers.IntegerField(read_only=True, allow_null=True)
    results = AssessmentHistoryItemSerializer(many=True, read_only=True)


class CurrentItemSerializer(serializers.Serializer):
    attempt_id = serializers.SerializerMethodField()
    item_version_id = serializers.SerializerMethodField()
    global_position = serializers.SerializerMethodField()
    section_position = serializers.SerializerMethodField()
    stem = serializers.SerializerMethodField()
    options = serializers.SerializerMethodField()
    section = serializers.SerializerMethodField()
    server_time = serializers.DateTimeField(read_only=True)
    remaining_seconds = serializers.IntegerField(read_only=True)
    answered_count = serializers.IntegerField(read_only=True)
    section_item_count = serializers.IntegerField(read_only=True)
    response = serializers.SerializerMethodField()

    def get_attempt_id(self, obj: CurrentDelivery) -> str:
        return str(obj.attempt.pk)

    def get_item_version_id(self, obj: CurrentDelivery) -> str:
        return str(obj.form_item.item_version_id)

    def get_global_position(self, obj: CurrentDelivery) -> int:
        return obj.form_item.global_position

    def get_section_position(self, obj: CurrentDelivery) -> int:
        return obj.form_item.position

    def get_stem(self, obj: CurrentDelivery) -> str:
        return obj.form_item.item_version.stem

    def get_options(self, obj: CurrentDelivery) -> list[dict[str, str]]:
        by_id = {str(option.pk): option for option in obj.form_item.item_version.options.all()}
        return [
            {
                "id": option_id,
                "display_label": chr(ord("A") + index),
                "text": by_id[option_id].text,
            }
            for index, option_id in enumerate(map(str, obj.form_item.frozen_option_order))
        ]

    def get_section(self, obj: CurrentDelivery) -> dict[str, Any]:
        section = obj.section_state.section
        return {
            "id": str(section.pk),
            "code": section.code,
            "name": section.name,
            "position": section.position,
            "item_count": section.item_count,
            "is_time_locked": section.is_time_locked,
            "deadline_at": obj.section_state.deadline_at,
        }

    def get_response(self, obj: CurrentDelivery) -> dict[str, Any]:
        return {
            "state": obj.answer.state,
            "selected_option_id": (
                str(obj.answer.selected_option_id) if obj.answer.selected_option_id else None
            ),
            "review_flag": obj.answer.review_flag,
            "confidence": obj.answer.confidence,
            "answer_change_count": obj.answer.answer_change_count,
        }


class ResponseInputSerializer(serializers.Serializer):
    idempotency_key = serializers.CharField(max_length=128, required=False)
    selected_option_id = serializers.UUIDField(required=False, allow_null=True)
    omitted = serializers.BooleanField(required=False, default=False)
    review_flag = serializers.BooleanField(required=False, default=False)
    confidence = serializers.IntegerField(min_value=1, max_value=5, required=False, allow_null=True)
    latency_ms = serializers.IntegerField(
        min_value=0,
        max_value=86_400_000,
        required=False,
        allow_null=True,
    )
    client_answered_at = serializers.DateTimeField(required=False, allow_null=True)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        attrs = super().validate(attrs)
        selected = attrs.get("selected_option_id")
        omitted = attrs.get("omitted", False)
        if omitted and selected is not None:
            raise serializers.ValidationError(
                "An omitted response cannot include selected_option_id."
            )
        if not omitted and selected is None:
            raise serializers.ValidationError("Provide selected_option_id or set omitted to true.")
        return attrs


class ResponseReceiptSerializer(serializers.ModelSerializer):
    item_version_id = serializers.UUIDField(source="form_item.item_version_id", read_only=True)
    selected_option_id = serializers.UUIDField(read_only=True, allow_null=True)

    class Meta:
        model = ResponseEvent
        fields = (
            "id",
            "item_version_id",
            "response_state",
            "selected_option_id",
            "server_received_at",
            "latency_ms",
            "answer_change_count",
            "review_flag",
            "confidence",
        )
        read_only_fields = fields


class AttemptResultSerializer(serializers.ModelSerializer):
    attempt_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = AttemptResult
        fields = (
            "id",
            "attempt_id",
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
        )
        read_only_fields = fields


class ItemReportInputSerializer(serializers.Serializer):
    category = serializers.ChoiceField(choices=ItemReport.Category.choices)
    details = serializers.CharField(max_length=2000, trim_whitespace=True)


class ItemReportSerializer(serializers.ModelSerializer):
    item_version_id = serializers.UUIDField(source="form_item.item_version_id", read_only=True)

    class Meta:
        model = ItemReport
        fields = ("id", "item_version_id", "category", "details", "status", "created_at")
        read_only_fields = fields


class QuestionMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuestionMessage
        fields = ("id", "role", "content", "status", "citations", "created_at")
        read_only_fields = fields


class QuestionThreadSerializer(serializers.ModelSerializer):
    attempt_id = serializers.UUIDField(read_only=True)
    item_version_id = serializers.UUIDField(source="form_item.item_version_id", read_only=True)
    messages = QuestionMessageSerializer(many=True, read_only=True)

    class Meta:
        model = QuestionThread
        fields = (
            "id",
            "attempt_id",
            "item_version_id",
            "status",
            "messages",
            "created_at",
        )
        read_only_fields = fields


class QuestionMessageInputSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=8000, trim_whitespace=True)
    idempotency_key = serializers.CharField(max_length=128, required=False, allow_blank=True)
