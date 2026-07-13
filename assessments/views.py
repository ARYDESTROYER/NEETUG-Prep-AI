from __future__ import annotations

import hashlib
import json
from typing import NoReturn

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import APIException, NotAuthenticated, NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.models import Learner
from assessments.exceptions import (
    AssessmentBoundaryError,
    AssessmentError,
    AssessmentNotFound,
    FormAssemblyError,
    IdempotencyConflict,
    InvalidAttemptState,
    SectionLocked,
)
from assessments.models import Attempt, AttemptResult, TestForm
from assessments.serializers import (
    AssessmentCreateSerializer,
    AssessmentHistoryItemSerializer,
    AssessmentHistoryPageSerializer,
    AssessmentHistoryQuerySerializer,
    AssessmentReviewSerializer,
    AttemptResultSerializer,
    AttemptSerializer,
    CurrentItemSerializer,
    FullMockCreateSerializer,
    ItemReportInputSerializer,
    ItemReportSerializer,
    QuestionMessageInputSerializer,
    QuestionMessageSerializer,
    QuestionThreadSerializer,
    ResponseInputSerializer,
    ResponseReceiptSerializer,
    SectionCompleteSerializer,
)
from assessments.services import (
    abandon_attempt,
    assemble_test_form,
    complete_attempt,
    complete_section,
    create_attempt,
    create_item_report,
    create_question_message,
    get_attempt_review,
    get_current_item,
    open_question_thread,
    record_response,
    start_attempt,
)
from curriculum.models import ExamBlueprint, ExamCycle, WeightageProfile


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The request conflicts with the current assessment state."
    default_code = "assessment_conflict"


def _learner(request) -> Learner:
    if isinstance(request.user, Learner):
        return request.user
    learner = getattr(request.user, "learner_profile", None)
    if learner is None:
        raise NotAuthenticated("A learner identity is required.")
    return learner


def _creation_identity(request, data: dict) -> tuple[str, str]:
    header_key = request.headers.get("Idempotency-Key", "").strip()
    body_key = str(data.get("idempotency_key", "")).strip()
    if header_key and body_key and header_key != body_key:
        raise ValidationError({"idempotency_key": "Header and body idempotency keys must match."})
    key = header_key or body_key
    if not key:
        raise ValidationError({"idempotency_key": "This field is required."})
    if len(key) > 128:
        raise ValidationError({"idempotency_key": "Ensure this value has at most 128 characters."})
    fingerprint_payload = {name: value for name, value in data.items() if name != "idempotency_key"}
    canonical = json.dumps(
        fingerprint_payload,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return key, hashlib.sha256(canonical.encode()).hexdigest()


def _raise_domain_error(exc: AssessmentError) -> NoReturn:
    if isinstance(exc, AssessmentNotFound):
        raise NotFound(str(exc)) from exc
    if isinstance(
        exc,
        AssessmentBoundaryError | IdempotencyConflict | InvalidAttemptState | SectionLocked,
    ):
        raise Conflict(str(exc)) from exc
    if isinstance(exc, FormAssemblyError):
        raise ValidationError({"detail": str(exc)}) from exc
    raise ValidationError({"detail": str(exc)}) from exc


def _in_flight_attempt(learner: Learner) -> Attempt | None:
    return (
        Attempt.objects.filter(
            learner=learner,
            status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
        )
        .select_related("test_form")
        .order_by("created_at")
        .first()
    )


def _resume_payload(attempt: Attempt) -> dict:
    return {
        "attempt": AttemptSerializer(attempt).data,
        "resume": {
            "start_url": reverse("assessments:assessment-start", args=[attempt.pk]),
            "current_item_url": reverse("assessments:current-item", args=[attempt.pk]),
            "abandon_url": reverse("assessments:assessment-abandon", args=[attempt.pk]),
        },
    }


def _full_mock_in_flight_response(attempt: Attempt) -> Response:
    payload = {
        **_resume_payload(attempt),
        "requested_mode": TestForm.Mode.FULL_MOCK,
        "in_flight_url": reverse("assessments:assessment-in-flight"),
    }
    if attempt.test_form.mode == TestForm.Mode.FULL_MOCK:
        payload.update({"reused_in_flight": True, "conflict": None})
        return Response(payload)
    detail = "Complete or abandon the current assessment before creating a full mock."
    payload.update(
        {
            "detail": detail,
            "reused_in_flight": False,
            "conflict": {
                "code": "IN_FLIGHT_ASSESSMENT",
                "detail": detail,
                "existing_mode": attempt.test_form.mode,
            },
            "full_mock_available_after_abandonment": True,
        }
    )
    return Response(payload, status=status.HTTP_409_CONFLICT)


class AssessmentInFlightView(APIView):
    """Return the learner's only resumable assessment without exposing item answers."""

    serializer_class = AttemptSerializer

    def get(self, request) -> Response:
        attempt = _in_flight_attempt(_learner(request))
        if attempt is None:
            return Response({"attempt": None, "resume": None})
        return Response(_resume_payload(attempt))


class AssessmentCreateView(APIView):
    serializer_class = AssessmentCreateSerializer

    @extend_schema(
        operation_id="assessment_history_list",
        parameters=[AssessmentHistoryQuerySerializer],
        responses=AssessmentHistoryPageSerializer,
    )
    def get(self, request) -> Response:
        query_serializer = AssessmentHistoryQuerySerializer(data=request.query_params)
        query_serializer.is_valid(raise_exception=True)
        limit = query_serializer.validated_data["limit"]
        offset = query_serializer.validated_data["offset"]
        attempts = list(
            Attempt.objects.filter(learner=_learner(request))
            .select_related("test_form", "result")
            .order_by("-created_at", "-pk")[offset : offset + limit + 1]
        )
        has_more = len(attempts) > limit
        page = attempts[:limit]
        return Response(
            {
                "limit": limit,
                "offset": offset,
                "next_offset": offset + limit if has_more else None,
                "results": AssessmentHistoryItemSerializer(page, many=True).data,
            }
        )

    def post(self, request) -> Response:
        serializer = AssessmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        learner = _learner(request)
        idempotency_key, creation_fingerprint = _creation_identity(request, data)
        existing = Attempt.objects.filter(
            learner=learner,
            creation_idempotency_key=idempotency_key,
        ).first()
        if existing:
            if existing.creation_fingerprint != creation_fingerprint:
                raise Conflict("The idempotency key was already used for another assessment.")
            return Response(AttemptSerializer(existing).data)
        exam_cycle = get_object_or_404(
            ExamCycle.objects.select_related("exam_family"),
            pk=data["exam_cycle_id"],
            is_published=True,
        )
        blueprint = None
        if data.get("blueprint_id"):
            blueprint = get_object_or_404(ExamBlueprint, pk=data["blueprint_id"])
        weightage_profile = None
        if data.get("weightage_profile_id"):
            weightage_profile = get_object_or_404(
                WeightageProfile,
                pk=data["weightage_profile_id"],
            )
        if Attempt.objects.filter(
            learner=learner,
            status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
        ).exists():
            raise Conflict("Complete or abandon the current assessment before creating another.")
        weak_subject_ids = []
        if data["mode"] in {TestForm.Mode.TARGETED, TestForm.Mode.MIXED}:
            from learning.models import LearnerConceptState

            states = LearnerConceptState.objects.filter(learner=learner).select_related(
                "concept__topic"
            )
            seen = set()
            for state in sorted(states, key=lambda value: value.mastery_mean):
                subject_id = state.concept.topic.subject_id
                if subject_id not in seen:
                    seen.add(subject_id)
                    weak_subject_ids.append(subject_id)
                if len(weak_subject_ids) == 3:
                    break
        try:
            with transaction.atomic():
                test_form = assemble_test_form(
                    exam_cycle=exam_cycle,
                    blueprint=blueprint,
                    weightage_profile=weightage_profile,
                    mode=data["mode"],
                    learner=learner,
                    weak_subject_ids=weak_subject_ids,
                    question_count=data.get("question_count"),
                    title=data.get("title", ""),
                )
                attempt = create_attempt(
                    learner=learner,
                    test_form=test_form,
                    idempotency_key=idempotency_key,
                    creation_fingerprint=creation_fingerprint,
                )
        except IntegrityError as exc:
            existing = Attempt.objects.filter(
                learner=learner,
                creation_idempotency_key=idempotency_key,
            ).first()
            if existing and existing.creation_fingerprint == creation_fingerprint:
                return Response(AttemptSerializer(existing).data)
            raise Conflict("Another assessment is already in progress.") from exc
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(AttemptSerializer(attempt).data, status=status.HTTP_201_CREATED)


class FullMockCreateView(APIView):
    """Provision the current authentic full mock, reusing reviewed items only when necessary."""

    serializer_class = FullMockCreateSerializer

    def post(self, request) -> Response:
        serializer = FullMockCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        learner = _learner(request)
        idempotency_key, creation_fingerprint = _creation_identity(
            request, serializer.validated_data
        )
        existing = Attempt.objects.filter(
            learner=learner,
            creation_idempotency_key=idempotency_key,
        ).first()
        if existing:
            if existing.creation_fingerprint != creation_fingerprint:
                raise Conflict("The idempotency key was already used for another assessment.")
            return Response(AttemptSerializer(existing).data)
        in_flight = _in_flight_attempt(learner)
        if in_flight is not None:
            return _full_mock_in_flight_response(in_flight)
        cycle_id = serializer.validated_data.get("exam_cycle_id")
        resolved_cycle: ExamCycle | None
        if cycle_id:
            resolved_cycle = get_object_or_404(ExamCycle, pk=cycle_id, is_published=True)
        else:
            resolved_cycle = (
                ExamCycle.objects.filter(
                    is_current=True,
                    is_published=True,
                    starts_at__gte=timezone.now(),
                )
                .order_by("starts_at")
                .first()
            )
        if resolved_cycle is None:
            raise ValidationError("No current published exam cycle is available.")
        exam_cycle = resolved_cycle

        try:
            with transaction.atomic():
                test_form = assemble_test_form(
                    exam_cycle=exam_cycle,
                    mode="FULL_MOCK",
                    learner=learner,
                    feature_snapshot={
                        "contains_exposed_items": False,
                        "score_comparability": "fresh",
                    },
                )
                attempt = create_attempt(
                    learner=learner,
                    test_form=test_form,
                    idempotency_key=idempotency_key,
                    creation_fingerprint=creation_fingerprint,
                )
        except IntegrityError as exc:
            existing = Attempt.objects.filter(
                learner=learner,
                creation_idempotency_key=idempotency_key,
            ).first()
            if existing and existing.creation_fingerprint == creation_fingerprint:
                return Response(AttemptSerializer(existing).data)
            in_flight = _in_flight_attempt(learner)
            if in_flight is not None:
                return _full_mock_in_flight_response(in_flight)
            raise Conflict("Another assessment is already in progress.") from exc
        except FormAssemblyError as exc:
            if "fresh operational items" not in str(exc):
                _raise_domain_error(exc)
            try:
                with transaction.atomic():
                    test_form = assemble_test_form(
                        exam_cycle=exam_cycle,
                        mode="FULL_MOCK",
                        learner=None,
                        feature_snapshot={
                            "contains_exposed_items": True,
                            "score_comparability": "reduced_item_freshness",
                        },
                    )
                    attempt = create_attempt(
                        learner=learner,
                        test_form=test_form,
                        idempotency_key=idempotency_key,
                        creation_fingerprint=creation_fingerprint,
                    )
            except IntegrityError as retry_db_exc:
                existing = Attempt.objects.filter(
                    learner=learner,
                    creation_idempotency_key=idempotency_key,
                ).first()
                if existing and existing.creation_fingerprint == creation_fingerprint:
                    return Response(AttemptSerializer(existing).data)
                in_flight = _in_flight_attempt(learner)
                if in_flight is not None:
                    return _full_mock_in_flight_response(in_flight)
                raise Conflict("Another assessment is already in progress.") from retry_db_exc
            except AssessmentError as retry_exc:
                _raise_domain_error(retry_exc)
        return Response(AttemptSerializer(attempt).data, status=status.HTTP_201_CREATED)


class AssessmentStartView(APIView):
    serializer_class = AttemptSerializer

    def post(self, request, attempt_id) -> Response:
        try:
            attempt = start_attempt(attempt_id=attempt_id, learner=_learner(request))
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(AttemptSerializer(attempt).data)


class AssessmentAbandonView(APIView):
    serializer_class = AttemptSerializer

    def post(self, request, attempt_id) -> Response:
        try:
            attempt = abandon_attempt(attempt_id=attempt_id, learner=_learner(request))
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(AttemptSerializer(attempt).data)


class CurrentItemView(APIView):
    serializer_class = CurrentItemSerializer

    def get(self, request, attempt_id) -> Response:
        try:
            delivery = get_current_item(attempt_id=attempt_id, learner=_learner(request))
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(CurrentItemSerializer(delivery).data)


class ResponseUpdateView(APIView):
    serializer_class = ResponseInputSerializer

    def put(self, request, attempt_id, item_version_id) -> Response:
        serializer = ResponseInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        header_key = request.headers.get("Idempotency-Key", "").strip()
        body_key = data.pop("idempotency_key", "").strip()
        if header_key and body_key and header_key != body_key:
            raise ValidationError(
                {"idempotency_key": "Header and body idempotency keys must match."}
            )
        idempotency_key = header_key or body_key
        if not idempotency_key:
            raise ValidationError({"idempotency_key": "This field is required."})
        try:
            event = record_response(
                attempt_id=attempt_id,
                learner=_learner(request),
                item_version_id=item_version_id,
                idempotency_key=idempotency_key,
                **data,
            )
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(ResponseReceiptSerializer(event).data)


class SectionCompleteView(APIView):
    serializer_class = SectionCompleteSerializer

    def post(self, request, attempt_id, section_id) -> Response:
        try:
            section_state = complete_section(
                attempt_id=attempt_id,
                learner=_learner(request),
                section_id=section_id,
            )
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(
            {
                "section_id": str(section_state.section_id),
                "status": section_state.status,
                "locked_at": section_state.locked_at,
            }
        )


class AssessmentCompleteView(APIView):
    serializer_class = AttemptResultSerializer

    def post(self, request, attempt_id) -> Response:
        try:
            result = complete_attempt(attempt_id=attempt_id, learner=_learner(request))
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(AttemptResultSerializer(result).data)


class AssessmentResultView(APIView):
    serializer_class = AttemptResultSerializer

    def get(self, request, attempt_id) -> Response:
        attempt = get_object_or_404(
            Attempt.objects.select_related("test_form").filter(learner=_learner(request)),
            pk=attempt_id,
        )
        if attempt.status != Attempt.Status.COMPLETED:
            raise Conflict("Results unlock only after assessment completion.")
        try:
            result = attempt.result
        except AttemptResult.DoesNotExist as exc:
            raise Conflict("The deterministic result is not available yet.") from exc
        return Response(AttemptResultSerializer(result).data)


class AssessmentReviewView(APIView):
    serializer_class = AssessmentReviewSerializer

    def get(self, request, attempt_id) -> Response:
        try:
            review = get_attempt_review(attempt_id=attempt_id, learner=_learner(request))
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response({"attempt_id": str(attempt_id), "items": review})


class ItemReportView(APIView):
    serializer_class = ItemReportInputSerializer

    def post(self, request, attempt_id, item_version_id) -> Response:
        serializer = ItemReportInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            report = create_item_report(
                attempt_id=attempt_id,
                learner=_learner(request),
                item_version_id=item_version_id,
                **serializer.validated_data,
            )
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(ItemReportSerializer(report).data, status=status.HTTP_201_CREATED)


class QuestionThreadView(APIView):
    serializer_class = QuestionThreadSerializer

    def post(self, request, attempt_id, item_version_id) -> Response:
        try:
            thread = open_question_thread(
                attempt_id=attempt_id,
                learner=_learner(request),
                item_version_id=item_version_id,
            )
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(QuestionThreadSerializer(thread).data, status=status.HTTP_201_CREATED)


class QuestionMessageView(APIView):
    serializer_class = QuestionMessageInputSerializer
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "tutor_question"

    def post(self, request, thread_id) -> Response:
        serializer = QuestionMessageInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        header_key = request.headers.get("Idempotency-Key", "").strip()
        body_key = serializer.validated_data.get("idempotency_key", "").strip()
        if header_key and body_key and header_key != body_key:
            raise ValidationError(
                {"idempotency_key": "Header and body idempotency keys must match."}
            )
        try:
            message = create_question_message(
                thread_id=thread_id,
                learner=_learner(request),
                content=serializer.validated_data["content"],
                idempotency_key=header_key or body_key,
            )
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(QuestionMessageSerializer(message).data, status=status.HTTP_202_ACCEPTED)
