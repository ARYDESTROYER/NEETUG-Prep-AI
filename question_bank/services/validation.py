from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction

from question_bank.models import (
    ContentReviewDecision,
    ContentSource,
    ItemConcept,
    ItemOption,
    ItemVersion,
    ReviewStatus,
    normalize_stem,
)

PROHIBITED_PROVENANCE_PHRASES = (
    "actual neet pg question",
    "actual neet-pg question",
    "memory based question",
    "memory-based question",
    "recalled exam",
    "recalled question",
    "previous year question",
    "prior year question",
    "pyq",
)


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    code: str
    message: str
    field: str | None = None
    severity: str = "ERROR"

    def as_dict(self) -> dict[str, str | None]:
        return {
            "code": self.code,
            "message": self.message,
            "field": self.field,
            "severity": self.severity,
        }


@dataclass(frozen=True, slots=True)
class ValidationReport:
    issues: tuple[ValidationIssue, ...]

    @property
    def structural_errors(self) -> tuple[ValidationIssue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "ERROR")

    @property
    def gate_failures(self) -> tuple[ValidationIssue, ...]:
        return tuple(issue for issue in self.issues if issue.severity == "GATE")

    @property
    def is_structurally_valid(self) -> bool:
        return not self.structural_errors

    @property
    def is_publishable(self) -> bool:
        return not self.issues

    def as_dict(self) -> dict[str, Any]:
        return {
            "is_structurally_valid": self.is_structurally_valid,
            "is_publishable": self.is_publishable,
            "issues": [issue.as_dict() for issue in self.issues],
        }


def _issue(
    issues: list[ValidationIssue],
    code: str,
    message: str,
    field: str | None = None,
    severity: str = "ERROR",
) -> None:
    issues.append(ValidationIssue(code=code, message=message, field=field, severity=severity))


def _validate_review_gate(
    issues: list[ValidationIssue],
    version: ItemVersion,
    *,
    status_field: str,
    reviewer_field: str,
    reviewed_at_field: str,
    code_prefix: str,
) -> None:
    if getattr(version, status_field) != ReviewStatus.APPROVED:
        _issue(
            issues,
            f"{code_prefix}_NOT_APPROVED",
            f"{code_prefix.replace('_', ' ').title()} approval is required.",
            status_field,
            "GATE",
        )
        return
    if not getattr(version, reviewer_field).strip() or getattr(version, reviewed_at_field) is None:
        _issue(
            issues,
            f"{code_prefix}_METADATA_MISSING",
            "An approved review requires reviewer identity and review timestamp.",
            reviewer_field,
            "GATE",
        )


def validate_item_version(version: ItemVersion) -> ValidationReport:
    """Validate authoring integrity and every independent serving gate.

    Drafts are allowed to have ``GATE`` failures so editorial work can be imported.
    ``ERROR`` issues are structurally unsafe and are rejected by the importer. Only a
    report with no issues can be promoted to the operational serving pool.
    """

    issues: list[ValidationIssue] = []

    if not version.stem.strip():
        _issue(issues, "EMPTY_STEM", "The item stem cannot be empty.", "stem")
    if not version.explanation.strip():
        _issue(
            issues,
            "EMPTY_EXPLANATION",
            "The educational explanation cannot be empty.",
            "explanation",
        )
    if not version.source_citation.strip():
        _issue(
            issues,
            "SOURCE_CITATION_MISSING",
            "A traceable source citation is required.",
            "source_citation",
        )
    if not version.rights_holder.strip() or not version.license_name.strip():
        _issue(
            issues,
            "RIGHTS_METADATA_MISSING",
            "Rights holder and license or internal-use basis are required.",
            "rights_holder",
        )

    options = list(version.options.all())
    if len(options) != 4:
        _issue(
            issues,
            "OPTION_COUNT",
            "Single-best-answer items must have exactly four options.",
            "options",
        )
    normalized_options = [normalize_stem(option.text) for option in options]
    if any(not option for option in normalized_options):
        _issue(issues, "EMPTY_OPTION", "All option texts must be nonempty.", "options")
    if len(normalized_options) != len(set(normalized_options)):
        _issue(issues, "DUPLICATE_OPTION", "Option texts must be unique.", "options")
    if {option.label for option in options} != {"A", "B", "C", "D"}:
        _issue(
            issues,
            "OPTION_LABELS",
            "The four option labels must be exactly A, B, C, and D.",
            "options",
        )
    if sum(option.is_correct for option in options) != 1:
        _issue(
            issues,
            "CORRECT_OPTION_COUNT",
            "Exactly one of the four options must be correct.",
            "options",
        )

    concept_links = list(version.concept_links.select_related("concept"))
    primary_count = sum(link.role == ItemConcept.Role.PRIMARY for link in concept_links)
    if primary_count != 1:
        _issue(
            issues,
            "PRIMARY_CONCEPT_COUNT",
            "Exactly one primary concept is required.",
            "concept_links",
        )
    if not concept_links:
        _issue(issues, "CONCEPT_MISSING", "At least one concept is required.", "concept_links")
    if sum((link.weight for link in concept_links), Decimal("0")) > Decimal("1.000"):
        _issue(
            issues,
            "CONCEPT_WEIGHT_TOTAL",
            "Concept weights cannot total more than 1.000.",
            "concept_links",
        )

    if version.stem.strip():
        duplicate = (
            ItemVersion.objects.filter(stem_fingerprint=version.stem_fingerprint)
            .exclude(item_id=version.item_id)
            .exists()
        )
        if duplicate:
            _issue(
                issues,
                "DUPLICATE_STEM",
                "Another item has the same normalized stem.",
                "stem",
            )

    source = version.source
    provenance_text = " ".join(
        (
            source.title,
            source.citation,
            version.source_citation,
            version.stem,
            version.explanation,
        )
    ).casefold()
    if source.provenance == ContentSource.Provenance.RECALLED_EXAM or any(
        phrase in provenance_text for phrase in PROHIBITED_PROVENANCE_PHRASES
    ):
        _issue(
            issues,
            "PROHIBITED_EXAM_RECALL",
            "Recalled, memory-based, or purported previous-exam content is prohibited.",
            "source",
        )

    if version.item.development_only:
        _issue(
            issues,
            "DEVELOPMENT_ONLY",
            "Development-only synthetic items can never be operational.",
            "item.development_only",
            "GATE",
        )
    if source.provenance == ContentSource.Provenance.SYNTHETIC_DEVELOPMENT:
        _issue(
            issues,
            "SYNTHETIC_DEVELOPMENT_SOURCE",
            "Synthetic development sources can never be operational.",
            "source.provenance",
            "GATE",
        )
    if source.approval_status != ReviewStatus.APPROVED:
        _issue(
            issues,
            "SOURCE_NOT_APPROVED",
            "The content source requires editorial approval.",
            "source.approval_status",
            "GATE",
        )
    elif not source.reviewed_by.strip() or source.reviewed_at is None:
        _issue(
            issues,
            "SOURCE_APPROVAL_METADATA_MISSING",
            "An approved source requires reviewer identity and review timestamp.",
            "source.reviewed_by",
            "GATE",
        )
    if source.rights_status != ContentSource.RightsStatus.APPROVED:
        _issue(
            issues,
            "SOURCE_RIGHTS_NOT_APPROVED",
            "The content source requires approved rights.",
            "source.rights_status",
            "GATE",
        )
    if source.provenance not in {
        ContentSource.Provenance.ORIGINAL,
        ContentSource.Provenance.LICENSED,
        ContentSource.Provenance.OPEN_LICENSE,
        ContentSource.Provenance.PUBLIC_DOMAIN,
    }:
        _issue(
            issues,
            "SOURCE_PROVENANCE_NOT_SERVABLE",
            "Source provenance is not eligible for operational use.",
            "source.provenance",
            "GATE",
        )

    _validate_review_gate(
        issues,
        version,
        status_field="medical_review_status",
        reviewer_field="medical_reviewer",
        reviewed_at_field="medical_reviewed_at",
        code_prefix="MEDICAL_REVIEW",
    )
    _validate_review_gate(
        issues,
        version,
        status_field="item_writing_review_status",
        reviewer_field="item_writing_reviewer",
        reviewed_at_field="item_writing_reviewed_at",
        code_prefix="ITEM_WRITING_REVIEW",
    )
    _validate_review_gate(
        issues,
        version,
        status_field="source_review_status",
        reviewer_field="source_reviewer",
        reviewed_at_field="source_reviewed_at",
        code_prefix="SOURCE_REVIEW",
    )
    _validate_review_gate(
        issues,
        version,
        status_field="rights_review_status",
        reviewer_field="rights_reviewer",
        reviewed_at_field="rights_reviewed_at",
        code_prefix="RIGHTS_REVIEW",
    )

    approved_item_gates = set(
        ContentReviewDecision.objects.filter(
            item_version=version,
            decision=ReviewStatus.APPROVED,
            gate__in=ContentReviewDecision.ITEM_GATES,
        ).values_list("gate", flat=True)
    )
    approved_source_gates = set(
        ContentReviewDecision.objects.filter(
            source=version.source,
            decision=ReviewStatus.APPROVED,
            gate__in=ContentReviewDecision.SOURCE_GATES,
        ).values_list("gate", flat=True)
    )
    for gate in ContentReviewDecision.ITEM_GATES:
        if gate not in approved_item_gates:
            _issue(
                issues,
                f"{gate}_AUDIT_MISSING",
                f"An append-only {ContentReviewDecision.Gate(gate).label} approval is required.",
                "review_decisions",
                "GATE",
            )
    for gate in ContentReviewDecision.SOURCE_GATES:
        if gate not in approved_source_gates:
            _issue(
                issues,
                f"{gate}_AUDIT_MISSING",
                f"An append-only {ContentReviewDecision.Gate(gate).label} approval is required.",
                "source.review_decisions",
                "GATE",
            )

    return ValidationReport(tuple(issues))


@transaction.atomic
def create_revision(version: ItemVersion, **overrides: Any) -> ItemVersion:
    """Clone an item version and its children; never edit the serving record."""

    item = version.item
    latest = (
        ItemVersion.objects.select_for_update()
        .filter(item=item)
        .order_by("-version_number")
        .first()
    )
    next_number = (latest.version_number if latest else 0) + 1
    copy_fields = {
        "stem": version.stem,
        "explanation": version.explanation,
        "source": version.source,
        "source_citation": version.source_citation,
        "difficulty": version.difficulty,
        "estimated_seconds": version.estimated_seconds,
        "rights_holder": version.rights_holder,
        "license_name": version.license_name,
        "license_url": version.license_url,
        "rights_notes": version.rights_notes,
    }
    copy_fields.update(overrides)
    revision = ItemVersion.objects.create(
        item=item,
        version_number=next_number,
        status=ItemVersion.Status.DRAFT,
        is_current=False,
        **copy_fields,
    )
    ItemOption.objects.bulk_create(
        [
            ItemOption(
                version=revision,
                position=option.position,
                label=option.label,
                text=option.text,
                is_correct=option.is_correct,
                rationale=option.rationale,
            )
            for option in version.options.all()
        ]
    )
    ItemConcept.objects.bulk_create(
        [
            ItemConcept(
                version=revision,
                concept=link.concept,
                role=link.role,
                weight=link.weight,
            )
            for link in version.concept_links.all()
        ]
    )
    return revision


@transaction.atomic
def promote_to_operational(version: ItemVersion) -> ItemVersion:
    """Atomically swap the serving pointer after all independent gates pass."""

    locked = (
        ItemVersion.objects.select_for_update().select_related("item", "source").get(pk=version.pk)
    )
    report = validate_item_version(locked)
    if not report.is_publishable:
        raise ValidationError({"item_version": [issue.message for issue in report.issues]})

    previous = (
        ItemVersion.objects.select_for_update()
        .filter(item=locked.item, is_current=True)
        .exclude(pk=locked.pk)
        .first()
    )
    if previous:
        previous.status = ItemVersion.Status.RETIRED
        previous.is_current = False
        previous.save(update_fields=("status", "is_current", "updated_at"))

    locked.status = ItemVersion.Status.OPERATIONAL
    locked.is_current = True
    locked.save(
        update_fields=("status", "is_current", "updated_at"),
        _allow_operational_transition=True,
    )
    return locked
