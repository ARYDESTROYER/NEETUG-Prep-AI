from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.exceptions import APIException, NotFound
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from assessments.api_exceptions import AssessmentCreationLimitedAPI
from assessments.exceptions import (
    AssessmentCreationLimited,
    AssessmentNotFound,
    FormAssemblyError,
    FullMockFreshnessError,
)
from assessments.limits import lock_and_check_assessment_creation
from assessments.models import Attempt, FormItem, TestForm
from assessments.public_scope import (
    PublicAssessmentScope,
    current_neet_pg_cycles,
    resolve_public_assessment_scope,
)
from assessments.serializers import AttemptSerializer
from assessments.services import assemble_test_form, create_attempt
from curriculum.exceptions import ExamCycleNotConfigured
from curriculum.models import Concept, ExamCycle, Subject
from learning.activity_events import (
    ActivityEventConflict,
    ActivityEventNotFound,
    ActivityEventValidationError,
    record_public_activity_event,
)
from learning.behavior import plan_behavior_snapshot
from learning.models import (
    ActivityStatus,
    ActivityType,
    ForecastSnapshot,
    LearnerConceptState,
    MasteryStatus,
    MistakeEntry,
    MistakeStatus,
    PlanActivityEvent,
    StagnationAction,
    StagnationDecision,
    StudyPlan,
    StudyPlanStatus,
)
from learning.serializers import (
    ActivityEventInputSerializer,
    ConceptStateSerializer,
    ForecastSnapshotSerializer,
    MistakeEntrySerializer,
    NextActionSkipInputSerializer,
    PlanActivitySerializer,
    PreparednessProgressSerializer,
    StagnationDecisionSerializer,
    StudyPlanSerializer,
)
from learning.services import (
    PLANNER_POLICY_VERSION,
    IndependentEvidenceSummary,
    adaptive_target_is_eligible,
    baseline_calibration_status,
    concept_for_mistake,
    create_gated_forecast,
    current_blueprint,
    current_weightage_profile,
    generate_study_plan,
    independent_evidence_summaries,
    learner_local_date,
    next_pending_activity,
    next_scheduled_activity,
    preparedness_progress,
    ranked_adaptive_targets,
    require_current_blueprint,
    summary_supports_weak_targeting,
    targeting_capacity,
)
from learning.skip_actions import (
    NextActionSkipConflict,
    NextActionSkipNoActivePlan,
    NextActionSkipNoDueActivity,
    NextActionSkipValidationError,
    skip_next_action,
)
from question_bank.models import ItemVersion
from question_bank.services.content_access import (
    LOCAL_DRAFT_LESSON_GROUNDING_METADATA_KEY,
    LocalDraftPreviewUnavailable,
    historical_assessment_item_versions,
    is_local_draft_preview_lesson_candidate,
    local_draft_preview_lesson_grounding,
)


def current_cycle() -> ExamCycle:
    cycle = (
        current_neet_pg_cycles().filter(starts_at__gte=timezone.now()).order_by("starts_at").first()
    )
    if cycle is None:
        cycle = current_neet_pg_cycles().order_by("-starts_at").first()
    if cycle is None:
        raise ExamCycleNotConfigured
    return cycle


def public_scope_for_cycle(cycle: ExamCycle) -> PublicAssessmentScope:
    try:
        return resolve_public_assessment_scope(exam_cycle_id=cycle.pk)
    except AssessmentNotFound as exc:
        raise NotFound("Current NEET-PG assessment configuration not found.") from exc


def no_due_activity_detail(plan: StudyPlan) -> str:
    future = next_scheduled_activity(plan)
    if future is not None:
        scheduled_date = learner_local_date(plan.learner, future.scheduled_for)
        return (
            "No plan activity is due today. "
            f"The next activity is scheduled for {scheduled_date.isoformat()}."
        )
    return "The current plan has no remaining action."


def current_plan(learner, *, regenerate: bool = False) -> StudyPlan:
    cycle = current_cycle()
    public_scope_for_cycle(cycle)
    plan = None
    if not regenerate:
        plan = (
            StudyPlan.objects.filter(
                learner=learner,
                status=StudyPlanStatus.ACTIVE,
                exam_cycle=cycle,
            )
            .select_related("exam_cycle")
            .prefetch_related("activities__subject", "activities__concept")
            .first()
        )
    has_active_attempt = Attempt.objects.filter(
        learner=learner,
        status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
    ).exists()
    has_in_progress_activity = bool(
        plan and plan.activities.filter(status=ActivityStatus.IN_PROGRESS).exists()
    )
    if plan is None:
        plan = generate_study_plan(learner, cycle)
    elif (
        plan.policy_version != PLANNER_POLICY_VERSION
        and not has_active_attempt
        and not has_in_progress_activity
    ):
        # Planner policy changes must not leave pending work on an obsolete evidence
        # contract. Preserve only genuinely in-flight lessons or assessments.
        plan = generate_study_plan(learner, cycle)
    elif (
        not plan.activities.filter(
            status__in={ActivityStatus.PENDING, ActivityStatus.IN_PROGRESS}
        ).exists()
        and not has_active_attempt
    ):
        # An exhausted active plan is a stale snapshot, not a terminal learner state.
        # Refresh it on the same read path that already creates missing plans so Today
        # always has a truthful continuation while preserving any in-flight assessment.
        plan = generate_study_plan(learner, cycle)
    if plan.exam_cycle_id != cycle.pk:
        raise serializers.ValidationError(
            {
                "detail": (
                    "Finish or abandon in-progress work from the previous NEET-PG cycle "
                    "before generating the current cycle plan."
                )
            }
        )
    return plan


class CurrentPlanView(APIView):
    serializer_class = StudyPlanSerializer

    def get(self, request) -> Response:
        plan = current_plan(request.user)
        return Response(StudyPlanSerializer(plan).data)

    def post(self, request) -> Response:
        existing_id = (
            StudyPlan.objects.filter(learner=request.user, status=StudyPlanStatus.ACTIVE)
            .values_list("id", flat=True)
            .first()
        )
        plan = current_plan(request.user, regenerate=True)
        response_status = status.HTTP_200_OK if existing_id == plan.pk else status.HTTP_201_CREATED
        return Response(StudyPlanSerializer(plan).data, status=response_status)


class NextActionView(APIView):
    serializer_class = PlanActivitySerializer

    def get(self, request) -> Response:
        plan = current_plan(request.user)
        activity = next_pending_activity(plan)
        future = next_scheduled_activity(plan) if activity is None else None
        blueprint = require_current_blueprint(plan.exam_cycle)
        response = {
            "countdown": {
                "exam_cycle_id": str(plan.exam_cycle_id),
                "starts_at": plan.exam_cycle.starts_at,
                "server_time": timezone.now(),
            },
            "next": PlanActivitySerializer(activity).data if activity else None,
            "next_scheduled": PlanActivitySerializer(future).data if future else None,
            "plan_complete": activity is None and future is None,
            "why_this_next": (activity.rationale if activity else no_due_activity_detail(plan)),
            "behavior": plan_behavior_snapshot(plan),
            "calibration": baseline_calibration_status(request.user, plan.exam_cycle),
            "full_mock": {
                "always_available": True,
                "duration_minutes": blueprint.duration_minutes,
                "create_url": "/api/v1/assessments/full-mock/",
                "fresh_form_required_for_comparable_score": True,
            },
            "plan_url": "/api/v1/me/plan/",
            "provision_url": "/api/v1/me/next-action/provision/",
        }
        return Response(response)


class ProvisionNextActionView(APIView):
    serializer_class = PlanActivitySerializer
    TEST_ACTIVITY_CONFIG = {
        "PATHFINDER": (TestForm.Mode.PATHFINDER, 8, False),
        "GUIDED_PRACTICE": (TestForm.Mode.TARGETED, 6, True),
        "DUE_REVIEW": (TestForm.Mode.TARGETED, 6, False),
        "TARGETED_TEST": (TestForm.Mode.TARGETED, 8, False),
        "REMEDIATION_CHECK": (TestForm.Mode.TARGETED, 8, False),
        "SENTINEL_TEST": (TestForm.Mode.TARGETED, 4, False),
        "MIXED_TEST": (TestForm.Mode.MIXED, 20, False),
        "FULL_MOCK": (TestForm.Mode.FULL_MOCK, None, False),
    }

    @transaction.atomic
    def post(self, request) -> Response:
        cycle = current_cycle()
        public_scope = public_scope_for_cycle(cycle)
        plan = (
            StudyPlan.objects.select_for_update()
            .filter(
                learner=request.user,
                status=StudyPlanStatus.ACTIVE,
                exam_cycle=cycle,
            )
            .first()
        )
        if plan is None:
            plan = generate_study_plan(request.user, cycle)
        if plan.exam_cycle_id != cycle.pk:
            raise serializers.ValidationError(
                {
                    "detail": (
                        "Finish or abandon in-progress work from the previous NEET-PG cycle "
                        "before provisioning the current cycle action."
                    )
                }
            )
        activity = next_pending_activity(plan, for_update=True)
        if activity is None:
            raise serializers.ValidationError(no_due_activity_detail(plan))

        config = self.TEST_ACTIVITY_CONFIG.get(activity.activity_type)
        if config is None:
            if activity.activity_type == ActivityType.LESSON and activity.resource_id is None:
                if not is_local_draft_preview_lesson_candidate(activity):
                    raise serializers.ValidationError(
                        "This lesson is blocked until a reviewed learning resource is available "
                        "through its governed content lifecycle."
                    )
                try:
                    grounding = local_draft_preview_lesson_grounding(
                        concept_id=activity.concept_id,
                    )
                except LocalDraftPreviewUnavailable as exc:
                    raise serializers.ValidationError(
                        "This lesson is blocked until a reviewed learning resource is published."
                    ) from exc
                if not adaptive_target_is_eligible(
                    request.user,
                    plan.exam_cycle,
                    activity.concept_id,
                ):
                    raise serializers.ValidationError(
                        "This lesson no longer has enough current independent evidence to be "
                        "treated as a weak-area priority. Refresh the study plan."
                    )
                snapshot = grounding.snapshot()
                metadata = dict(activity.metadata or {})
                frozen = metadata.get(LOCAL_DRAFT_LESSON_GROUNDING_METADATA_KEY)
                if frozen is not None and frozen != snapshot:
                    raise serializers.ValidationError(
                        "The provisional lesson grounding no longer matches this study-plan "
                        "activity. Refresh the study plan."
                    )
                if frozen is None:
                    metadata[LOCAL_DRAFT_LESSON_GROUNDING_METADATA_KEY] = snapshot
                    metadata["content_ready"] = True
                    metadata["source_review_required"] = True
                    metadata["provisional_content"] = True
                    activity.metadata = metadata
                    activity.save(update_fields=["metadata", "updated_at"])
            launch_url = (
                f"/api/v1/tutor/plan-activities/{activity.pk}/adapt-lesson/"
                if activity.activity_type == "LESSON"
                else None
            )
            return Response(
                {
                    "activity": PlanActivitySerializer(activity).data,
                    "launch_type": "LESSON" if launch_url else "DISPLAY_ONLY",
                    "launch_url": launch_url,
                }
            )

        existing_attempt = None
        if activity.test_form_id:
            existing_attempt = (
                Attempt.objects.filter(
                    learner=request.user,
                    test_form_id=activity.test_form_id,
                    status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
                )
                .order_by("created_at")
                .first()
            )
        if existing_attempt:
            return Response(
                {
                    "activity": PlanActivitySerializer(activity).data,
                    "attempt": AttemptSerializer(existing_attempt).data,
                    "reused_provision": True,
                }
            )
        if Attempt.objects.filter(
            learner=request.user,
            status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
        ).exists():
            raise serializers.ValidationError(
                "Complete or abandon the current assessment before provisioning another action."
            )

        mode, question_count, assisted = config
        try:
            _, _, locked_in_flight = lock_and_check_assessment_creation(
                learner=request.user,
                mode=mode,
                # This is a server-curated continuation of the visible plan, not a
                # free-form allocation request. The row lock, one-in-flight guard,
                # and rolling daily quota still apply; only the short anti-burst
                # cooldown is skipped so a completed Pathfinder can advance.
                enforce_cooldown=False,
            )
            if locked_in_flight is not None:
                raise serializers.ValidationError(
                    "Complete or abandon the current assessment before provisioning another action."
                )
        except AssessmentCreationLimited as exc:
            raise AssessmentCreationLimitedAPI(exc) from exc
        mistake_retest = bool(activity.metadata.get("mistake_retest"))
        explicit_sentinel = activity.activity_type == ActivityType.SENTINEL_TEST
        target_concept_ids = []
        target_domain_ids = []
        target_revalidation = "not_applicable"
        if activity.subject_id:
            weak_subject_ids = []
            activity_concept = activity.concept
            if mode == TestForm.Mode.TARGETED and activity_concept is not None:
                if mistake_retest:
                    target_revalidation = "explicit_mistake_retest"
                elif explicit_sentinel:
                    sentinel_decision_id = activity.metadata.get("stagnation_decision_id")
                    sentinel_is_current = bool(
                        sentinel_decision_id
                        and StagnationDecision.objects.filter(
                            pk=sentinel_decision_id,
                            learner=request.user,
                            exam_cycle=plan.exam_cycle,
                            concept=activity_concept,
                            action=StagnationAction.DEPRIORITIZE,
                            active=True,
                            user_overridden=False,
                        ).exists()
                    )
                    target_revalidation = (
                        "explicit_deprioritized_sentinel"
                        if sentinel_is_current
                        else "fallback_neutral_stale_sentinel"
                    )
                elif adaptive_target_is_eligible(
                    request.user,
                    plan.exam_cycle,
                    activity_concept.pk,
                ):
                    target_revalidation = "eligible_independent_weakness"
                else:
                    target_revalidation = "fallback_neutral_insufficient_evidence"
                if not target_revalidation.startswith("fallback_neutral"):
                    weak_subject_ids = [activity.subject_id]
                    target_concept_ids = [activity_concept.pk]
                    domain_id = activity_concept.topic.domain_id
                    if domain_id is not None:
                        target_domain_ids = [str(domain_id)]
            elif mode != TestForm.Mode.TARGETED:
                weak_subject_ids = [activity.subject_id]
        else:
            adaptive_targets = ranked_adaptive_targets(request.user, plan.exam_cycle)
            weak_subject_ids = [target.subject_id for target in adaptive_targets]
            if mode == TestForm.Mode.TARGETED:
                target_concept_ids = [target.concept_id for target in adaptive_targets]
                target_domain_ids = sorted(
                    {
                        str(target.domain_id)
                        for target in adaptive_targets
                        if target.domain_id is not None
                    }
                )
                target_revalidation = (
                    "eligible_ranked_independent_weakness"
                    if target_concept_ids
                    else "fallback_neutral_insufficient_evidence"
                )

        if mistake_retest and question_count is not None:
            question_count = min(question_count, 4)

        target_capacity = None
        if target_concept_ids and question_count is not None and not mistake_retest:
            target_capacity = targeting_capacity(
                request.user,
                plan.exam_cycle,
                target_concept_ids,
                question_count=question_count,
            )
            if not target_capacity.is_sufficient:
                # Invalid/oversized target sets cannot be represented honestly. Thin exact
                # pools remain sufficient because assembly now uses governed transfer fallback.
                weak_subject_ids = []
                target_concept_ids = []
                target_domain_ids = []
                target_revalidation = "fallback_neutral_capacity_limited"

        feature_snapshot = {
            "plan_activity_id": str(activity.pk),
            "plan_activity_type": activity.activity_type,
            "server_curated": True,
            "assisted": assisted,
            "mistake_retest": mistake_retest,
            "mistake_entry_ids": activity.metadata.get("mistake_entry_ids", []),
            "deprioritized_sentinel": explicit_sentinel,
            "target_revalidation": target_revalidation,
            "selection_basis": "independent_evidence_and_editorial_weightage",
            "target_domain_ids": target_domain_ids,
            "score_comparability": "fresh",
            "target_capacity": target_capacity.snapshot() if target_capacity else None,
        }
        if mistake_retest:
            form = None
            last_error = None
            for retest_count in range(question_count or 1, 0, -1):
                try:
                    form = assemble_test_form(
                        exam_cycle=plan.exam_cycle,
                        blueprint=public_scope.blueprint,
                        weightage_profile=public_scope.weightage_profile,
                        mode=mode,
                        learner=request.user,
                        weak_subject_ids=weak_subject_ids,
                        target_concept_ids=target_concept_ids,
                        question_count=retest_count,
                        feature_snapshot=feature_snapshot,
                    )
                    break
                except FormAssemblyError as exc:
                    last_error = exc
            if form is None:
                raise serializers.ValidationError(
                    {
                        "detail": f"No eligible reviewed item is available for this check: {last_error}"
                    }
                )
        else:
            try:
                form = assemble_test_form(
                    exam_cycle=plan.exam_cycle,
                    blueprint=public_scope.blueprint,
                    weightage_profile=public_scope.weightage_profile,
                    mode=mode,
                    learner=request.user,
                    weak_subject_ids=weak_subject_ids,
                    target_concept_ids=target_concept_ids,
                    question_count=question_count,
                    feature_snapshot=feature_snapshot,
                )
            except FormAssemblyError as exc:
                if target_concept_ids:
                    # Content can be withdrawn between the advisory preflight and assembly.
                    # Retry once without the exact target rather than exposing a dead-end.
                    feature_snapshot.update(
                        {
                            "target_revalidation": "fallback_neutral_capacity_changed",
                            "target_capacity_changed_during_assembly": True,
                        }
                    )
                    try:
                        form = assemble_test_form(
                            exam_cycle=plan.exam_cycle,
                            blueprint=public_scope.blueprint,
                            weightage_profile=public_scope.weightage_profile,
                            mode=mode,
                            learner=request.user,
                            weak_subject_ids=[],
                            target_concept_ids=[],
                            question_count=question_count,
                            feature_snapshot=feature_snapshot,
                        )
                    except FormAssemblyError as retry_exc:
                        raise serializers.ValidationError({"detail": str(retry_exc)}) from retry_exc
                elif mode != TestForm.Mode.FULL_MOCK or not isinstance(
                    exc,
                    FullMockFreshnessError,
                ):
                    raise serializers.ValidationError({"detail": str(exc)}) from exc
                else:
                    feature_snapshot.update(
                        {
                            "contains_exposed_items": True,
                            "score_comparability": "reduced_item_freshness",
                        }
                    )
                    try:
                        form = assemble_test_form(
                            exam_cycle=plan.exam_cycle,
                            blueprint=public_scope.blueprint,
                            weightage_profile=public_scope.weightage_profile,
                            mode=mode,
                            learner=None,
                            weak_subject_ids=weak_subject_ids,
                            target_concept_ids=target_concept_ids,
                            question_count=question_count,
                            feature_snapshot=feature_snapshot,
                        )
                    except FormAssemblyError as retry_exc:
                        raise serializers.ValidationError({"detail": str(retry_exc)}) from retry_exc
        attempt = create_attempt(learner=request.user, test_form=form)
        activity.test_form = form
        activity.status = ActivityStatus.IN_PROGRESS
        activity.save(update_fields=["test_form", "status", "updated_at"])
        PlanActivityEvent.objects.create(
            activity=activity,
            event_type="PROVISIONED",
            payload={
                "attempt_id": str(attempt.pk),
                "mode": mode,
                "question_count": form.total_items,
            },
            occurred_at=timezone.now(),
        )
        return Response(
            {
                "activity": PlanActivitySerializer(activity).data,
                "attempt": AttemptSerializer(attempt).data,
                "reused_provision": False,
            },
            status=status.HTTP_201_CREATED,
        )


class NextActionSkipConflictResponse(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The skip request conflicts with the current plan state."
    default_code = "next_action_skip_conflict"


class NextActionSkipView(APIView):
    serializer_class = NextActionSkipInputSerializer

    def post(self, request) -> Response:
        serializer = NextActionSkipInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        header_key = request.headers.get("Idempotency-Key", "").strip()
        body_key = data.get("idempotency_key", "").strip()
        if header_key and body_key and header_key != body_key:
            raise serializers.ValidationError(
                {"idempotency_key": "Header and body idempotency keys must match."}
            )
        try:
            result = skip_next_action(
                learner=request.user,
                reason=data["reason"],
                idempotency_key=header_key or body_key,
            )
        except NextActionSkipNoActivePlan as exc:
            raise serializers.ValidationError(str(exc)) from exc
        except NextActionSkipNoDueActivity as exc:
            raise serializers.ValidationError(no_due_activity_detail(exc.plan)) from exc
        except NextActionSkipValidationError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        except NextActionSkipConflict as exc:
            raise NextActionSkipConflictResponse(str(exc)) from exc
        response = Response(
            {
                "skipped": str(result.skipped_activity.pk),
                "next": (
                    PlanActivitySerializer(result.next_activity).data
                    if result.next_activity
                    else None
                ),
                "next_scheduled": (
                    PlanActivitySerializer(result.next_scheduled_activity).data
                    if result.next_scheduled_activity
                    else None
                ),
                "plan_complete": result.plan_complete,
            }
        )
        if result.replayed:
            response["Idempotent-Replayed"] = "true"
        return response


class WeaknessesView(APIView):
    serializer_class = ConceptStateSerializer

    def get(self, request) -> Response:
        cycle = current_cycle()
        states = list(
            LearnerConceptState.objects.filter(
                learner=request.user,
                concept__topic__subject__exam_family=cycle.exam_family,
                concept__is_current=True,
                concept__is_active=True,
                concept__topic__is_current=True,
                concept__topic__is_active=True,
                concept__topic__subject__is_current=True,
                concept__topic__subject__is_active=True,
            ).select_related("concept__topic__subject")
        )
        summaries = independent_evidence_summaries(
            request.user, [state.concept_id for state in states]
        )
        active_decision_concept_ids = set(
            StagnationDecision.objects.filter(
                learner=request.user,
                exam_cycle=cycle,
                action=StagnationAction.DEPRIORITIZE,
                active=True,
                user_overridden=False,
                concept_id__isnull=False,
            ).values_list("concept_id", flat=True)
        )
        states = [
            state
            for state in states
            if state.status != MasteryStatus.DEPRIORITIZED
            and state.concept_id not in active_decision_concept_ids
            and summary_supports_weak_targeting(
                summaries.get(state.concept_id, IndependentEvidenceSummary())
            )
        ]
        states.sort(
            key=lambda state: (
                summaries.get(state.concept_id, IndependentEvidenceSummary()).mastery_mean,
                -summaries.get(state.concept_id, IndependentEvidenceSummary()).mastery_variance,
                state.concept.topic.subject.display_order,
                state.concept.name,
            )
        )
        return Response(
            ConceptStateSerializer(
                states,
                many=True,
                context={"independent_summaries": summaries},
            ).data
        )


class MistakeNotebookView(APIView):
    serializer_class = MistakeEntrySerializer

    @transaction.atomic
    def get(self, request) -> Response:
        entries = list(MistakeEntry.objects.filter(learner=request.user).select_related("concept"))
        item_version_ids = {entry.item_version_id for entry in entries}
        if item_version_ids:
            # Lock bare rows before the governance query so a concurrent takedown cannot
            # race content serialization and PostgreSQL never locks nullable joined rows.
            list(
                ItemVersion.objects.select_for_update()
                .filter(pk__in=item_version_ids)
                .order_by("pk")
                .values_list("pk", flat=True)
            )
        eligible_versions = (
            historical_assessment_item_versions().filter(pk__in=item_version_ids).in_bulk()
        )
        attempt_form_ids = dict(
            Attempt.objects.filter(
                pk__in={entry.source_attempt_id for entry in entries},
                learner=request.user,
                status=Attempt.Status.COMPLETED,
            ).values_list("pk", "test_form_id")
        )
        form_items = {
            (form_item.test_form_id, form_item.item_version_id): form_item
            for form_item in FormItem.objects.filter(
                test_form_id__in=set(attempt_form_ids.values()),
                item_version_id__in=set(eligible_versions),
            ).select_related("item_version__source")
        }
        source_form_items = {
            entry.pk: form_item
            for entry in entries
            if (
                (form_id := attempt_form_ids.get(entry.source_attempt_id)) is not None
                and (form_item := form_items.get((form_id, entry.item_version_id))) is not None
            )
        }
        return Response(
            MistakeEntrySerializer(
                entries,
                many=True,
                context={
                    "eligible_item_versions": eligible_versions,
                    "source_form_items": source_form_items,
                },
            ).data
        )


class MistakeRetestProvisionView(APIView):
    serializer_class = MistakeEntrySerializer
    maximum_question_count = 4

    @staticmethod
    def _response_payload(entry, attempt, *, reused: bool) -> dict:
        form = attempt.test_form
        concept = concept_for_mistake(entry)
        subject = concept.topic.subject if concept else None
        source_item_repeated = form.form_items.filter(item_version=entry.item_version).exists()
        return {
            "attempt": AttemptSerializer(attempt).data,
            "reused_provision": reused,
            "retest": {
                "mistake_entry_id": str(entry.pk),
                "concept_id": str(concept.pk) if concept else None,
                "concept_name": concept.name if concept else None,
                "subject_id": str(subject.pk) if subject else None,
                "subject_name": subject.name if subject else None,
                "actual_question_count": form.total_items,
                "maximum_question_count": MistakeRetestProvisionView.maximum_question_count,
                "fresh_items_only": bool(
                    form.assembly_policy.get("fresh_items_only", False) and not source_item_repeated
                ),
                "source_item_repeated": source_item_repeated,
                "exact_concept_targeting": bool(
                    concept
                    and form.assembly_policy.get("target_concept_ids", []) == [str(concept.pk)]
                    and form.assembly_policy.get("realized_target_concept_count", 0)
                    == form.total_items
                ),
                "assisted": False,
                "evidence_policy": "valid_unassisted_attempted_answers",
                "manual_mastery_override": False,
            },
        }

    @transaction.atomic
    def post(self, request, mistake_id) -> Response:
        entry = get_object_or_404(
            MistakeEntry.objects.select_for_update(of=("self",)).select_related(
                "concept__topic__subject",
                "item_version",
            ),
            pk=mistake_id,
            learner=request.user,
        )
        if entry.status == MistakeStatus.RESOLVED:
            raise serializers.ValidationError("Resolved mistakes do not need another retest.")
        concept = concept_for_mistake(entry)
        if concept is None:
            raise serializers.ValidationError(
                "This mistake has no reviewed primary concept and cannot be retested yet."
            )

        in_flight_attempts = list(
            Attempt.objects.select_for_update()
            .filter(
                learner=request.user,
                status__in={Attempt.Status.NOT_STARTED, Attempt.Status.ACTIVE},
            )
            .select_related("test_form")
            .order_by("created_at")
        )
        for attempt in in_flight_attempts:
            mistake_ids = attempt.test_form.feature_snapshot.get("mistake_entry_ids", [])
            if str(entry.pk) in map(str, mistake_ids):
                return Response(self._response_payload(entry, attempt, reused=True))
        if in_flight_attempts:
            raise serializers.ValidationError(
                "Complete or abandon the current assessment before provisioning a mistake retest."
            )
        exam_cycle = current_cycle()
        public_scope = public_scope_for_cycle(exam_cycle)
        if concept.topic.subject.exam_family_id != exam_cycle.exam_family_id:
            raise serializers.ValidationError(
                "The mistake concept does not belong to the current NEET-PG exam family."
            )
        try:
            _, _, locked_in_flight = lock_and_check_assessment_creation(
                learner=request.user,
                mode=TestForm.Mode.TARGETED,
                # A due mistake retest is another server-curated plan transition.
                # Preserve daily storage bounds without making the learner wait
                # after completing the assessment that scheduled the retest.
                enforce_cooldown=False,
            )
            if locked_in_flight is not None:
                raise serializers.ValidationError(
                    "Complete or abandon the current assessment before provisioning a mistake retest."
                )
        except AssessmentCreationLimited as exc:
            raise AssessmentCreationLimitedAPI(exc) from exc

        linked_activity = None
        active_plan = StudyPlan.objects.filter(
            learner=request.user,
            exam_cycle=exam_cycle,
            status=StudyPlanStatus.ACTIVE,
        ).first()
        if active_plan:
            for activity in active_plan.activities.filter(
                status__in={ActivityStatus.PENDING, ActivityStatus.IN_PROGRESS},
                activity_type="DUE_REVIEW",
            ):
                mistake_ids = activity.metadata.get("mistake_entry_ids", [])
                if str(entry.pk) in map(str, mistake_ids):
                    linked_activity = activity
                    break

        feature_snapshot = {
            "mistake_retest": True,
            "mistake_entry_ids": [str(entry.pk)],
            "target_concept_id": str(concept.pk),
            "target_subject_id": str(concept.topic.subject_id),
            "assisted": False,
            "server_curated": True,
            "score_comparability": "targeted_retest",
        }
        if linked_activity:
            feature_snapshot["plan_activity_id"] = str(linked_activity.pk)

        form = None
        last_error = None
        for question_count in range(self.maximum_question_count, 0, -1):
            try:
                form = assemble_test_form(
                    exam_cycle=exam_cycle,
                    blueprint=public_scope.blueprint,
                    weightage_profile=public_scope.weightage_profile,
                    mode=TestForm.Mode.TARGETED,
                    learner=request.user,
                    weak_subject_ids=[concept.topic.subject_id],
                    target_concept_ids=[concept.pk],
                    question_count=question_count,
                    feature_snapshot=feature_snapshot,
                    title=f"Adaptive mistake check: {concept.name}",
                )
                break
            except FormAssemblyError as exc:
                last_error = exc
        if form is None:
            raise serializers.ValidationError(
                f"No eligible reviewed items are currently available for this check: {last_error}"
            )

        attempt = create_attempt(learner=request.user, test_form=form)
        if linked_activity:
            linked_activity.test_form = form
            linked_activity.status = ActivityStatus.IN_PROGRESS
            linked_activity.save(update_fields=["test_form", "status", "updated_at"])
            PlanActivityEvent.objects.create(
                activity=linked_activity,
                event_type="MISTAKE_RETEST_PROVISIONED",
                payload={
                    "attempt_id": str(attempt.pk),
                    "mistake_entry_id": str(entry.pk),
                    "question_count": form.total_items,
                },
                occurred_at=timezone.now(),
            )
        return Response(
            self._response_payload(entry, attempt, reused=False),
            status=status.HTTP_201_CREATED,
        )


class ForecastView(APIView):
    serializer_class = ForecastSnapshotSerializer

    def get(self, request) -> Response:
        cycle = current_cycle()
        snapshot = ForecastSnapshot.objects.filter(
            learner=request.user,
            exam_cycle=cycle,
        ).first()
        if snapshot is None or not snapshot.calibration:
            snapshot = create_gated_forecast(request.user, cycle)
        return Response(ForecastSnapshotSerializer(snapshot).data)


class PreparednessView(APIView):
    serializer_class = PreparednessProgressSerializer

    def get(self, request) -> Response:
        cycle = current_cycle()
        snapshot = ForecastSnapshot.objects.filter(
            learner=request.user,
            exam_cycle=cycle,
        ).first()
        if snapshot is None or not snapshot.calibration:
            snapshot = create_gated_forecast(request.user, cycle)
        serializer = self.serializer_class(preparedness_progress(request.user, snapshot))
        return Response(serializer.data)


class ProgressView(APIView):
    serializer_class = ForecastSnapshotSerializer

    def get(self, request) -> Response:
        cycle = current_cycle()
        profile = current_weightage_profile(cycle)
        blueprint = current_blueprint(cycle)
        weights = (
            {str(entry.subject_id): entry for entry in profile.entries.all()} if profile else {}
        )
        active_subjects = list(
            Subject.objects.filter(
                exam_family=cycle.exam_family,
                is_current=True,
                is_active=True,
            ).order_by("display_order", "name")
        )
        concept_totals = {str(subject.id): 0 for subject in active_subjects}
        for subject_id in Concept.objects.filter(
            topic__subject__exam_family=cycle.exam_family,
            is_current=True,
            is_active=True,
            topic__is_current=True,
            topic__is_active=True,
            topic__subject__is_current=True,
            topic__subject__is_active=True,
        ).values_list("topic__subject_id", flat=True):
            concept_totals[str(subject_id)] = concept_totals.get(str(subject_id), 0) + 1

        states = list(
            LearnerConceptState.objects.filter(
                learner=request.user,
                concept__topic__subject__exam_family=cycle.exam_family,
                concept__is_current=True,
                concept__is_active=True,
                concept__topic__is_current=True,
                concept__topic__is_active=True,
                concept__topic__subject__is_current=True,
                concept__topic__subject__is_active=True,
            ).select_related("concept__topic__subject")
        )
        summaries = independent_evidence_summaries(
            request.user, [state.concept_id for state in states]
        )
        buckets: dict[str, dict] = {
            str(subject.id): {
                "subject_id": str(subject.id),
                "subject": subject.name,
                "mastery_values": [],
                "baseline_values": [],
                "evidence_count": 0,
                "all_evidence_count": 0,
                "active_remediation_concepts": 0,
                "measured_concepts": 0,
                "total_concepts": concept_totals.get(str(subject.id), 0),
            }
            for subject in active_subjects
        }
        for state in states:
            subject = state.concept.topic.subject
            bucket = buckets[str(subject.id)]
            summary = summaries.get(
                state.concept_id,
                IndependentEvidenceSummary(),
            )
            bucket["evidence_count"] += summary.evidence_count
            bucket["all_evidence_count"] += state.evidence_count
            if summary.evidence_count:
                bucket["mastery_values"].append(summary.mastery_mean)
                bucket["baseline_values"].append(state.baseline_mastery)
                bucket["measured_concepts"] += 1
            if state.status in {"PROVISIONAL_PRIORITY", "ACTIVE_REMEDIATION", "VERIFICATION"}:
                bucket["active_remediation_concepts"] += 1

        subject_progress = []
        for subject_key, bucket in buckets.items():
            mastery_values = bucket.pop("mastery_values")
            baseline_values = bucket.pop("baseline_values")
            current = sum(mastery_values) / len(mastery_values) if mastery_values else None
            baseline = sum(baseline_values) / len(baseline_values) if baseline_values else None
            entry = weights.get(subject_key)
            bucket.update(
                {
                    "mastery": round(current, 4) if current is not None else None,
                    "baseline_mastery": round(baseline, 4) if baseline is not None else None,
                    "change": (
                        round(current - baseline, 4)
                        if current is not None and baseline is not None
                        else None
                    ),
                    "concept_coverage": round(
                        bucket["measured_concepts"] / max(bucket["total_concepts"], 1), 4
                    ),
                    "measurement_basis": "valid_unassisted_attempted_answers",
                    "expected_questions": float(entry.expected_questions) if entry else None,
                    "expected_marks": float(entry.expected_marks) if entry else None,
                }
            )
            subject_progress.append(bucket)
        subject_progress.sort(
            key=lambda row: (
                row["mastery"] is None,
                row["mastery"] if row["mastery"] is not None else 1.0,
                -(row["expected_questions"] or 0),
                row["subject"],
            )
        )

        forecast = ForecastSnapshot.objects.filter(learner=request.user, exam_cycle=cycle).first()
        if forecast is None or not forecast.calibration:
            forecast = create_gated_forecast(request.user, cycle)
        forecast_history = list(
            ForecastSnapshot.objects.filter(
                learner=request.user,
                exam_cycle=cycle,
                is_ready=True,
            ).order_by("-as_of")[:24]
        )
        forecast_history.reverse()
        active_plan = StudyPlan.objects.filter(
            learner=request.user, status=StudyPlanStatus.ACTIVE
        ).first()
        next_activities = (
            active_plan.activities.filter(status=ActivityStatus.PENDING)[:5] if active_plan else []
        )
        attempts = Attempt.objects.filter(
            learner=request.user,
            status=Attempt.Status.COMPLETED,
            test_form__exam_cycle__exam_family=cycle.exam_family,
        )
        measured_subject_count = sum(1 for row in subject_progress if row["measured_concepts"] > 0)
        measured_concept_count = sum(row["measured_concepts"] for row in subject_progress)
        total_concept_count = sum(row["total_concepts"] for row in subject_progress)
        return Response(
            {
                "exam": {
                    "cycle_id": str(cycle.id),
                    "name": cycle.name,
                    "starts_at": cycle.starts_at,
                    "server_time": timezone.now(),
                    "seconds_remaining": cycle.seconds_until_start(),
                    "maximum_marks": float(blueprint.maximum_marks) if blueprint else None,
                },
                "evidence": {
                    "completed_tests": attempts.count(),
                    "subject_count_measured": measured_subject_count,
                    "subject_count_total": len(subject_progress),
                    "concept_count_measured": measured_concept_count,
                    "concept_count_total": total_concept_count,
                    "measurement_disclosure": (
                        "Mastery and evidence counts use valid, unassisted, attempted answers only. "
                        "Unmeasured subjects are shown with null mastery rather than treated as average."
                    ),
                    "subject_progress": subject_progress,
                },
                "score_forecast": ForecastSnapshotSerializer(forecast).data,
                "preparedness": PreparednessProgressSerializer(
                    preparedness_progress(request.user, forecast)
                ).data,
                "forecast_history": [
                    {
                        "as_of": snapshot.as_of,
                        "median_score": snapshot.median_score,
                        "lower_80": snapshot.lower_80,
                        "upper_80": snapshot.upper_80,
                        "full_mock_calibration": {
                            "status": snapshot.calibration.get("status"),
                            "eligible_mock_count": snapshot.calibration.get(
                                "eligible_mock_count", 0
                            ),
                            "latest_observed_score": snapshot.calibration.get(
                                "latest_observed_score"
                            ),
                        },
                    }
                    for snapshot in forecast_history
                ],
                "weightage": {
                    "provenance": profile.provenance if profile else None,
                    "confidence": profile.confidence if profile else None,
                    "disclaimer": profile.disclaimer if profile else None,
                },
                "up_next": PlanActivitySerializer(next_activities, many=True).data,
                "full_mock_always_available": True,
            }
        )


class ActivityEventConflictResponse(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The activity event conflicts with the current activity state."
    default_code = "activity_event_conflict"


class ActivityEventView(APIView):
    serializer_class = ActivityEventInputSerializer
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "activity_event"

    def post(self, request, activity_id) -> Response:
        serializer = ActivityEventInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        header_key = request.headers.get("Idempotency-Key", "").strip()
        body_key = data.pop("idempotency_key", "").strip()
        if header_key and body_key and header_key != body_key:
            raise serializers.ValidationError(
                {"idempotency_key": "Header and body idempotency keys must match."}
            )
        try:
            result = record_public_activity_event(
                activity_id=activity_id,
                learner=request.user,
                event_type=data["event_type"],
                payload=data["payload"],
                idempotency_key=header_key or body_key,
            )
        except ActivityEventNotFound as exc:
            raise NotFound(str(exc)) from exc
        except ActivityEventValidationError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        except ActivityEventConflict as exc:
            raise ActivityEventConflictResponse(str(exc)) from exc
        response = Response(PlanActivitySerializer(result.activity).data)
        if result.replayed:
            response["Idempotent-Replayed"] = "true"
        return response


class StagnationOverrideView(APIView):
    serializer_class = StagnationDecisionSerializer

    @transaction.atomic
    def post(self, request, decision_id) -> Response:
        decision = get_object_or_404(
            StagnationDecision.objects.select_for_update(),
            id=decision_id,
            learner=request.user,
            active=True,
        )
        decision.user_overridden = True
        decision.override_reason = str(request.data.get("reason", "Learner chose to continue"))[
            :1000
        ]
        decision.save(update_fields=["user_overridden", "override_reason", "updated_at"])
        existing_plan_id = (
            StudyPlan.objects.filter(learner=request.user, status=StudyPlanStatus.ACTIVE)
            .values_list("id", flat=True)
            .first()
        )
        plan = generate_study_plan(request.user, decision.exam_cycle)
        regenerated = existing_plan_id != plan.pk
        return Response(
            {
                "decision": StagnationDecisionSerializer(decision).data,
                "plan_id": str(plan.pk),
                "plan_regenerated": regenerated,
                "regeneration_deferred_for_in_flight_work": not regenerated,
            }
        )


class StrategyDecisionsView(APIView):
    serializer_class = StagnationDecisionSerializer

    def get(self, request) -> Response:
        decisions = StagnationDecision.objects.filter(
            learner=request.user, active=True
        ).select_related("subject", "concept")
        return Response(StagnationDecisionSerializer(decisions, many=True).data)
