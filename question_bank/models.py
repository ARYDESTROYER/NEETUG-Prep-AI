from __future__ import annotations

import hashlib
import re
import unicodedata
from typing import Any

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from common.models import UUIDTimeStampedModel


def normalize_stem(value: str) -> str:
    """Return a stable, comparison-friendly form without storing learner content."""

    normalized = unicodedata.normalize("NFKC", value).casefold()
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def stem_fingerprint(value: str) -> str:
    return hashlib.sha256(normalize_stem(value).encode("utf-8")).hexdigest()


class ReviewStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"


class ContentSource(UUIDTimeStampedModel):
    IMMUTABLE_WHEN_PUBLISHED_FIELDS = (
        "external_id",
        "title",
        "source_type",
        "provenance",
        "citation",
        "url",
        "publisher",
        "publication_year",
        "license_name",
        "license_url",
        "rights_holder",
        "rights_notes",
    )

    class SourceType(models.TextChoices):
        GUIDELINE = "GUIDELINE", "Clinical guideline"
        TEXTBOOK = "TEXTBOOK", "Textbook"
        JOURNAL = "JOURNAL", "Journal article"
        GOVERNMENT = "GOVERNMENT", "Government publication"
        EDUCATIONAL = "EDUCATIONAL", "Educational resource"
        INTERNAL = "INTERNAL", "Internal original content"
        OTHER = "OTHER", "Other"

    class Provenance(models.TextChoices):
        ORIGINAL = "ORIGINAL", "Original"
        LICENSED = "LICENSED", "Licensed"
        OPEN_LICENSE = "OPEN_LICENSE", "Openly licensed"
        PUBLIC_DOMAIN = "PUBLIC_DOMAIN", "Public domain"
        SYNTHETIC_DEVELOPMENT = (
            "SYNTHETIC_DEVELOPMENT",
            "AI/synthetic development-only draft",
        )
        UNVERIFIED = "UNVERIFIED", "Unverified"
        RECALLED_EXAM = "RECALLED_EXAM", "Prohibited recalled examination content"

    class RightsStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        EXPIRED = "EXPIRED", "Expired"

    external_id: Any = models.CharField(max_length=120, unique=True)
    title: Any = models.CharField(max_length=500)
    source_type: Any = models.CharField(
        max_length=24,
        choices=SourceType.choices,
        default=SourceType.OTHER,
    )
    provenance: Any = models.CharField(
        max_length=32,
        choices=Provenance.choices,
        default=Provenance.UNVERIFIED,
    )
    citation: Any = models.TextField()
    url: Any = models.URLField(max_length=1000, blank=True)
    publisher: Any = models.CharField(max_length=255, blank=True)
    publication_year: Any = models.PositiveSmallIntegerField(null=True, blank=True)
    license_name: Any = models.CharField(max_length=255, blank=True)
    license_url: Any = models.URLField(max_length=1000, blank=True)
    rights_holder: Any = models.CharField(max_length=255, blank=True)
    rights_notes: Any = models.TextField(blank=True)
    rights_status: Any = models.CharField(
        max_length=16,
        choices=RightsStatus.choices,
        default=RightsStatus.PENDING,
    )
    approval_status: Any = models.CharField(
        max_length=16,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING,
    )
    reviewed_by: Any = models.CharField(max_length=255, blank=True)
    reviewed_at: Any = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("title", "external_id")
        indexes = [
            models.Index(fields=("approval_status", "rights_status")),
            models.Index(fields=("provenance",)),
        ]

    def __str__(self) -> str:
        return self.title

    def save(self, *args: Any, **kwargs: Any) -> None:
        if (
            self.pk
            and self.item_versions.filter(status__in=ItemVersion.LOCKED_CONTENT_STATUSES).exists()
        ):
            original = type(self).objects.get(pk=self.pk)
            changed = [
                field
                for field in self.IMMUTABLE_WHEN_PUBLISHED_FIELDS
                if getattr(original, field) != getattr(self, field)
            ]
            if changed:
                raise ValidationError(
                    "A source cited by published content is immutable; create a new source "
                    f"record. Changed fields: {', '.join(changed)}"
                )
        super().save(*args, **kwargs)

    @property
    def is_approved_for_use(self) -> bool:
        return (
            self.approval_status == ReviewStatus.APPROVED
            and self.rights_status == self.RightsStatus.APPROVED
            and bool(self.reviewed_by.strip())
            and self.reviewed_at is not None
            and self.provenance
            in {
                self.Provenance.ORIGINAL,
                self.Provenance.LICENSED,
                self.Provenance.OPEN_LICENSE,
                self.Provenance.PUBLIC_DOMAIN,
            }
        )


class LearningResourceQuerySet(models.QuerySet):
    def operational(self):
        allowed_provenance = (
            ContentSource.Provenance.ORIGINAL,
            ContentSource.Provenance.LICENSED,
            ContentSource.Provenance.OPEN_LICENSE,
            ContentSource.Provenance.PUBLIC_DOMAIN,
        )
        return (
            self.filter(
                external_id__isnull=False,
                is_current=True,
                is_active=True,
                approval_status=ReviewStatus.APPROVED,
                reviewed_at__isnull=False,
                source__approval_status=ReviewStatus.APPROVED,
                source__rights_status=ContentSource.RightsStatus.APPROVED,
                source__reviewed_at__isnull=False,
                source__provenance__in=allowed_provenance,
            )
            .exclude(reviewed_by="")
            .exclude(source__reviewed_by="")
        )


class LearningResource(UUIDTimeStampedModel):
    class ResourceType(models.TextChoices):
        ARTICLE = "ARTICLE", "Article"
        VIDEO = "VIDEO", "Video"
        GUIDELINE = "GUIDELINE", "Guideline"
        MICRO_LESSON = "MICRO_LESSON", "Micro-lesson"
        TEXTBOOK_SECTION = "TEXTBOOK_SECTION", "Textbook section"
        OTHER = "OTHER", "Other"

    IMMUTABLE_FIELDS = (
        "external_id",
        "version_number",
        "title",
        "resource_type",
        "source_id",
        "url",
        "summary",
        "estimated_minutes",
        "content_hash",
    )

    external_id: Any = models.CharField(max_length=120, null=True, blank=True)
    version_number: Any = models.PositiveIntegerField(default=1)
    is_current: Any = models.BooleanField(default=True)
    title: Any = models.CharField(max_length=500)
    resource_type: Any = models.CharField(
        max_length=24,
        choices=ResourceType.choices,
        default=ResourceType.OTHER,
    )
    source: Any = models.ForeignKey(
        ContentSource,
        on_delete=models.PROTECT,
        related_name="learning_resources",
    )
    concepts: Any = models.ManyToManyField("curriculum.Concept", related_name="learning_resources")
    url: Any = models.URLField(max_length=1000, blank=True)
    summary: Any = models.TextField()
    estimated_minutes: Any = models.PositiveSmallIntegerField(default=5)
    approval_status: Any = models.CharField(
        max_length=16,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING,
    )
    reviewed_by: Any = models.CharField(max_length=255, blank=True)
    reviewed_at: Any = models.DateTimeField(null=True, blank=True)
    content_hash: Any = models.CharField(max_length=64, editable=False, blank=True)
    is_active: Any = models.BooleanField(default=True)

    objects = LearningResourceQuerySet.as_manager()

    class Meta:
        ordering = ("title",)
        constraints = [
            models.CheckConstraint(
                condition=Q(estimated_minutes__gte=1),
                name="qb_resource_estimated_minutes_positive",
            ),
            models.UniqueConstraint(
                fields=("external_id", "version_number"),
                condition=Q(external_id__isnull=False),
                name="qb_resource_external_version_unique",
            ),
            models.UniqueConstraint(
                fields=("external_id",),
                condition=Q(external_id__isnull=False, is_current=True),
                name="qb_one_current_resource_version",
            ),
        ]

    def __str__(self) -> str:
        return self.title

    @property
    def is_approved_for_use(self) -> bool:
        return (
            self.external_id is not None
            and self.is_current
            and self.is_active
            and self.approval_status == ReviewStatus.APPROVED
            and bool(self.reviewed_by.strip())
            and self.reviewed_at is not None
            and self.source.is_approved_for_use
        )

    def save(self, *args: Any, **kwargs: Any) -> None:
        canonical = "\n".join(
            (
                self.external_id or "",
                str(self.version_number),
                self.title,
                self.resource_type,
                str(self.source_id or ""),
                self.url,
                self.summary,
                str(self.estimated_minutes),
            )
        )
        self.content_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        if self.pk:
            original = type(self).objects.filter(pk=self.pk).first()
            if original and original.approval_status == ReviewStatus.APPROVED:
                changed = [
                    field
                    for field in self.IMMUTABLE_FIELDS
                    if getattr(original, field) != getattr(self, field)
                ]
                if changed:
                    raise ValidationError(
                        "Approved learning-resource content is immutable; create a new version."
                    )
        super().save(*args, **kwargs)


class Item(UUIDTimeStampedModel):
    class ItemType(models.TextChoices):
        SINGLE_BEST_ANSWER = "SBA", "Single best answer"

    external_id: Any = models.CharField(max_length=120, unique=True)
    title: Any = models.CharField(max_length=500, blank=True)
    item_type: Any = models.CharField(
        max_length=16,
        choices=ItemType.choices,
        default=ItemType.SINGLE_BEST_ANSWER,
    )
    development_only: Any = models.BooleanField(default=False)
    development_label: Any = models.CharField(max_length=255, blank=True)
    is_active: Any = models.BooleanField(default=True)

    class Meta:
        ordering = ("external_id",)
        indexes = [models.Index(fields=("is_active", "development_only"))]

    def __str__(self) -> str:
        return self.external_id

    @property
    def latest_version(self) -> ItemVersion | None:
        return self.versions.order_by("-version_number").first()


class ItemVersionQuerySet(models.QuerySet):
    def operational(self) -> ItemVersionQuerySet:
        """The only item pool assessment assembly is allowed to consume."""

        allowed_provenance = (
            ContentSource.Provenance.ORIGINAL,
            ContentSource.Provenance.LICENSED,
            ContentSource.Provenance.OPEN_LICENSE,
            ContentSource.Provenance.PUBLIC_DOMAIN,
        )
        return self.filter(
            status=ItemVersion.Status.OPERATIONAL,
            is_current=True,
            item__is_active=True,
            item__development_only=False,
            source__approval_status=ReviewStatus.APPROVED,
            source__rights_status=ContentSource.RightsStatus.APPROVED,
            source__provenance__in=allowed_provenance,
            source__reviewed_at__isnull=False,
            medical_review_status=ReviewStatus.APPROVED,
            medical_reviewed_at__isnull=False,
            item_writing_review_status=ReviewStatus.APPROVED,
            item_writing_reviewed_at__isnull=False,
            source_review_status=ReviewStatus.APPROVED,
            source_reviewed_at__isnull=False,
            rights_review_status=ReviewStatus.APPROVED,
            rights_reviewed_at__isnull=False,
        ).exclude(
            Q(source__reviewed_by="")
            | Q(medical_reviewer="")
            | Q(item_writing_reviewer="")
            | Q(source_reviewer="")
            | Q(rights_reviewer="")
        )


ItemVersionManager: Any = models.Manager.from_queryset(ItemVersionQuerySet)


class ItemVersion(UUIDTimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        MEDICAL_REVIEW = "MEDICAL_REVIEW", "Medical review"
        FIELD_TEST = "FIELD_TEST", "Field test"
        OPERATIONAL = "OPERATIONAL", "Operational"
        RETIRED = "RETIRED", "Retired"
        QUARANTINED = "QUARANTINED", "Quarantined"

    LOCKED_CONTENT_STATUSES = {
        Status.FIELD_TEST,
        Status.OPERATIONAL,
        Status.RETIRED,
        Status.QUARANTINED,
    }
    IMMUTABLE_CONTENT_FIELDS = (
        "item_id",
        "version_number",
        "stem",
        "explanation",
        "source_id",
        "source_citation",
        "difficulty",
        "estimated_seconds",
        "rights_holder",
        "license_name",
        "license_url",
        "rights_notes",
        "content_hash",
        "medical_review_status",
        "medical_reviewer",
        "medical_reviewed_at",
        "item_writing_review_status",
        "item_writing_reviewer",
        "item_writing_reviewed_at",
        "source_review_status",
        "source_reviewer",
        "source_reviewed_at",
        "rights_review_status",
        "rights_reviewer",
        "rights_reviewed_at",
    )

    item: Any = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="versions")
    version_number: Any = models.PositiveIntegerField()
    status: Any = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)
    is_current: Any = models.BooleanField(
        default=False,
        help_text="Serving pointer. Draft revisions remain false until separately promoted.",
    )
    stem: Any = models.TextField()
    stem_fingerprint: Any = models.CharField(max_length=64, db_index=True, editable=False)
    explanation: Any = models.TextField()
    source: Any = models.ForeignKey(
        ContentSource,
        on_delete=models.PROTECT,
        related_name="item_versions",
    )
    source_citation: Any = models.TextField()
    difficulty: Any = models.DecimalField(max_digits=4, decimal_places=3, default=0.5)
    estimated_seconds: Any = models.PositiveSmallIntegerField(default=60)
    content_hash: Any = models.CharField(max_length=64, db_index=True, blank=True, editable=False)

    rights_holder: Any = models.CharField(max_length=255)
    license_name: Any = models.CharField(max_length=255)
    license_url: Any = models.URLField(max_length=1000, blank=True)
    rights_notes: Any = models.TextField(blank=True)

    medical_review_status: Any = models.CharField(
        max_length=16,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING,
    )
    medical_reviewer: Any = models.CharField(max_length=255, blank=True)
    medical_reviewed_at: Any = models.DateTimeField(null=True, blank=True)
    item_writing_review_status: Any = models.CharField(
        max_length=16,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING,
    )
    item_writing_reviewer: Any = models.CharField(max_length=255, blank=True)
    item_writing_reviewed_at: Any = models.DateTimeField(null=True, blank=True)
    source_review_status: Any = models.CharField(
        max_length=16,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING,
    )
    source_reviewer: Any = models.CharField(max_length=255, blank=True)
    source_reviewed_at: Any = models.DateTimeField(null=True, blank=True)
    rights_review_status: Any = models.CharField(
        max_length=16,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING,
    )
    rights_reviewer: Any = models.CharField(max_length=255, blank=True)
    rights_reviewed_at: Any = models.DateTimeField(null=True, blank=True)

    objects: Any = ItemVersionManager()

    class Meta:
        ordering = ("item__external_id", "version_number")
        constraints = [
            models.UniqueConstraint(
                fields=("item", "version_number"),
                name="qb_item_version_number_unique",
            ),
            models.UniqueConstraint(
                fields=("item",),
                condition=Q(is_current=True),
                name="qb_one_current_version_per_item",
            ),
            models.CheckConstraint(
                condition=Q(version_number__gte=1),
                name="qb_version_number_positive",
            ),
            models.CheckConstraint(
                condition=Q(difficulty__gte=0) & Q(difficulty__lte=1),
                name="qb_difficulty_between_zero_one",
            ),
            models.CheckConstraint(
                condition=Q(estimated_seconds__gte=1),
                name="qb_estimated_seconds_positive",
            ),
            models.CheckConstraint(
                condition=(Q(status="OPERATIONAL", is_current=True))
                | (~Q(status="OPERATIONAL") & Q(is_current=False)),
                name="qb_operational_current_coherent",
            ),
        ]
        indexes = [
            models.Index(fields=("status", "is_current")),
            models.Index(fields=("medical_review_status", "item_writing_review_status")),
        ]

    def __str__(self) -> str:
        return f"{self.item.external_id} v{self.version_number}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        allow_operational_transition = kwargs.pop("_allow_operational_transition", False)
        self.stem_fingerprint = stem_fingerprint(self.stem)
        original = None
        if self.pk:
            original = type(self).objects.filter(pk=self.pk).first()
            if original and original.status in self.LOCKED_CONTENT_STATUSES:
                changed = [
                    field
                    for field in self.IMMUTABLE_CONTENT_FIELDS
                    if getattr(original, field) != getattr(self, field)
                ]
                if changed:
                    raise ValidationError(
                        {
                            "item_version": (
                                "Published item content is immutable; create a new version. "
                                f"Changed fields: {', '.join(changed)}"
                            )
                        }
                    )
        if (
            self.status == self.Status.OPERATIONAL
            and (original is None or original.status != self.Status.OPERATIONAL)
            and not allow_operational_transition
        ):
            raise ValidationError(
                "Use the gated promote_to_operational service to publish an item version."
            )
        super().save(*args, **kwargs)

    @property
    def content_is_locked(self) -> bool:
        return self.status in self.LOCKED_CONTENT_STATUSES


class ItemOption(UUIDTimeStampedModel):
    version: Any = models.ForeignKey(ItemVersion, on_delete=models.CASCADE, related_name="options")
    position: Any = models.PositiveSmallIntegerField()
    label: Any = models.CharField(max_length=1)
    text: Any = models.TextField()
    is_correct: Any = models.BooleanField(default=False)
    rationale: Any = models.TextField(blank=True)

    class Meta:
        ordering = ("position",)
        constraints = [
            models.UniqueConstraint(
                fields=("version", "position"),
                name="qb_option_position_unique_per_version",
            ),
            models.UniqueConstraint(
                fields=("version", "label"),
                name="qb_option_label_unique_per_version",
            ),
            models.CheckConstraint(
                condition=Q(position__gte=1) & Q(position__lte=4),
                name="qb_option_position_one_to_four",
            ),
            models.CheckConstraint(
                condition=Q(label__in=("A", "B", "C", "D")),
                name="qb_option_label_a_to_d",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.version}: {self.label}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.label = self.label.strip().upper()
        self.text = self.text.strip()
        if (
            self.version_id
            and ItemVersion.objects.filter(
                pk=self.version_id,
                status__in=ItemVersion.LOCKED_CONTENT_STATUSES,
            ).exists()
        ):
            raise ValidationError("Options on a published item version are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        if ItemVersion.objects.filter(
            pk=self.version_id,
            status__in=ItemVersion.LOCKED_CONTENT_STATUSES,
        ).exists():
            raise ValidationError("Options on a published item version are immutable.")
        return super().delete(*args, **kwargs)


class ItemConcept(UUIDTimeStampedModel):
    class Role(models.TextChoices):
        PRIMARY = "PRIMARY", "Primary"
        SECONDARY = "SECONDARY", "Secondary"

    version: Any = models.ForeignKey(
        ItemVersion,
        on_delete=models.CASCADE,
        related_name="concept_links",
    )
    concept: Any = models.ForeignKey(
        "curriculum.Concept",
        on_delete=models.PROTECT,
        related_name="item_links",
    )
    role: Any = models.CharField(max_length=16, choices=Role.choices)
    weight: Any = models.DecimalField(max_digits=4, decimal_places=3, default=1)

    class Meta:
        ordering = ("role", "concept__code")
        constraints = [
            models.UniqueConstraint(
                fields=("version", "concept"),
                name="qb_concept_unique_per_version",
            ),
            models.UniqueConstraint(
                fields=("version",),
                condition=Q(role="PRIMARY"),
                name="qb_one_primary_concept_per_version",
            ),
            models.CheckConstraint(
                condition=Q(weight__gt=0) & Q(weight__lte=1),
                name="qb_concept_weight_between_zero_one",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.version}: {self.concept.code} ({self.role})"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if (
            self.version_id
            and ItemVersion.objects.filter(
                pk=self.version_id,
                status__in=ItemVersion.LOCKED_CONTENT_STATUSES,
            ).exists()
        ):
            raise ValidationError("Concept mappings on a published item version are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        if ItemVersion.objects.filter(
            pk=self.version_id,
            status__in=ItemVersion.LOCKED_CONTENT_STATUSES,
        ).exists():
            raise ValidationError("Concept mappings on a published item version are immutable.")
        return super().delete(*args, **kwargs)


class EditorialQueueEntry(UUIDTimeStampedModel):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_REVIEW = "IN_REVIEW", "In review"
        RESOLVED = "RESOLVED", "Resolved"
        DISMISSED = "DISMISSED", "Dismissed"

    class AdjudicationDecision(models.TextChoices):
        PENDING = "PENDING", "Pending"
        UPHOLD = "UPHOLD", "Uphold report"
        REJECT = "REJECT", "Reject report"

    source_event: Any = models.OneToOneField(
        "assessments.OutboxEvent",
        on_delete=models.SET_NULL,
        related_name="editorial_queue_entry",
        null=True,
        blank=True,
    )
    report: Any = models.ForeignKey(
        "assessments.ItemReport",
        on_delete=models.SET_NULL,
        related_name="editorial_queue_entries",
        null=True,
        blank=True,
    )
    item_version: Any = models.ForeignKey(
        ItemVersion,
        on_delete=models.PROTECT,
        related_name="editorial_queue_entries",
    )
    report_category: Any = models.CharField(max_length=20)
    status: Any = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    priority: Any = models.PositiveSmallIntegerField(default=80)
    assigned_to: Any = models.CharField(max_length=255, blank=True)
    resolution_notes: Any = models.TextField(blank=True)
    adjudication_decision: Any = models.CharField(
        max_length=16,
        choices=AdjudicationDecision.choices,
        default=AdjudicationDecision.PENDING,
    )
    adjudication_key: Any = models.CharField(max_length=128, blank=True)
    adjudicated_by: Any = models.CharField(max_length=255, blank=True)
    adjudicated_at: Any = models.DateTimeField(null=True, blank=True)
    invalidated_evidence_count: Any = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("-priority", "created_at")
        indexes = [models.Index(fields=("status", "priority", "created_at"))]
        constraints = [
            models.UniqueConstraint(
                fields=("adjudication_key",),
                condition=~Q(adjudication_key=""),
                name="qb_editorial_adjudication_key_unique",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        adjudication_decision="PENDING",
                        adjudicated_at__isnull=True,
                        adjudicated_by="",
                    )
                    | Q(
                        adjudication_decision__in=("UPHOLD", "REJECT"),
                        adjudicated_at__isnull=False,
                    )
                ),
                name="qb_editorial_adjudication_coherent",
            ),
        ]


class ContentReviewDecision(UUIDTimeStampedModel):
    """Append-only evidence of an explicit human content-governance decision."""

    class Gate(models.TextChoices):
        MEDICAL = "MEDICAL", "Clinical correctness"
        ITEM_WRITING = "ITEM_WRITING", "Item-writing quality"
        ITEM_SOURCE = "ITEM_SOURCE", "Item source/citation"
        ITEM_RIGHTS = "ITEM_RIGHTS", "Item rights"
        SOURCE_EDITORIAL = "SOURCE_EDITORIAL", "Source editorial approval"
        SOURCE_RIGHTS = "SOURCE_RIGHTS", "Source rights approval"

    ITEM_GATES = (Gate.MEDICAL, Gate.ITEM_WRITING, Gate.ITEM_SOURCE, Gate.ITEM_RIGHTS)
    SOURCE_GATES = (Gate.SOURCE_EDITORIAL, Gate.SOURCE_RIGHTS)

    item_version: Any = models.ForeignKey(
        ItemVersion,
        on_delete=models.PROTECT,
        related_name="review_decisions",
        null=True,
        blank=True,
    )
    source: Any = models.ForeignKey(
        ContentSource,
        on_delete=models.PROTECT,
        related_name="review_decisions",
        null=True,
        blank=True,
    )
    gate: Any = models.CharField(max_length=24, choices=Gate.choices)
    decision: Any = models.CharField(max_length=16, choices=ReviewStatus.choices)
    reviewer: Any = models.CharField(max_length=255)
    notes: Any = models.TextField()
    idempotency_key: Any = models.CharField(max_length=128, unique=True)
    request_fingerprint: Any = models.CharField(max_length=64)
    decided_at: Any = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ("-decided_at", "-created_at")
        indexes = [
            models.Index(fields=("item_version", "gate", "decided_at")),
            models.Index(fields=("source", "gate", "decided_at")),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(Q(item_version__isnull=False, source__isnull=True))
                | (Q(item_version__isnull=True, source__isnull=False)),
                name="qb_review_decision_one_target",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        item_version__isnull=False,
                        gate__in=("MEDICAL", "ITEM_WRITING", "ITEM_SOURCE", "ITEM_RIGHTS"),
                    )
                    | Q(
                        source__isnull=False,
                        gate__in=("SOURCE_EDITORIAL", "SOURCE_RIGHTS"),
                    )
                ),
                name="qb_review_decision_gate_target",
            ),
            models.CheckConstraint(
                condition=Q(decision__in=(ReviewStatus.APPROVED, ReviewStatus.REJECTED)),
                name="qb_review_decision_terminal",
            ),
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Content review decisions are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("Content review decisions are append-only.")


class ItemCalibrationSnapshot(UUIDTimeStampedModel):
    """Immutable classical-test-theory estimates derived from completed responses."""

    item_version: Any = models.ForeignKey(
        ItemVersion,
        on_delete=models.PROTECT,
        related_name="calibration_snapshots",
    )
    evidence_fingerprint: Any = models.CharField(max_length=64)
    sample_size: Any = models.PositiveIntegerField()
    correct_count: Any = models.PositiveIntegerField()
    facility: Any = models.DecimalField(max_digits=6, decimal_places=5)
    difficulty_estimate: Any = models.DecimalField(max_digits=6, decimal_places=5)
    discrimination: Any = models.DecimalField(
        max_digits=7,
        decimal_places=6,
        null=True,
        blank=True,
    )
    method: Any = models.CharField(max_length=80, default="ctt-exposure-facility-restscore-v1")
    operator: Any = models.CharField(max_length=255)
    item_status_snapshot: Any = models.CharField(max_length=24)
    source_provenance_snapshot: Any = models.CharField(max_length=32)
    calibrated_at: Any = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ("-calibrated_at", "-created_at")
        constraints = [
            models.UniqueConstraint(
                fields=("item_version", "evidence_fingerprint"),
                name="qb_calibration_evidence_unique",
            ),
            models.CheckConstraint(
                condition=Q(sample_size__gte=1) & Q(correct_count__lte=F("sample_size")),
                name="qb_calibration_counts_coherent",
            ),
            models.CheckConstraint(
                condition=Q(facility__gte=0) & Q(facility__lte=1),
                name="qb_calibration_facility_range",
            ),
            models.CheckConstraint(
                condition=Q(difficulty_estimate__gte=0) & Q(difficulty_estimate__lte=1),
                name="qb_calibration_difficulty_range",
            ),
            models.CheckConstraint(
                condition=Q(discrimination__isnull=True)
                | (Q(discrimination__gte=-1) & Q(discrimination__lte=1)),
                name="qb_calibration_discrimination_range",
            ),
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValidationError("Calibration snapshots are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("Calibration snapshots are immutable.")
