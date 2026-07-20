from __future__ import annotations

import hashlib
import json
from typing import NoReturn

from django.db import IntegrityError, transaction
from django.http import HttpResponse, HttpResponseNotModified
from django.shortcuts import get_object_or_404
from django.urls import reverse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import APIException, NotAuthenticated, NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.models import Learner
from accounts.throttling import GatewayPeerSafetyThrottle
from assessments.api_exceptions import (
    AssessmentCreationLimitedAPI,
    AssessmentReviewUnavailableAPI,
)
from assessments.exceptions import (
    ASSESSMENT_CONTENT_UNAVAILABLE_MESSAGE,
    AssessmentBoundaryError,
    AssessmentContentUnavailable,
    AssessmentCreationLimited,
    AssessmentError,
    AssessmentNotFound,
    AssessmentReviewUnavailable,
    FormAssemblyError,
    FullMockFreshnessError,
    IdempotencyConflict,
    InvalidAttemptState,
    ResponseMutationLimitReached,
    SectionLocked,
)
from assessments.limits import lock_and_check_assessment_creation
from assessments.models import Attempt, AttemptResult, TestForm
from assessments.opaque_tokens import resolve_option_token, resolve_question_token
from assessments.public_scope import resolve_public_assessment_scope
from assessments.serializers import (
    AssessmentCreateSerializer,
    AssessmentHistoryItemSerializer,
    AssessmentHistoryPageSerializer,
    AssessmentHistoryQuerySerializer,
    AssessmentReviewSerializer,
    AttemptResultSerializer,
    AttemptSerializer,
    CurrentItemQuerySerializer,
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
from assessments.services.delivery import assert_form_content_available
from assessments.services.review import assert_historical_review_content_available
from question_bank.media_assets import (
    MediaAssetValidationError,
    normalize_media_assets,
    verified_media_bytes,
)
from question_bank.services.content_access import frozen_content_access


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The request conflicts with the current assessment state."
    default_code = "assessment_conflict"


class ContentUnavailableConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = ASSESSMENT_CONTENT_UNAVAILABLE_MESSAGE
    default_code = "assessment_content_unavailable"


class ResponseMutationConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The response-change limit for this question has been reached."
    default_code = "response_mutation_limit"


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
    if isinstance(exc, AssessmentContentUnavailable):
        raise ContentUnavailableConflict from exc
    if isinstance(exc, AssessmentReviewUnavailable):
        raise AssessmentReviewUnavailableAPI from exc
    if isinstance(exc, AssessmentCreationLimited):
        raise AssessmentCreationLimitedAPI(exc) from exc
    if isinstance(exc, ResponseMutationLimitReached):
        raise ResponseMutationConflict from exc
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
        if Attempt.objects.filter(
            learner=learner,
            status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
        ).exists():
            raise Conflict("Complete or abandon the current assessment before creating another.")
        try:
            scope = resolve_public_assessment_scope(
                exam_cycle_id=data["exam_cycle_id"],
                blueprint_id=data.get("blueprint_id"),
                weightage_profile_id=data.get("weightage_profile_id"),
            )
            with transaction.atomic():
                locked_learner, existing, locked_in_flight = lock_and_check_assessment_creation(
                    learner=learner,
                    mode=data["mode"],
                    idempotency_key=idempotency_key,
                    creation_fingerprint=creation_fingerprint,
                )
                if existing is not None:
                    return Response(AttemptSerializer(existing).data)
                if locked_in_flight is not None:
                    raise InvalidAttemptState(
                        "Complete or abandon the current assessment before creating another."
                    )
                weak_subject_ids = []
                target_concept_ids = []
                feature_snapshot = {}
                if data["mode"] in {TestForm.Mode.TARGETED, TestForm.Mode.MIXED}:
                    from learning.services import ranked_adaptive_targets

                    adaptive_targets = ranked_adaptive_targets(
                        locked_learner,
                        scope.exam_cycle,
                        weightage_profile=scope.weightage_profile,
                    )
                    weak_subject_ids = [target.subject_id for target in adaptive_targets]
                    if data["mode"] == TestForm.Mode.TARGETED:
                        target_concept_ids = [target.concept_id for target in adaptive_targets]
                    feature_snapshot = {
                        "server_curated": True,
                        "selection_basis": "independent_evidence_and_editorial_weightage",
                        "target_domain_ids": sorted(
                            {
                                str(target.domain_id)
                                for target in adaptive_targets
                                if target.domain_id is not None
                            }
                        ),
                    }
                test_form = assemble_test_form(
                    exam_cycle=scope.exam_cycle,
                    blueprint=scope.blueprint,
                    weightage_profile=scope.weightage_profile,
                    mode=data["mode"],
                    learner=locked_learner,
                    weak_subject_ids=weak_subject_ids,
                    target_concept_ids=target_concept_ids,
                    question_count=data.get("question_count"),
                    title=data.get("title", ""),
                    feature_snapshot=feature_snapshot,
                )
                attempt = create_attempt(
                    learner=locked_learner,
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
    """Provision a full mock or atomically replace a confirmed in-flight short test."""

    serializer_class = FullMockCreateSerializer

    def post(self, request) -> Response:
        serializer = FullMockCreateSerializer(data=request.data)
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
        in_flight = _in_flight_attempt(learner)
        if in_flight is not None:
            replacement_id = data.get("replace_attempt_id")
            if (
                in_flight.test_form.mode == TestForm.Mode.FULL_MOCK
                or replacement_id is None
                or in_flight.pk != replacement_id
            ):
                return _full_mock_in_flight_response(in_flight)
        replacement_id = data.get("replace_attempt_id")
        cycle_id = data.get("exam_cycle_id")
        try:
            scope = resolve_public_assessment_scope(exam_cycle_id=cycle_id)
            with transaction.atomic():
                locked_learner, existing, locked_in_flight = lock_and_check_assessment_creation(
                    learner=learner,
                    mode=TestForm.Mode.FULL_MOCK,
                    idempotency_key=idempotency_key,
                    creation_fingerprint=creation_fingerprint,
                    # "Always available" means immediately after another assessment too.
                    # Idempotency, the one-in-flight guard, rolling daily storage quota,
                    # and the stricter full-mock quota remain enforced.
                    enforce_cooldown=False,
                    replace_in_flight_attempt_id=replacement_id,
                )
                if existing is not None:
                    return Response(AttemptSerializer(existing).data)
                if locked_in_flight is not None:
                    return _full_mock_in_flight_response(locked_in_flight)
                replacement_attempt = None
                if replacement_id is not None:
                    replacement_attempt = (
                        Attempt.objects.select_for_update()
                        .select_related("test_form")
                        .filter(
                            pk=replacement_id,
                            learner=locked_learner,
                            status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
                        )
                        .first()
                    )
                    if replacement_attempt is None:
                        raise InvalidAttemptState(
                            "The assessment selected for replacement is no longer in progress."
                        )
                    if replacement_attempt.test_form.mode == TestForm.Mode.FULL_MOCK:
                        return _full_mock_in_flight_response(replacement_attempt)
                try:
                    test_form = assemble_test_form(
                        exam_cycle=scope.exam_cycle,
                        blueprint=scope.blueprint,
                        weightage_profile=scope.weightage_profile,
                        mode=TestForm.Mode.FULL_MOCK,
                        learner=locked_learner,
                        feature_snapshot={
                            "contains_exposed_items": False,
                            "score_comparability": "fresh",
                        },
                    )
                except FormAssemblyError as exc:
                    if not isinstance(exc, FullMockFreshnessError):
                        raise
                    test_form = assemble_test_form(
                        exam_cycle=scope.exam_cycle,
                        blueprint=scope.blueprint,
                        weightage_profile=scope.weightage_profile,
                        mode=TestForm.Mode.FULL_MOCK,
                        learner=None,
                        feature_snapshot={
                            "contains_exposed_items": True,
                            "score_comparability": "reduced_item_freshness",
                        },
                    )
                if replacement_attempt is not None:
                    abandon_attempt(
                        attempt_id=replacement_attempt.pk,
                        learner=locked_learner,
                    )
                attempt = create_attempt(
                    learner=locked_learner,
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
        except AssessmentError as exc:
            _raise_domain_error(exc)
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

    @extend_schema(parameters=[CurrentItemQuerySerializer])
    def get(self, request, attempt_id) -> Response:
        query_serializer = CurrentItemQuerySerializer(data=request.query_params)
        query_serializer.is_valid(raise_exception=True)
        try:
            delivery = get_current_item(
                attempt_id=attempt_id,
                learner=_learner(request),
                question_token=query_serializer.validated_data.get("question_token"),
                position=query_serializer.validated_data.get("position"),
            )
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(CurrentItemSerializer(delivery).data)


class ItemMediaView(APIView):
    """Deliver an immutable question image only inside its learner-owned frozen form."""

    @extend_schema(responses={(200, "image/png"): OpenApiTypes.BINARY})
    @transaction.atomic
    def get(self, request, attempt_id, question_token, asset_key) -> HttpResponse:
        learner = _learner(request)
        attempt = get_object_or_404(
            Attempt.objects.select_for_update(of=("self",))
            .select_related("test_form")
            .filter(learner=learner),
            pk=attempt_id,
        )
        try:
            form_item = resolve_question_token(attempt=attempt, token=question_token)
            if attempt.status in {Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE}:
                assert_form_content_available(attempt)
            elif attempt.status == Attempt.Status.COMPLETED:
                assert_historical_review_content_available([form_item.item_version_id])
            else:
                raise NotFound("Question image not found.")
            assets = normalize_media_assets(form_item.item_version.media_assets)
            asset = next(item for item in assets if item["asset_key"] == asset_key)
            content = verified_media_bytes(asset)
        except (AssessmentError, MediaAssetValidationError, StopIteration):
            raise NotFound("Question image not found.") from None

        etag = f'"{asset["sha256"]}"'
        if request.headers.get("If-None-Match", "").strip() == etag:
            response: HttpResponse = HttpResponseNotModified()
        else:
            response = HttpResponse(content, content_type=asset["mime_type"])
            response.headers["Content-Length"] = str(len(content))
            response.headers["Content-Disposition"] = 'inline; filename="question-image.png"'
        response.headers["Cache-Control"] = "private, max-age=31536000, immutable"
        response.headers["ETag"] = etag
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response


class ResponseUpdateView(APIView):
    serializer_class = ResponseInputSerializer

    def put(self, request, attempt_id, question_token) -> Response:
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
        learner = _learner(request)
        attempt = get_object_or_404(
            Attempt.objects.select_related("test_form").filter(learner=learner),
            pk=attempt_id,
        )
        try:
            form_item = resolve_question_token(attempt=attempt, token=question_token)
            selected_option_token = data.pop("selected_option_token", None)
            selected_option_id = (
                resolve_option_token(
                    attempt=attempt,
                    form_item=form_item,
                    token=selected_option_token,
                )
                if selected_option_token is not None
                else None
            )
            event = record_response(
                attempt_id=attempt_id,
                learner=learner,
                item_version_id=form_item.item_version_id,
                selected_option_id=selected_option_id,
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
        attempt = get_object_or_404(
            Attempt.objects.select_related("test_form").filter(learner=_learner(request)),
            pk=attempt_id,
        )
        try:
            review = get_attempt_review(attempt_id=attempt_id, learner=_learner(request))
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(
            {
                "attempt_id": str(attempt_id),
                "content_access": frozen_content_access(attempt.test_form),
                "items": review,
            }
        )


class ItemReportView(APIView):
    serializer_class = ItemReportInputSerializer

    def post(self, request, attempt_id, question_token) -> Response:
        serializer = ItemReportInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        learner = _learner(request)
        attempt = get_object_or_404(
            Attempt.objects.select_related("test_form").filter(learner=learner),
            pk=attempt_id,
        )
        try:
            form_item = resolve_question_token(attempt=attempt, token=question_token)
            report = create_item_report(
                attempt_id=attempt_id,
                learner=learner,
                item_version_id=form_item.item_version_id,
                **serializer.validated_data,
            )
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(ItemReportSerializer(report).data, status=status.HTTP_201_CREATED)


class QuestionThreadView(APIView):
    serializer_class = QuestionThreadSerializer

    @transaction.atomic
    def post(self, request, attempt_id, question_token) -> Response:
        learner = _learner(request)
        attempt = get_object_or_404(
            Attempt.objects.select_related("test_form").filter(learner=learner),
            pk=attempt_id,
        )
        try:
            form_item = resolve_question_token(attempt=attempt, token=question_token)
            thread = open_question_thread(
                attempt_id=attempt_id,
                learner=learner,
                item_version_id=form_item.item_version_id,
            )
        except AssessmentError as exc:
            _raise_domain_error(exc)
        return Response(QuestionThreadSerializer(thread).data, status=status.HTTP_201_CREATED)


class QuestionMessageView(APIView):
    serializer_class = QuestionMessageInputSerializer
    throttle_classes = (ScopedRateThrottle, GatewayPeerSafetyThrottle)
    throttle_scope = "tutor_question"
    gateway_safety_scope = "tutor_gateway_safety"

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
