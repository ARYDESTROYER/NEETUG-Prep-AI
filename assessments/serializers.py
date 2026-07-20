from __future__ import annotations

from typing import Any

from django.urls import reverse
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from assessments.citations import learner_citation_display
from assessments.item_context import learner_selection_rationale, learner_source_display
from assessments.models import (
    Attempt,
    AttemptResult,
    ItemReport,
    QuestionMessage,
    QuestionThread,
    ResponseEvent,
    TestForm,
)
from assessments.opaque_tokens import option_token, question_token
from assessments.services.delivery import CurrentDelivery
from question_bank.media_assets import learner_media_assets
from question_bank.services.content_access import frozen_content_access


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
    replace_attempt_id = serializers.UUIDField(required=False)
    idempotency_key = serializers.CharField(max_length=128, required=False, allow_blank=True)


class SectionCompleteSerializer(serializers.Serializer):
    section_id = serializers.UUIDField(read_only=True)
    status = serializers.CharField(read_only=True)
    locked_at = serializers.DateTimeField(read_only=True)


class AssessmentReviewSerializer(serializers.Serializer):
    attempt_id = serializers.UUIDField(read_only=True)
    content_access = serializers.DictField(read_only=True)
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
    content_access = serializers.SerializerMethodField()

    def get_fresh_items_only(self, obj: Attempt) -> bool:
        return bool(obj.test_form.assembly_policy.get("fresh_items_only", False))

    def get_score_comparability(self, obj: Attempt) -> str:
        return str(obj.test_form.feature_snapshot.get("score_comparability", "fresh"))

    def get_content_access(self, obj: Attempt) -> dict[str, Any]:
        return frozen_content_access(obj.test_form)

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
            "content_access",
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


class CurrentItemQuerySerializer(serializers.Serializer):
    question_token = serializers.CharField(max_length=64, required=False)
    position = serializers.IntegerField(min_value=1, max_value=180, required=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        attrs = super().validate(attrs)
        if "question_token" in attrs and "position" in attrs:
            raise serializers.ValidationError("Choose question_token or position, not both.")
        return attrs


class CurrentItemSerializer(serializers.Serializer):
    attempt_id = serializers.SerializerMethodField()
    question_token = serializers.SerializerMethodField()
    global_position = serializers.SerializerMethodField()
    section_position = serializers.SerializerMethodField()
    stem = serializers.SerializerMethodField()
    media = serializers.SerializerMethodField()
    options = serializers.SerializerMethodField()
    section = serializers.SerializerMethodField()
    server_time = serializers.DateTimeField(read_only=True)
    remaining_seconds = serializers.IntegerField(read_only=True)
    answered_count = serializers.IntegerField(read_only=True)
    section_item_count = serializers.IntegerField(read_only=True)
    navigation = serializers.SerializerMethodField()
    response = serializers.SerializerMethodField()
    why_asked = serializers.SerializerMethodField()
    source: Any = serializers.SerializerMethodField()
    content_access = serializers.SerializerMethodField()

    def get_attempt_id(self, obj: CurrentDelivery) -> str:
        return str(obj.attempt.pk)

    def get_question_token(self, obj: CurrentDelivery) -> str:
        return question_token(
            attempt_id=obj.attempt.pk,
            form_item_id=obj.form_item.pk,
        )

    def get_global_position(self, obj: CurrentDelivery) -> int:
        return obj.form_item.global_position

    def get_section_position(self, obj: CurrentDelivery) -> int:
        return obj.form_item.position

    def get_stem(self, obj: CurrentDelivery) -> str:
        return obj.form_item.item_version.stem

    def get_media(self, obj: CurrentDelivery) -> list[dict[str, Any]]:
        public_question_token = question_token(
            attempt_id=obj.attempt.pk,
            form_item_id=obj.form_item.pk,
        )
        return learner_media_assets(
            obj.form_item.item_version.media_assets,
            attempt_id=obj.attempt.pk,
            question_token=public_question_token,
        )

    def get_options(self, obj: CurrentDelivery) -> list[dict[str, str]]:
        by_id = {str(option.pk): option for option in obj.form_item.item_version.options.all()}
        return [
            {
                "token": option_token(
                    attempt_id=obj.attempt.pk,
                    form_item_id=obj.form_item.pk,
                    option_id=option_id,
                ),
                "display_label": chr(ord("A") + index),
                "text": by_id[option_id].text,
            }
            for index, option_id in enumerate(map(str, obj.form_item.frozen_option_order))
        ]

    def get_section(self, obj: CurrentDelivery) -> dict[str, Any]:
        section = obj.section_state.section
        total_sections = obj.attempt.test_form.sections.count()
        return {
            "id": str(section.pk),
            "code": section.code,
            "name": section.name,
            "position": section.position,
            "total_sections": total_sections,
            "is_final": section.position == total_sections,
            "item_count": section.item_count,
            "is_time_locked": section.is_time_locked,
            "deadline_at": obj.section_state.deadline_at,
        }

    def get_navigation(self, obj: CurrentDelivery) -> list[dict[str, Any]]:
        return [
            {
                "question_token": question_token(
                    attempt_id=obj.attempt.pk,
                    form_item_id=entry.form_item.pk,
                ),
                "position": entry.form_item.position,
                "global_position": entry.form_item.global_position,
                "state": entry.state,
                "review_flag": entry.review_flag,
                "is_current": entry.form_item.pk == obj.form_item.pk,
            }
            for entry in obj.navigation
        ]

    def get_response(self, obj: CurrentDelivery) -> dict[str, Any]:
        return {
            "state": obj.answer.state,
            "selected_option_token": (
                option_token(
                    attempt_id=obj.attempt.pk,
                    form_item_id=obj.form_item.pk,
                    option_id=obj.answer.selected_option_id,
                )
                if obj.answer.selected_option_id
                else None
            ),
            "review_flag": obj.answer.review_flag,
            "confidence": obj.answer.confidence,
            "answer_change_count": obj.answer.answer_change_count,
        }

    def get_why_asked(self, obj: CurrentDelivery) -> dict[str, Any]:
        return learner_selection_rationale(obj.form_item)

    def get_source(self, obj: CurrentDelivery) -> dict[str, Any]:
        return learner_source_display(obj.form_item)

    def get_content_access(self, obj: CurrentDelivery) -> dict[str, Any]:
        return frozen_content_access(obj.attempt.test_form)


class ResponseInputSerializer(serializers.Serializer):
    idempotency_key = serializers.CharField(max_length=128, required=False)
    selected_option_token = serializers.CharField(
        max_length=64,
        required=False,
        allow_null=True,
    )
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
        selected = attrs.get("selected_option_token")
        omitted = attrs.get("omitted", False)
        if omitted and selected is not None:
            raise serializers.ValidationError(
                "An omitted response cannot include selected_option_token."
            )
        if not omitted and selected is None:
            raise serializers.ValidationError(
                "Provide selected_option_token or set omitted to true."
            )
        return attrs


class ResponseReceiptSerializer(serializers.ModelSerializer):
    question_token = serializers.SerializerMethodField()
    selected_option_token = serializers.SerializerMethodField()

    def get_question_token(self, obj: ResponseEvent) -> str:
        return question_token(
            attempt_id=obj.attempt_id,
            form_item_id=obj.form_item_id,
        )

    def get_selected_option_token(self, obj: ResponseEvent) -> str | None:
        if obj.selected_option_id is None:
            return None
        return option_token(
            attempt_id=obj.attempt_id,
            form_item_id=obj.form_item_id,
            option_id=obj.selected_option_id,
        )

    class Meta:
        model = ResponseEvent
        fields = (
            "id",
            "question_token",
            "response_state",
            "selected_option_token",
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
    question_token = serializers.SerializerMethodField()

    def get_question_token(self, obj: ItemReport) -> str:
        return question_token(
            attempt_id=obj.attempt_id,
            form_item_id=obj.form_item_id,
        )

    class Meta:
        model = ItemReport
        fields = ("id", "question_token", "category", "details", "status", "created_at")
        read_only_fields = fields


class QuestionMessageSerializer(serializers.ModelSerializer):
    citations = serializers.SerializerMethodField()

    def get_citations(self, obj: QuestionMessage) -> list[dict[str, str]]:
        return learner_citation_display(obj.citations)

    class Meta:
        model = QuestionMessage
        fields = ("id", "role", "content", "status", "citations", "created_at")
        read_only_fields = fields


class QuestionThreadSerializer(serializers.ModelSerializer):
    attempt_id = serializers.UUIDField(read_only=True)
    question_token = serializers.SerializerMethodField()
    messages = QuestionMessageSerializer(many=True, read_only=True)

    def get_question_token(self, obj: QuestionThread) -> str:
        return question_token(
            attempt_id=obj.attempt_id,
            form_item_id=obj.form_item_id,
        )

    class Meta:
        model = QuestionThread
        fields = (
            "id",
            "attempt_id",
            "question_token",
            "status",
            "messages",
            "created_at",
        )
        read_only_fields = fields


class QuestionMessageInputSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=8000, trim_whitespace=True)
    idempotency_key = serializers.CharField(max_length=128, required=False, allow_blank=True)
