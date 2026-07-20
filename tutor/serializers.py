from rest_framework import serializers

from assessments.citations import learner_citation_display
from assessments.models import QuestionMessage, QuestionThread
from assessments.opaque_tokens import question_token
from tutor.models import TutorRun


class AdaptLessonInputSerializer(serializers.Serializer):
    pass


class TutorFeedbackInputSerializer(serializers.Serializer):
    helpful = serializers.BooleanField(required=False, allow_null=True)
    issue_code = serializers.CharField(max_length=32, required=False, allow_blank=True)
    comment = serializers.CharField(max_length=2000, required=False, allow_blank=True)


class QuestionThreadListQuerySerializer(serializers.Serializer):
    limit = serializers.IntegerField(min_value=1, max_value=100, required=False, default=50)


class QuestionMessageListQuerySerializer(QuestionThreadListQuerySerializer):
    since = serializers.DateTimeField(required=False)


class QuestionThreadLifecycleSerializer(serializers.ModelSerializer):
    attempt_id = serializers.UUIDField(read_only=True)
    question_token = serializers.SerializerMethodField()
    status = serializers.CharField(read_only=True)
    message_count = serializers.IntegerField(read_only=True)
    latest_message_at = serializers.DateTimeField(read_only=True, allow_null=True)

    class Meta:
        model = QuestionThread
        fields = (
            "id",
            "attempt_id",
            "question_token",
            "status",
            "message_count",
            "latest_message_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_question_token(self, obj: QuestionThread) -> str:
        return question_token(
            attempt_id=obj.attempt_id,
            form_item_id=obj.form_item_id,
        )


class QuestionMessageLifecycleSerializer(serializers.ModelSerializer):
    role = serializers.CharField(read_only=True)
    status = serializers.CharField(read_only=True)
    reply_id = serializers.SerializerMethodField()
    in_reply_to = serializers.UUIDField(source="reply_to_id", read_only=True, allow_null=True)
    processing_status = serializers.SerializerMethodField()
    tutor_run_id = serializers.SerializerMethodField()
    tutor_run_status = serializers.SerializerMethodField()
    citations = serializers.SerializerMethodField()

    class Meta:
        model = QuestionMessage
        fields = (
            "id",
            "role",
            "content",
            "status",
            "processing_status",
            "reply_id",
            "in_reply_to",
            "tutor_run_id",
            "tutor_run_status",
            "citations",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    @staticmethod
    def _run(obj: QuestionMessage) -> TutorRun | None:
        try:
            return obj.tutor_run
        except TutorRun.DoesNotExist:
            return None

    def get_reply_id(self, obj: QuestionMessage) -> str | None:
        try:
            return str(obj.reply.pk)
        except QuestionMessage.DoesNotExist:
            return None

    def get_processing_status(self, obj: QuestionMessage) -> str:
        if obj.role != QuestionMessage.Role.LEARNER:
            return obj.status
        run = self._run(obj)
        if run is not None:
            return run.status
        if obj.status == QuestionMessage.Status.FAILED:
            return QuestionMessage.Status.FAILED
        try:
            if obj.reply is not None:
                return QuestionMessage.Status.COMPLETED
        except QuestionMessage.DoesNotExist:
            # This also repairs the public state of pre-fix queued rows that were
            # prematurely stored as COMPLETED before a worker created its run.
            return QuestionMessage.Status.PENDING
        return QuestionMessage.Status.PENDING

    def get_tutor_run_id(self, obj: QuestionMessage) -> str | None:
        run = self._run(obj)
        return str(run.id) if run is not None else None

    def get_tutor_run_status(self, obj: QuestionMessage) -> str | None:
        run = self._run(obj)
        return run.status if run is not None else None

    def get_citations(self, obj: QuestionMessage) -> list[dict[str, str]]:
        return learner_citation_display(obj.citations)
