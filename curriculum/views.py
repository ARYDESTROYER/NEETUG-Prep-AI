from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from curriculum.exceptions import ExamCycleNotConfigured
from curriculum.models import ExamBlueprint, ExamCycle
from curriculum.serializers import ExamBlueprintSerializer, ExamCycleSerializer


def _cycle_queryset():
    return ExamCycle.objects.select_related("exam_family").filter(is_published=True)


class CurrentExamCycleView(APIView):
    serializer_class = ExamCycleSerializer
    authentication_classes = ()
    permission_classes = (permissions.AllowAny,)

    def get(self, request) -> Response:
        cycle = (
            _cycle_queryset()
            .filter(
                exam_family__code="neet-pg",
                exam_family__is_current=True,
                is_current=True,
            )
            .first()
        )
        if cycle is None:
            raise ExamCycleNotConfigured
        server_time = timezone.now()
        return Response(ExamCycleSerializer(cycle, context={"server_time": server_time}).data)


class ExamCycleDetailView(APIView):
    serializer_class = ExamCycleSerializer
    authentication_classes = ()
    permission_classes = (permissions.AllowAny,)

    def get(self, request, code: str) -> Response:
        cycle = get_object_or_404(_cycle_queryset(), code=code, is_current=True)
        server_time = timezone.now()
        return Response(ExamCycleSerializer(cycle, context={"server_time": server_time}).data)


class ExamCycleBlueprintView(APIView):
    serializer_class = ExamBlueprintSerializer
    authentication_classes = ()
    permission_classes = (permissions.AllowAny,)

    def get(self, request, code: str) -> Response:
        blueprint = get_object_or_404(
            ExamBlueprint.objects.select_related(
                "exam_cycle",
                "exam_cycle__exam_family",
                "scoring_policy",
            ).prefetch_related(
                "sections",
                "weightage_profiles__entries__subject",
            ),
            exam_cycle__code=code,
            exam_cycle__is_current=True,
            exam_cycle__is_published=True,
            is_current=True,
            is_published=True,
        )
        server_time = timezone.now()
        return Response(
            ExamBlueprintSerializer(blueprint, context={"server_time": server_time}).data
        )
