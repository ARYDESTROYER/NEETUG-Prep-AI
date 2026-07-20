from __future__ import annotations

import hashlib
import json
from collections.abc import Collection, Iterable
from decimal import Decimal
from typing import Any, NoReturn, cast
from urllib.parse import urlparse

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models import Q, Sum
from django.utils import timezone

from common.models import UUIDTimeStampedModel

CURRICULUM_CONFIGURATION_IMMUTABLE_ERROR = (
    "Published curriculum configuration is immutable; create and promote a new version."
)
CURRICULUM_POINTER_TRANSITION_ERROR = (
    "Current-version pointers may only change through promote_to_current() or retire_current()."
)
WEIGHTAGE_EVIDENCE_APPEND_ONLY_ERROR = (
    "Weightage evidence is append-only; record a new version instead of changing history."
)


def _evidence_fingerprint(payload: dict[str, Any]) -> str:
    canonical = json.dumps(
        payload,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class CurriculumConfigurationQuerySet(models.QuerySet):
    """Guard every public ORM mutation path for versioned exam configuration."""

    def _target_ids(self) -> set[Any]:
        return set(self.values_list("pk", flat=True))

    def _lock_and_assert_mutable(self, target_ids: set[Any]) -> None:
        if not target_ids:
            return
        locked = self.model._base_manager.select_for_update().filter(pk__in=target_ids)
        locked_ids = set(locked.order_by("pk").values_list("pk", flat=True))
        if (
            locked_ids != target_ids
            or locked.filter(self.model.configuration_published_q()).exists()
        ):
            raise ValidationError(CURRICULUM_CONFIGURATION_IMMUTABLE_ERROR)

    def update(self, **kwargs: Any) -> int:
        if "is_current" in kwargs:
            raise ValidationError(CURRICULUM_POINTER_TRANSITION_ERROR)
        if "is_published" in kwargs:
            raise ValidationError(
                "Publication transitions require publish(); published rows cannot be unpublished."
            )
        parent_field = self.model.PUBLISHED_PARENT_FIELD
        if parent_field and {parent_field, f"{parent_field}_id"}.intersection(kwargs):
            raise ValidationError(
                "Child curriculum rows cannot be rebound in bulk; create a new parent version."
            )
        with transaction.atomic():
            self._lock_and_assert_mutable(self._target_ids())
            return super().update(**kwargs)

    def bulk_update(
        self,
        objs: Any,
        fields: Any,
        batch_size: int | None = None,
    ) -> int:
        objects = list(objs)
        field_names = set(fields)
        if "is_current" in field_names:
            raise ValidationError(CURRICULUM_POINTER_TRANSITION_ERROR)
        if "is_published" in field_names:
            raise ValidationError(
                "Publication transitions require publish(); published rows cannot be unpublished."
            )
        parent_field = self.model.PUBLISHED_PARENT_FIELD
        if parent_field and {parent_field, f"{parent_field}_id"}.intersection(field_names):
            raise ValidationError(
                "Child curriculum rows cannot be rebound in bulk; create a new parent version."
            )
        with transaction.atomic():
            target_ids = {obj.pk for obj in objects if obj.pk}
            self._lock_and_assert_mutable(target_ids)
            for obj in objects:
                obj._validate_new_version_insert()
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
                "Curriculum upserts are forbidden; create a new explicit version."
            )
        with transaction.atomic():
            for obj in objects:
                obj._validate_new_version_insert()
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
            self._lock_and_assert_mutable(self._target_ids())
            return super().delete()

    def _governed_pointer_update(self, *, is_current: bool) -> int:
        """Private primitive used only after the model workflow locks the scope."""

        return super().update(is_current=is_current, updated_at=timezone.now())

    def _governed_publish(self) -> int:
        """Private primitive used only after publish() validates and locks a draft."""

        return super().update(is_published=True, updated_at=timezone.now())


_CurriculumConfigurationManagerBase: Any = models.Manager.from_queryset(
    CurriculumConfigurationQuerySet
)


class CurriculumConfigurationManager(_CurriculumConfigurationManagerBase):
    use_in_migrations = True


class VersionedSourceModel(UUIDTimeStampedModel):
    """Common audit fields for rules and taxonomies that may change over time."""

    version: Any = models.PositiveIntegerField(default=1)
    is_current: Any = models.BooleanField(default=True)
    source_title: Any = models.CharField(max_length=500, blank=True)
    source_url: Any = models.URLField(max_length=1000, blank=True)
    source_published_at: Any = models.DateField(blank=True, null=True)
    source_verified_at: Any = models.DateTimeField(blank=True, null=True)
    source_notes: Any = models.TextField(blank=True)

    class Meta:
        abstract = True


class GovernedCurriculumConfiguration(VersionedSourceModel):
    """Append-only base for configuration that can reach learner-facing delivery."""

    objects: Any = CurriculumConfigurationManager()

    PUBLISHED_LOOKUP = "is_published"
    PUBLISHED_ATTRIBUTE_PATH = "is_published"
    CURRENT_SCOPE_FIELDS: tuple[str, ...] = ()
    HAS_DIRECT_PUBLICATION = True
    PUBLISHED_PARENT_FIELD = ""

    class Meta:
        abstract = True

    @classmethod
    def configuration_published_q(cls) -> Q:
        return Q(**{cls.PUBLISHED_LOOKUP: True})

    def configuration_is_published(self) -> bool:
        value: Any = self
        for segment in self.PUBLISHED_ATTRIBUTE_PATH.split("__"):
            value = getattr(value, segment)
        return bool(value)

    def _validate_new_version_insert(self) -> None:
        if self.HAS_DIRECT_PUBLICATION:
            if bool(getattr(self, "is_published", False)):
                raise ValidationError(
                    "New curriculum configuration must be created as a draft and published "
                    "through publish()."
                )
            return
        parent_field = self._meta.get_field(self.PUBLISHED_PARENT_FIELD)
        if not isinstance(parent_field, models.ForeignKey):
            raise ValidationError(
                "Published aggregate configuration must reference a governed parent."
            )
        parent_id = getattr(self, parent_field.attname)
        if parent_id is None:
            return
        remote_field = parent_field.remote_field
        if remote_field is None:
            raise ValidationError(
                "Published aggregate configuration must reference a governed parent."
            )
        parent_model = remote_field.model
        if not isinstance(parent_model, type) or not issubclass(
            parent_model, GovernedCurriculumConfiguration
        ):
            raise ValidationError(
                "Published aggregate configuration must reference a governed parent."
            )
        parent = parent_model._base_manager.select_for_update().get(pk=parent_id)
        if parent.configuration_is_published():
            raise ValidationError(
                "A published aggregate cannot gain or rebind child configuration; "
                "create a new parent version."
            )

    def _validate_for_publication(self) -> None:
        """Aggregate roots override this for cross-row publication invariants."""

    def save(self, *args: Any, **kwargs: Any) -> None:
        with transaction.atomic():
            if self.pk:
                original = type(self)._base_manager.select_for_update().filter(pk=self.pk).first()
                if original is not None:
                    if self.is_current != original.is_current:
                        raise ValidationError(CURRICULUM_POINTER_TRANSITION_ERROR)
                    if (
                        self.HAS_DIRECT_PUBLICATION
                        and self.configuration_is_published()
                        != original.configuration_is_published()
                    ):
                        raise ValidationError(
                            "Publication transitions require publish(); published rows cannot "
                            "be unpublished."
                        )
                    if original.configuration_is_published():
                        raise ValidationError(CURRICULUM_CONFIGURATION_IMMUTABLE_ERROR)
                    self._validate_new_version_insert()
                else:
                    self._validate_new_version_insert()
            else:
                self._validate_new_version_insert()
            super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        with transaction.atomic():
            original = (
                type(self)._base_manager.select_for_update().filter(pk=self.pk).first()
                if self.pk
                else None
            )
            if original is not None and original.configuration_is_published():
                raise ValidationError(CURRICULUM_CONFIGURATION_IMMUTABLE_ERROR)
            return super().delete(*args, **kwargs)

    def publish(self) -> None:
        if not self.HAS_DIRECT_PUBLICATION:
            raise ValidationError("This row is published only through its parent aggregate.")
        if not self.pk:
            raise ValidationError("Save the draft before publishing it.")
        with transaction.atomic():
            current = type(self)._base_manager.select_for_update().get(pk=self.pk)
            if current.configuration_is_published():
                self.refresh_from_db()
                return
            current.full_clean()
            current._validate_for_publication()
            publish_queryset = cast(
                CurriculumConfigurationQuerySet,
                type(self)._base_manager.filter(pk=current.pk),
            )
            updated = publish_queryset._governed_publish()
            if updated != 1:
                raise ValidationError("Curriculum publication failed closed.")
        self.refresh_from_db()

    def promote_to_current(self) -> None:
        """Atomically promote this published version and retire its scoped predecessor."""

        if not self.pk:
            raise ValidationError("Save the version before promoting it.")
        if not self.CURRENT_SCOPE_FIELDS:
            raise ValidationError("This configuration model has no current-version scope.")
        with transaction.atomic():
            target = type(self)._base_manager.select_for_update().get(pk=self.pk)
            if not target.configuration_is_published():
                raise ValidationError("Only published curriculum configuration can be current.")
            scope = {field: getattr(target, field) for field in self.CURRENT_SCOPE_FIELDS}
            scoped = cast(
                CurriculumConfigurationQuerySet,
                type(self)._base_manager.select_for_update().filter(**scope).order_by("pk"),
            )
            list(scoped.values_list("pk", flat=True))
            if target.is_current:
                self.refresh_from_db()
                return
            scoped.filter(is_current=True)._governed_pointer_update(is_current=False)
            updated = scoped.filter(pk=target.pk)._governed_pointer_update(is_current=True)
            if updated != 1:
                raise ValidationError("Curriculum promotion failed closed.")
        self.refresh_from_db()

    def retire_current(self) -> None:
        """Explicitly clear this row's current pointer without changing semantic fields."""

        if not self.pk:
            raise ValidationError("Save the version before retiring it.")
        with transaction.atomic():
            target = type(self)._base_manager.select_for_update().get(pk=self.pk)
            if not target.is_current:
                self.refresh_from_db()
                return
            retirement_queryset = cast(
                CurriculumConfigurationQuerySet,
                type(self)._base_manager.filter(pk=target.pk),
            )
            updated = retirement_queryset._governed_pointer_update(is_current=False)
            if updated != 1:
                raise ValidationError("Curriculum current-pointer retirement failed closed.")
        self.refresh_from_db()


class ExamFamily(VersionedSourceModel):
    code: Any = models.SlugField(max_length=64)
    name: Any = models.CharField(max_length=160)
    governing_body: Any = models.CharField(max_length=160, blank=True)
    description: Any = models.TextField(blank=True)

    class Meta:
        ordering = ("code", "-version")
        constraints = [
            models.UniqueConstraint(
                fields=("code", "version"),
                name="curr_exam_family_code_version_unique",
            ),
            models.UniqueConstraint(
                fields=("code",),
                condition=Q(is_current=True),
                name="curr_one_current_exam_family",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_exam_family_version_positive",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class ScoringPolicy(GovernedCurriculumConfiguration):
    CURRENT_SCOPE_FIELDS = ("exam_family_id", "code")

    exam_family: Any = models.ForeignKey(
        ExamFamily,
        related_name="scoring_policies",
        on_delete=models.PROTECT,
    )
    code: Any = models.SlugField(max_length=80)
    name: Any = models.CharField(max_length=160)
    marks_correct: Any = models.DecimalField(max_digits=6, decimal_places=2)
    marks_incorrect: Any = models.DecimalField(max_digits=6, decimal_places=2)
    marks_unanswered: Any = models.DecimalField(
        max_digits=6, decimal_places=2, default=Decimal("0")
    )
    is_published: Any = models.BooleanField(default=False)

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("exam_family__code", "code", "-version")
        constraints = [
            models.UniqueConstraint(
                fields=("exam_family", "code", "version"),
                name="curr_scoring_policy_version_unique",
            ),
            models.UniqueConstraint(
                fields=("exam_family", "code"),
                condition=Q(is_current=True),
                name="curr_one_current_scoring_policy",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_scoring_policy_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(marks_correct__gt=0),
                name="curr_correct_marks_positive",
            ),
            models.CheckConstraint(
                condition=Q(marks_incorrect__lte=0),
                name="curr_incorrect_marks_nonpositive",
            ),
            models.CheckConstraint(
                condition=Q(marks_unanswered__lte=0),
                name="curr_unanswered_marks_nonpositive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} v{self.version}"

    def score(self, *, correct: int, incorrect: int, unanswered: int) -> Decimal:
        if min(correct, incorrect, unanswered) < 0:
            raise ValueError("Answer counts cannot be negative")
        return (
            self.marks_correct * correct
            + self.marks_incorrect * incorrect
            + self.marks_unanswered * unanswered
        )

    def maximum_marks(self, total_questions: int) -> Decimal:
        if total_questions < 0:
            raise ValueError("Question count cannot be negative")
        return self.marks_correct * total_questions


class ExamCycle(GovernedCurriculumConfiguration):
    CURRENT_SCOPE_FIELDS = ("exam_family_id",)

    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        POSTPONED = "POSTPONED", "Postponed"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    exam_family: Any = models.ForeignKey(
        ExamFamily, related_name="cycles", on_delete=models.PROTECT
    )
    code: Any = models.SlugField(max_length=80)
    name: Any = models.CharField(max_length=160)
    starts_at: Any = models.DateTimeField(db_index=True)
    ends_at: Any = models.DateTimeField(blank=True, null=True)
    is_single_shift: Any = models.BooleanField(default=False)
    eligibility_summary: Any = models.TextField(blank=True)
    internship_completion_cutoff: Any = models.DateField(blank=True, null=True)
    status: Any = models.CharField(max_length=16, choices=Status.choices, default=Status.SCHEDULED)
    is_published: Any = models.BooleanField(default=False)

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("-starts_at", "-version")
        constraints = [
            models.UniqueConstraint(
                fields=("code", "version"),
                name="curr_exam_cycle_code_version_unique",
            ),
            models.UniqueConstraint(
                fields=("exam_family",),
                condition=Q(is_current=True),
                name="curr_one_current_cycle_per_family",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_exam_cycle_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(ends_at__isnull=True) | Q(ends_at__gt=models.F("starts_at")),
                name="curr_exam_cycle_end_after_start",
            ),
            models.CheckConstraint(
                condition=Q(status__in=("SCHEDULED", "POSTPONED", "COMPLETED", "CANCELLED")),
                name="curr_exam_cycle_status_valid",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    def temporal_state_at(self, at=None) -> str:
        at = at or timezone.now()
        if self.status == self.Status.CANCELLED:
            return "cancelled"
        if self.status == self.Status.POSTPONED:
            return "postponed"
        if self.status == self.Status.COMPLETED:
            return "completed"
        if at < self.starts_at:
            return "upcoming"
        if self.ends_at is None or at < self.ends_at:
            return "in_progress"
        return "completed"

    def seconds_until_start(self, at=None) -> int:
        at = at or timezone.now()
        return max(0, int((self.starts_at - at).total_seconds()))

    @property
    def current_blueprint(self):
        return self.blueprints.filter(is_current=True, is_published=True).first()


class ExamBlueprint(GovernedCurriculumConfiguration):
    CURRENT_SCOPE_FIELDS = ("exam_cycle_id",)

    exam_cycle: Any = models.ForeignKey(
        ExamCycle, related_name="blueprints", on_delete=models.PROTECT
    )
    scoring_policy: Any = models.ForeignKey(
        ScoringPolicy,
        related_name="blueprints",
        on_delete=models.PROTECT,
    )
    code: Any = models.SlugField(max_length=100)
    name: Any = models.CharField(max_length=200)
    total_questions: Any = models.PositiveSmallIntegerField()
    duration_minutes: Any = models.PositiveSmallIntegerField()
    delivery_language: Any = models.CharField(max_length=80, default="English")
    options_per_question: Any = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(2), MaxValueValidator(10)],
    )
    syllabus_basis: Any = models.TextField(blank=True)
    section_count_may_vary: Any = models.BooleanField(default=False)
    format_caveat: Any = models.TextField(blank=True)
    is_published: Any = models.BooleanField(default=False)

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("exam_cycle__starts_at", "-version")
        constraints = [
            models.UniqueConstraint(
                fields=("exam_cycle", "code", "version"),
                name="curr_blueprint_code_version_unique",
            ),
            models.UniqueConstraint(
                fields=("exam_cycle",),
                condition=Q(is_current=True),
                name="curr_one_current_blueprint_per_cycle",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_blueprint_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(total_questions__gte=1),
                name="curr_blueprint_questions_positive",
            ),
            models.CheckConstraint(
                condition=Q(duration_minutes__gte=1),
                name="curr_blueprint_duration_positive",
            ),
            models.CheckConstraint(
                condition=Q(options_per_question__gte=2) & Q(options_per_question__lte=10),
                name="curr_blueprint_options_valid",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} v{self.version}"

    def clean(self) -> None:
        super().clean()
        if (
            self.exam_cycle_id
            and self.scoring_policy_id
            and self.exam_cycle.exam_family_id != self.scoring_policy.exam_family_id
        ):
            raise ValidationError(
                {"scoring_policy": "Scoring policy and exam cycle must share an exam family."}
            )

    @property
    def maximum_marks(self) -> Decimal:
        return self.scoring_policy.maximum_marks(self.total_questions)

    @property
    def max_marks(self) -> Decimal:
        return self.maximum_marks

    @property
    def section_question_total(self) -> int:
        return sum(self.sections.values_list("question_count", flat=True))

    @property
    def section_duration_total(self) -> int:
        return sum(self.sections.values_list("duration_minutes", flat=True))

    @property
    def sections_match_blueprint(self) -> bool:
        return (
            self.section_question_total == self.total_questions
            and self.section_duration_total == self.duration_minutes
        )

    def validate_sections(self) -> None:
        if not self.sections_match_blueprint:
            raise ValidationError(
                "Section question and duration totals must equal their blueprint totals."
            )

    def _validate_for_publication(self) -> None:
        list(self.sections.select_for_update().order_by("pk").values_list("pk", flat=True))
        self.validate_sections()


class BlueprintSection(GovernedCurriculumConfiguration):
    PUBLISHED_LOOKUP = "blueprint__is_published"
    PUBLISHED_ATTRIBUTE_PATH = "blueprint__is_published"
    CURRENT_SCOPE_FIELDS = ("blueprint_id", "code")
    HAS_DIRECT_PUBLICATION = False
    PUBLISHED_PARENT_FIELD = "blueprint"

    blueprint: Any = models.ForeignKey(
        ExamBlueprint, related_name="sections", on_delete=models.CASCADE
    )
    code: Any = models.SlugField(max_length=40)
    name: Any = models.CharField(max_length=120)
    position: Any = models.PositiveSmallIntegerField()
    question_count: Any = models.PositiveSmallIntegerField()
    duration_minutes: Any = models.PositiveSmallIntegerField()
    is_time_locked: Any = models.BooleanField(default=True)

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("position",)
        constraints = [
            models.UniqueConstraint(
                fields=("blueprint", "code", "version"),
                name="curr_section_code_version_unique",
            ),
            models.UniqueConstraint(
                fields=("blueprint", "position", "version"),
                name="curr_section_position_version_unique",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_section_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(position__gte=1),
                name="curr_section_position_positive",
            ),
            models.CheckConstraint(
                condition=Q(question_count__gte=1),
                name="curr_section_questions_positive",
            ),
            models.CheckConstraint(
                condition=Q(duration_minutes__gte=1),
                name="curr_section_duration_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.blueprint.code}: {self.name}"


class Subject(VersionedSourceModel):
    exam_family: Any = models.ForeignKey(
        ExamFamily, related_name="subjects", on_delete=models.PROTECT
    )
    code: Any = models.SlugField(max_length=80)
    name: Any = models.CharField(max_length=160)
    description: Any = models.TextField(blank=True)
    display_order: Any = models.PositiveSmallIntegerField(default=1)
    is_active: Any = models.BooleanField(default=True)

    class Meta:
        ordering = ("display_order", "name")
        constraints = [
            models.UniqueConstraint(
                fields=("exam_family", "code", "version"),
                name="curr_subject_code_version_unique",
            ),
            models.UniqueConstraint(
                fields=("exam_family", "code"),
                condition=Q(is_current=True),
                name="curr_one_current_subject",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_subject_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(display_order__gte=1),
                name="curr_subject_order_positive",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Domain(VersionedSourceModel):
    """A stable discipline subdivision between a subject and its detailed topics."""

    subject: Any = models.ForeignKey(Subject, related_name="domains", on_delete=models.PROTECT)
    code: Any = models.SlugField(max_length=120)
    name: Any = models.CharField(max_length=200)
    description: Any = models.TextField(blank=True)
    display_order: Any = models.PositiveSmallIntegerField(default=1)
    is_active: Any = models.BooleanField(default=True)

    class Meta:
        ordering = ("subject__display_order", "display_order", "name")
        constraints = [
            models.UniqueConstraint(
                fields=("subject", "code", "version"),
                name="curr_domain_code_version_unique",
            ),
            models.UniqueConstraint(
                fields=("subject", "code"),
                condition=Q(is_current=True),
                name="curr_one_current_domain",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_domain_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(display_order__gte=1),
                name="curr_domain_order_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.subject.name}: {self.name}"


class Topic(VersionedSourceModel):
    subject: Any = models.ForeignKey(Subject, related_name="topics", on_delete=models.PROTECT)
    domain: Any = models.ForeignKey(
        Domain,
        related_name="topics",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        help_text=(
            "Nullable only for legacy/import-review rows. New reviewed taxonomy should map a domain."
        ),
    )
    code: Any = models.SlugField(max_length=120)
    name: Any = models.CharField(max_length=200)
    description: Any = models.TextField(blank=True)
    display_order: Any = models.PositiveSmallIntegerField(default=1)
    is_active: Any = models.BooleanField(default=True)

    class Meta:
        ordering = ("subject__display_order", "display_order", "name")
        constraints = [
            models.UniqueConstraint(
                fields=("subject", "code", "version"),
                name="curr_topic_code_version_unique",
            ),
            models.UniqueConstraint(
                fields=("subject", "code"),
                condition=Q(is_current=True),
                name="curr_one_current_topic",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_topic_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(display_order__gte=1),
                name="curr_topic_order_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.subject.name}: {self.name}"

    def clean(self) -> None:
        super().clean()
        if self.domain_id and self.subject_id and self.domain.subject_id != self.subject_id:
            raise ValidationError({"domain": "Domain and topic must belong to the same subject."})


class Concept(VersionedSourceModel):
    topic: Any = models.ForeignKey(Topic, related_name="concepts", on_delete=models.PROTECT)
    code: Any = models.SlugField(max_length=160)
    name: Any = models.CharField(max_length=240)
    description: Any = models.TextField(blank=True)
    learning_objectives: Any = models.JSONField(default=list, blank=True)
    display_order: Any = models.PositiveSmallIntegerField(default=1)
    is_active: Any = models.BooleanField(default=True)

    class Meta:
        ordering = (
            "topic__subject__display_order",
            "topic__display_order",
            "display_order",
            "name",
        )
        constraints = [
            models.UniqueConstraint(
                fields=("topic", "code", "version"),
                name="curr_concept_code_version_unique",
            ),
            models.UniqueConstraint(
                fields=("topic", "code"),
                condition=Q(is_current=True),
                name="curr_one_current_concept",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_concept_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(display_order__gte=1),
                name="curr_concept_order_positive",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    @property
    def subject(self) -> Subject:
        return self.topic.subject

    def clean(self) -> None:
        super().clean()
        if not isinstance(self.learning_objectives, list):
            raise ValidationError({"learning_objectives": "Must be a JSON list."})


class ConceptEdge(VersionedSourceModel):
    class Relation(models.TextChoices):
        PREREQUISITE = "PREREQUISITE", "Prerequisite"
        RELATED = "RELATED", "Related"
        PART_OF = "PART_OF", "Part of"

    from_concept: Any = models.ForeignKey(
        Concept,
        related_name="outgoing_edges",
        on_delete=models.CASCADE,
    )
    to_concept: Any = models.ForeignKey(
        Concept,
        related_name="incoming_edges",
        on_delete=models.CASCADE,
    )
    relation: Any = models.CharField(
        max_length=24,
        choices=Relation.choices,
        default=Relation.PREREQUISITE,
    )
    strength: Any = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=Decimal("1.00"),
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("1"))],
    )

    class Meta:
        ordering = ("from_concept__code", "to_concept__code")
        constraints = [
            models.UniqueConstraint(
                fields=("from_concept", "to_concept", "relation", "version"),
                name="curr_concept_edge_version_unique",
            ),
            models.CheckConstraint(
                condition=~Q(from_concept=models.F("to_concept")),
                name="curr_concept_edge_not_self",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_concept_edge_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(strength__gte=0) & Q(strength__lte=1),
                name="curr_concept_edge_strength_range",
            ),
            models.CheckConstraint(
                condition=Q(relation__in=("PREREQUISITE", "RELATED", "PART_OF")),
                name="curr_concept_edge_relation_valid",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.from_concept} -> {self.to_concept} ({self.relation})"

    def clean(self) -> None:
        super().clean()
        if self.from_concept_id == self.to_concept_id:
            raise ValidationError("A concept cannot have an edge to itself.")


class WeightageProfile(GovernedCurriculumConfiguration):
    CURRENT_SCOPE_FIELDS = ("blueprint_id", "code")

    class Provenance(models.TextChoices):
        OFFICIAL = "OFFICIAL", "Official"
        EDITORIAL = "EDITORIAL", "Editorial estimate"
        INTERNAL = "INTERNAL", "Internal model"

    class Confidence(models.TextChoices):
        LOW = "LOW", "Low confidence"
        MEDIUM = "MEDIUM", "Medium confidence"
        HIGH = "HIGH", "High confidence"

    blueprint: Any = models.ForeignKey(
        ExamBlueprint,
        related_name="weightage_profiles",
        on_delete=models.CASCADE,
    )
    code: Any = models.SlugField(max_length=120)
    name: Any = models.CharField(max_length=240)
    provenance: Any = models.CharField(
        max_length=16,
        choices=Provenance.choices,
        default=Provenance.INTERNAL,
    )
    is_official: Any = models.BooleanField(default=False)
    confidence: Any = models.CharField(
        max_length=16,
        choices=Confidence.choices,
        default=Confidence.LOW,
    )
    methodology: Any = models.TextField(blank=True)
    disclaimer: Any = models.TextField(blank=True)
    is_published: Any = models.BooleanField(default=False)

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("blueprint__exam_cycle__starts_at", "name", "-version")
        constraints = [
            models.UniqueConstraint(
                fields=("blueprint", "code", "version"),
                name="curr_weight_profile_version_unique",
            ),
            models.UniqueConstraint(
                fields=("blueprint", "code"),
                condition=Q(is_current=True),
                name="curr_one_current_weight_profile",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_weight_profile_version_positive",
            ),
            models.CheckConstraint(
                condition=(
                    Q(provenance="OFFICIAL", is_official=True)
                    | (~Q(provenance="OFFICIAL") & Q(is_official=False))
                ),
                name="curr_weight_profile_official_consistent",
            ),
            models.CheckConstraint(
                condition=Q(provenance__in=("OFFICIAL", "EDITORIAL", "INTERNAL")),
                name="curr_weight_profile_provenance_valid",
            ),
            models.CheckConstraint(
                condition=Q(confidence__in=("LOW", "MEDIUM", "HIGH")),
                name="curr_weight_profile_confidence_valid",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        super().clean()
        official_provenance = self.provenance == self.Provenance.OFFICIAL
        if self.is_official != official_provenance:
            raise ValidationError(
                {"is_official": "Only OFFICIAL provenance may be labelled official."}
            )
        if not self.is_official and not self.disclaimer:
            raise ValidationError(
                {"disclaimer": "Non-official profiles must include a visible disclaimer."}
            )

    @property
    def total_expected_questions(self) -> int:
        return int(self.entries.aggregate(total=Sum("expected_questions"))["total"] or 0)

    @property
    def total_expected_marks(self) -> Decimal:
        return self.entries.aggregate(total=Sum("expected_marks"))["total"] or Decimal("0")

    @property
    def matches_blueprint_total(self) -> bool:
        return self.total_expected_questions == self.blueprint.total_questions

    def validate_entries(self) -> None:
        if not self.matches_blueprint_total:
            raise ValidationError(
                "Expected subject questions must total the blueprint question count."
            )

    def _validate_for_publication(self) -> None:
        list(self.entries.select_for_update().order_by("pk").values_list("pk", flat=True))
        self.validate_entries()


class WeightageEntry(GovernedCurriculumConfiguration):
    PUBLISHED_LOOKUP = "profile__is_published"
    PUBLISHED_ATTRIBUTE_PATH = "profile__is_published"
    CURRENT_SCOPE_FIELDS = ("profile_id", "subject_id")
    HAS_DIRECT_PUBLICATION = False
    PUBLISHED_PARENT_FIELD = "profile"

    profile: Any = models.ForeignKey(
        WeightageProfile, related_name="entries", on_delete=models.CASCADE
    )
    subject: Any = models.ForeignKey(
        Subject,
        related_name="weightage_entries",
        on_delete=models.PROTECT,
    )
    expected_questions: Any = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    expected_marks: Any = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        blank=True,
        editable=False,
    )
    confidence: Any = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=Decimal("0.35"),
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("1"))],
    )
    minimum_coverage_questions: Any = models.PositiveSmallIntegerField(default=1)

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("subject__display_order",)
        constraints = [
            models.UniqueConstraint(
                fields=("profile", "subject", "version"),
                name="curr_weight_entry_version_unique",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_weight_entry_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(expected_questions__gte=1),
                name="curr_weight_entry_questions_positive",
            ),
            models.CheckConstraint(
                condition=Q(expected_marks__gte=0),
                name="curr_weight_entry_marks_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(confidence__gte=0) & Q(confidence__lte=1),
                name="curr_weight_entry_confidence_range",
            ),
            models.CheckConstraint(
                condition=Q(minimum_coverage_questions__lte=models.F("expected_questions")),
                name="curr_weight_entry_coverage_lte_expected",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.profile.name}: {self.subject.name}"

    @property
    def derived_expected_marks(self) -> Decimal:
        marks = (
            Decimal(self.expected_questions) * self.profile.blueprint.scoring_policy.marks_correct
        )
        return marks.quantize(Decimal("0.01"))

    def clean(self) -> None:
        super().clean()
        errors: dict[str, str] = {}
        if self.profile_id and self.subject_id:
            expected_family_id = self.profile.blueprint.exam_cycle.exam_family_id
            if self.subject.exam_family_id != expected_family_id:
                errors["subject"] = "Subject and weightage blueprint must share an exam family."
        if (
            self.minimum_coverage_questions is not None
            and self.expected_questions is not None
            and self.minimum_coverage_questions > self.expected_questions
        ):
            errors["minimum_coverage_questions"] = (
                "Minimum coverage cannot exceed expected questions."
            )
        derived = None
        if self.profile_id and self.expected_questions is not None:
            derived = self.derived_expected_marks
            if self.expected_marks is not None and self.expected_marks != derived:
                errors["expected_marks"] = (
                    "Expected marks must equal expected questions x correct marks."
                )
        if errors:
            raise ValidationError(errors)
        if derived is not None:
            self.expected_marks = derived

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.expected_marks = self.derived_expected_marks
        self.clean()
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = set(update_fields) | {"expected_marks"}
        super().save(*args, **kwargs)


class WeightageEvidenceQuerySet(models.QuerySet):
    """Read access plus guarded inserts for an immutable research ledger."""

    @staticmethod
    def _blocked() -> NoReturn:
        raise ValidationError(WEIGHTAGE_EVIDENCE_APPEND_ONLY_ERROR)

    def update(self, **kwargs: Any) -> int:
        self._blocked()

    def update_or_create(
        self,
        defaults: Any = None,
        create_defaults: Any = None,
        **kwargs: Any,
    ) -> Any:
        self._blocked()

    def bulk_update(
        self,
        objs: Any,
        fields: Any,
        batch_size: int | None = None,
    ) -> int:
        self._blocked()

    def bulk_create(
        self,
        objs: Any,
        batch_size: int | None = None,
        ignore_conflicts: bool = False,
        update_conflicts: bool = False,
        update_fields: Any = None,
        unique_fields: Any = None,
    ) -> list[Any]:
        self._blocked()

    def delete(self) -> tuple[int, dict[str, int]]:
        self._blocked()


WeightageEvidenceManager: Any = models.Manager.from_queryset(WeightageEvidenceQuerySet)


class WeightageEvidenceSource(UUIDTimeStampedModel):
    """Versioned source record used to audit a planning profile, never question content."""

    class ClaimScope(models.TextChoices):
        FORMAT_ONLY = "FORMAT_ONLY", "Exam format only"
        SUBJECT_WEIGHTAGE = "SUBJECT_WEIGHTAGE", "Subject-weightage estimate"

    class ProvenanceTier(models.TextChoices):
        OFFICIAL_CURRENT = "OFFICIAL_CURRENT", "Current official primary source"
        OFFICIAL_HISTORICAL = "OFFICIAL_HISTORICAL", "Historical official primary source"
        SECONDARY_PUBLISHER = "SECONDARY_PUBLISHER", "Secondary publisher estimate"
        RECALL_DERIVED = "RECALL_DERIVED", "Recall-derived secondary evidence"
        INTERNAL_ANALYSIS = "INTERNAL_ANALYSIS", "Internal analysis"

    class Confidence(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"

    class UseStatus(models.TextChoices):
        FORMAT_ONLY = "FORMAT_ONLY", "Format evidence only"
        INCLUDED = "INCLUDED", "Eligible for planning synthesis"
        EXCLUDED_INCOMPATIBLE_TOTAL = (
            "EXCLUDED_INCOMPATIBLE_TOTAL",
            "Excluded: incompatible question total",
        )
        EXCLUDED_METHOD_LIMITATION = (
            "EXCLUDED_METHOD_LIMITATION",
            "Excluded: methodology limitation",
        )
        EXCLUDED_RECALL = "EXCLUDED_RECALL", "Excluded: recall-derived"
        REVIEW_REQUIRED = "REVIEW_REQUIRED", "Review required"

    objects: Any = WeightageEvidenceManager()

    profile: Any = models.ForeignKey(
        WeightageProfile,
        on_delete=models.PROTECT,
        related_name="evidence_sources",
    )
    source_key: Any = models.SlugField(max_length=160)
    version: Any = models.PositiveSmallIntegerField(default=1)
    supersedes: Any = models.ForeignKey(
        "self",
        blank=True,
        null=True,
        on_delete=models.PROTECT,
        related_name="superseding_versions",
    )
    source_title: Any = models.CharField(max_length=500)
    source_url: Any = models.URLField(max_length=1000)
    source_published_on: Any = models.DateField(blank=True, null=True)
    accessed_on: Any = models.DateField()
    observation_year_start: Any = models.PositiveSmallIntegerField(blank=True, null=True)
    observation_year_end: Any = models.PositiveSmallIntegerField(blank=True, null=True)
    methodology: Any = models.TextField()
    declared_question_total: Any = models.PositiveSmallIntegerField(blank=True, null=True)
    claim_scope: Any = models.CharField(max_length=24, choices=ClaimScope.choices)
    provenance_tier: Any = models.CharField(max_length=32, choices=ProvenanceTier.choices)
    is_official_source: Any = models.BooleanField(default=False)
    confidence: Any = models.CharField(
        max_length=16,
        choices=Confidence.choices,
        default=Confidence.LOW,
    )
    use_status: Any = models.CharField(max_length=40, choices=UseStatus.choices)
    exclusion_reason: Any = models.TextField(blank=True)
    reviewer: Any = models.CharField(max_length=240)
    notes: Any = models.TextField(blank=True)
    evidence_fingerprint: Any = models.CharField(max_length=64, editable=False)

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("profile", "source_key", "version")
        constraints = [
            models.UniqueConstraint(
                fields=("profile", "source_key", "version"),
                name="curr_weight_ev_source_key_ver_unique",
            ),
            models.UniqueConstraint(
                fields=("profile", "evidence_fingerprint"),
                name="curr_weight_ev_source_profile_fp_unique",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="curr_weight_ev_source_ver_positive",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        provenance_tier__in=("OFFICIAL_CURRENT", "OFFICIAL_HISTORICAL"),
                        is_official_source=True,
                    )
                    | (
                        ~Q(
                            provenance_tier__in=(
                                "OFFICIAL_CURRENT",
                                "OFFICIAL_HISTORICAL",
                            )
                        )
                        & Q(is_official_source=False)
                    )
                ),
                name="curr_weight_ev_official_tier_consistent",
            ),
            models.CheckConstraint(
                condition=(
                    Q(observation_year_start__isnull=True, observation_year_end__isnull=True)
                    | Q(
                        observation_year_start__isnull=False,
                        observation_year_end__isnull=False,
                        observation_year_end__gte=models.F("observation_year_start"),
                    )
                ),
                name="curr_weight_ev_observation_years_valid",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.source_title} v{self.version}"

    @property
    def is_blueprint_total_compatible(self) -> bool:
        return (
            self.declared_question_total is not None
            and self.declared_question_total == self.profile.blueprint.total_questions
        )

    @property
    def can_inform_planning(self) -> bool:
        return (
            self.claim_scope == self.ClaimScope.SUBJECT_WEIGHTAGE
            and self.use_status == self.UseStatus.INCLUDED
            and self.is_blueprint_total_compatible
        )

    def fingerprint_payload(self) -> dict[str, Any]:
        return {
            "exam_family_code": self.profile.blueprint.exam_cycle.exam_family.code,
            "exam_family_version": self.profile.blueprint.exam_cycle.exam_family.version,
            "exam_cycle_code": self.profile.blueprint.exam_cycle.code,
            "exam_cycle_version": self.profile.blueprint.exam_cycle.version,
            "blueprint_code": self.profile.blueprint.code,
            "blueprint_version": self.profile.blueprint.version,
            "profile_code": self.profile.code,
            "profile_version": self.profile.version,
            "source_key": self.source_key,
            "version": self.version,
            "supersedes_fingerprint": (
                self.supersedes.evidence_fingerprint if self.supersedes_id else None
            ),
            "source_title": self.source_title,
            "source_url": self.source_url,
            "source_published_on": (
                self.source_published_on.isoformat() if self.source_published_on else None
            ),
            "accessed_on": self.accessed_on.isoformat() if self.accessed_on else None,
            "observation_year_start": self.observation_year_start,
            "observation_year_end": self.observation_year_end,
            "methodology": self.methodology,
            "declared_question_total": self.declared_question_total,
            "claim_scope": self.claim_scope,
            "provenance_tier": self.provenance_tier,
            "is_official_source": self.is_official_source,
            "confidence": self.confidence,
            "use_status": self.use_status,
            "exclusion_reason": self.exclusion_reason,
            "reviewer": self.reviewer,
            "notes": self.notes,
        }

    def calculate_fingerprint(self) -> str:
        return _evidence_fingerprint(self.fingerprint_payload())

    def clean(self) -> None:
        super().clean()
        errors: dict[str, str] = {}
        official_tiers = {
            self.ProvenanceTier.OFFICIAL_CURRENT,
            self.ProvenanceTier.OFFICIAL_HISTORICAL,
        }
        if self.is_official_source != (self.provenance_tier in official_tiers):
            errors["is_official_source"] = (
                "Only current or historical primary-source tiers may be labelled official."
            )
        if self.is_official_source:
            host = (urlparse(self.source_url).hostname or "").lower()
            if host not in {
                "natboard.edu.in",
                "www.natboard.edu.in",
                "nbe.edu.in",
                "www.nbe.edu.in",
            }:
                errors["source_url"] = (
                    "Official evidence must point to an NBEMS/NBE-controlled source."
                )
        years_are_partial = (self.observation_year_start is None) != (
            self.observation_year_end is None
        )
        if years_are_partial:
            errors["observation_year_end"] = (
                "Observation start and end years must be recorded together."
            )
        elif (
            self.observation_year_start is not None
            and self.observation_year_end is not None
            and self.observation_year_start > self.observation_year_end
        ):
            errors["observation_year_end"] = "Observation end year cannot precede start year."

        if self.version == 1 and self.supersedes_id:
            errors["supersedes"] = "Version 1 cannot supersede an earlier evidence source."
        elif self.version > 1:
            if not self.supersedes_id:
                errors["supersedes"] = "Later evidence versions must identify what they supersede."
            elif (
                self.supersedes.profile_id != self.profile_id
                or self.supersedes.source_key != self.source_key
                or self.supersedes.version + 1 != self.version
            ):
                errors["supersedes"] = (
                    "A revision must follow the same profile/source key at the next version."
                )

        if self.claim_scope == self.ClaimScope.FORMAT_ONLY:
            if self.use_status != self.UseStatus.FORMAT_ONLY:
                errors["use_status"] = "Format-only evidence must remain format-only."
        elif self.use_status == self.UseStatus.FORMAT_ONLY:
            errors["use_status"] = "Subject-weightage evidence cannot be marked format-only."

        total_is_incompatible = (
            self.declared_question_total is not None
            and self.profile_id
            and self.declared_question_total != self.profile.blueprint.total_questions
        )
        if total_is_incompatible:
            if self.use_status != self.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL:
                errors["use_status"] = (
                    "Evidence based on a different exam total must be excluded as incompatible."
                )
        elif self.use_status == self.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL:
            errors["use_status"] = (
                "The declared total matches this blueprint; use a specific non-total exclusion."
            )

        if self.provenance_tier == self.ProvenanceTier.RECALL_DERIVED:
            if self.use_status != self.UseStatus.EXCLUDED_RECALL:
                errors["use_status"] = "Recall-derived evidence must be excluded from planning."
            if self.is_official_source:
                errors["is_official_source"] = "Recall-derived evidence cannot be official."

        if self.use_status == self.UseStatus.INCLUDED:
            if self.claim_scope != self.ClaimScope.SUBJECT_WEIGHTAGE:
                errors["claim_scope"] = "Only subject-weightage evidence can inform planning."
            if self.declared_question_total is None:
                errors["declared_question_total"] = (
                    "Planning evidence requires a declared source question total."
                )
        elif self.use_status not in {self.UseStatus.FORMAT_ONLY, self.UseStatus.REVIEW_REQUIRED}:
            if not self.exclusion_reason.strip():
                errors["exclusion_reason"] = "Excluded evidence requires a specific reason."

        if self.evidence_fingerprint and self.evidence_fingerprint != self.calculate_fingerprint():
            errors["evidence_fingerprint"] = "Evidence fingerprint does not match source metadata."
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and type(self)._base_manager.filter(pk=self.pk).exists():
            raise ValidationError(WEIGHTAGE_EVIDENCE_APPEND_ONLY_ERROR)
        self.evidence_fingerprint = self.calculate_fingerprint()
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError(WEIGHTAGE_EVIDENCE_APPEND_ONLY_ERROR)


class WeightageEvidenceObservation(UUIDTimeStampedModel):
    """Normalized subject value transcribed from one immutable evidence-source version."""

    class SubjectScope(models.TextChoices):
        EXACT_SUBJECT = "EXACT_SUBJECT", "Exact subject"
        GROUPED_SUBJECTS = "GROUPED_SUBJECTS", "Subject grouped with allied disciplines"
        OVERLAPPING_CATEGORY = "OVERLAPPING_CATEGORY", "Overlapping category"

    objects: Any = WeightageEvidenceManager()

    source: Any = models.ForeignKey(
        WeightageEvidenceSource,
        on_delete=models.PROTECT,
        related_name="observations",
    )
    subject: Any = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        related_name="weightage_evidence_observations",
    )
    source_subject_label: Any = models.CharField(max_length=300)
    subject_scope: Any = models.CharField(max_length=32, choices=SubjectScope.choices)
    estimated_questions: Any = models.PositiveSmallIntegerField(blank=True, null=True)
    minimum_questions: Any = models.PositiveSmallIntegerField(blank=True, null=True)
    maximum_questions: Any = models.PositiveSmallIntegerField(blank=True, null=True)
    confidence: Any = models.CharField(
        max_length=16,
        choices=WeightageEvidenceSource.Confidence.choices,
        default=WeightageEvidenceSource.Confidence.LOW,
    )
    is_included_in_profile: Any = models.BooleanField(default=False)
    reviewer: Any = models.CharField(max_length=240)
    notes: Any = models.TextField(blank=True)
    evidence_fingerprint: Any = models.CharField(max_length=64, editable=False)

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("source", "subject__display_order", "source_subject_label")
        constraints = [
            models.UniqueConstraint(
                fields=("source", "subject", "source_subject_label"),
                name="curr_weight_ev_observation_unique",
            ),
            models.UniqueConstraint(
                fields=("source", "evidence_fingerprint"),
                name="curr_weight_ev_observation_source_fp_unique",
            ),
            models.CheckConstraint(
                condition=(
                    Q(estimated_questions__isnull=False)
                    | Q(minimum_questions__isnull=False, maximum_questions__isnull=False)
                ),
                name="curr_weight_ev_observation_has_value",
            ),
            models.CheckConstraint(
                condition=(
                    Q(minimum_questions__isnull=True, maximum_questions__isnull=True)
                    | Q(
                        minimum_questions__isnull=False,
                        maximum_questions__isnull=False,
                        maximum_questions__gte=models.F("minimum_questions"),
                    )
                ),
                name="curr_weight_ev_observation_range_valid",
            ),
            models.CheckConstraint(
                condition=(
                    Q(estimated_questions__isnull=True)
                    | Q(minimum_questions__isnull=True)
                    | Q(estimated_questions__gte=models.F("minimum_questions"))
                ),
                name="curr_weight_ev_estimate_gte_min",
            ),
            models.CheckConstraint(
                condition=(
                    Q(estimated_questions__isnull=True)
                    | Q(maximum_questions__isnull=True)
                    | Q(estimated_questions__lte=models.F("maximum_questions"))
                ),
                name="curr_weight_ev_estimate_lte_max",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.source.source_key}: {self.source_subject_label}"

    def fingerprint_payload(self) -> dict[str, Any]:
        return {
            "source_fingerprint": self.source.evidence_fingerprint,
            "subject_code": self.subject.code,
            "subject_version": self.subject.version,
            "source_subject_label": self.source_subject_label,
            "subject_scope": self.subject_scope,
            "estimated_questions": self.estimated_questions,
            "minimum_questions": self.minimum_questions,
            "maximum_questions": self.maximum_questions,
            "confidence": self.confidence,
            "is_included_in_profile": self.is_included_in_profile,
            "reviewer": self.reviewer,
            "notes": self.notes,
        }

    def calculate_fingerprint(self) -> str:
        return _evidence_fingerprint(self.fingerprint_payload())

    def clean(self) -> None:
        super().clean()
        errors: dict[str, str] = {}
        has_complete_range = (
            self.minimum_questions is not None and self.maximum_questions is not None
        )
        if self.estimated_questions is None and not has_complete_range:
            errors["estimated_questions"] = (
                "Record an estimate or a complete minimum/maximum range."
            )
        if (self.minimum_questions is None) != (self.maximum_questions is None):
            errors["maximum_questions"] = "Minimum and maximum must be recorded together."
        elif has_complete_range:
            if self.minimum_questions > self.maximum_questions:
                errors["maximum_questions"] = "Maximum cannot be less than minimum."
            if self.estimated_questions is not None and not (
                self.minimum_questions <= self.estimated_questions <= self.maximum_questions
            ):
                errors["estimated_questions"] = "Estimate must fall within its recorded range."

        if self.source_id and self.subject_id:
            profile = self.source.profile
            profile_family_id = profile.blueprint.exam_cycle.exam_family_id
            if self.subject.exam_family_id != profile_family_id:
                errors["subject"] = "Evidence subject and profile must share an exam family."
            entry = profile.entries.filter(subject_id=self.subject_id).first()
            if entry is None:
                errors["subject"] = "Evidence subjects must belong to the exact target profile."
            elif self.is_included_in_profile:
                if self.subject_scope != self.SubjectScope.EXACT_SUBJECT:
                    errors["subject_scope"] = (
                        "Grouped or overlapping values cannot be included as subject allocations."
                    )
                if (
                    self.estimated_questions is not None
                    and self.estimated_questions != entry.expected_questions
                ):
                    errors["estimated_questions"] = (
                        "Included evidence must reconcile to the target profile entry."
                    )
                if has_complete_range and not (
                    self.minimum_questions <= entry.expected_questions <= self.maximum_questions
                ):
                    errors["minimum_questions"] = (
                        "The included evidence range must contain the target profile entry."
                    )
        if (
            self.source_id
            and self.source.claim_scope == WeightageEvidenceSource.ClaimScope.FORMAT_ONLY
        ):
            errors["source"] = "Format-only sources cannot contain subject-weightage observations."
        if self.source_id and self.is_included_in_profile and not self.source.can_inform_planning:
            errors["is_included_in_profile"] = (
                "An observation can be included only from compatible, planning-eligible evidence."
            )
        if self.evidence_fingerprint and self.evidence_fingerprint != self.calculate_fingerprint():
            errors["evidence_fingerprint"] = (
                "Evidence fingerprint does not match normalized observation metadata."
            )
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and type(self)._base_manager.filter(pk=self.pk).exists():
            raise ValidationError(WEIGHTAGE_EVIDENCE_APPEND_ONLY_ERROR)
        self.evidence_fingerprint = self.calculate_fingerprint()
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError(WEIGHTAGE_EVIDENCE_APPEND_ONLY_ERROR)


class WeightageEvidenceArtifact(UUIDTimeStampedModel):
    """Immutable receipt for the bytes retrieved, or an explicit no-artifact record."""

    objects: Any = WeightageEvidenceManager()

    source: Any = models.OneToOneField(
        WeightageEvidenceSource,
        on_delete=models.PROTECT,
        related_name="retrieved_artifact",
    )
    retrieved_on: Any = models.DateField()
    artifact_sha256: Any = models.CharField(max_length=64, blank=True)
    artifact_byte_size: Any = models.PositiveBigIntegerField(blank=True, null=True)
    artifact_locator: Any = models.CharField(max_length=1000, blank=True)
    artifact_referrer_url: Any = models.URLField(max_length=1000)
    digest_unavailable_reason: Any = models.TextField(blank=True)
    evidence_fingerprint: Any = models.CharField(max_length=64, editable=False)

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("source",)
        constraints = [
            models.UniqueConstraint(
                fields=("source", "evidence_fingerprint"),
                name="curr_weight_ev_artifact_source_fp_unique",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        artifact_sha256="",
                        artifact_byte_size__isnull=True,
                        digest_unavailable_reason__gt="",
                    )
                    | (
                        ~Q(artifact_sha256="")
                        & Q(
                            artifact_byte_size__isnull=False,
                            artifact_locator__gt="",
                            digest_unavailable_reason="",
                        )
                    )
                ),
                name="curr_weight_ev_artifact_digest_state_valid",
            ),
            models.CheckConstraint(
                condition=Q(artifact_byte_size__isnull=True) | Q(artifact_byte_size__gte=1),
                name="curr_weight_ev_artifact_size_positive",
            ),
        ]

    def __str__(self) -> str:
        state = self.artifact_sha256[:12] if self.artifact_sha256 else "digest-unavailable"
        return f"{self.source.source_key}: {state}"

    @property
    def has_verified_digest(self) -> bool:
        return bool(self.artifact_sha256)

    def fingerprint_payload(self) -> dict[str, Any]:
        return {
            "source_fingerprint": self.source.evidence_fingerprint,
            "retrieved_on": self.retrieved_on.isoformat() if self.retrieved_on else None,
            "artifact_sha256": self.artifact_sha256,
            "artifact_byte_size": self.artifact_byte_size,
            "artifact_locator": self.artifact_locator,
            "artifact_referrer_url": self.artifact_referrer_url,
            "digest_unavailable_reason": self.digest_unavailable_reason,
        }

    def calculate_fingerprint(self) -> str:
        return _evidence_fingerprint(self.fingerprint_payload())

    def clean(self) -> None:
        super().clean()
        errors: dict[str, str] = {}
        if self.artifact_sha256:
            is_lower_hex_sha256 = len(self.artifact_sha256) == 64 and all(
                character in "0123456789abcdef" for character in self.artifact_sha256
            )
            if not is_lower_hex_sha256:
                errors["artifact_sha256"] = "Artifact SHA-256 must be 64 lowercase hex characters."
            if not self.artifact_byte_size:
                errors["artifact_byte_size"] = "A verified artifact digest requires a byte size."
            if not self.artifact_locator.strip():
                errors["artifact_locator"] = "A verified artifact requires a durable locator."
            if self.digest_unavailable_reason.strip():
                errors["digest_unavailable_reason"] = (
                    "A verified artifact cannot also claim that its digest is unavailable."
                )
        else:
            if self.artifact_byte_size is not None:
                errors["artifact_byte_size"] = "Byte size requires a verified artifact digest."
            if not self.digest_unavailable_reason.strip():
                errors["digest_unavailable_reason"] = (
                    "State why no verified artifact digest is available."
                )
        if self.evidence_fingerprint and self.evidence_fingerprint != self.calculate_fingerprint():
            errors["evidence_fingerprint"] = "Artifact fingerprint does not match its receipt."
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and type(self)._base_manager.filter(pk=self.pk).exists():
            raise ValidationError(WEIGHTAGE_EVIDENCE_APPEND_ONLY_ERROR)
        self.evidence_fingerprint = self.calculate_fingerprint()
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError(WEIGHTAGE_EVIDENCE_APPEND_ONLY_ERROR)


class WeightageEvidenceGroupMembership(UUIDTimeStampedModel):
    """A local subject covered by a grouped row, without assigning it a split value."""

    class Role(models.TextChoices):
        ANCHOR = "ANCHOR", "Mapped anchor subject"
        ALLIED = "ALLIED", "Allied subject in source label"

    objects: Any = WeightageEvidenceManager()

    observation: Any = models.ForeignKey(
        WeightageEvidenceObservation,
        on_delete=models.PROTECT,
        related_name="subject_memberships",
    )
    subject: Any = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        related_name="grouped_weightage_evidence_memberships",
    )
    role: Any = models.CharField(max_length=16, choices=Role.choices)
    receives_numeric_allocation: Any = models.BooleanField(default=False, editable=False)
    notes: Any = models.TextField(blank=True)
    evidence_fingerprint: Any = models.CharField(max_length=64, editable=False)

    class Meta:
        base_manager_name = "objects"
        default_manager_name = "objects"
        ordering = ("observation", "role", "subject__display_order")
        constraints = [
            models.UniqueConstraint(
                fields=("observation", "subject"),
                name="curr_weight_ev_group_member_unique",
            ),
            models.UniqueConstraint(
                fields=("observation", "evidence_fingerprint"),
                name="curr_weight_ev_group_member_fp_unique",
            ),
            models.CheckConstraint(
                condition=Q(receives_numeric_allocation=False),
                name="curr_weight_ev_group_no_split_value",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.observation}: {self.subject.code} ({self.role})"

    def fingerprint_payload(self) -> dict[str, Any]:
        return {
            "observation_fingerprint": self.observation.evidence_fingerprint,
            "subject_code": self.subject.code,
            "subject_version": self.subject.version,
            "role": self.role,
            "receives_numeric_allocation": self.receives_numeric_allocation,
            "notes": self.notes,
        }

    def calculate_fingerprint(self) -> str:
        return _evidence_fingerprint(self.fingerprint_payload())

    def clean(self) -> None:
        super().clean()
        errors: dict[str, str] = {}
        if (
            self.observation_id
            and self.observation.subject_scope
            != WeightageEvidenceObservation.SubjectScope.GROUPED_SUBJECTS
        ):
            errors["observation"] = "Membership rows are only valid for grouped observations."
        if self.observation_id and self.subject_id:
            profile = self.observation.source.profile
            if not profile.entries.filter(subject_id=self.subject_id).exists():
                errors["subject"] = "Grouped members must be subjects in the exact target profile."
            is_anchor_subject = self.subject_id == self.observation.subject_id
            if is_anchor_subject != (self.role == self.Role.ANCHOR):
                errors["role"] = "Only the observation's mapped subject may be the anchor."
        if self.receives_numeric_allocation:
            errors["receives_numeric_allocation"] = (
                "Grouped membership is discoverability only; split values must not be invented."
            )
        if self.evidence_fingerprint and self.evidence_fingerprint != self.calculate_fingerprint():
            errors["evidence_fingerprint"] = (
                "Group-membership fingerprint does not match its metadata."
            )
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and type(self)._base_manager.filter(pk=self.pk).exists():
            raise ValidationError(WEIGHTAGE_EVIDENCE_APPEND_ONLY_ERROR)
        self.evidence_fingerprint = self.calculate_fingerprint()
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError(WEIGHTAGE_EVIDENCE_APPEND_ONLY_ERROR)
