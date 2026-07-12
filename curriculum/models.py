from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone

from common.models import UUIDTimeStampedModel


class VersionedSourceModel(UUIDTimeStampedModel):
    """Common audit fields for rules and taxonomies that may change over time."""

    version = models.PositiveIntegerField(default=1)
    is_current = models.BooleanField(default=True)
    source_title = models.CharField(max_length=500, blank=True)
    source_url = models.URLField(max_length=1000, blank=True)
    source_published_at = models.DateField(blank=True, null=True)
    source_verified_at = models.DateTimeField(blank=True, null=True)
    source_notes = models.TextField(blank=True)

    class Meta:
        abstract = True


class ExamFamily(VersionedSourceModel):
    code = models.SlugField(max_length=64)
    name = models.CharField(max_length=160)
    governing_body = models.CharField(max_length=160, blank=True)
    description = models.TextField(blank=True)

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


class ScoringPolicy(VersionedSourceModel):
    exam_family = models.ForeignKey(
        ExamFamily,
        related_name="scoring_policies",
        on_delete=models.PROTECT,
    )
    code = models.SlugField(max_length=80)
    name = models.CharField(max_length=160)
    marks_correct = models.DecimalField(max_digits=6, decimal_places=2)
    marks_incorrect = models.DecimalField(max_digits=6, decimal_places=2)
    marks_unanswered = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0"))
    is_published = models.BooleanField(default=False)

    class Meta:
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


class ExamCycle(VersionedSourceModel):
    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        POSTPONED = "POSTPONED", "Postponed"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    exam_family = models.ForeignKey(ExamFamily, related_name="cycles", on_delete=models.PROTECT)
    code = models.SlugField(max_length=80)
    name = models.CharField(max_length=160)
    starts_at = models.DateTimeField(db_index=True)
    ends_at = models.DateTimeField(blank=True, null=True)
    is_single_shift = models.BooleanField(default=False)
    eligibility_summary = models.TextField(blank=True)
    internship_completion_cutoff = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.SCHEDULED)
    is_published = models.BooleanField(default=False)

    class Meta:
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


class ExamBlueprint(VersionedSourceModel):
    exam_cycle = models.ForeignKey(ExamCycle, related_name="blueprints", on_delete=models.PROTECT)
    scoring_policy = models.ForeignKey(
        ScoringPolicy,
        related_name="blueprints",
        on_delete=models.PROTECT,
    )
    code = models.SlugField(max_length=100)
    name = models.CharField(max_length=200)
    total_questions = models.PositiveSmallIntegerField()
    duration_minutes = models.PositiveSmallIntegerField()
    delivery_language = models.CharField(max_length=80, default="English")
    options_per_question = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(2), MaxValueValidator(10)],
    )
    syllabus_basis = models.TextField(blank=True)
    section_count_may_vary = models.BooleanField(default=False)
    format_caveat = models.TextField(blank=True)
    is_published = models.BooleanField(default=False)

    class Meta:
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


class BlueprintSection(VersionedSourceModel):
    blueprint = models.ForeignKey(ExamBlueprint, related_name="sections", on_delete=models.CASCADE)
    code = models.SlugField(max_length=40)
    name = models.CharField(max_length=120)
    position = models.PositiveSmallIntegerField()
    question_count = models.PositiveSmallIntegerField()
    duration_minutes = models.PositiveSmallIntegerField()
    is_time_locked = models.BooleanField(default=True)

    class Meta:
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
    exam_family = models.ForeignKey(ExamFamily, related_name="subjects", on_delete=models.PROTECT)
    code = models.SlugField(max_length=80)
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    display_order = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)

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


class Topic(VersionedSourceModel):
    subject = models.ForeignKey(Subject, related_name="topics", on_delete=models.PROTECT)
    code = models.SlugField(max_length=120)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    display_order = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)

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


class Concept(VersionedSourceModel):
    topic = models.ForeignKey(Topic, related_name="concepts", on_delete=models.PROTECT)
    code = models.SlugField(max_length=160)
    name = models.CharField(max_length=240)
    description = models.TextField(blank=True)
    learning_objectives = models.JSONField(default=list, blank=True)
    display_order = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)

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

    from_concept = models.ForeignKey(
        Concept,
        related_name="outgoing_edges",
        on_delete=models.CASCADE,
    )
    to_concept = models.ForeignKey(
        Concept,
        related_name="incoming_edges",
        on_delete=models.CASCADE,
    )
    relation = models.CharField(
        max_length=24,
        choices=Relation.choices,
        default=Relation.PREREQUISITE,
    )
    strength = models.DecimalField(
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


class WeightageProfile(VersionedSourceModel):
    class Provenance(models.TextChoices):
        OFFICIAL = "OFFICIAL", "Official"
        EDITORIAL = "EDITORIAL", "Editorial estimate"
        INTERNAL = "INTERNAL", "Internal model"

    class Confidence(models.TextChoices):
        LOW = "LOW", "Low confidence"
        MEDIUM = "MEDIUM", "Medium confidence"
        HIGH = "HIGH", "High confidence"

    blueprint = models.ForeignKey(
        ExamBlueprint,
        related_name="weightage_profiles",
        on_delete=models.CASCADE,
    )
    code = models.SlugField(max_length=120)
    name = models.CharField(max_length=240)
    provenance = models.CharField(
        max_length=16,
        choices=Provenance.choices,
        default=Provenance.INTERNAL,
    )
    is_official = models.BooleanField(default=False)
    confidence = models.CharField(
        max_length=16,
        choices=Confidence.choices,
        default=Confidence.LOW,
    )
    methodology = models.TextField(blank=True)
    disclaimer = models.TextField(blank=True)
    is_published = models.BooleanField(default=False)

    class Meta:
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


class WeightageEntry(VersionedSourceModel):
    profile = models.ForeignKey(WeightageProfile, related_name="entries", on_delete=models.CASCADE)
    subject = models.ForeignKey(
        Subject,
        related_name="weightage_entries",
        on_delete=models.PROTECT,
    )
    expected_questions = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    expected_marks = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        blank=True,
        editable=False,
    )
    confidence = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=Decimal("0.35"),
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("1"))],
    )
    minimum_coverage_questions = models.PositiveSmallIntegerField(default=1)

    class Meta:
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
