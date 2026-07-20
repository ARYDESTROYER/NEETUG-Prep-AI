from __future__ import annotations

from collections.abc import Collection, Iterable
from typing import TYPE_CHECKING, Any

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models import F, Q
from django.utils import timezone

if TYPE_CHECKING:
    from django.db.models import Model as UUIDTimeStampedModel
else:
    from common.models import UUIDTimeStampedModel


FORM_IMMUTABLE_ERROR = "A published or used assessment form is immutable."


class TestFormQuerySet(models.QuerySet):
    @staticmethod
    def _assert_mutable(form_model: Any, form_ids: set[Any]) -> None:
        if not form_ids:
            return
        locked_ids = set(
            form_model._base_manager.select_for_update()
            .filter(pk__in=form_ids)
            .order_by("pk")
            .values_list("pk", flat=True)
        )
        if (
            locked_ids != form_ids
            or form_model._base_manager.filter(
                Q(pk__in=form_ids) & (~Q(status="DRAFT") | Q(attempts__isnull=False))
            ).exists()
        ):
            raise ValidationError(FORM_IMMUTABLE_ERROR)

    def update(self, **kwargs: Any) -> int:
        if {"status", "published_at"}.intersection(kwargs):
            raise ValidationError(
                "Assessment publication transitions must use the governed form service."
            )
        with transaction.atomic():
            form_ids = set(self.values_list("pk", flat=True))
            self._assert_mutable(self.model, form_ids)
            return super().update(**kwargs)

    def bulk_update(
        self,
        objs: Any,
        fields: Any,
        batch_size: int | None = None,
    ) -> int:
        objects = list(objs)
        if {"status", "published_at"}.intersection(fields):
            raise ValidationError(
                "Assessment publication transitions must use the governed form service."
            )
        with transaction.atomic():
            form_ids = {obj.pk for obj in objects if obj.pk}
            self._assert_mutable(self.model, form_ids)
            return super().bulk_update(objects, fields, batch_size=batch_size)

    def bulk_create(
        self,
        objs: Iterable[Any],
        batch_size: int | None = None,
        ignore_conflicts: bool = False,
        update_conflicts: bool = False,
        update_fields: Collection[str] | None = None,
        unique_fields: Collection[str] | None = None,
    ) -> list[Any]:
        objects = list(objs)
        if update_conflicts:
            raise ValidationError(
                "Assessment-form upserts are forbidden; create a new draft explicitly."
            )
        if any(obj.status != "DRAFT" or obj.published_at is not None for obj in objects):
            raise ValidationError(
                "Bulk form creation may create drafts only; publish each assembled form explicitly."
            )
        return super().bulk_create(
            objects,
            batch_size=batch_size,
            ignore_conflicts=ignore_conflicts,
            update_conflicts=update_conflicts,
            update_fields=update_fields,
            unique_fields=unique_fields,
        )

    def delete(self) -> tuple[int, dict[str, int]]:
        with transaction.atomic():
            form_ids = set(self.values_list("pk", flat=True))
            self._assert_mutable(self.model, form_ids)
            return super().delete()


class FrozenFormChildQuerySet(models.QuerySet):
    @staticmethod
    def _assert_forms_mutable(child_model: Any, form_ids: set[Any]) -> None:
        if not form_ids:
            return
        form_model = child_model._meta.get_field("test_form").remote_field.model
        TestFormQuerySet._assert_mutable(form_model, form_ids)

    def update(self, **kwargs: Any) -> int:
        if {"test_form", "test_form_id"}.intersection(kwargs):
            raise ValidationError("Frozen form membership cannot be reassigned in bulk.")
        with transaction.atomic():
            form_ids = set(self.values_list("test_form_id", flat=True))
            self._assert_forms_mutable(self.model, form_ids)
            return super().update(**kwargs)

    def bulk_update(
        self,
        objs: Any,
        fields: Any,
        batch_size: int | None = None,
    ) -> int:
        objects = list(objs)
        if {"test_form", "test_form_id"}.intersection(fields):
            raise ValidationError("Frozen form membership cannot be reassigned in bulk.")
        object_ids = {obj.pk for obj in objects if obj.pk}
        form_ids = {obj.test_form_id for obj in objects if obj.test_form_id}
        with transaction.atomic():
            if object_ids:
                form_ids.update(
                    self.model._base_manager.filter(pk__in=object_ids).values_list(
                        "test_form_id", flat=True
                    )
                )
            self._assert_forms_mutable(self.model, form_ids)
            return super().bulk_update(objects, fields, batch_size=batch_size)

    def bulk_create(
        self,
        objs: Iterable[Any],
        batch_size: int | None = None,
        ignore_conflicts: bool = False,
        update_conflicts: bool = False,
        update_fields: Collection[str] | None = None,
        unique_fields: Collection[str] | None = None,
    ) -> list[Any]:
        objects = list(objs)
        if update_conflicts:
            raise ValidationError(
                "Frozen form-membership upserts are forbidden; assemble a new form explicitly."
            )
        form_ids = {obj.test_form_id for obj in objects if obj.test_form_id}
        with transaction.atomic():
            self._assert_forms_mutable(self.model, form_ids)
            return super().bulk_create(
                objects,
                batch_size=batch_size,
                ignore_conflicts=ignore_conflicts,
                update_conflicts=update_conflicts,
                update_fields=update_fields,
                unique_fields=unique_fields,
            )

    def delete(self) -> tuple[int, dict[str, int]]:
        with transaction.atomic():
            form_ids = set(self.values_list("test_form_id", flat=True))
            self._assert_forms_mutable(self.model, form_ids)
            return super().delete()


TestFormManager: Any = models.Manager.from_queryset(TestFormQuerySet)
FrozenFormChildManager: Any = models.Manager.from_queryset(FrozenFormChildQuerySet)


class TestForm(UUIDTimeStampedModel):
    """An immutable, fully assembled assessment form.

    A form is private implementation data until publication. Publication freezes the
    blueprint, scoring, item versions, section membership, and option order used for
    every attempt on it.
    """

    class Mode(models.TextChoices):
        PATHFINDER = "PATHFINDER", "Pathfinder"
        TARGETED = "TARGETED", "Targeted"
        MIXED = "MIXED", "Mixed"
        FULL_MOCK = "FULL_MOCK", "Full mock"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        RETIRED = "RETIRED", "Retired"

    IMMUTABLE_FIELDS = (
        "exam_cycle_id",
        "blueprint_id",
        "weightage_profile_id",
        "mode",
        "title",
        "duration_seconds",
        "total_items",
        "blueprint_snapshot",
        "weightage_snapshot",
        "scoring_policy_snapshot",
        "assembly_policy",
        "feature_snapshot",
        "published_at",
    )

    exam_cycle = models.ForeignKey(
        "curriculum.ExamCycle",
        on_delete=models.PROTECT,
        related_name="test_forms",
    )
    blueprint = models.ForeignKey(
        "curriculum.ExamBlueprint",
        on_delete=models.PROTECT,
        related_name="test_forms",
    )
    weightage_profile = models.ForeignKey(
        "curriculum.WeightageProfile",
        on_delete=models.PROTECT,
        related_name="test_forms",
        null=True,
        blank=True,
    )
    mode = models.CharField(max_length=16, choices=Mode.choices)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    title = models.CharField(max_length=255)
    duration_seconds = models.PositiveIntegerField()
    total_items = models.PositiveSmallIntegerField()
    blueprint_snapshot = models.JSONField(default=dict)
    weightage_snapshot = models.JSONField(default=dict, blank=True)
    scoring_policy_snapshot = models.JSONField(default=dict)
    assembly_policy = models.JSONField(default=dict)
    feature_snapshot = models.JSONField(default=dict, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)

    objects: Any = TestFormManager()

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("exam_cycle", "mode", "status"), name="assess_form_lookup_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(duration_seconds__gte=1),
                name="assess_form_duration_positive",
            ),
            models.CheckConstraint(
                condition=Q(total_items__gte=1),
                name="assess_form_items_positive",
            ),
            models.CheckConstraint(
                condition=(Q(status="DRAFT", published_at__isnull=True))
                | (Q(status__in=("PUBLISHED", "RETIRED"), published_at__isnull=False)),
                name="assess_form_publication_coherent",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.get_mode_display()})"

    def save(self, *args: Any, **kwargs: Any) -> None:
        with transaction.atomic():
            original = None
            if self.pk:
                original = type(self)._base_manager.select_for_update().filter(pk=self.pk).first()
            if original is not None:
                changed = [
                    field
                    for field in self.IMMUTABLE_FIELDS
                    if getattr(original, field) != getattr(self, field)
                ]
                if original.status in {self.Status.PUBLISHED, self.Status.RETIRED}:
                    status_change_allowed = (
                        original.status == self.Status.PUBLISHED
                        and self.status == self.Status.RETIRED
                    )
                    if changed or (self.status != original.status and not status_change_allowed):
                        raise ValidationError(
                            "A published assessment form is immutable; assemble a new form instead."
                        )
                elif original.attempts.exists() and (changed or self.status != original.status):
                    raise ValidationError(FORM_IMMUTABLE_ERROR)
            super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        with transaction.atomic():
            original = (
                type(self)._base_manager.select_for_update().filter(pk=self.pk).first()
                if self.pk
                else None
            )
            if original is not None and (
                original.status != self.Status.DRAFT or original.attempts.exists()
            ):
                raise ValidationError(FORM_IMMUTABLE_ERROR)
            return super().delete(*args, **kwargs)


class FormSection(UUIDTimeStampedModel):
    test_form = models.ForeignKey(TestForm, on_delete=models.CASCADE, related_name="sections")
    blueprint_section = models.ForeignKey(
        "curriculum.BlueprintSection",
        on_delete=models.PROTECT,
        related_name="form_sections",
        null=True,
        blank=True,
    )
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=120)
    position = models.PositiveSmallIntegerField()
    duration_seconds = models.PositiveIntegerField()
    item_count = models.PositiveSmallIntegerField()
    is_time_locked = models.BooleanField(default=False)

    objects: Any = FrozenFormChildManager()

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("position",)
        constraints = [
            models.UniqueConstraint(
                fields=("test_form", "position"),
                name="assess_form_section_position_unique",
            ),
            models.UniqueConstraint(
                fields=("test_form", "code"),
                name="assess_form_section_code_unique",
            ),
            models.CheckConstraint(
                condition=Q(position__gte=1),
                name="assess_section_position_positive",
            ),
            models.CheckConstraint(
                condition=Q(duration_seconds__gte=1),
                name="assess_section_duration_positive",
            ),
            models.CheckConstraint(
                condition=Q(item_count__gte=1),
                name="assess_section_items_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.test_form}: {self.code}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        with transaction.atomic():
            form_ids = {self.test_form_id} if self.test_form_id else set()
            if self.pk:
                original_form_id = (
                    type(self)
                    ._base_manager.filter(pk=self.pk)
                    .values_list("test_form_id", flat=True)
                    .first()
                )
                if original_form_id:
                    form_ids.add(original_form_id)
            TestFormQuerySet._assert_mutable(TestForm, form_ids)
            super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        with transaction.atomic():
            form_ids = set(
                type(self)._base_manager.filter(pk=self.pk).values_list("test_form_id", flat=True)
            )
            TestFormQuerySet._assert_mutable(TestForm, form_ids)
            return super().delete(*args, **kwargs)


class FormItem(UUIDTimeStampedModel):
    test_form = models.ForeignKey(TestForm, on_delete=models.CASCADE, related_name="form_items")
    section = models.ForeignKey(FormSection, on_delete=models.CASCADE, related_name="items")
    item_version = models.ForeignKey(
        "question_bank.ItemVersion",
        on_delete=models.PROTECT,
        related_name="form_items",
    )
    position = models.PositiveSmallIntegerField(help_text="One-based position in its section.")
    global_position = models.PositiveSmallIntegerField()
    frozen_option_order = models.JSONField(
        help_text="Ordered ItemOption UUID strings; never includes correctness."
    )
    selection_metadata = models.JSONField(default=dict, blank=True)

    objects: Any = FrozenFormChildManager()

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("global_position",)
        constraints = [
            models.UniqueConstraint(
                fields=("section", "position"),
                name="assess_section_item_position_unique",
            ),
            models.UniqueConstraint(
                fields=("test_form", "global_position"),
                name="assess_form_global_position_unique",
            ),
            models.UniqueConstraint(
                fields=("test_form", "item_version"),
                name="assess_form_item_version_unique",
            ),
            models.CheckConstraint(
                condition=Q(position__gte=1),
                name="assess_form_item_position_positive",
            ),
            models.CheckConstraint(
                condition=Q(global_position__gte=1),
                name="assess_global_position_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.test_form} Q{self.global_position}"

    def clean(self) -> None:
        super().clean()
        if self.section_id and self.test_form_id and self.section.test_form_id != self.test_form_id:
            raise ValidationError({"section": "The section must belong to the same form."})
        option_order = self.frozen_option_order
        if not isinstance(option_order, list) or len(option_order) != 4:
            raise ValidationError({"frozen_option_order": "Exactly four option IDs are required."})
        if len(set(map(str, option_order))) != 4:
            raise ValidationError({"frozen_option_order": "Option IDs must be unique."})

    def save(self, *args: Any, **kwargs: Any) -> None:
        with transaction.atomic():
            form_ids = {self.test_form_id} if self.test_form_id else set()
            if self.pk:
                original_form_id = (
                    type(self)
                    ._base_manager.filter(pk=self.pk)
                    .values_list("test_form_id", flat=True)
                    .first()
                )
                if original_form_id:
                    form_ids.add(original_form_id)
            TestFormQuerySet._assert_mutable(TestForm, form_ids)
            self.full_clean()
            super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        with transaction.atomic():
            form_ids = set(
                type(self)._base_manager.filter(pk=self.pk).values_list("test_form_id", flat=True)
            )
            TestFormQuerySet._assert_mutable(TestForm, form_ids)
            return super().delete(*args, **kwargs)


class Attempt(UUIDTimeStampedModel):
    class Status(models.TextChoices):
        NOT_STARTED = "NOT_STARTED", "Not started"
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        ABANDONED = "ABANDONED", "Abandoned"

    learner = models.ForeignKey(
        "accounts.Learner",
        on_delete=models.CASCADE,
        related_name="assessment_attempts",
    )
    test_form = models.ForeignKey(TestForm, on_delete=models.PROTECT, related_name="attempts")
    creation_idempotency_key = models.CharField(max_length=128, blank=True)
    creation_fingerprint = models.CharField(max_length=64, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.NOT_STARTED)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    abandoned_at = models.DateTimeField(null=True, blank=True)
    current_section = models.ForeignKey(
        FormSection,
        on_delete=models.PROTECT,
        related_name="current_attempts",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=("learner", "status", "created_at"), name="assess_attempt_owner_idx"
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        status="NOT_STARTED",
                        started_at__isnull=True,
                        completed_at__isnull=True,
                        abandoned_at__isnull=True,
                    )
                )
                | Q(
                    status="ACTIVE",
                    started_at__isnull=False,
                    completed_at__isnull=True,
                    abandoned_at__isnull=True,
                )
                | Q(
                    status="COMPLETED",
                    started_at__isnull=False,
                    completed_at__isnull=False,
                    abandoned_at__isnull=True,
                )
                | Q(status="ABANDONED", completed_at__isnull=True, abandoned_at__isnull=False),
                name="assess_attempt_timestamps_coherent",
            ),
            models.UniqueConstraint(
                fields=("learner",),
                condition=Q(status__in=("NOT_STARTED", "ACTIVE")),
                name="assess_one_inflight_attempt_per_learner",
            ),
            models.UniqueConstraint(
                fields=("learner", "creation_idempotency_key"),
                condition=~Q(creation_idempotency_key=""),
                name="assess_attempt_creation_idempotency_unique",
            ),
        ]

    def __str__(self) -> str:
        return f"Attempt {self.pk} ({self.get_status_display()})"


class AttemptSection(UUIDTimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACTIVE = "ACTIVE", "Active"
        LOCKED = "LOCKED", "Locked"

    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="section_states")
    section = models.ForeignKey(
        FormSection, on_delete=models.PROTECT, related_name="attempt_states"
    )
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    started_at = models.DateTimeField(null=True, blank=True)
    deadline_at = models.DateTimeField(null=True, blank=True, db_index=True)
    locked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("section__position",)
        constraints = [
            models.UniqueConstraint(
                fields=("attempt", "section"),
                name="assess_attempt_section_unique",
            ),
            models.UniqueConstraint(
                fields=("attempt",),
                condition=Q(status="ACTIVE"),
                name="assess_one_active_section_per_attempt",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        status="PENDING",
                        started_at__isnull=True,
                        deadline_at__isnull=True,
                        locked_at__isnull=True,
                    )
                    | Q(
                        status="ACTIVE",
                        started_at__isnull=False,
                        deadline_at__isnull=False,
                        locked_at__isnull=True,
                    )
                    | Q(
                        status="LOCKED",
                        started_at__isnull=False,
                        deadline_at__isnull=False,
                        locked_at__isnull=False,
                    )
                ),
                name="assess_attempt_section_times_coherent",
            ),
            models.CheckConstraint(
                condition=Q(deadline_at__isnull=True)
                | Q(started_at__isnull=True)
                | Q(deadline_at__gt=F("started_at")),
                name="assess_section_deadline_after_start",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.attempt}: {self.section.code} ({self.status})"


class AttemptAnswer(UUIDTimeStampedModel):
    class State(models.TextChoices):
        UNANSWERED = "UNANSWERED", "Unanswered"
        ANSWERED = "ANSWERED", "Answered"
        OMITTED = "OMITTED", "Omitted"

    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="answers")
    attempt_section = models.ForeignKey(
        AttemptSection,
        on_delete=models.CASCADE,
        related_name="answers",
    )
    form_item = models.ForeignKey(FormItem, on_delete=models.PROTECT, related_name="answers")
    state = models.CharField(max_length=12, choices=State.choices, default=State.UNANSWERED)
    selected_option = models.ForeignKey(
        "question_bank.ItemOption",
        on_delete=models.PROTECT,
        related_name="assessment_answers",
        null=True,
        blank=True,
    )
    first_seen_at = models.DateTimeField(null=True, blank=True)
    answered_at = models.DateTimeField(null=True, blank=True)
    answer_change_count = models.PositiveIntegerField(default=0)
    review_flag = models.BooleanField(default=False)
    confidence = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    total_time_ms = models.PositiveIntegerField(default=0)
    last_latency_ms = models.PositiveIntegerField(null=True, blank=True)
    is_correct = models.BooleanField(null=True, blank=True)
    awarded_points = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ("form_item__global_position",)
        constraints = [
            models.UniqueConstraint(
                fields=("attempt", "form_item"),
                name="assess_attempt_answer_unique",
            ),
            models.CheckConstraint(
                condition=(Q(state="ANSWERED", selected_option__isnull=False))
                | (Q(state__in=("UNANSWERED", "OMITTED"), selected_option__isnull=True)),
                name="assess_answer_state_selection_coherent",
            ),
            models.CheckConstraint(
                condition=Q(confidence__isnull=True)
                | (Q(confidence__gte=1) & Q(confidence__lte=5)),
                name="assess_answer_confidence_range",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if (
            self.attempt_section_id
            and self.attempt_id
            and self.attempt_section.attempt_id != self.attempt_id
        ):
            raise ValidationError({"attempt_section": "Section state belongs to another attempt."})
        if (
            self.form_item_id
            and self.attempt_id
            and self.form_item.test_form_id != self.attempt.test_form_id
        ):
            raise ValidationError({"form_item": "Item belongs to another form."})
        if self.selected_option_id and self.form_item_id:
            selected_option = self.selected_option
            if (
                selected_option is None
                or selected_option.version_id != self.form_item.item_version_id
            ):
                raise ValidationError({"selected_option": "Option belongs to another item."})


class ResponseEvent(UUIDTimeStampedModel):
    """Append-only answer evidence; AttemptAnswer is its current projection."""

    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="response_events")
    learner = models.ForeignKey(
        "accounts.Learner",
        on_delete=models.CASCADE,
        related_name="response_events",
    )
    attempt_section = models.ForeignKey(
        AttemptSection,
        on_delete=models.PROTECT,
        related_name="response_events",
    )
    form_item = models.ForeignKey(
        FormItem, on_delete=models.PROTECT, related_name="response_events"
    )
    idempotency_key = models.CharField(max_length=128)
    request_fingerprint = models.CharField(max_length=64)
    prior_state = models.CharField(max_length=12, choices=AttemptAnswer.State.choices)
    response_state = models.CharField(max_length=12, choices=AttemptAnswer.State.choices)
    selected_option = models.ForeignKey(
        "question_bank.ItemOption",
        on_delete=models.PROTECT,
        related_name="response_events",
        null=True,
        blank=True,
    )
    server_received_at = models.DateTimeField(default=timezone.now)
    client_answered_at = models.DateTimeField(null=True, blank=True)
    latency_ms = models.PositiveIntegerField(null=True, blank=True)
    answer_change_count = models.PositiveIntegerField(default=0)
    review_flag = models.BooleanField(default=False)
    confidence = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    is_correct = models.BooleanField(null=True, blank=True)
    deterministic_points = models.DecimalField(
        max_digits=7, decimal_places=2, null=True, blank=True
    )

    class Meta:
        ordering = ("server_received_at", "created_at")
        constraints = [
            models.UniqueConstraint(
                fields=("attempt", "idempotency_key"),
                name="assess_response_idempotency_unique",
            ),
            models.CheckConstraint(
                condition=(Q(response_state="ANSWERED", selected_option__isnull=False))
                | (Q(response_state__in=("UNANSWERED", "OMITTED"), selected_option__isnull=True)),
                name="assess_event_state_selection_coherent",
            ),
            models.CheckConstraint(
                condition=Q(confidence__isnull=True)
                | (Q(confidence__gte=1) & Q(confidence__lte=5)),
                name="assess_event_confidence_range",
            ),
        ]
        indexes = [
            models.Index(fields=("learner", "server_received_at"), name="assess_event_learner_idx"),
            models.Index(fields=("attempt", "form_item"), name="assess_event_item_idx"),
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Response events are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("Response events are append-only.")


class AttemptResult(UUIDTimeStampedModel):
    attempt = models.OneToOneField(Attempt, on_delete=models.CASCADE, related_name="result")
    score = models.DecimalField(max_digits=8, decimal_places=2)
    maximum_score = models.DecimalField(max_digits=8, decimal_places=2)
    correct_count = models.PositiveSmallIntegerField()
    incorrect_count = models.PositiveSmallIntegerField()
    omitted_count = models.PositiveSmallIntegerField()
    negative_marks = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    duration_seconds = models.PositiveIntegerField(default=0)
    summary = models.JSONField(default=dict)
    scoring_policy_snapshot = models.JSONField(default=dict)
    scored_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ("-scored_at",)
        constraints = [
            models.CheckConstraint(
                condition=Q(correct_count__gte=0)
                & Q(incorrect_count__gte=0)
                & Q(omitted_count__gte=0),
                name="assess_result_counts_nonnegative",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.attempt}: {self.score}/{self.maximum_score}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Assessment results are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("Assessment results are immutable.")


class ItemReport(UUIDTimeStampedModel):
    class Category(models.TextChoices):
        AMBIGUOUS = "AMBIGUOUS", "Ambiguous"
        INCORRECT_KEY = "INCORRECT_KEY", "Potentially incorrect key"
        OUTDATED = "OUTDATED", "Potentially outdated"
        TYPO = "TYPO", "Typographical error"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        RESOLVED = "RESOLVED", "Resolved"
        DISMISSED = "DISMISSED", "Dismissed"

    learner = models.ForeignKey(
        "accounts.Learner",
        on_delete=models.CASCADE,
        related_name="item_reports",
    )
    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="item_reports")
    form_item = models.ForeignKey(FormItem, on_delete=models.PROTECT, related_name="reports")
    category = models.CharField(max_length=20, choices=Category.choices)
    details = models.TextField(max_length=2000)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    resolution_notes = models.TextField(blank=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("learner", "attempt", "form_item", "category"),
                name="assess_item_report_duplicate_unique",
            ),
        ]


class QuestionThread(UUIDTimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        CLOSED = "CLOSED", "Closed"

    learner = models.ForeignKey(
        "accounts.Learner",
        on_delete=models.CASCADE,
        related_name="question_threads",
    )
    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="question_threads")
    form_item = models.ForeignKey(FormItem, on_delete=models.PROTECT, related_name="threads")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("learner", "attempt", "form_item"),
                name="assess_question_thread_unique",
            ),
        ]


class QuestionMessage(UUIDTimeStampedModel):
    class Role(models.TextChoices):
        LEARNER = "LEARNER", "Learner"
        ASSISTANT = "ASSISTANT", "Assistant"
        SYSTEM = "SYSTEM", "System"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"

    thread = models.ForeignKey(QuestionThread, on_delete=models.CASCADE, related_name="messages")
    reply_to = models.OneToOneField(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reply",
    )
    idempotency_key = models.CharField(max_length=128, blank=True)
    role = models.CharField(max_length=12, choices=Role.choices)
    content = models.TextField(max_length=8000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.COMPLETED)
    ai_consent_version_snapshot = models.CharField(max_length=32, blank=True)
    ai_consent_granted_at_snapshot = models.DateTimeField(null=True, blank=True)
    citations = models.JSONField(default=list, blank=True)
    model_metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("thread", "idempotency_key"),
                condition=~Q(idempotency_key=""),
                name="assess_thread_message_idempotency_unique",
            )
        ]


class OutboxEvent(UUIDTimeStampedModel):
    """Transactional handoff for asynchronous mastery/planning/tutor work."""

    topic = models.CharField(max_length=120)
    aggregate_type = models.CharField(max_length=80)
    aggregate_id = models.UUIDField()
    deduplication_key = models.CharField(max_length=255, unique=True)
    payload = models.JSONField(default=dict)
    available_at = models.DateTimeField(default=timezone.now, db_index=True)
    processed_at = models.DateTimeField(null=True, blank=True, db_index=True)
    dead_lettered_at = models.DateTimeField(null=True, blank=True, db_index=True)
    processing_attempts = models.PositiveIntegerField(default=0)
    last_error = models.TextField(blank=True)

    class Meta:
        ordering = ("created_at",)
        indexes = [
            models.Index(fields=("processed_at", "available_at"), name="assess_outbox_pending_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.topic}:{self.aggregate_id}"
