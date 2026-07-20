from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from typing import Any, NoReturn

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import Case, CharField, Exists, F, OuterRef, Q, Subquery, Value, When
from django.db.models.fields.json import KeyTextTransform
from django.db.models.functions import Cast, Coalesce
from django.utils import timezone

from common.models import UUIDTimeStampedModel
from question_bank.media_assets import MediaAssetValidationError, normalize_media_assets


def normalize_stem(value: str) -> str:
    """Return a stable, comparison-friendly form without storing learner content."""

    normalized = unicodedata.normalize("NFKC", value).casefold()
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def stem_fingerprint(value: str) -> str:
    return hashlib.sha256(normalize_stem(value).encode("utf-8")).hexdigest()


def external_candidate_content_hash(
    *,
    stem: str,
    options: list[dict[str, str]],
    correct_labels: list[str],
    explanation: str,
    question_kind: str,
    language: str,
    content_role: str,
) -> str:
    """Fingerprint normalized candidate content independently from its source rows."""

    canonical = {
        "content_role": content_role,
        "correct_labels": sorted(label.strip().upper() for label in correct_labels),
        "explanation": normalize_stem(explanation),
        "language": language.strip().casefold(),
        "options": [
            {
                "label": str(option.get("label", "")).strip().upper(),
                "text": normalize_stem(str(option.get("text", ""))),
            }
            for option in options
        ],
        "question_kind": question_kind,
        "stem": normalize_stem(stem),
    }
    payload = json.dumps(canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class ReviewStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"


class ContentSourceQuerySet(models.QuerySet):
    _BULK_PROTECTED_FIELDS = {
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
        "rights_status",
        "approval_status",
        "reviewed_by",
        "reviewed_at",
        "review_target_fingerprint",
    }

    def update(self, **kwargs: Any) -> int:
        if self._BULK_PROTECTED_FIELDS.intersection(kwargs):
            raise ValidationError(
                "Source content and review projections cannot be bulk-updated; use the "
                "governed source/review workflow."
            )
        return super().update(**kwargs)

    def bulk_update(
        self,
        objs: Any,
        fields: Any,
        batch_size: int | None = None,
    ) -> int:
        if self._BULK_PROTECTED_FIELDS.intersection(fields):
            raise ValidationError(
                "Source content and review projections cannot be bulk-updated; use the "
                "governed source/review workflow."
            )
        return super().bulk_update(objs, fields, batch_size=batch_size)

    def bulk_create(
        self,
        objs: Any,
        batch_size: int | None = None,
        ignore_conflicts: bool = False,
        update_conflicts: bool = False,
        update_fields: Any = None,
        unique_fields: Any = None,
    ) -> Any:
        objects = list(objs)
        if update_conflicts:
            raise ValidationError(
                "Source bulk upserts are prohibited; use the governed source workflow."
            )
        if any(
            obj.rights_status != ReviewStatus.PENDING
            or obj.approval_status != ReviewStatus.PENDING
            or obj.reviewed_by
            or obj.reviewed_at is not None
            or obj.review_target_fingerprint
            for obj in objects
        ):
            raise ValidationError(
                "Source review state must be recorded through the governed review service."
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
        raise ValidationError("Governed content sources cannot be deleted.")


class ItemQuerySet(models.QuerySet):
    _BULK_PROTECTED_FIELDS = {
        "external_id",
        "title",
        "item_type",
        "development_only",
        "development_label",
    }

    def update(self, **kwargs: Any) -> int:
        if self._BULK_PROTECTED_FIELDS.intersection(kwargs):
            raise ValidationError(
                "Item identity and classification cannot be bulk-updated; save an unreviewed "
                "item explicitly or create a revision."
            )
        return super().update(**kwargs)

    def bulk_update(
        self,
        objs: Any,
        fields: Any,
        batch_size: int | None = None,
    ) -> int:
        if self._BULK_PROTECTED_FIELDS.intersection(fields):
            raise ValidationError(
                "Item identity and classification cannot be bulk-updated; save an unreviewed "
                "item explicitly or create a revision."
            )
        return super().bulk_update(objs, fields, batch_size=batch_size)

    def bulk_create(
        self,
        objs: Any,
        batch_size: int | None = None,
        ignore_conflicts: bool = False,
        update_conflicts: bool = False,
        update_fields: Any = None,
        unique_fields: Any = None,
    ) -> Any:
        if update_conflicts:
            raise ValidationError(
                "Item bulk upserts are prohibited; create a new item or revision."
            )
        return super().bulk_create(
            list(objs),
            batch_size=batch_size,
            ignore_conflicts=ignore_conflicts,
            update_conflicts=update_conflicts,
            update_fields=update_fields,
            unique_fields=unique_fields,
        )

    def delete(self) -> tuple[int, dict[str, int]]:
        raise ValidationError("Governed items cannot be deleted.")


class ReviewBoundChildQuerySet(models.QuerySet):
    @staticmethod
    def _lock_mutable_versions(version_ids: set[Any]) -> None:
        if not version_ids:
            return
        list(
            ItemVersion.objects.select_for_update()
            .filter(pk__in=version_ids)
            .order_by("pk")
            .values_list("pk", flat=True)
        )
        blocked = (
            ItemVersion.objects.filter(pk__in=version_ids)
            .filter(
                Q(review_target_fingerprint__gt="")
                | Q(review_decisions__isnull=False)
                | Q(status__in=ItemVersion.LOCKED_CONTENT_STATUSES)
            )
            .exists()
        )
        if blocked:
            raise ValidationError("Options and concept mappings are immutable once review starts.")

    def update(self, **kwargs: Any) -> int:
        raise ValidationError(
            "Options and concept mappings cannot be bulk-updated; edit an unreviewed row "
            "explicitly."
        )

    def bulk_update(
        self,
        objs: Any,
        fields: Any,
        batch_size: int | None = None,
    ) -> int:
        raise ValidationError(
            "Options and concept mappings cannot be bulk-updated; edit an unreviewed row "
            "explicitly."
        )

    def bulk_create(
        self,
        objs: Any,
        batch_size: int | None = None,
        ignore_conflicts: bool = False,
        update_conflicts: bool = False,
        update_fields: Any = None,
        unique_fields: Any = None,
    ) -> Any:
        objects = list(objs)
        if update_conflicts:
            raise ValidationError(
                "Option and concept bulk upserts are prohibited; create a revision."
            )
        version_ids = {obj.version_id for obj in objects if obj.version_id}
        with transaction.atomic():
            self._lock_mutable_versions(version_ids)
            return super().bulk_create(
                objects,
                batch_size=batch_size,
                ignore_conflicts=ignore_conflicts,
                update_conflicts=update_conflicts,
                update_fields=update_fields,
                unique_fields=unique_fields,
            )

    def delete(self) -> tuple[int, dict[str, int]]:
        version_ids = set(self.values_list("version_id", flat=True))
        with transaction.atomic():
            self._lock_mutable_versions(version_ids)
            return super().delete()


class AppendOnlyReviewDecisionQuerySet(models.QuerySet):
    def update(self, **kwargs: Any) -> int:
        raise ValidationError("Content review decisions are append-only.")

    def bulk_update(
        self,
        objs: Any,
        fields: Any,
        batch_size: int | None = None,
    ) -> int:
        raise ValidationError("Content review decisions are append-only.")

    def bulk_create(
        self,
        objs: Any,
        batch_size: int | None = None,
        ignore_conflicts: bool = False,
        update_conflicts: bool = False,
        update_fields: Any = None,
        unique_fields: Any = None,
    ) -> Any:
        raise ValidationError("Content review decisions must use the governed review service.")

    def delete(self) -> tuple[int, dict[str, int]]:
        raise ValidationError("Content review decisions are append-only.")


class GovernedReadOnlyQuerySet(models.QuerySet):
    """Unfiltered read access with every public ORM mutation path disabled."""

    @staticmethod
    def _blocked() -> NoReturn:
        raise ValidationError(
            "Governed content may only be changed through its explicit service workflow."
        )

    def create(self, **kwargs: Any) -> Any:
        self._blocked()

    def get_or_create(self, defaults: Any = None, **kwargs: Any) -> Any:
        self._blocked()

    def update_or_create(
        self,
        defaults: Any = None,
        create_defaults: Any = None,
        **kwargs: Any,
    ) -> Any:
        self._blocked()

    def update(self, **kwargs: Any) -> int:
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
    ) -> Any:
        self._blocked()

    def delete(self) -> tuple[int, dict[str, int]]:
        self._blocked()


class GovernedReadOnlyManager(models.Manager):
    """Migration-serializable guarded base manager for governed content models."""

    use_in_migrations = True

    def get_queryset(self) -> GovernedReadOnlyQuerySet:
        return GovernedReadOnlyQuerySet(
            model=self.model,
            using=self._db,
            hints=getattr(self, "_hints", {}),
        )


ContentSourceManager: Any = models.Manager.from_queryset(ContentSourceQuerySet)
ItemManager: Any = models.Manager.from_queryset(ItemQuerySet)
ReviewBoundChildManager: Any = models.Manager.from_queryset(ReviewBoundChildQuerySet)
AppendOnlyReviewDecisionManager: Any = models.Manager.from_queryset(
    AppendOnlyReviewDecisionQuerySet
)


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
    REVIEW_PROJECTION_FIELDS = (
        "rights_status",
        "approval_status",
        "reviewed_by",
        "reviewed_at",
        "review_target_fingerprint",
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
    review_target_fingerprint: Any = models.CharField(
        max_length=64,
        blank=True,
        editable=False,
        db_index=True,
    )

    objects: Any = ContentSourceManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
        ordering = ("title", "external_id")
        indexes = [
            models.Index(fields=("approval_status", "rights_status")),
            models.Index(fields=("provenance",)),
        ]

    def __str__(self) -> str:
        return self.title

    def save(self, *args: Any, **kwargs: Any) -> None:
        if "_allow_review_projection_update" in kwargs:
            raise ValidationError("Source review override capabilities are not accepted.")
        if self._state.adding:
            has_review_projection = (
                self.rights_status != self.RightsStatus.PENDING
                or self.approval_status != ReviewStatus.PENDING
                or bool(self.reviewed_by)
                or self.reviewed_at is not None
                or bool(self.review_target_fingerprint)
            )
            if has_review_projection:
                raise ValidationError(
                    "Source review state must be recorded through the governed review service."
                )
            super().save(*args, **kwargs)
            return
        with transaction.atomic():
            original = type(self).objects.select_for_update().get(pk=self.pk)
            projection_changed = any(
                getattr(original, field) != getattr(self, field)
                for field in self.REVIEW_PROJECTION_FIELDS
            )
            if projection_changed:
                raise ValidationError(
                    "Source review state must be recorded through the governed review service."
                )
            review_started = (
                bool(original.review_target_fingerprint)
                or ContentReviewDecision.objects.filter(source_id=self.pk).exists()
                or original.item_versions.filter(
                    status__in=ItemVersion.LOCKED_CONTENT_STATUSES
                ).exists()
            )
            changed = [
                field
                for field in self.IMMUTABLE_WHEN_PUBLISHED_FIELDS
                if getattr(original, field) != getattr(self, field)
            ]
            if review_started and changed:
                raise ValidationError(
                    "A reviewed source is immutable; create a new source "
                    f"record. Changed fields: {', '.join(changed)}"
                )
            if (
                original.review_target_fingerprint
                and self.review_target_fingerprint != original.review_target_fingerprint
            ):
                raise ValidationError("A source review fingerprint cannot be changed.")
            super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("Governed content sources cannot be deleted.")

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


class ExternalDatasetSnapshot(UUIDTimeStampedModel):
    """An immutable upstream dataset revision; card claims are not rights approval."""

    IMMUTABLE_FIELDS = (
        "dataset_id",
        "revision",
        "config",
        "split",
        "dataset_url",
        "dataset_card_url",
        "dataset_card_license_name",
        "dataset_card_license_url",
        "dataset_card_license_assertion",
        "adapter",
        "adapter_version",
        "language",
        "content_role",
        "manifest_hash",
        "expected_rows",
        "source_file_sha256",
        "source_file_locator",
        "normalized_file_sha256",
        "normalization_method",
        "admission_report",
    )

    class ContentRole(models.TextChoices):
        ASSESSMENT_CANDIDATE = "ASSESSMENT_CANDIDATE", "Assessment candidate"
        LEARNING_SOURCE = "LEARNING_SOURCE", "Learning source"

    dataset_id: Any = models.CharField(max_length=240)
    revision: Any = models.CharField(max_length=64)
    config: Any = models.CharField(max_length=120)
    split: Any = models.CharField(max_length=120)
    dataset_url: Any = models.URLField(max_length=1000)
    dataset_card_url: Any = models.URLField(max_length=1000)
    dataset_card_license_name: Any = models.CharField(max_length=255, blank=True)
    dataset_card_license_url: Any = models.URLField(max_length=1000, blank=True)
    dataset_card_license_assertion: Any = models.TextField()
    rights_status: Any = models.CharField(
        max_length=16,
        choices=ContentSource.RightsStatus.choices,
        default=ContentSource.RightsStatus.PENDING,
    )
    rights_verified_by: Any = models.CharField(max_length=255, blank=True)
    rights_verified_at: Any = models.DateTimeField(null=True, blank=True)
    rights_notes: Any = models.TextField(blank=True)
    rights_provenance: Any = models.CharField(
        max_length=24, choices=ContentSource.Provenance.choices, blank=True
    )
    rights_holder: Any = models.CharField(max_length=255, blank=True)
    rights_license_name: Any = models.CharField(max_length=255, blank=True)
    rights_license_url: Any = models.URLField(max_length=1000, blank=True)
    rights_attribution: Any = models.TextField(blank=True)
    rights_change_disclosure: Any = models.TextField(blank=True)
    rights_publisher: Any = models.CharField(max_length=255, blank=True)
    rights_source_updated_at: Any = models.DateField(null=True, blank=True)
    adapter: Any = models.CharField(max_length=80)
    adapter_version: Any = models.CharField(max_length=40)
    language: Any = models.CharField(max_length=16)
    content_role: Any = models.CharField(max_length=32, choices=ContentRole.choices)
    manifest_hash: Any = models.CharField(max_length=64)
    expected_rows: Any = models.PositiveIntegerField(null=True, blank=True)
    source_file_sha256: Any = models.CharField(max_length=64, blank=True)
    source_file_locator: Any = models.CharField(max_length=1000, blank=True)
    normalized_file_sha256: Any = models.CharField(max_length=64, blank=True)
    normalization_method: Any = models.CharField(max_length=255, blank=True)
    admission_report: Any = models.JSONField(default=dict, blank=True)

    objects: Any = GovernedReadOnlyManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
        ordering = ("dataset_id", "config", "split", "revision")
        constraints = [
            models.UniqueConstraint(
                fields=("dataset_id", "revision", "config", "split"),
                name="qb_external_snapshot_identity_unique",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        rights_status=ContentSource.RightsStatus.PENDING,
                        rights_verified_by="",
                        rights_verified_at__isnull=True,
                    )
                    | (
                        Q(
                            rights_status__in=(
                                ContentSource.RightsStatus.APPROVED,
                                ContentSource.RightsStatus.REJECTED,
                                ContentSource.RightsStatus.EXPIRED,
                            ),
                            rights_verified_at__isnull=False,
                        )
                        & ~Q(rights_verified_by="")
                    )
                ),
                name="qb_external_snapshot_rights_coherent",
            ),
            models.CheckConstraint(
                condition=(
                    ~Q(rights_status=ContentSource.RightsStatus.APPROVED)
                    | (
                        ~Q(rights_provenance="")
                        & ~Q(rights_holder="")
                        & ~Q(rights_license_name="")
                        & ~Q(rights_attribution="")
                        & ~Q(rights_change_disclosure="")
                        & ~Q(rights_publisher="")
                    )
                ),
                name="qb_external_approved_rights_metadata",
            ),
        ]
        indexes = [
            models.Index(fields=("dataset_id", "revision")),
            models.Index(fields=("rights_status",)),
        ]

    def __str__(self) -> str:
        return f"{self.dataset_id}@{self.revision[:12]} {self.config}/{self.split}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError(
            "External dataset snapshots may only be persisted by the staging/rights services."
        )

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("External dataset snapshots cannot be deleted.")


class ExternalQuestionCandidate(UUIDTimeStampedModel):
    """Quarantined external content, deliberately outside the governed serving pool."""

    class Status(models.TextChoices):
        QUARANTINED = "QUARANTINED", "Quarantined"
        EDITORIAL_REVIEW = "EDITORIAL_REVIEW", "Editorial review"
        READY_FOR_PROMOTION = "READY_FOR_PROMOTION", "Ready for draft promotion"
        PROMOTED = "PROMOTED", "Promoted to governed draft"
        REJECTED = "REJECTED", "Rejected"

    class QuestionKind(models.TextChoices):
        SINGLE_BEST_ANSWER = "SINGLE_BEST_ANSWER", "Single best answer"
        MULTIPLE_SELECT = "MULTIPLE_SELECT", "Multiple select"
        OPEN_RESPONSE = "OPEN_RESPONSE", "Open response"
        QA_PAIR = "QA_PAIR", "Question-answer learning pair"

    class MappingStatus(models.TextChoices):
        UNMAPPED = "UNMAPPED", "Unmapped"
        PARTIAL = "PARTIAL", "Partially auto-mapped"
        AUTO_MAPPED = "AUTO_MAPPED", "Auto-mapped; human review required"
        NEEDS_REVIEW = "NEEDS_REVIEW", "Mapping conflict; human review required"
        HUMAN_REVIEWED = "HUMAN_REVIEWED", "Human reviewed"
        REJECTED = "REJECTED", "Rejected"

    IMMUTABLE_CONTENT_FIELDS = (
        "content_role",
        "question_kind",
        "language",
        "stem",
        "options",
        "correct_labels",
        "explanation",
        "stem_fingerprint",
        "content_hash",
    )

    content_role: Any = models.CharField(
        max_length=32,
        choices=ExternalDatasetSnapshot.ContentRole.choices,
    )
    question_kind: Any = models.CharField(max_length=32, choices=QuestionKind.choices)
    language: Any = models.CharField(max_length=16)
    stem: Any = models.TextField()
    options: Any = models.JSONField(default=list)
    correct_labels: Any = models.JSONField(default=list)
    explanation: Any = models.TextField(blank=True)
    stem_fingerprint: Any = models.CharField(max_length=64, db_index=True, editable=False)
    content_hash: Any = models.CharField(max_length=64, unique=True, editable=False)
    status: Any = models.CharField(
        max_length=32, choices=Status.choices, default=Status.QUARANTINED
    )
    mapped_subject: Any = models.ForeignKey(
        "curriculum.Subject",
        on_delete=models.SET_NULL,
        related_name="external_question_candidates",
        null=True,
        blank=True,
    )
    mapped_domain: Any = models.ForeignKey(
        "curriculum.Domain",
        on_delete=models.SET_NULL,
        related_name="external_question_candidates",
        null=True,
        blank=True,
    )
    mapped_topic: Any = models.ForeignKey(
        "curriculum.Topic",
        on_delete=models.SET_NULL,
        related_name="external_question_candidates",
        null=True,
        blank=True,
    )
    mapped_concept: Any = models.ForeignKey(
        "curriculum.Concept",
        on_delete=models.SET_NULL,
        related_name="external_question_candidates",
        null=True,
        blank=True,
    )
    mapped_weightage_entry: Any = models.ForeignKey(
        "curriculum.WeightageEntry",
        on_delete=models.SET_NULL,
        related_name="external_question_candidates",
        null=True,
        blank=True,
    )
    mapping_status: Any = models.CharField(
        max_length=24,
        choices=MappingStatus.choices,
        default=MappingStatus.UNMAPPED,
    )
    mapping_confidence: Any = models.DecimalField(max_digits=4, decimal_places=3, default=0)
    mapping_method: Any = models.CharField(max_length=120, blank=True)
    taxonomy_map_version: Any = models.CharField(max_length=80, blank=True)
    mapping_reviewed_by: Any = models.CharField(max_length=255, blank=True)
    mapping_reviewed_at: Any = models.DateTimeField(null=True, blank=True)
    mapping_review_notes: Any = models.TextField(blank=True)
    promoted_version: Any = models.OneToOneField(
        "ItemVersion",
        on_delete=models.SET_NULL,
        related_name="external_candidate",
        null=True,
        blank=True,
    )

    objects: Any = GovernedReadOnlyManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
        ordering = ("created_at",)
        constraints = [
            models.CheckConstraint(
                condition=Q(mapping_confidence__gte=0) & Q(mapping_confidence__lte=1),
                name="qb_external_mapping_confidence_range",
            ),
            models.CheckConstraint(
                condition=(
                    Q(status="PROMOTED", promoted_version__isnull=False)
                    | (~Q(status="PROMOTED") & Q(promoted_version__isnull=True))
                ),
                name="qb_external_promotion_coherent",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        mapping_status="HUMAN_REVIEWED",
                        mapping_reviewed_at__isnull=False,
                    )
                    & ~Q(mapping_reviewed_by="")
                )
                | ~Q(mapping_status="HUMAN_REVIEWED"),
                name="qb_external_mapping_review_coherent",
            ),
        ]
        indexes = [
            models.Index(fields=("status", "mapping_status")),
            models.Index(fields=("mapped_subject", "mapped_domain")),
            models.Index(fields=("question_kind", "language")),
        ]

    def __str__(self) -> str:
        return f"External candidate {self.content_hash[:12]} ({self.status})"

    def clean(self) -> None:
        super().clean()
        errors: dict[str, str] = {}
        if not isinstance(self.options, list):
            errors["options"] = "Options must be a JSON list."
        if not isinstance(self.correct_labels, list):
            errors["correct_labels"] = "Correct labels must be a JSON list."
        if isinstance(self.options, list):
            labels: list[str] = []
            for option in self.options:
                if not isinstance(option, dict):
                    errors["options"] = "Every option must be an object with label and text."
                    break
                label = str(option.get("label", "")).strip().upper()
                if not label:
                    errors["options"] = "Every option requires a nonempty label."
                    break
                labels.append(label)
            if len(set(labels)) != len(labels):
                errors["options"] = "Option labels must be unique."
            correct = {
                str(label).strip().upper()
                for label in self.correct_labels
                if isinstance(label, str)
            }
            if not correct.issubset(set(labels)):
                errors["correct_labels"] = "Correct labels must reference available options."
            if self.question_kind == self.QuestionKind.SINGLE_BEST_ANSWER and len(correct) != 1:
                errors["correct_labels"] = "Single-best-answer candidates need one correct label."
            if self.question_kind == self.QuestionKind.MULTIPLE_SELECT and len(correct) < 1:
                errors["correct_labels"] = "Multiple-select candidates need a correct label."
            if (
                self.question_kind
                in {
                    self.QuestionKind.SINGLE_BEST_ANSWER,
                    self.QuestionKind.MULTIPLE_SELECT,
                }
                and not 2 <= len(labels) <= 10
            ):
                errors["options"] = "Assessment candidates need between two and ten options."
        if self.question_kind == self.QuestionKind.QA_PAIR and not self.explanation.strip():
            errors["explanation"] = "Question-answer learning pairs require an answer."
        if (
            self.mapped_domain_id
            and self.mapped_subject_id
            and self.mapped_domain.subject_id != self.mapped_subject_id
        ):
            errors["mapped_domain"] = "Mapped domain and subject do not match."
        if (
            self.mapped_topic_id
            and self.mapped_subject_id
            and self.mapped_topic.subject_id != self.mapped_subject_id
        ):
            errors["mapped_topic"] = "Mapped topic and subject do not match."
        if (
            self.mapped_topic_id
            and self.mapped_domain_id
            and self.mapped_topic.domain_id != self.mapped_domain_id
        ):
            errors["mapped_topic"] = "Mapped topic and domain do not match."
        if (
            self.mapped_concept_id
            and self.mapped_topic_id
            and self.mapped_concept.topic_id != self.mapped_topic_id
        ):
            errors["mapped_concept"] = "Mapped concept and topic do not match."
        if (
            self.mapped_weightage_entry_id
            and self.mapped_subject_id
            and self.mapped_weightage_entry.subject_id != self.mapped_subject_id
        ):
            errors["mapped_weightage_entry"] = "Mapped weightage entry and subject do not match."
        current_taxonomy = (
            ("mapped_subject", self.mapped_subject, ("is_current", "is_active")),
            ("mapped_domain", self.mapped_domain, ("is_current", "is_active")),
            ("mapped_topic", self.mapped_topic, ("is_current", "is_active")),
            ("mapped_concept", self.mapped_concept, ("is_current", "is_active")),
        )
        for field_name, value, flags in current_taxonomy:
            if value is not None and any(not getattr(value, flag) for flag in flags):
                errors[field_name] = "Mapped taxonomy nodes must be current and active."
        if self.mapped_weightage_entry_id:
            entry = self.mapped_weightage_entry
            profile = entry.profile
            blueprint = profile.blueprint
            cycle = blueprint.exam_cycle
            if not (
                entry.is_current
                and profile.is_current
                and profile.is_published
                and blueprint.is_current
                and blueprint.is_published
                and cycle.is_current
                and cycle.is_published
                and cycle.exam_family.is_current
                and cycle.exam_family.code == "neet-pg"
            ):
                errors["mapped_weightage_entry"] = (
                    "Mapped weightage must belong to the current published NEET-PG cycle."
                )
        if self.mapping_status == self.MappingStatus.HUMAN_REVIEWED:
            required_mapping = (
                "mapped_subject",
                "mapped_domain",
                "mapped_topic",
                "mapped_concept",
                "mapped_weightage_entry",
            )
            for field_name in required_mapping:
                if not getattr(self, f"{field_name}_id"):
                    errors[field_name] = (
                        "Human-reviewed promotion mapping requires the complete current hierarchy."
                    )
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError(
            "External candidates may only be persisted by the staging/editorial services."
        )

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("External question candidates cannot be deleted.")


class ExternalCandidateProvenance(UUIDTimeStampedModel):
    """One exact source-row observation for a deduplicated external candidate."""

    IMMUTABLE_FIELDS = (
        "snapshot_id",
        "candidate_id",
        "source_row_id",
        "source_row_index",
        "source_record_hash",
        "source_url",
        "source_subject",
        "source_domain",
        "source_topic",
        "source_concept",
        "source_year",
        "source_metadata",
        "answer_caveat",
    )

    snapshot: Any = models.ForeignKey(
        ExternalDatasetSnapshot,
        on_delete=models.PROTECT,
        related_name="candidate_provenances",
    )
    candidate: Any = models.ForeignKey(
        ExternalQuestionCandidate,
        on_delete=models.PROTECT,
        related_name="provenances",
    )
    source_row_id: Any = models.CharField(max_length=255)
    source_row_index: Any = models.PositiveIntegerField(null=True, blank=True)
    source_record_hash: Any = models.CharField(max_length=64)
    source_url: Any = models.URLField(max_length=1000, blank=True)
    source_subject: Any = models.CharField(max_length=255, blank=True)
    source_domain: Any = models.CharField(max_length=255, blank=True)
    source_topic: Any = models.CharField(max_length=255, blank=True)
    source_concept: Any = models.CharField(max_length=255, blank=True)
    source_year: Any = models.CharField(max_length=32, blank=True)
    source_metadata: Any = models.JSONField(default=dict, blank=True)
    answer_caveat: Any = models.TextField(blank=True)

    objects: Any = GovernedReadOnlyManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
        ordering = ("snapshot", "source_row_index", "source_row_id")
        constraints = [
            models.UniqueConstraint(
                fields=("snapshot", "source_row_id"),
                name="qb_external_source_row_unique",
            ),
            models.UniqueConstraint(
                fields=("snapshot", "source_row_index"),
                condition=Q(source_row_index__isnull=False),
                name="qb_external_source_index_unique",
            ),
        ]
        indexes = [
            models.Index(fields=("snapshot", "source_record_hash")),
            models.Index(fields=("source_subject", "source_domain")),
        ]

    def __str__(self) -> str:
        return f"{self.snapshot}: row {self.source_row_id}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError("External provenance may only be persisted by the staging service.")

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("External candidate provenance cannot be deleted.")


class ExternalCandidateClassification(UUIDTimeStampedModel):
    """Append-only, typed source classification for one provenance observation.

    The raw source metadata remains frozen on :class:`ExternalCandidateProvenance`.
    This projection makes source/exam and NEET-PG relationships queryable without
    changing, relabelling, or exposing the underlying question or answer key.
    """

    class SourceExamFamily(models.TextChoices):
        SPANISH_FSE = "SPANISH_FSE", "Spanish FSE"
        FRENCH_NATIONAL_MEDICAL = (
            "FRENCH_NATIONAL_MEDICAL",
            "French national medical examinations",
        )
        CONSUMER_HEALTH_QA = "CONSUMER_HEALTH_QA", "Consumer health question-answer"

    class Language(models.TextChoices):
        ENGLISH = "en", "English"
        FRENCH = "fr", "French"
        SPANISH = "es", "Spanish"

    class TranslationMethod(models.TextChoices):
        NONE = "NONE", "No translation"
        GPT4_0314_SAMPLED_VALIDATION = (
            "GPT4_0314_SAMPLED_VALIDATION",
            "GPT-4-0314 translation with sampled human validation",
        )
        DATASET_AUTHOR_TRANSLATION = (
            "DATASET_AUTHOR_TRANSLATION",
            "English translation supplied by dataset authors",
        )

    class CognitiveType(models.TextChoices):
        UNDERSTANDING = "UNDERSTANDING", "Understanding"
        REASONING = "REASONING", "Reasoning"
        UNSPECIFIED = "UNSPECIFIED", "Unspecified"

    class Modality(models.TextChoices):
        TEXT_ONLY = "TEXT_ONLY", "Text only"
        IMAGE_DEPENDENT = "IMAGE_DEPENDENT", "Image dependent"

    class NeetPgRelationship(models.TextChoices):
        NOT_NEETPG_SOURCE = "NOT_NEETPG_SOURCE", "Not a NEET-PG source"
        LICENSED_NEETPG_SOURCE = "LICENSED_NEETPG_SOURCE", "Licensed NEET-PG source"
        OFFICIAL_NBEMS_RELEASE = "OFFICIAL_NBEMS_RELEASE", "Official NBEMS release"
        UNVERIFIED_PROHIBITED_CLAIM = (
            "UNVERIFIED_PROHIBITED_CLAIM",
            "Unverified or prohibited NEET-PG claim",
        )

    class RelationshipBasis(models.TextChoices):
        PINNED_SOURCE_DOCUMENTATION = (
            "PINNED_SOURCE_DOCUMENTATION",
            "Pinned source documentation",
        )
        AUTHORITATIVE_OFFICIAL_RELEASE = (
            "AUTHORITATIVE_OFFICIAL_RELEASE",
            "Authoritative official release",
        )

    class NeetPgOccurrenceStatus(models.TextChoices):
        NO_PUBLIC_OCCURRENCE_CLAIM = (
            "NO_PUBLIC_OCCURRENCE_CLAIM",
            "No public authoritative NEET-PG occurrence claim",
        )
        AUTHORITATIVE_EXACT_OCCURRENCE = (
            "AUTHORITATIVE_EXACT_OCCURRENCE",
            "Authoritative exact NEET-PG occurrence",
        )

    class ClassificationMethod(models.TextChoices):
        PINNED_SOURCE_RULES = "PINNED_SOURCE_RULES", "Pinned deterministic source rules"

    provenance: Any = models.ForeignKey(
        ExternalCandidateProvenance,
        on_delete=models.PROTECT,
        related_name="classifications",
    )
    source_exam_family: Any = models.CharField(
        max_length=40,
        choices=SourceExamFamily.choices,
    )
    source_exam_name: Any = models.CharField(max_length=255)
    source_authority: Any = models.CharField(max_length=255)
    source_jurisdiction: Any = models.CharField(max_length=16)
    original_language: Any = models.CharField(max_length=16, choices=Language.choices)
    staged_language: Any = models.CharField(max_length=16, choices=Language.choices)
    translation_method: Any = models.CharField(
        max_length=48,
        choices=TranslationMethod.choices,
    )
    translation_model: Any = models.CharField(max_length=80, blank=True)
    source_question_number: Any = models.CharField(max_length=64, blank=True)
    source_category: Any = models.CharField(max_length=255, blank=True)
    cognitive_type: Any = models.CharField(max_length=24, choices=CognitiveType.choices)
    modality: Any = models.CharField(max_length=24, choices=Modality.choices)
    neetpg_relationship: Any = models.CharField(
        max_length=40,
        choices=NeetPgRelationship.choices,
    )
    neetpg_relationship_basis: Any = models.CharField(
        max_length=40,
        choices=RelationshipBasis.choices,
    )
    neetpg_occurrence_status: Any = models.CharField(
        max_length=48,
        choices=NeetPgOccurrenceStatus.choices,
    )
    classification_method: Any = models.CharField(
        max_length=40,
        choices=ClassificationMethod.choices,
    )
    classification_version: Any = models.CharField(max_length=80)
    classification_confidence: Any = models.DecimalField(
        max_digits=4,
        decimal_places=3,
    )
    payload_fingerprint: Any = models.CharField(max_length=64, unique=True, editable=False)

    objects: Any = GovernedReadOnlyManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
        ordering = ("provenance", "classification_version")
        constraints = [
            models.UniqueConstraint(
                fields=("provenance", "classification_version"),
                name="qb_external_classification_version_unique",
            ),
            models.CheckConstraint(
                condition=(
                    Q(classification_confidence__gte=0) & Q(classification_confidence__lte=1)
                ),
                name="qb_external_classification_confidence_range",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        translation_method="NONE",
                        original_language=F("staged_language"),
                        translation_model="",
                    )
                    | (~Q(translation_method="NONE") & ~Q(original_language=F("staged_language")))
                ),
                name="qb_external_classification_translation_coherent",
            ),
            models.CheckConstraint(
                condition=(
                    ~Q(neetpg_relationship="NOT_NEETPG_SOURCE")
                    | Q(
                        neetpg_relationship_basis="PINNED_SOURCE_DOCUMENTATION",
                        neetpg_occurrence_status="NO_PUBLIC_OCCURRENCE_CLAIM",
                    )
                ),
                name="qb_external_classification_neetpg_coherent",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        neetpg_relationship="OFFICIAL_NBEMS_RELEASE",
                        neetpg_relationship_basis="AUTHORITATIVE_OFFICIAL_RELEASE",
                    )
                    | (
                        ~Q(neetpg_relationship="OFFICIAL_NBEMS_RELEASE")
                        & Q(
                            neetpg_relationship_basis="PINNED_SOURCE_DOCUMENTATION",
                            neetpg_occurrence_status="NO_PUBLIC_OCCURRENCE_CLAIM",
                        )
                    )
                ),
                name="qb_external_classification_authoritative_coherent",
            ),
        ]
        indexes = [
            models.Index(
                fields=("source_exam_family", "source_jurisdiction"),
                name="qb_ext_class_exam_idx",
            ),
            models.Index(
                fields=("cognitive_type", "translation_method"),
                name="qb_ext_class_cognitive_idx",
            ),
            models.Index(
                fields=("neetpg_relationship", "neetpg_occurrence_status"),
                name="qb_ext_class_neetpg_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.provenance_id}: {self.classification_version}"

    def clean(self) -> None:
        super().clean()
        errors: dict[str, str] = {}
        required_text_fields = (
            "source_exam_name",
            "source_authority",
            "source_jurisdiction",
            "classification_version",
            "payload_fingerprint",
        )
        for field_name in required_text_fields:
            if not str(getattr(self, field_name, "") or "").strip():
                errors[field_name] = "This immutable classification field must be nonempty."
        if not re.fullmatch(r"[0-9a-f]{64}", str(self.payload_fingerprint or "")):
            errors["payload_fingerprint"] = "Payload fingerprint must be a lowercase SHA-256."
        if self.translation_method == self.TranslationMethod.NONE:
            if self.original_language != self.staged_language:
                errors["translation_method"] = (
                    "No-translation classifications require matching source and staged languages."
                )
            if self.translation_model:
                errors["translation_model"] = (
                    "No-translation classifications cannot name a translation model."
                )
        elif self.original_language == self.staged_language:
            errors["translation_method"] = (
                "Translated classifications require different source and staged languages."
            )
        if self.neetpg_relationship == self.NeetPgRelationship.NOT_NEETPG_SOURCE and (
            self.neetpg_relationship_basis != self.RelationshipBasis.PINNED_SOURCE_DOCUMENTATION
            or self.neetpg_occurrence_status
            != self.NeetPgOccurrenceStatus.NO_PUBLIC_OCCURRENCE_CLAIM
        ):
            errors["neetpg_relationship"] = (
                "Non-NEET-PG classifications must retain the pinned-source basis and must not "
                "claim occurrence in an unpublished NEET-PG paper."
            )
        is_official_release = (
            self.neetpg_relationship == self.NeetPgRelationship.OFFICIAL_NBEMS_RELEASE
        )
        if is_official_release:
            if (
                self.neetpg_relationship_basis
                != self.RelationshipBasis.AUTHORITATIVE_OFFICIAL_RELEASE
            ):
                errors["neetpg_relationship_basis"] = (
                    "An official NBEMS release requires an authoritative official-release basis."
                )
        elif (
            self.neetpg_relationship_basis != self.RelationshipBasis.PINNED_SOURCE_DOCUMENTATION
            or self.neetpg_occurrence_status
            != self.NeetPgOccurrenceStatus.NO_PUBLIC_OCCURRENCE_CLAIM
        ):
            errors["neetpg_occurrence_status"] = (
                "Only an authoritative official NBEMS release may assert an exact NEET-PG "
                "occurrence."
            )
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError(
            "External source classifications may only be persisted by the classification service."
        )

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("External source classifications are append-only.")


class ExternalDatasetRightsDecision(UUIDTimeStampedModel):
    """Append-only legal/editorial decision; snapshot rights fields are only projections."""

    snapshot: Any = models.ForeignKey(
        ExternalDatasetSnapshot,
        on_delete=models.PROTECT,
        related_name="rights_decisions",
    )
    decision: Any = models.CharField(max_length=16, choices=ContentSource.RightsStatus.choices)
    provenance_basis: Any = models.CharField(
        max_length=24, choices=ContentSource.Provenance.choices, blank=True
    )
    rights_holder: Any = models.CharField(max_length=255, blank=True)
    license_name: Any = models.CharField(max_length=255, blank=True)
    license_url: Any = models.URLField(max_length=1000, blank=True)
    publisher: Any = models.CharField(max_length=255, blank=True)
    attribution: Any = models.TextField(blank=True)
    change_disclosure: Any = models.TextField(blank=True)
    approved_scope: Any = models.TextField(blank=True)
    permits_internal_review_storage: Any = models.BooleanField(default=False)
    permits_derivative_creation: Any = models.BooleanField(default=False)
    permits_translation: Any = models.BooleanField(default=False)
    permits_commercial_learner_delivery: Any = models.BooleanField(default=False)
    permits_external_processor: Any = models.BooleanField(default=False)
    expires_at: Any = models.DateField(null=True, blank=True)
    recheck_at: Any = models.DateField(null=True, blank=True)
    source_updated_at: Any = models.DateField(null=True, blank=True)
    takedown_contact: Any = models.CharField(max_length=255, blank=True)
    reviewer: Any = models.CharField(max_length=255)
    notes: Any = models.TextField()
    idempotency_key: Any = models.CharField(max_length=255, unique=True)
    request_fingerprint: Any = models.CharField(max_length=64)
    decided_at: Any = models.DateTimeField()

    objects: Any = GovernedReadOnlyManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
        ordering = ("snapshot", "decided_at", "created_at")
        indexes = [models.Index(fields=("snapshot", "decision", "decided_at"))]

    def save(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError(
            "External rights decisions may only be appended by the atomic rights service."
        )

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("External dataset rights decisions cannot be deleted.")


class ExternalCandidateAdaptation(UUIDTimeStampedModel):
    """Immutable reviewed derivative; imported source candidates are never edited in place."""

    class TransformationMethod(models.TextChoices):
        RATIONALE = "RATIONALE", "Rationale authoring"
        TRANSLATION = "TRANSLATION", "Translation"
        FOUR_OPTION = "FOUR_OPTION", "Four-option adaptation"
        COMBINED = "COMBINED", "Translation/four-option/rationale adaptation"

    candidate: Any = models.ForeignKey(
        ExternalQuestionCandidate,
        on_delete=models.PROTECT,
        related_name="adaptations",
    )
    provenance: Any = models.ForeignKey(
        ExternalCandidateProvenance,
        on_delete=models.PROTECT,
        related_name="adaptations",
    )
    revision_number: Any = models.PositiveIntegerField()
    parent: Any = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        related_name="revisions",
        null=True,
        blank=True,
    )
    target_language: Any = models.CharField(max_length=16, default="en")
    stem: Any = models.TextField()
    options: Any = models.JSONField(default=list)
    correct_label: Any = models.CharField(max_length=1)
    explanation: Any = models.TextField()
    option_lineage: Any = models.JSONField(default=dict)
    transformation_method: Any = models.CharField(
        max_length=24, choices=TransformationMethod.choices
    )
    transformation_version: Any = models.CharField(max_length=80)
    transformation_notes: Any = models.TextField()
    evidence_citations: Any = models.JSONField(default=list)
    mapped_concept: Any = models.ForeignKey(
        "curriculum.Concept",
        on_delete=models.PROTECT,
        related_name="external_candidate_adaptations",
    )
    mapped_weightage_entry: Any = models.ForeignKey(
        "curriculum.WeightageEntry",
        on_delete=models.PROTECT,
        related_name="external_candidate_adaptations",
    )
    taxonomy_map_version: Any = models.CharField(max_length=80)
    source_candidate_hash: Any = models.CharField(max_length=64)
    source_record_hash: Any = models.CharField(max_length=64)
    payload_hash: Any = models.CharField(max_length=64, unique=True, editable=False)
    idempotency_key: Any = models.CharField(max_length=255, unique=True)
    request_fingerprint: Any = models.CharField(max_length=64)
    authored_by: Any = models.CharField(max_length=255)
    authored_at: Any = models.DateTimeField()

    objects: Any = GovernedReadOnlyManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
        ordering = ("candidate", "revision_number")
        constraints = [
            models.UniqueConstraint(
                fields=("candidate", "revision_number"),
                name="qb_external_adaptation_revision_unique",
            ),
            models.CheckConstraint(
                condition=Q(revision_number__gte=1),
                name="qb_external_adaptation_revision_positive",
            ),
        ]
        indexes = [models.Index(fields=("candidate", "revision_number"))]

    def canonical_payload(self) -> dict[str, Any]:
        return {
            "authored_at": self.authored_at.isoformat() if self.authored_at else "",
            "authored_by": self.authored_by.strip(),
            "candidate_id": str(self.candidate_id or ""),
            "correct_label": self.correct_label.strip().upper(),
            "evidence_citations": self.evidence_citations,
            "explanation": self.explanation.strip(),
            "mapped_concept_id": str(self.mapped_concept_id or ""),
            "mapped_weightage_entry_id": str(self.mapped_weightage_entry_id or ""),
            "option_lineage": self.option_lineage,
            "options": self.options,
            "parent_id": str(self.parent_id or ""),
            "provenance_id": str(self.provenance_id or ""),
            "revision_number": self.revision_number,
            "source_candidate_hash": self.source_candidate_hash,
            "source_record_hash": self.source_record_hash,
            "stem": self.stem.strip(),
            "target_language": self.target_language.strip().casefold(),
            "taxonomy_map_version": self.taxonomy_map_version,
            "transformation_method": self.transformation_method,
            "transformation_notes": self.transformation_notes.strip(),
            "transformation_version": self.transformation_version.strip(),
        }

    def computed_payload_hash(self) -> str:
        payload = json.dumps(
            self.canonical_payload(), sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def clean(self) -> None:
        super().clean()
        errors: dict[str, str] = {}
        if (
            self.provenance_id
            and self.candidate_id
            and self.provenance.candidate_id != self.candidate_id
        ):
            errors["provenance"] = "Adaptation provenance must belong to its candidate."
        if self.parent_id and self.candidate_id and self.parent.candidate_id != self.candidate_id:
            errors["parent"] = "Parent adaptation must belong to the same candidate."
        if (
            self.source_candidate_hash
            and self.candidate_id
            and self.source_candidate_hash != self.candidate.content_hash
        ):
            errors["source_candidate_hash"] = "Candidate hash snapshot does not match."
        if (
            self.source_record_hash
            and self.provenance_id
            and self.source_record_hash != self.provenance.source_record_hash
        ):
            errors["source_record_hash"] = "Source-row hash snapshot does not match."
        if not self.stem.strip():
            errors["stem"] = "Adapted stem is required."
        if not self.explanation.strip():
            errors["explanation"] = "Reviewed explanation is required."
        if not self.authored_by.strip():
            errors["authored_by"] = "Named author is required."
        if not self.transformation_notes.strip() or not self.transformation_version.strip():
            errors["transformation_notes"] = "Versioned transformation notes are required."
        if not isinstance(self.options, list) or len(self.options) != 4:
            errors["options"] = "Adaptation requires exactly four options."
        else:
            labels = [str(option.get("label", "")).strip().upper() for option in self.options]
            if labels != list("ABCD"):
                errors["options"] = "Adapted option labels must be exactly A, B, C, D in order."
            if any(
                not isinstance(option, dict)
                or not str(option.get("text", "")).strip()
                or not str(option.get("rationale", "")).strip()
                for option in self.options
            ):
                errors["options"] = "Every adapted option requires text and rationale."
        correct = self.correct_label.strip().upper()
        if correct not in set("ABCD"):
            errors["correct_label"] = "Adapted key must be A, B, C, or D."
        source_labels = {
            str(option.get("label", "")).strip().upper() for option in self.candidate.options
        }
        if not isinstance(self.option_lineage, dict):
            errors["option_lineage"] = "Option lineage must be an object."
        else:
            lineage = {
                str(target).strip().upper(): str(source).strip().upper()
                for target, source in self.option_lineage.items()
            }
            if set(lineage) != set("ABCD") or len(set(lineage.values())) != 4:
                errors["option_lineage"] = (
                    "Option lineage must map A-D to four unique source labels."
                )
            elif not set(lineage.values()).issubset(source_labels):
                errors["option_lineage"] = "Option lineage references a missing source option."
            elif (
                len(self.candidate.correct_labels) != 1
                or lineage.get(correct) != self.candidate.correct_labels[0]
            ):
                errors["option_lineage"] = "Adaptation must retain the exact source key lineage."
        if not isinstance(self.evidence_citations, list) or not self.evidence_citations:
            errors["evidence_citations"] = "At least one clinical evidence citation is required."
        elif any(
            not isinstance(citation, dict)
            or not str(citation.get("title", "")).strip()
            or not str(citation.get("url", "")).startswith("https://")
            for citation in self.evidence_citations
        ):
            errors["evidence_citations"] = "Each evidence citation requires a title and HTTPS URL."
        if (
            self.mapped_concept_id
            and self.mapped_weightage_entry_id
            and self.mapped_concept.topic.subject_id != self.mapped_weightage_entry.subject_id
        ):
            errors["mapped_weightage_entry"] = (
                "Adaptation concept and weightage entry must share a subject."
            )
        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError(
            "External adaptations may only be persisted by the adaptation service."
        )

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("External candidate adaptations cannot be deleted.")


class ExternalCandidateAdaptationDecision(UUIDTimeStampedModel):
    class Gate(models.TextChoices):
        EDITOR = "EDITOR", "Editorial adaptation review"
        INDEPENDENT = "INDEPENDENT", "Independent clinical/item review"

    adaptation: Any = models.ForeignKey(
        ExternalCandidateAdaptation,
        on_delete=models.PROTECT,
        related_name="decisions",
    )
    gate: Any = models.CharField(max_length=16, choices=Gate.choices)
    decision: Any = models.CharField(max_length=16, choices=ReviewStatus.choices)
    reviewer: Any = models.CharField(max_length=255)
    notes: Any = models.TextField()
    content_hash_snapshot: Any = models.CharField(max_length=64)
    idempotency_key: Any = models.CharField(max_length=255, unique=True)
    request_fingerprint: Any = models.CharField(max_length=64)
    decided_at: Any = models.DateTimeField()

    objects: Any = GovernedReadOnlyManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
        ordering = ("adaptation", "gate", "decided_at")
        constraints = [
            models.UniqueConstraint(
                fields=("adaptation", "gate"),
                name="qb_external_adaptation_gate_unique",
            )
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        raise ValidationError(
            "External adaptation decisions may only be appended by the review service."
        )

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("External adaptation decisions cannot be deleted.")


class LearningResourceQuerySet(models.QuerySet):
    def operational(self):
        return self._governed_eligibility(require_serving_lifecycle=True)

    def historical_disclosure_eligible(self):
        """Approved lesson content that has not been explicitly withdrawn."""

        return self._governed_eligibility(require_serving_lifecycle=False)

    def _governed_eligibility(self, *, require_serving_lifecycle: bool):
        allowed_provenance = (
            ContentSource.Provenance.ORIGINAL,
            ContentSource.Provenance.LICENSED,
            ContentSource.Provenance.OPEN_LICENSE,
            ContentSource.Provenance.PUBLIC_DOMAIN,
        )
        latest_source_reviews = {
            gate: ContentReviewDecision.objects.filter(
                source_id=OuterRef("source_id"),
                gate=gate,
            ).order_by("-decided_at", "-created_at", "-pk")
            for gate in ContentReviewDecision.SOURCE_GATES
        }
        lifecycle = Q()
        if require_serving_lifecycle:
            lifecycle &= Q(is_current=True, is_active=True)
        return (
            self.annotate(
                _resource_source_editorial_decision=Subquery(
                    latest_source_reviews[ContentReviewDecision.Gate.SOURCE_EDITORIAL].values(
                        "decision"
                    )[:1]
                ),
                _resource_source_editorial_target=Subquery(
                    latest_source_reviews[ContentReviewDecision.Gate.SOURCE_EDITORIAL].values(
                        "target_fingerprint"
                    )[:1]
                ),
                _resource_source_rights_decision=Subquery(
                    latest_source_reviews[ContentReviewDecision.Gate.SOURCE_RIGHTS].values(
                        "decision"
                    )[:1]
                ),
                _resource_source_rights_target=Subquery(
                    latest_source_reviews[ContentReviewDecision.Gate.SOURCE_RIGHTS].values(
                        "target_fingerprint"
                    )[:1]
                ),
            )
            .filter(
                lifecycle,
                external_id__isnull=False,
                approval_status=ReviewStatus.APPROVED,
                reviewed_at__isnull=False,
                source__approval_status=ReviewStatus.APPROVED,
                source__rights_status=ContentSource.RightsStatus.APPROVED,
                source__reviewed_at__isnull=False,
                source__review_target_fingerprint__gt="",
                source__provenance__in=allowed_provenance,
                _resource_source_editorial_decision=ReviewStatus.APPROVED,
                _resource_source_editorial_target=F("source__review_target_fingerprint"),
                _resource_source_rights_decision=ReviewStatus.APPROVED,
                _resource_source_rights_target=F("source__review_target_fingerprint"),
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
    REVIEW_BOUND_FIELDS = (
        "external_id",
        "title",
        "item_type",
        "development_only",
        "development_label",
    )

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

    objects: Any = ItemManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
        ordering = ("external_id",)
        indexes = [models.Index(fields=("is_active", "development_only"))]

    def __str__(self) -> str:
        return self.external_id

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self._state.adding:
            super().save(*args, **kwargs)
            return
        with transaction.atomic():
            list(
                ItemVersion.objects.select_for_update()
                .filter(item_id=self.pk)
                .order_by("pk")
                .values_list("pk", flat=True)
            )
            original = type(self).objects.select_for_update().get(pk=self.pk)
            review_started = original.versions.filter(
                Q(review_target_fingerprint__gt="")
                | Q(review_decisions__isnull=False)
                | Q(status__in=ItemVersion.LOCKED_CONTENT_STATUSES)
            ).exists()
            changed = [
                field
                for field in self.REVIEW_BOUND_FIELDS
                if getattr(original, field) != getattr(self, field)
            ]
            if review_started and changed:
                raise ValidationError(
                    "Reviewed item identity/classification is immutable; create a new item or "
                    f"revision. Changed fields: {', '.join(changed)}"
                )
            super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("Governed items cannot be deleted.")

    @property
    def latest_version(self) -> ItemVersion | None:
        return self.versions.order_by("-version_number").first()


class ItemVersionQuerySet(models.QuerySet):
    _BULK_PROTECTED_FIELDS = {
        "item",
        "item_id",
        "version_number",
        "stem",
        "stem_fingerprint",
        "explanation",
        "source",
        "source_id",
        "source_citation",
        "evidence_citations",
        "media_assets",
        "external_provenance",
        "external_provenance_id",
        "external_adaptation",
        "external_adaptation_id",
        "external_rights_decision",
        "external_rights_decision_id",
        "external_rights_provenance_basis",
        "external_rights_publisher",
        "external_rights_attribution",
        "external_rights_change_disclosure",
        "external_rights_approved_scope",
        "external_rights_permits_internal_review_storage",
        "external_rights_permits_derivative_creation",
        "external_rights_permits_translation",
        "external_rights_permits_commercial_learner_delivery",
        "external_rights_permits_external_processor",
        "external_rights_source_updated_at",
        "external_rights_takedown_contact",
        "external_rights_notes",
        "external_rights_material_terms",
        "question_style",
        "cognitive_level",
        "difficulty",
        "estimated_seconds",
        "content_hash",
        "rights_holder",
        "license_name",
        "license_url",
        "rights_notes",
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
        "review_target_fingerprint",
    }

    def operational(self) -> ItemVersionQuerySet:
        """The only item pool assessment assembly is allowed to consume."""

        return self._governed_eligibility(require_serving_lifecycle=True)

    def historical_review_eligible(self) -> ItemVersionQuerySet:
        """Reviewed content still legally/editorially eligible for historical disclosure."""

        return self._governed_eligibility(require_serving_lifecycle=False)

    def _governed_eligibility(
        self,
        *,
        require_serving_lifecycle: bool,
    ) -> ItemVersionQuerySet:
        """Apply governance checks, optionally requiring the current serving lifecycle."""

        allowed_provenance = (
            ContentSource.Provenance.ORIGINAL,
            ContentSource.Provenance.LICENSED,
            ContentSource.Provenance.OPEN_LICENSE,
            ContentSource.Provenance.PUBLIC_DOMAIN,
        )
        approved_editor = ExternalCandidateAdaptationDecision.objects.filter(
            adaptation_id=OuterRef("external_adaptation_id"),
            gate=ExternalCandidateAdaptationDecision.Gate.EDITOR,
            decision=ReviewStatus.APPROVED,
            content_hash_snapshot=OuterRef("external_adaptation__payload_hash"),
        )
        approved_independent = ExternalCandidateAdaptationDecision.objects.filter(
            adaptation_id=OuterRef("external_adaptation_id"),
            gate=ExternalCandidateAdaptationDecision.Gate.INDEPENDENT,
            decision=ReviewStatus.APPROVED,
            content_hash_snapshot=OuterRef("external_adaptation__payload_hash"),
        )
        newer_adaptation = ExternalCandidateAdaptation.objects.filter(
            candidate_id=OuterRef("external_adaptation__candidate_id"),
            revision_number__gt=OuterRef("external_adaptation__revision_number"),
        )
        latest_rights = ExternalDatasetRightsDecision.objects.filter(
            snapshot_id=OuterRef("external_provenance__snapshot_id")
        ).order_by("-decided_at", "-created_at", "-pk")
        latest_item_reviews = {
            gate: ContentReviewDecision.objects.filter(
                item_version_id=OuterRef("pk"),
                gate=gate,
            ).order_by("-decided_at", "-created_at", "-pk")
            for gate in ContentReviewDecision.ITEM_GATES
        }
        latest_source_reviews = {
            gate: ContentReviewDecision.objects.filter(
                source_id=OuterRef("source_id"),
                gate=gate,
            ).order_by("-decided_at", "-created_at", "-pk")
            for gate in ContentReviewDecision.SOURCE_GATES
        }
        today = timezone.localdate()
        internal_lineage = Q(
            external_provenance__isnull=True,
            external_adaptation__isnull=True,
        )
        latest_rights_matches_snapshot = Q(
            _external_rights_provenance=F("external_provenance__snapshot__rights_provenance"),
            _external_rights_holder=F("external_provenance__snapshot__rights_holder"),
            _external_rights_license_name=F("external_provenance__snapshot__rights_license_name"),
            _external_rights_license_url=F("external_provenance__snapshot__rights_license_url"),
            _external_rights_publisher=F("external_provenance__snapshot__rights_publisher"),
            _external_rights_attribution=F("external_provenance__snapshot__rights_attribution"),
            _external_rights_change_disclosure=F(
                "external_provenance__snapshot__rights_change_disclosure"
            ),
            _external_rights_notes=F("external_provenance__snapshot__rights_notes"),
        )
        latest_rights_matches_frozen = Q(
            _external_rights_provenance=F("external_rights_provenance_basis"),
            _external_rights_holder=F("rights_holder"),
            _external_rights_license_name=F("license_name"),
            _external_rights_license_url=F("license_url"),
            _external_rights_publisher=F("external_rights_publisher"),
            _external_rights_attribution=F("external_rights_attribution"),
            _external_rights_change_disclosure=F("external_rights_change_disclosure"),
            _external_rights_scope=F("external_rights_approved_scope"),
            _external_rights_permits_internal_review_storage=F(
                "external_rights_permits_internal_review_storage"
            ),
            _external_rights_permits_derivative_creation=F(
                "external_rights_permits_derivative_creation"
            ),
            _external_rights_permits_translation=F("external_rights_permits_translation"),
            _external_rights_permits_commercial_learner_delivery=F(
                "external_rights_permits_commercial_learner_delivery"
            ),
            _external_rights_permits_external_processor=F(
                "external_rights_permits_external_processor"
            ),
            _external_rights_takedown_contact=F("external_rights_takedown_contact"),
            _external_rights_notes=F("external_rights_notes"),
        )
        snapshot_rights_matches_frozen = Q(
            external_provenance__snapshot__rights_provenance=F("external_rights_provenance_basis"),
            external_provenance__snapshot__rights_holder=F("rights_holder"),
            external_provenance__snapshot__rights_license_name=F("license_name"),
            external_provenance__snapshot__rights_license_url=F("license_url"),
            external_provenance__snapshot__rights_publisher=F("external_rights_publisher"),
            external_provenance__snapshot__rights_attribution=F("external_rights_attribution"),
            external_provenance__snapshot__rights_change_disclosure=F(
                "external_rights_change_disclosure"
            ),
            external_provenance__snapshot__rights_notes=F("external_rights_notes"),
        )
        source_rights_matches_frozen = Q(
            source__provenance=F("external_rights_provenance_basis"),
            source__rights_holder=F("rights_holder"),
            source__license_name=F("license_name"),
            source__license_url=F("license_url"),
            source__publisher=F("external_rights_publisher"),
            source__rights_notes=F("external_rights_notes"),
        )
        bound_rights_decision_matches_frozen = Q(
            external_rights_decision__snapshot=F("external_provenance__snapshot"),
            external_rights_decision__decision=ContentSource.RightsStatus.APPROVED,
            external_rights_decision__provenance_basis=F("external_rights_provenance_basis"),
            external_rights_decision__rights_holder=F("rights_holder"),
            external_rights_decision__license_name=F("license_name"),
            external_rights_decision__license_url=F("license_url"),
            external_rights_decision__publisher=F("external_rights_publisher"),
            external_rights_decision__attribution=F("external_rights_attribution"),
            external_rights_decision__change_disclosure=F("external_rights_change_disclosure"),
            external_rights_decision__approved_scope=F("external_rights_approved_scope"),
            external_rights_decision__permits_internal_review_storage=F(
                "external_rights_permits_internal_review_storage"
            ),
            external_rights_decision__permits_derivative_creation=F(
                "external_rights_permits_derivative_creation"
            ),
            external_rights_decision__permits_translation=F("external_rights_permits_translation"),
            external_rights_decision__permits_commercial_learner_delivery=F(
                "external_rights_permits_commercial_learner_delivery"
            ),
            external_rights_decision__permits_external_processor=F(
                "external_rights_permits_external_processor"
            ),
            external_rights_decision__takedown_contact=F("external_rights_takedown_contact"),
            external_rights_decision__notes=F("external_rights_notes"),
        )
        canonical_rights_matches_frozen = Q(
            _frozen_json_provenance=F("external_rights_provenance_basis"),
            _frozen_json_rights_holder=F("rights_holder"),
            _frozen_json_license_name=F("license_name"),
            _frozen_json_license_url=F("license_url"),
            _frozen_json_publisher=F("external_rights_publisher"),
            _frozen_json_attribution=F("external_rights_attribution"),
            _frozen_json_change_disclosure=F("external_rights_change_disclosure"),
            _frozen_json_scope=F("external_rights_approved_scope"),
            _frozen_json_permits_internal_review_storage=F(
                "_frozen_permits_internal_review_storage_text"
            ),
            _frozen_json_permits_derivative_creation=F("_frozen_permits_derivative_creation_text"),
            _frozen_json_permits_translation=F("_frozen_permits_translation_text"),
            _frozen_json_permits_commercial_learner_delivery=F(
                "_frozen_permits_commercial_learner_delivery_text"
            ),
            _frozen_json_permits_external_processor=F("_frozen_permits_external_processor_text"),
            _frozen_json_source_updated_at=F("_frozen_source_updated_at_text"),
            _frozen_json_takedown_contact=F("external_rights_takedown_contact"),
            _frozen_json_notes=F("external_rights_notes"),
        )
        rights_source_dates_match = Q(
            _external_rights_source_updated_at__isnull=True,
            external_provenance__snapshot__rights_source_updated_at__isnull=True,
            external_rights_source_updated_at__isnull=True,
        ) | (
            Q(
                _external_rights_source_updated_at=F(
                    "external_provenance__snapshot__rights_source_updated_at"
                )
            )
            & Q(_external_rights_source_updated_at=F("external_rights_source_updated_at"))
        )
        bound_rights_source_date_matches = Q(
            external_rights_decision__source_updated_at__isnull=True,
            external_rights_source_updated_at__isnull=True,
        ) | Q(external_rights_decision__source_updated_at=F("external_rights_source_updated_at"))
        external_lineage = (
            Q(
                external_provenance__isnull=False,
                external_adaptation__isnull=False,
                external_rights_decision__isnull=False,
                _external_editor_approved=True,
                _external_independent_approved=True,
                _external_has_newer_adaptation=False,
                _external_latest_rights_decision=ContentSource.RightsStatus.APPROVED,
                external_adaptation__candidate=F("external_provenance__candidate"),
                external_adaptation__provenance=F("external_provenance"),
                external_adaptation__source_candidate_hash=F(
                    "external_provenance__candidate__content_hash"
                ),
                external_adaptation__source_record_hash=F(
                    "external_provenance__source_record_hash"
                ),
                external_adaptation__mapped_concept=F(
                    "external_provenance__candidate__mapped_concept"
                ),
                external_adaptation__mapped_weightage_entry=F(
                    "external_provenance__candidate__mapped_weightage_entry"
                ),
                external_adaptation__taxonomy_map_version=F(
                    "external_provenance__candidate__taxonomy_map_version"
                ),
                external_adaptation__candidate__mapping_status=(
                    ExternalQuestionCandidate.MappingStatus.HUMAN_REVIEWED
                ),
                external_adaptation__candidate__status=(ExternalQuestionCandidate.Status.PROMOTED),
                external_adaptation__candidate__promoted_version=F("pk"),
                external_rights_permits_derivative_creation=True,
                external_rights_permits_commercial_learner_delivery=True,
            )
            & latest_rights_matches_snapshot
            & latest_rights_matches_frozen
            & snapshot_rights_matches_frozen
            & source_rights_matches_frozen
            & bound_rights_decision_matches_frozen
            & bound_rights_source_date_matches
            & canonical_rights_matches_frozen
            & rights_source_dates_match
            & (
                ~Q(
                    external_adaptation__transformation_method__in=(
                        ExternalCandidateAdaptation.TransformationMethod.TRANSLATION,
                        ExternalCandidateAdaptation.TransformationMethod.COMBINED,
                    )
                )
                | Q(external_rights_permits_translation=True)
            )
            & (
                Q(_external_rights_expires_at__isnull=True)
                | Q(_external_rights_expires_at__gte=today)
            )
            & (
                Q(_external_rights_recheck_at__isnull=True)
                | Q(_external_rights_recheck_at__gte=today)
            )
            & ~Q(_external_rights_scope="")
            & ~Q(_external_rights_takedown_contact="")
            & ~Q(external_rights_material_terms={})
        )
        lifecycle = Q(item__development_only=False)
        if require_serving_lifecycle:
            lifecycle &= Q(
                status=ItemVersion.Status.OPERATIONAL,
                is_current=True,
                item__is_active=True,
            )
        return (
            self.annotate(
                _external_editor_approved=Exists(approved_editor),
                _external_independent_approved=Exists(approved_independent),
                _external_has_newer_adaptation=Exists(newer_adaptation),
                _external_latest_rights_decision=Subquery(latest_rights.values("decision")[:1]),
                _external_rights_expires_at=Subquery(latest_rights.values("expires_at")[:1]),
                _external_rights_recheck_at=Subquery(latest_rights.values("recheck_at")[:1]),
                _external_rights_provenance=Subquery(latest_rights.values("provenance_basis")[:1]),
                _external_rights_holder=Subquery(latest_rights.values("rights_holder")[:1]),
                _external_rights_license_name=Subquery(latest_rights.values("license_name")[:1]),
                _external_rights_license_url=Subquery(latest_rights.values("license_url")[:1]),
                _external_rights_publisher=Subquery(latest_rights.values("publisher")[:1]),
                _external_rights_attribution=Subquery(latest_rights.values("attribution")[:1]),
                _external_rights_change_disclosure=Subquery(
                    latest_rights.values("change_disclosure")[:1]
                ),
                _external_rights_notes=Subquery(latest_rights.values("notes")[:1]),
                _external_rights_source_updated_at=Subquery(
                    latest_rights.values("source_updated_at")[:1]
                ),
                _external_rights_scope=Subquery(latest_rights.values("approved_scope")[:1]),
                _external_rights_takedown_contact=Subquery(
                    latest_rights.values("takedown_contact")[:1]
                ),
                _external_rights_permits_internal_review_storage=Subquery(
                    latest_rights.values("permits_internal_review_storage")[:1]
                ),
                _external_rights_permits_derivative_creation=Subquery(
                    latest_rights.values("permits_derivative_creation")[:1]
                ),
                _external_rights_permits_translation=Subquery(
                    latest_rights.values("permits_translation")[:1]
                ),
                _external_rights_permits_commercial_learner_delivery=Subquery(
                    latest_rights.values("permits_commercial_learner_delivery")[:1]
                ),
                _external_rights_permits_external_processor=Subquery(
                    latest_rights.values("permits_external_processor")[:1]
                ),
                _frozen_json_provenance=KeyTextTransform(
                    "provenance_basis", "external_rights_material_terms"
                ),
                _frozen_json_rights_holder=KeyTextTransform(
                    "rights_holder", "external_rights_material_terms"
                ),
                _frozen_json_license_name=KeyTextTransform(
                    "license_name", "external_rights_material_terms"
                ),
                _frozen_json_license_url=KeyTextTransform(
                    "license_url", "external_rights_material_terms"
                ),
                _frozen_json_publisher=KeyTextTransform(
                    "publisher", "external_rights_material_terms"
                ),
                _frozen_json_attribution=KeyTextTransform(
                    "attribution", "external_rights_material_terms"
                ),
                _frozen_json_change_disclosure=KeyTextTransform(
                    "change_disclosure", "external_rights_material_terms"
                ),
                _frozen_json_scope=KeyTextTransform(
                    "approved_scope", "external_rights_material_terms"
                ),
                _frozen_json_permits_internal_review_storage=KeyTextTransform(
                    "permits_internal_review_storage", "external_rights_material_terms"
                ),
                _frozen_json_permits_derivative_creation=KeyTextTransform(
                    "permits_derivative_creation", "external_rights_material_terms"
                ),
                _frozen_json_permits_translation=KeyTextTransform(
                    "permits_translation", "external_rights_material_terms"
                ),
                _frozen_json_permits_commercial_learner_delivery=KeyTextTransform(
                    "permits_commercial_learner_delivery", "external_rights_material_terms"
                ),
                _frozen_json_permits_external_processor=KeyTextTransform(
                    "permits_external_processor", "external_rights_material_terms"
                ),
                _frozen_json_source_updated_at=KeyTextTransform(
                    "source_updated_at", "external_rights_material_terms"
                ),
                _frozen_json_takedown_contact=KeyTextTransform(
                    "takedown_contact", "external_rights_material_terms"
                ),
                _frozen_json_notes=KeyTextTransform("notes", "external_rights_material_terms"),
                _frozen_source_updated_at_text=Coalesce(
                    Cast("external_rights_source_updated_at", output_field=CharField()),
                    Value(""),
                ),
                _frozen_permits_internal_review_storage_text=Case(
                    When(external_rights_permits_internal_review_storage=True, then=Value("true")),
                    default=Value("false"),
                    output_field=CharField(),
                ),
                _frozen_permits_derivative_creation_text=Case(
                    When(external_rights_permits_derivative_creation=True, then=Value("true")),
                    default=Value("false"),
                    output_field=CharField(),
                ),
                _frozen_permits_translation_text=Case(
                    When(external_rights_permits_translation=True, then=Value("true")),
                    default=Value("false"),
                    output_field=CharField(),
                ),
                _frozen_permits_commercial_learner_delivery_text=Case(
                    When(
                        external_rights_permits_commercial_learner_delivery=True,
                        then=Value("true"),
                    ),
                    default=Value("false"),
                    output_field=CharField(),
                ),
                _frozen_permits_external_processor_text=Case(
                    When(external_rights_permits_external_processor=True, then=Value("true")),
                    default=Value("false"),
                    output_field=CharField(),
                ),
                _review_medical_decision=Subquery(
                    latest_item_reviews[ContentReviewDecision.Gate.MEDICAL].values("decision")[:1]
                ),
                _review_medical_target=Subquery(
                    latest_item_reviews[ContentReviewDecision.Gate.MEDICAL].values(
                        "target_fingerprint"
                    )[:1]
                ),
                _review_item_writing_decision=Subquery(
                    latest_item_reviews[ContentReviewDecision.Gate.ITEM_WRITING].values("decision")[
                        :1
                    ]
                ),
                _review_item_writing_target=Subquery(
                    latest_item_reviews[ContentReviewDecision.Gate.ITEM_WRITING].values(
                        "target_fingerprint"
                    )[:1]
                ),
                _review_item_source_decision=Subquery(
                    latest_item_reviews[ContentReviewDecision.Gate.ITEM_SOURCE].values("decision")[
                        :1
                    ]
                ),
                _review_item_source_target=Subquery(
                    latest_item_reviews[ContentReviewDecision.Gate.ITEM_SOURCE].values(
                        "target_fingerprint"
                    )[:1]
                ),
                _review_item_rights_decision=Subquery(
                    latest_item_reviews[ContentReviewDecision.Gate.ITEM_RIGHTS].values("decision")[
                        :1
                    ]
                ),
                _review_item_rights_target=Subquery(
                    latest_item_reviews[ContentReviewDecision.Gate.ITEM_RIGHTS].values(
                        "target_fingerprint"
                    )[:1]
                ),
                _review_source_editorial_decision=Subquery(
                    latest_source_reviews[ContentReviewDecision.Gate.SOURCE_EDITORIAL].values(
                        "decision"
                    )[:1]
                ),
                _review_source_editorial_target=Subquery(
                    latest_source_reviews[ContentReviewDecision.Gate.SOURCE_EDITORIAL].values(
                        "target_fingerprint"
                    )[:1]
                ),
                _review_source_rights_decision=Subquery(
                    latest_source_reviews[ContentReviewDecision.Gate.SOURCE_RIGHTS].values(
                        "decision"
                    )[:1]
                ),
                _review_source_rights_target=Subquery(
                    latest_source_reviews[ContentReviewDecision.Gate.SOURCE_RIGHTS].values(
                        "target_fingerprint"
                    )[:1]
                ),
            )
            .filter(internal_lineage | external_lineage)
            .filter(
                lifecycle,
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
                review_target_fingerprint__gt="",
                source__review_target_fingerprint__gt="",
                _review_medical_decision=ReviewStatus.APPROVED,
                _review_medical_target=F("review_target_fingerprint"),
                _review_item_writing_decision=ReviewStatus.APPROVED,
                _review_item_writing_target=F("review_target_fingerprint"),
                _review_item_source_decision=ReviewStatus.APPROVED,
                _review_item_source_target=F("review_target_fingerprint"),
                _review_item_rights_decision=ReviewStatus.APPROVED,
                _review_item_rights_target=F("review_target_fingerprint"),
                _review_source_editorial_decision=ReviewStatus.APPROVED,
                _review_source_editorial_target=F("source__review_target_fingerprint"),
                _review_source_rights_decision=ReviewStatus.APPROVED,
                _review_source_rights_target=F("source__review_target_fingerprint"),
            )
            .filter(
                Q(external_provenance__isnull=True)
                | Q(
                    external_provenance__snapshot__rights_status=(
                        ContentSource.RightsStatus.APPROVED
                    )
                )
            )
            .exclude(
                Q(source__reviewed_by="")
                | Q(medical_reviewer="")
                | Q(item_writing_reviewer="")
                | Q(source_reviewer="")
                | Q(rights_reviewer="")
            )
        )

    def update(self, **kwargs: Any) -> int:
        if self._BULK_PROTECTED_FIELDS.intersection(kwargs):
            raise ValidationError(
                "Question content, lineage, and review projections cannot be bulk-updated."
            )
        if "status" in kwargs and kwargs["status"] not in {
            ItemVersion.Status.RETIRED,
            ItemVersion.Status.QUARANTINED,
        }:
            raise ValidationError(
                "Bulk item-version transitions may only retire or quarantine content."
            )
        if "is_current" in kwargs and kwargs["is_current"] is not False:
            raise ValidationError("Bulk item-version updates cannot create a serving pointer.")
        return super().update(**kwargs)

    def bulk_update(
        self,
        objs: Any,
        fields: Any,
        batch_size: int | None = None,
    ) -> int:
        field_names = set(fields)
        if self._BULK_PROTECTED_FIELDS.intersection(field_names) or {
            "status",
            "is_current",
        }.intersection(field_names):
            raise ValidationError(
                "Question content, lineage, review projections, and serving state cannot be "
                "bulk-updated."
            )
        return super().bulk_update(objs, fields, batch_size=batch_size)

    def bulk_create(
        self,
        objs: Any,
        batch_size: int | None = None,
        ignore_conflicts: bool = False,
        update_conflicts: bool = False,
        update_fields: Any = None,
        unique_fields: Any = None,
    ) -> Any:
        objects = list(objs)
        if update_conflicts:
            raise ValidationError(
                "Item-version bulk upserts are prohibited; create a governed revision."
            )
        forged_review_state = any(
            obj.review_target_fingerprint
            or any(
                status != ReviewStatus.PENDING or reviewer or reviewed_at is not None
                for status, reviewer, reviewed_at in (
                    (
                        obj.medical_review_status,
                        obj.medical_reviewer,
                        obj.medical_reviewed_at,
                    ),
                    (
                        obj.item_writing_review_status,
                        obj.item_writing_reviewer,
                        obj.item_writing_reviewed_at,
                    ),
                    (
                        obj.source_review_status,
                        obj.source_reviewer,
                        obj.source_reviewed_at,
                    ),
                    (
                        obj.rights_review_status,
                        obj.rights_reviewer,
                        obj.rights_reviewed_at,
                    ),
                )
            )
            for obj in objects
        )
        if forged_review_state:
            raise ValidationError(
                "Item review state must be recorded through the governed review service."
            )
        if any(obj.status == ItemVersion.Status.OPERATIONAL for obj in objects):
            raise ValidationError(
                "Use the gated promote_to_operational service to publish an item version."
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
        raise ValidationError("Governed item versions cannot be deleted.")


ItemVersionManager: Any = models.Manager.from_queryset(ItemVersionQuerySet)


class ItemVersion(UUIDTimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        MEDICAL_REVIEW = "MEDICAL_REVIEW", "Medical review"
        FIELD_TEST = "FIELD_TEST", "Field test"
        OPERATIONAL = "OPERATIONAL", "Operational"
        RETIRED = "RETIRED", "Retired"
        QUARANTINED = "QUARANTINED", "Quarantined"

    class QuestionStyle(models.TextChoices):
        CLINICAL_VIGNETTE = "CLINICAL_VIGNETTE", "Clinical vignette"
        DIRECT = "DIRECT", "Direct question"
        DATA_INTERPRETATION = "DATA_INTERPRETATION", "Data interpretation"
        CALCULATION = "CALCULATION", "Calculation"
        SEQUENTIAL_REASONING = "SEQUENTIAL_REASONING", "Sequential reasoning"

    class CognitiveLevel(models.TextChoices):
        RECALL = "RECALL", "Recall"
        UNDERSTANDING = "UNDERSTANDING", "Understanding"
        APPLICATION = "APPLICATION", "Application"
        REASONING = "REASONING", "Reasoning"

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
        "evidence_citations",
        "media_assets",
        "external_provenance_id",
        "external_adaptation_id",
        "external_rights_decision_id",
        "external_rights_provenance_basis",
        "external_rights_publisher",
        "external_rights_attribution",
        "external_rights_change_disclosure",
        "external_rights_approved_scope",
        "external_rights_permits_internal_review_storage",
        "external_rights_permits_derivative_creation",
        "external_rights_permits_translation",
        "external_rights_permits_commercial_learner_delivery",
        "external_rights_permits_external_processor",
        "external_rights_source_updated_at",
        "external_rights_takedown_contact",
        "external_rights_notes",
        "external_rights_material_terms",
        "question_style",
        "cognitive_level",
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
        "review_target_fingerprint",
    )
    REVIEW_BOUND_CONTENT_FIELDS = (
        "item_id",
        "version_number",
        "stem",
        "explanation",
        "source_id",
        "source_citation",
        "evidence_citations",
        "media_assets",
        "external_provenance_id",
        "external_adaptation_id",
        "external_rights_decision_id",
        "external_rights_provenance_basis",
        "external_rights_publisher",
        "external_rights_attribution",
        "external_rights_change_disclosure",
        "external_rights_approved_scope",
        "external_rights_permits_internal_review_storage",
        "external_rights_permits_derivative_creation",
        "external_rights_permits_translation",
        "external_rights_permits_commercial_learner_delivery",
        "external_rights_permits_external_processor",
        "external_rights_source_updated_at",
        "external_rights_takedown_contact",
        "external_rights_notes",
        "external_rights_material_terms",
        "question_style",
        "cognitive_level",
        "difficulty",
        "estimated_seconds",
        "rights_holder",
        "license_name",
        "license_url",
        "rights_notes",
    )
    REVIEW_PROJECTION_FIELDS = (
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
        "review_target_fingerprint",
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
    evidence_citations: Any = models.JSONField(default=list, blank=True)
    media_assets: Any = models.JSONField(
        default=list,
        blank=True,
        help_text=(
            "Immutable original-media metadata. Files remain backend-owned and are delivered "
            "only through an attempt-bound opaque question token."
        ),
    )
    external_provenance: Any = models.ForeignKey(
        ExternalCandidateProvenance,
        on_delete=models.PROTECT,
        related_name="governed_versions",
        null=True,
        blank=True,
        help_text="Exact staged source row selected for a governed external draft.",
    )
    external_adaptation: Any = models.OneToOneField(
        ExternalCandidateAdaptation,
        on_delete=models.PROTECT,
        related_name="governed_version",
        null=True,
        blank=True,
        help_text="Approved immutable derivative consumed for this external governed draft.",
    )
    external_rights_decision: Any = models.ForeignKey(
        ExternalDatasetRightsDecision,
        on_delete=models.PROTECT,
        related_name="governed_versions",
        null=True,
        blank=True,
        editable=False,
        help_text="Rights approval whose material terms were frozen into this governed draft.",
    )
    external_rights_provenance_basis: Any = models.CharField(
        max_length=24,
        blank=True,
        editable=False,
    )
    external_rights_publisher: Any = models.CharField(
        max_length=255,
        blank=True,
        editable=False,
    )
    external_rights_attribution: Any = models.TextField(blank=True, editable=False)
    external_rights_change_disclosure: Any = models.TextField(blank=True, editable=False)
    external_rights_approved_scope: Any = models.TextField(blank=True, editable=False)
    external_rights_permits_internal_review_storage: Any = models.BooleanField(
        default=False,
        editable=False,
    )
    external_rights_permits_derivative_creation: Any = models.BooleanField(
        default=False,
        editable=False,
    )
    external_rights_permits_translation: Any = models.BooleanField(
        default=False,
        editable=False,
    )
    external_rights_permits_commercial_learner_delivery: Any = models.BooleanField(
        default=False,
        editable=False,
    )
    external_rights_permits_external_processor: Any = models.BooleanField(
        default=False,
        editable=False,
    )
    external_rights_source_updated_at: Any = models.DateField(
        null=True,
        blank=True,
        editable=False,
    )
    external_rights_takedown_contact: Any = models.CharField(
        max_length=255,
        blank=True,
        editable=False,
    )
    external_rights_notes: Any = models.TextField(blank=True, editable=False)
    external_rights_material_terms: Any = models.JSONField(
        default=dict,
        blank=True,
        editable=False,
    )
    question_style: Any = models.CharField(
        max_length=32,
        choices=QuestionStyle.choices,
        default=QuestionStyle.DIRECT,
    )
    cognitive_level: Any = models.CharField(
        max_length=24,
        choices=CognitiveLevel.choices,
        default=CognitiveLevel.UNDERSTANDING,
    )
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
    review_target_fingerprint: Any = models.CharField(
        max_length=64,
        blank=True,
        editable=False,
        db_index=True,
    )

    objects: Any = ItemVersionManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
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
        if {
            "_allow_operational_transition",
            "_allow_review_projection_update",
        }.intersection(kwargs):
            raise ValidationError("Item review/serving override capabilities are not accepted.")
        self.stem_fingerprint = stem_fingerprint(self.stem)
        try:
            self.media_assets = normalize_media_assets(self.media_assets)
        except MediaAssetValidationError as exc:
            raise ValidationError({"media_assets": str(exc)}) from exc
        if self._state.adding:
            has_review_projection = bool(self.review_target_fingerprint) or any(
                status != ReviewStatus.PENDING or reviewer or reviewed_at is not None
                for status, reviewer, reviewed_at in (
                    (
                        self.medical_review_status,
                        self.medical_reviewer,
                        self.medical_reviewed_at,
                    ),
                    (
                        self.item_writing_review_status,
                        self.item_writing_reviewer,
                        self.item_writing_reviewed_at,
                    ),
                    (
                        self.source_review_status,
                        self.source_reviewer,
                        self.source_reviewed_at,
                    ),
                    (
                        self.rights_review_status,
                        self.rights_reviewer,
                        self.rights_reviewed_at,
                    ),
                )
            )
            if has_review_projection:
                raise ValidationError(
                    "Item review state must be recorded through the governed review service."
                )
            if self.status == self.Status.OPERATIONAL:
                raise ValidationError(
                    "Use the gated promote_to_operational service to publish an item version."
                )
            super().save(*args, **kwargs)
            return
        with transaction.atomic():
            original = type(self).objects.select_for_update().get(pk=self.pk)
            projection_changed = any(
                getattr(original, field) != getattr(self, field)
                for field in self.REVIEW_PROJECTION_FIELDS
            )
            if projection_changed:
                raise ValidationError(
                    "Item review state must be recorded through the governed review service."
                )
            review_started = (
                bool(original.review_target_fingerprint)
                or original.review_decisions.exists()
                or any(
                    status != ReviewStatus.PENDING
                    for status in (
                        original.medical_review_status,
                        original.item_writing_review_status,
                        original.source_review_status,
                        original.rights_review_status,
                    )
                )
            )
            if review_started:
                changed_after_review = [
                    field
                    for field in self.REVIEW_BOUND_CONTENT_FIELDS
                    if getattr(original, field) != getattr(self, field)
                ]
                if changed_after_review:
                    raise ValidationError(
                        "Reviewed content/lineage is immutable; create a new version/revision. "
                        f"Changed fields: {', '.join(changed_after_review)}"
                    )
            if (
                original.review_target_fingerprint
                and self.review_target_fingerprint != original.review_target_fingerprint
            ):
                raise ValidationError("An item review fingerprint cannot be changed.")
            if original.status in self.LOCKED_CONTENT_STATUSES:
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
                and original.status != self.Status.OPERATIONAL
            ):
                raise ValidationError(
                    "Use the gated promote_to_operational service to publish an item version."
                )
            super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        raise ValidationError("Governed item versions cannot be deleted.")

    @property
    def content_is_locked(self) -> bool:
        return self.status in self.LOCKED_CONTENT_STATUSES

    @property
    def review_has_started(self) -> bool:
        return (
            bool(self.review_target_fingerprint)
            or any(
                status != ReviewStatus.PENDING
                for status in (
                    self.medical_review_status,
                    self.item_writing_review_status,
                    self.source_review_status,
                    self.rights_review_status,
                )
            )
            or (not self._state.adding and self.review_decisions.exists())
        )


class ItemOption(UUIDTimeStampedModel):
    version: Any = models.ForeignKey(ItemVersion, on_delete=models.CASCADE, related_name="options")
    position: Any = models.PositiveSmallIntegerField()
    label: Any = models.CharField(max_length=1)
    text: Any = models.TextField()
    is_correct: Any = models.BooleanField(default=False)
    rationale: Any = models.TextField(blank=True)

    objects: Any = ReviewBoundChildManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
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
        if not self.version_id:
            super().save(*args, **kwargs)
            return
        with transaction.atomic():
            ReviewBoundChildQuerySet._lock_mutable_versions({self.version_id})
            super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        with transaction.atomic():
            ReviewBoundChildQuerySet._lock_mutable_versions({self.version_id})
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

    objects: Any = ReviewBoundChildManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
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
        if not self.version_id:
            super().save(*args, **kwargs)
            return
        with transaction.atomic():
            ReviewBoundChildQuerySet._lock_mutable_versions({self.version_id})
            super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        with transaction.atomic():
            ReviewBoundChildQuerySet._lock_mutable_versions({self.version_id})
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
    target_fingerprint: Any = models.CharField(max_length=64, blank=True)
    decided_at: Any = models.DateTimeField(default=timezone.now)

    objects: Any = AppendOnlyReviewDecisionManager()
    governed_base: Any = GovernedReadOnlyManager()

    class Meta:
        base_manager_name = "governed_base"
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
        raise ValidationError(
            "Content review decisions are append-only and must use the governed review service."
        )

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
