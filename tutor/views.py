from django.db import transaction
from django.db.models import Count, Max
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.throttling import GatewayPeerSafetyThrottle
from assessments.api_exceptions import AssessmentReviewUnavailableAPI
from assessments.exceptions import AssessmentReviewUnavailable
from assessments.models import QuestionThread
from assessments.services.review import assert_historical_review_content_available
from common.content_access import governed_content_disclosure
from learning.models import ActivityType, PlanActivity
from tutor.exceptions import (
    TUTOR_ACTIVITY_NOT_DUE_MESSAGE,
    TUTOR_CONTENT_NOT_READY_MESSAGE,
    TUTOR_CONTENT_UNAVAILABLE_MESSAGE,
    TutorActivityNotDue,
    TutorContentNotReady,
    TutorContentUnavailable,
)
from tutor.models import TutorFeedback, TutorRun
from tutor.serializers import (
    AdaptLessonInputSerializer,
    QuestionMessageLifecycleSerializer,
    QuestionMessageListQuerySerializer,
    QuestionThreadLifecycleSerializer,
    QuestionThreadListQuerySerializer,
    TutorFeedbackInputSerializer,
)
from tutor.services import adapt_lesson


class TutorContentUnavailableAPI(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = TUTOR_CONTENT_UNAVAILABLE_MESSAGE
    default_code = "tutor_content_unavailable"


class TutorContentNotReadyAPI(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = TUTOR_CONTENT_NOT_READY_MESSAGE
    default_code = "tutor_content_not_ready"


class TutorActivityNotDueAPI(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = TUTOR_ACTIVITY_NOT_DUE_MESSAGE
    default_code = "tutor_activity_not_due"


class AdaptLessonView(APIView):
    serializer_class = AdaptLessonInputSerializer
    throttle_classes = (ScopedRateThrottle, GatewayPeerSafetyThrottle)
    throttle_scope = "tutor_lesson"
    gateway_safety_scope = "tutor_gateway_safety"

    def post(self, request, activity_id) -> Response:
        activity = get_object_or_404(
            PlanActivity.objects.select_related("plan", "concept", "resource"),
            id=activity_id,
            plan__learner=request.user,
            activity_type=ActivityType.LESSON,
        )
        try:
            result = adapt_lesson(learner=request.user, activity=activity)
        except TutorActivityNotDue as exc:
            raise TutorActivityNotDueAPI from exc
        except TutorContentNotReady as exc:
            raise TutorContentNotReadyAPI from exc
        except TutorContentUnavailable as exc:
            raise TutorContentUnavailableAPI from exc
        return Response(
            {
                "run_id": result.run_id,
                "status": result.status,
                "lesson": result.payload,
                "citations": result.citations,
                "content_access": result.content_access or governed_content_disclosure(),
            },
            status=status.HTTP_201_CREATED,
        )


class TutorFeedbackView(APIView):
    serializer_class = TutorFeedbackInputSerializer

    def post(self, request, run_id) -> Response:
        run = get_object_or_404(TutorRun, id=run_id, learner=request.user)
        helpful = request.data.get("helpful")
        if helpful not in {True, False, None}:
            raise serializers.ValidationError("helpful must be true, false, or null")
        feedback, _ = TutorFeedback.objects.update_or_create(
            run=run,
            defaults={
                "learner": request.user,
                "helpful": helpful,
                "issue_code": str(request.data.get("issue_code", ""))[:32],
                "comment": str(request.data.get("comment", ""))[:2000],
            },
        )
        return Response({"id": str(feedback.id), "saved": True})


def _thread_queryset(learner):
    return (
        QuestionThread.objects.filter(learner=learner)
        .select_related("attempt", "form_item")
        .annotate(message_count=Count("messages"), latest_message_at=Max("messages__created_at"))
    )


class QuestionThreadListView(APIView):
    serializer_class = QuestionThreadLifecycleSerializer

    @extend_schema(operation_id="tutor_question_threads_list")
    def get(self, request) -> Response:
        query = QuestionThreadListQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        limit = query.validated_data["limit"]
        threads = list(_thread_queryset(request.user).order_by("-updated_at")[:limit])
        return Response(
            {
                "count": len(threads),
                "results": QuestionThreadLifecycleSerializer(threads, many=True).data,
            }
        )


class QuestionThreadDetailView(APIView):
    serializer_class = QuestionThreadLifecycleSerializer

    @extend_schema(operation_id="tutor_question_threads_retrieve")
    def get(self, request, thread_id) -> Response:
        thread = get_object_or_404(_thread_queryset(request.user), pk=thread_id)
        return Response(QuestionThreadLifecycleSerializer(thread).data)


class QuestionMessageListView(APIView):
    serializer_class = QuestionMessageLifecycleSerializer

    @extend_schema(operation_id="tutor_question_thread_messages_list")
    @transaction.atomic
    def get(self, request, thread_id) -> Response:
        thread = get_object_or_404(
            QuestionThread.objects.select_related("form_item"),
            pk=thread_id,
            learner=request.user,
        )
        try:
            assert_historical_review_content_available([thread.form_item.item_version_id])
        except AssessmentReviewUnavailable as exc:
            raise AssessmentReviewUnavailableAPI from exc
        query = QuestionMessageListQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        limit = query.validated_data["limit"]
        messages = thread.messages.select_related("reply_to", "tutor_run", "reply").order_by(
            "created_at", "id"
        )
        since = query.validated_data.get("since")
        if since is not None:
            messages = messages.filter(created_at__gte=since)
        rows = list(messages[: limit + 1])
        has_more = len(rows) > limit
        rows = rows[:limit]
        return Response(
            {
                "thread_id": str(thread.pk),
                "polled_at": timezone.now(),
                "has_more": has_more,
                "results": QuestionMessageLifecycleSerializer(rows, many=True).data,
            }
        )
