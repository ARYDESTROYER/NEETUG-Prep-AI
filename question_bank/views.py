from django.conf import settings
from django.db.models import Count
from rest_framework import serializers, status
from rest_framework.permissions import IsAdminUser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from question_bank.models import (
    ContentSource,
    EditorialQueueEntry,
    Item,
    ItemVersion,
    LearningResource,
)
from question_bank.services.editorial import (
    EditorialAdjudicationConflict,
    EditorialAdjudicationError,
    EditorialAdjudicationNotFound,
    adjudicate_answer_key_dispute,
)
from question_bank.services.reporting import content_readiness_report
from question_bank.services.validation import validate_item_version


class EmptyStaffRequestSerializer(serializers.Serializer):
    pass


class EditorialAdjudicationSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=(
            EditorialQueueEntry.AdjudicationDecision.UPHOLD,
            EditorialQueueEntry.AdjudicationDecision.REJECT,
        )
    )
    resolution_notes = serializers.CharField(max_length=4000, trim_whitespace=True)
    idempotency_key = serializers.CharField(max_length=128, required=False, allow_blank=True)


class QuestionBankStatsView(APIView):
    """Staff-only aggregate diagnostics; never returns stems or answer keys."""

    permission_classes = (IsAdminUser,)
    serializer_class = EmptyStaffRequestSerializer

    def get(self, request: Request) -> Response:
        coverage_readiness = content_readiness_report()
        blueprint_minimum = int(coverage_readiness.get("required_full_mock_items", 0) or 0)
        minimum_required = max(
            1,
            int(getattr(settings, "MIN_OPERATIONAL_ITEMS_FOR_READINESS", 180)),
            blueprint_minimum,
        )
        pathfinder_minimum = 8
        operational_versions = ItemVersion.objects.operational()
        operational_total = operational_versions.count()
        status_counts = {
            row["status"]: row["count"]
            for row in ItemVersion.objects.values("status").annotate(count=Count("id"))
        }
        subject_counts = list(
            ItemVersion.objects.values(
                "concept_links__concept__topic__subject__code",
                "concept_links__concept__topic__subject__name",
            )
            .annotate(count=Count("id", distinct=True))
            .order_by("concept_links__concept__topic__subject__display_order")
        )
        operational_subject_counts = [
            {
                "subject_code": row["concept_links__concept__topic__subject__code"],
                "subject_name": row["concept_links__concept__topic__subject__name"],
                "count": row["count"],
            }
            for row in operational_versions.values(
                "concept_links__concept__topic__subject__code",
                "concept_links__concept__topic__subject__name",
            )
            .annotate(count=Count("id", distinct=True))
            .order_by("concept_links__concept__topic__subject__display_order")
            if row["concept_links__concept__topic__subject__code"] is not None
        ]
        operational_resource_count = LearningResource.objects.operational().count()
        return Response(
            {
                "items": Item.objects.count(),
                "development_only_items": Item.objects.filter(development_only=True).count(),
                "versions": ItemVersion.objects.count(),
                "operational_versions": operational_total,
                "operational_versions_by_subject": operational_subject_counts,
                "operational_approved_learning_resources": operational_resource_count,
                "learner_content_readiness": {
                    "minimum_operational_items_required": minimum_required,
                    "operational_total": operational_total,
                    "pathfinder_minimum_items": pathfinder_minimum,
                    "pathfinder_ready": operational_total >= pathfinder_minimum,
                    "full_mock_ready": operational_total >= minimum_required,
                    "readiness_threshold_met": operational_total >= minimum_required,
                },
                "coverage_readiness": coverage_readiness,
                "sources": ContentSource.objects.count(),
                "versions_by_status": status_counts,
                "versions_by_subject": [
                    {
                        "subject_code": row["concept_links__concept__topic__subject__code"],
                        "subject_name": row["concept_links__concept__topic__subject__name"],
                        "count": row["count"],
                    }
                    for row in subject_counts
                    if row["concept_links__concept__topic__subject__code"] is not None
                ],
            }
        )


class QuestionBankValidationView(APIView):
    """Staff-only gate report without exposing content or correct choices."""

    permission_classes = (IsAdminUser,)
    serializer_class = EmptyStaffRequestSerializer

    def get(self, request: Request) -> Response:
        try:
            limit = min(max(int(request.query_params.get("limit", "100")), 1), 500)
        except ValueError:
            limit = 100
        versions = ItemVersion.objects.select_related("item", "source").prefetch_related(
            "options",
            "concept_links__concept",
        )[:limit]
        results = []
        for version in versions:
            report = validate_item_version(version)
            results.append(
                {
                    "version_id": version.id,
                    "external_id": version.item.external_id,
                    "version_number": version.version_number,
                    "status": version.status,
                    "is_structurally_valid": report.is_structurally_valid,
                    "is_publishable": report.is_publishable,
                    "issues": [issue.as_dict() for issue in report.issues],
                }
            )
        return Response({"count": len(results), "results": results})


class EditorialAdjudicationView(APIView):
    """Staff-only, idempotent human adjudication for possible answer-key errors."""

    permission_classes = (IsAdminUser,)
    serializer_class = EditorialAdjudicationSerializer

    def post(self, request: Request, entry_id) -> Response:
        serializer = EditorialAdjudicationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        header_key = request.headers.get("Idempotency-Key", "").strip()
        body_key = serializer.validated_data.get("idempotency_key", "").strip()
        if header_key and body_key and header_key != body_key:
            raise serializers.ValidationError(
                {"idempotency_key": "Header and body idempotency keys must match."}
            )
        staff_user = getattr(request.user, "user", None) or request.user
        reviewer = (
            getattr(staff_user, "email", "")
            or getattr(staff_user, "username", "")
            or str(getattr(staff_user, "pk", ""))
        )
        try:
            result = adjudicate_answer_key_dispute(
                entry_id=entry_id,
                decision=serializer.validated_data["decision"],
                reviewer=reviewer,
                resolution_notes=serializer.validated_data["resolution_notes"],
                idempotency_key=header_key or body_key,
            )
        except EditorialAdjudicationNotFound as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except EditorialAdjudicationConflict as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except EditorialAdjudicationError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        return Response(
            {
                "entry_id": result.entry_id,
                "decision": result.decision,
                "status": result.status,
                "item_version_id": result.item_version_id,
                "item_status": result.item_status,
                "invalidated_evidence_count": result.invalidated_evidence_count,
                "adjudicated_by": result.adjudicated_by,
                "adjudicated_at": result.adjudicated_at,
            }
        )
