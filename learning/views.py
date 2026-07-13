from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from assessments.exceptions import FormAssemblyError
from assessments.models import Attempt, TestForm
from assessments.serializers import AttemptSerializer
from assessments.services import assemble_test_form, create_attempt
from curriculum.models import Concept, ExamCycle, Subject
from learning.models import (
    ActivityStatus,
    ForecastSnapshot,
    LearnerConceptState,
    MistakeEntry,
    MistakeStatus,
    PlanActivity,
    PlanActivityEvent,
    StagnationDecision,
    StudyPlan,
    StudyPlanStatus,
)
from learning.serializers import (
    ConceptStateSerializer,
    ForecastSnapshotSerializer,
    MistakeEntrySerializer,
    PlanActivitySerializer,
    StagnationDecisionSerializer,
    StudyPlanSerializer,
)
from learning.services import (
    IndependentEvidenceSummary,
    concept_for_mistake,
    create_gated_forecast,
    current_blueprint,
    current_weightage_profile,
    generate_study_plan,
    independent_evidence_summaries,
    next_pending_activity,
)

NEET_PG_FAMILY_CODE = "neet-pg"


def current_cycle() -> ExamCycle:
    neet_pg_family = Q(exam_family__code=NEET_PG_FAMILY_CODE) | Q(
        exam_family__code__startswith=f"{NEET_PG_FAMILY_CODE}-"
    )
    cycle = (
        ExamCycle.objects.filter(
            neet_pg_family,
            exam_family__is_current=True,
            starts_at__gte=timezone.now(),
            is_current=True,
            is_published=True,
        )
        .order_by("starts_at")
        .first()
    )
    if cycle is None:
        cycle = (
            ExamCycle.objects.filter(
                neet_pg_family,
                exam_family__is_current=True,
                is_current=True,
                is_published=True,
            )
            .order_by("-starts_at")
            .first()
        )
    if cycle is None:
        raise serializers.ValidationError("No exam cycle is configured.")
    return cycle


def current_plan(learner, *, regenerate: bool = False) -> StudyPlan:
    cycle = current_cycle()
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
    if plan is None:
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
        blueprint = current_blueprint(plan.exam_cycle)
        response = {
            "countdown": {
                "exam_cycle_id": str(plan.exam_cycle_id),
                "starts_at": plan.exam_cycle.starts_at,
                "server_time": timezone.now(),
            },
            "next": PlanActivitySerializer(activity).data if activity else None,
            "why_this_next": activity.rationale if activity else "Your current plan is complete.",
            "full_mock": {
                "always_available": True,
                "duration_minutes": blueprint.duration_minutes if blueprint else 210,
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
        activity = next_pending_activity(plan)
        if activity is None:
            raise serializers.ValidationError("The current plan has no remaining action.")

        config = self.TEST_ACTIVITY_CONFIG.get(activity.activity_type)
        if config is None:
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
        if activity.subject_id:
            weak_subject_ids = [activity.subject_id]
        else:
            weak_subject_ids = []
            seen_subjects = set()
            states = list(
                LearnerConceptState.objects.filter(
                    learner=request.user,
                    concept__topic__subject__exam_family=plan.exam_cycle.exam_family,
                ).select_related("concept__topic")
            )
            summaries = independent_evidence_summaries(
                request.user, [state.concept_id for state in states]
            )
            for state in sorted(
                states,
                key=lambda value: summaries.get(
                    value.concept_id, IndependentEvidenceSummary()
                ).mastery_mean,
            ):
                subject_id = state.concept.topic.subject_id
                if subject_id not in seen_subjects:
                    seen_subjects.add(subject_id)
                    weak_subject_ids.append(subject_id)
                if len(weak_subject_ids) == 3:
                    break

        feature_snapshot = {
            "plan_activity_id": str(activity.pk),
            "server_curated": True,
            "assisted": assisted,
            "score_comparability": "fresh",
        }
        try:
            form = assemble_test_form(
                exam_cycle=plan.exam_cycle,
                mode=mode,
                learner=request.user,
                weak_subject_ids=weak_subject_ids,
                question_count=question_count,
                feature_snapshot=feature_snapshot,
            )
        except FormAssemblyError as exc:
            if mode != TestForm.Mode.FULL_MOCK or "fresh operational items" not in str(exc):
                raise serializers.ValidationError({"detail": str(exc)}) from exc
            feature_snapshot.update(
                {
                    "contains_exposed_items": True,
                    "score_comparability": "reduced_item_freshness",
                }
            )
            form = assemble_test_form(
                exam_cycle=plan.exam_cycle,
                mode=mode,
                learner=None,
                weak_subject_ids=weak_subject_ids,
                question_count=question_count,
                feature_snapshot=feature_snapshot,
            )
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


class NextActionSkipView(APIView):
    serializer_class = PlanActivitySerializer

    @transaction.atomic
    def post(self, request) -> Response:
        plan = StudyPlan.objects.filter(learner=request.user, status=StudyPlanStatus.ACTIVE).first()
        if plan is None:
            raise serializers.ValidationError("No active plan exists.")
        activity = next_pending_activity(plan)
        if activity is None:
            raise serializers.ValidationError("No pending activity exists.")
        reason = str(request.data.get("reason", "Not now"))[:500]
        if activity.test_form_id:
            active_attempt = Attempt.objects.filter(
                learner=request.user,
                test_form_id=activity.test_form_id,
                status=Attempt.Status.ACTIVE,
            ).exists()
            if active_attempt:
                raise serializers.ValidationError(
                    "An active assessment must be completed or explicitly abandoned before skipping."
                )
            Attempt.objects.filter(
                learner=request.user,
                test_form_id=activity.test_form_id,
                status=Attempt.Status.NOT_STARTED,
            ).update(
                status=Attempt.Status.ABANDONED,
                abandoned_at=timezone.now(),
                updated_at=timezone.now(),
            )
        activity.status = ActivityStatus.SKIPPED
        activity.save(update_fields=["status", "updated_at"])
        PlanActivityEvent.objects.create(
            activity=activity,
            event_type="SKIPPED",
            payload={"reason": reason},
            occurred_at=timezone.now(),
        )
        return Response(
            {
                "skipped": str(activity.pk),
                "next": PlanActivitySerializer(next_pending_activity(plan)).data,
            }
        )


class WeaknessesView(APIView):
    serializer_class = ConceptStateSerializer

    def get(self, request) -> Response:
        cycle = current_cycle()
        states = list(
            LearnerConceptState.objects.filter(
                learner=request.user,
                concept__topic__subject__exam_family=cycle.exam_family,
            ).select_related("concept__topic__subject")
        )
        summaries = independent_evidence_summaries(
            request.user, [state.concept_id for state in states]
        )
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

    def get(self, request) -> Response:
        entries = MistakeEntry.objects.filter(learner=request.user).select_related(
            "concept", "item_version"
        )
        return Response(MistakeEntrySerializer(entries, many=True).data)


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
                "exact_concept_targeting": form.assembly_policy.get("target_concept_ids", [])
                == ([str(concept.pk)] if concept else []),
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

        source_attempt = (
            Attempt.objects.filter(pk=entry.source_attempt_id, learner=request.user)
            .select_related("test_form__exam_cycle")
            .first()
        )
        exam_cycle = source_attempt.test_form.exam_cycle if source_attempt else current_cycle()
        if concept.topic.subject.exam_family_id != exam_cycle.exam_family_id:
            raise serializers.ValidationError(
                "The mistake concept does not belong to the source assessment's exam family."
            )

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
                    mode=TestForm.Mode.TARGETED,
                    learner=request.user,
                    weak_subject_ids=[concept.topic.subject_id],
                    target_concept_ids=[concept.pk],
                    question_count=question_count,
                    feature_snapshot=feature_snapshot,
                    title=f"Fresh mistake retest: {concept.name}",
                )
                break
            except FormAssemblyError as exc:
                last_error = exc
        if form is None:
            raise serializers.ValidationError(
                f"No fresh reviewed items are currently available for this retest: {last_error}"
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
        if snapshot is None:
            snapshot = create_gated_forecast(request.user, cycle)
        return Response(ForecastSnapshotSerializer(snapshot).data)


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
        if forecast is None:
            forecast = create_gated_forecast(request.user, cycle)
        forecast_history = ForecastSnapshot.objects.filter(
            learner=request.user,
            exam_cycle=cycle,
            is_ready=True,
        ).order_by("as_of")[:24]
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
                "forecast_history": [
                    {
                        "as_of": snapshot.as_of,
                        "median_score": snapshot.median_score,
                        "lower_80": snapshot.lower_80,
                        "upper_80": snapshot.upper_80,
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


class ActivityEventView(APIView):
    serializer_class = PlanActivitySerializer

    @transaction.atomic
    def post(self, request, activity_id) -> Response:
        activity = get_object_or_404(
            PlanActivity.objects.select_for_update(),
            id=activity_id,
            plan__learner=request.user,
        )
        if activity.test_form_id:
            raise serializers.ValidationError(
                "Assessment activities are updated by the assessment state machine."
            )
        event_type = str(request.data.get("event_type", "COMPLETED")).upper()
        if event_type not in {"STARTED", "COMPLETED"}:
            raise serializers.ValidationError("event_type must be STARTED or COMPLETED")
        activity.status = (
            ActivityStatus.IN_PROGRESS if event_type == "STARTED" else ActivityStatus.COMPLETED
        )
        if event_type == "COMPLETED":
            activity.completed_at = timezone.now()
        activity.save()
        PlanActivityEvent.objects.create(
            activity=activity,
            event_type=event_type,
            payload=request.data.get("payload", {}),
            occurred_at=timezone.now(),
        )
        return Response(PlanActivitySerializer(activity).data)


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
