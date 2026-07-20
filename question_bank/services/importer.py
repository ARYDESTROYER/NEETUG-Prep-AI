from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.enums import ChoicesType
from django.utils.dateparse import parse_datetime

from curriculum.models import Concept
from question_bank.media_assets import MediaAssetValidationError, normalize_media_assets
from question_bank.models import (
    ContentSource,
    Item,
    ItemConcept,
    ItemOption,
    ItemVersion,
    ReviewStatus,
)
from question_bank.services.external_candidates import (
    collegedunia_blocked_question_origin,
)
from question_bank.services.validation import validate_item_version


class BankImportError(ValueError):
    pass


@dataclass(slots=True)
class ImportResult:
    dry_run: bool = False
    created: int = 0
    revised: int = 0
    skipped: int = 0
    failed: int = 0
    gate_blocked: int = 0
    errors: list[dict[str, Any]] = field(default_factory=list)

    @property
    def processed(self) -> int:
        return self.created + self.revised + self.skipped + self.failed

    def as_dict(self) -> dict[str, Any]:
        return {
            "dry_run": self.dry_run,
            "processed": self.processed,
            "created": self.created,
            "revised": self.revised,
            "skipped": self.skipped,
            "failed": self.failed,
            "gate_blocked": self.gate_blocked,
            "errors": self.errors,
        }


def iter_bank_records(path: str | Path) -> Iterator[Mapping[str, Any]]:
    source_path = Path(path)
    if source_path.suffix.casefold() == ".jsonl":
        with source_path.open(encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise BankImportError(f"Invalid JSONL at line {line_number}: {exc}") from exc
                if not isinstance(record, dict):
                    raise BankImportError(f"JSONL line {line_number} is not an object")
                yield record
        return

    with source_path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    records = payload.get("items") if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise BankImportError("JSON input must be an array or an object with an 'items' array")
    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            raise BankImportError(f"JSON item {index} is not an object")
        yield record


def _required_text(record: Mapping[str, Any], key: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise BankImportError(f"'{key}' must be a nonempty string")
    return value.strip()


def _canonical_hash(record: Mapping[str, Any]) -> str:
    payload = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _choice(value: Any, choices: ChoicesType, field_name: str, default: str) -> str:
    selected = str(value or default).upper()
    allowed = {str(choice) for choice in choices.values}
    if selected not in allowed:
        raise BankImportError(f"Unknown {field_name} '{selected}'")
    return selected


def _strict_bool(value: Any, field_name: str, *, default: bool | None = None) -> bool:
    if value is None and default is not None:
        return default
    if not isinstance(value, bool):
        raise BankImportError(f"'{field_name}' must be a JSON boolean")
    return value


def _validate_numeric_fields(record: Mapping[str, Any]) -> tuple[Decimal, int]:
    try:
        difficulty = Decimal(str(record.get("difficulty", "0.500")))
    except InvalidOperation as exc:
        raise BankImportError("'difficulty' must be a decimal from 0 to 1") from exc
    if not difficulty.is_finite() or not Decimal("0") <= difficulty <= Decimal("1"):
        raise BankImportError("'difficulty' must be a finite decimal from 0 to 1")
    estimated_seconds = record.get("estimated_seconds", 60)
    if isinstance(estimated_seconds, bool) or not isinstance(estimated_seconds, int):
        raise BankImportError("'estimated_seconds' must be a positive integer")
    if not 1 <= estimated_seconds <= 65535:
        raise BankImportError("'estimated_seconds' must be between 1 and 65535")
    return difficulty, estimated_seconds


def _evidence_citations(record: Mapping[str, Any]) -> list[dict[str, str]]:
    payload = record.get("evidence_citations", [])
    if not isinstance(payload, list):
        raise BankImportError("'evidence_citations' must be an array")
    normalized: list[dict[str, str]] = []
    for index, raw in enumerate(payload, start=1):
        if not isinstance(raw, dict):
            raise BankImportError(f"evidence_citations[{index}] must be an object")
        citation: dict[str, str] = {}
        for key in ("title", "publisher", "url", "locator", "verified_on"):
            value = raw.get(key)
            if not isinstance(value, str) or not value.strip():
                raise BankImportError(
                    f"evidence_citations[{index}].{key} must be a nonempty string"
                )
            citation[key] = value.strip()
        try:
            parsed = urlsplit(citation["url"])
        except ValueError:
            parsed = None
        if parsed is None or parsed.scheme != "https" or not parsed.netloc:
            raise BankImportError(f"evidence_citations[{index}].url must be a valid HTTPS URL")
        try:
            date.fromisoformat(citation["verified_on"])
        except ValueError as exc:
            raise BankImportError(
                f"evidence_citations[{index}].verified_on must be an ISO 8601 date"
            ) from exc
        evidence_date = raw.get("evidence_date")
        if evidence_date not in (None, ""):
            if not isinstance(evidence_date, str):
                raise BankImportError(
                    f"evidence_citations[{index}].evidence_date must be an ISO 8601 date"
                )
            try:
                date.fromisoformat(evidence_date.strip())
            except ValueError as exc:
                raise BankImportError(
                    f"evidence_citations[{index}].evidence_date must be an ISO 8601 date"
                ) from exc
            citation["evidence_date"] = evidence_date.strip()
        normalized.append(citation)
    return normalized


def _media_assets(record: Mapping[str, Any]) -> list[dict[str, Any]]:
    try:
        return normalize_media_assets(record.get("media_assets", []))
    except MediaAssetValidationError as exc:
        raise BankImportError(str(exc)) from exc


def _validate_option_payloads(options: list[Any]) -> None:
    if len(options) != 4:
        raise BankImportError("'options' must contain exactly four objects")
    for index, option in enumerate(options, start=1):
        if not isinstance(option, dict):
            raise BankImportError(f"options[{index}] must be an object")
        _strict_bool(option.get("is_correct"), f"options[{index}].is_correct")


def _optional_datetime(value: Any, field_name: str) -> datetime | None:
    if value in (None, ""):
        return None
    parsed = parse_datetime(str(value))
    if parsed is None:
        raise BankImportError(f"'{field_name}' must be an ISO 8601 datetime")
    return parsed


def _publication_year(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not 1000 <= value <= 9999:
        raise BankImportError("'source.publication_year' must be a four-digit integer")
    return value


def _resolve_concept(reference: Any) -> Concept:
    if isinstance(reference, dict):
        reference = reference.get("code") or reference.get("id")
    if not isinstance(reference, str) or not reference.strip():
        raise BankImportError("Each concept reference must contain a code or id")
    value = reference.strip()
    query = Concept.objects.filter(
        code=value,
        is_current=True,
        topic__is_current=True,
        topic__subject__is_current=True,
        topic__subject__exam_family__code="neet-pg",
        topic__subject__exam_family__is_current=True,
    )
    if query.count() > 1:
        raise BankImportError(f"Concept code '{value}' is ambiguous")
    concept = query.first()
    if concept is None:
        try:
            concept = Concept.objects.filter(pk=value).first()
        except (ValidationError, ValueError):
            concept = None
    if concept is None:
        raise BankImportError(f"Unknown concept '{value}'")
    return concept


def _resolve_source(payload: Any) -> ContentSource:
    if not isinstance(payload, dict):
        raise BankImportError("'source' must be an object")
    external_id = _required_text(payload, "external_id")
    source_url = str(payload.get("url", "")).strip()
    if any(
        collegedunia_blocked_question_origin(reference) is not None
        for reference in (external_id, source_url)
    ):
        raise BankImportError(
            "The Collegedunia NEET-PG question-paper collection is blocked from "
            "question or answer ingestion."
        )
    source_content_values = {
        "title": _required_text(payload, "title"),
        "source_type": _choice(
            payload.get("source_type"),
            ContentSource.SourceType,
            "source_type",
            ContentSource.SourceType.OTHER,
        ),
        "provenance": _choice(
            payload.get("provenance"),
            ContentSource.Provenance,
            "source provenance",
            ContentSource.Provenance.UNVERIFIED,
        ),
        "citation": _required_text(payload, "citation"),
        "url": source_url,
        "publisher": str(payload.get("publisher", "")).strip(),
        "publication_year": _publication_year(payload.get("publication_year")),
        "license_name": str(payload.get("license_name", "")).strip(),
        "license_url": str(payload.get("license_url", "")).strip(),
        "rights_holder": str(payload.get("rights_holder", "")).strip(),
        "rights_notes": str(payload.get("rights_notes", "")).strip(),
    }
    source_workflow_values = {
        "rights_status": _choice(
            payload.get("rights_status"),
            ContentSource.RightsStatus,
            "source rights_status",
            ContentSource.RightsStatus.PENDING,
        ),
        "approval_status": _choice(
            payload.get("approval_status"),
            ReviewStatus,
            "source approval_status",
            ReviewStatus.PENDING,
        ),
        "reviewed_by": str(payload.get("reviewed_by", "")).strip(),
        "reviewed_at": _optional_datetime(payload.get("reviewed_at"), "source.reviewed_at"),
    }
    if (
        source_workflow_values["rights_status"] != ContentSource.RightsStatus.PENDING
        or source_workflow_values["approval_status"] != ReviewStatus.PENDING
        or source_workflow_values["reviewed_by"]
        or source_workflow_values["reviewed_at"] is not None
    ):
        raise BankImportError(
            "Source approvals cannot be imported. Use the explicit staff review workflow."
        )
    existing = ContentSource.objects.filter(external_id=external_id).first()
    if existing:
        conflicts = [
            field_name
            for field_name, value in source_content_values.items()
            if getattr(existing, field_name) != value
        ]
        if conflicts:
            raise BankImportError(
                f"Source '{external_id}' conflicts with its existing immutable record: "
                f"{', '.join(conflicts)}"
            )
        updates: dict[str, Any] = {}
        for field_name, pending_value in (
            ("rights_status", ContentSource.RightsStatus.PENDING),
            ("approval_status", ReviewStatus.PENDING),
        ):
            incoming = source_workflow_values[field_name]
            current = getattr(existing, field_name)
            if incoming == pending_value:
                continue
            if current not in {pending_value, incoming}:
                raise BankImportError(
                    f"Source '{external_id}' cannot transition {field_name} from "
                    f"{current} to {incoming} through import"
                )
            if current != incoming:
                updates[field_name] = incoming
        for field_name in ("reviewed_by", "reviewed_at"):
            incoming = source_workflow_values[field_name]
            current = getattr(existing, field_name)
            if incoming in (None, ""):
                continue
            if current not in (None, "", incoming):
                raise BankImportError(
                    f"Source '{external_id}' has conflicting {field_name} metadata"
                )
            if current != incoming:
                updates[field_name] = incoming
        if updates:
            for field_name, value in updates.items():
                setattr(existing, field_name, value)
            existing.save(update_fields=(*updates, "updated_at"))
        return existing
    return ContentSource.objects.create(
        external_id=external_id,
        **source_content_values,
        **source_workflow_values,
    )


def _review_values(record: Mapping[str, Any]) -> dict[str, Any]:
    payload = record.get("reviews")
    if payload is None:
        payload = {}
    if not isinstance(payload, dict):
        raise BankImportError("'reviews' must be an object")
    values: dict[str, Any] = {}
    for key, prefix in (
        ("medical", "medical"),
        ("item_writing", "item_writing"),
        ("source", "source"),
        ("rights", "rights"),
    ):
        review = payload.get(key) or {}
        if not isinstance(review, dict):
            raise BankImportError(f"reviews.{key} must be an object")
        status = _choice(
            review.get("status"),
            ReviewStatus,
            f"reviews.{key}.status",
            ReviewStatus.PENDING,
        )
        reviewer = str(review.get("reviewer", "")).strip()
        reviewed_at = _optional_datetime(review.get("reviewed_at"), f"reviews.{key}.reviewed_at")
        if status != ReviewStatus.PENDING or reviewer or reviewed_at is not None:
            raise BankImportError(
                "Human review decisions cannot be imported. Use the explicit staff review workflow."
            )
        values[f"{prefix}_review_status"] = status
        values[f"{prefix}_reviewer"] = reviewer
        values[f"{prefix}_reviewed_at"] = reviewed_at
    return values


def _import_record(record: Mapping[str, Any]) -> tuple[str, bool]:
    external_id = _required_text(record, "external_id")
    options = record.get("options")
    if not isinstance(options, list):
        raise BankImportError("'options' must be an array")
    _validate_option_payloads(options)
    concepts = record.get("concepts")
    if not isinstance(concepts, list):
        raise BankImportError("'concepts' must be an array")
    difficulty, estimated_seconds = _validate_numeric_fields(record)

    digest = _canonical_hash(record)
    item = Item.objects.filter(external_id=external_id).first()
    if item and item.versions.filter(external_provenance__isnull=False).exists():
        raise BankImportError(
            "Externally sourced items can only be revised through the governed adaptation workflow"
        )
    last_version = (
        ItemVersion.objects.filter(item=item).order_by("-version_number").first()
        if item is not None
        else None
    )
    if last_version is not None and last_version.content_hash == digest:
        return "skipped", False

    source = _resolve_source(record.get("source"))
    review_values = _review_values(record)
    requested_status = _choice(
        record.get("status"),
        ItemVersion.Status,
        "status",
        ItemVersion.Status.DRAFT,
    )

    created_item = item is None
    if item is None:
        item = Item.objects.create(
            external_id=external_id,
            title=str(record.get("title", "")).strip(),
            development_only=_strict_bool(
                record.get("development_only"), "development_only", default=False
            ),
            development_label=str(record.get("development_label", "")).strip(),
        )
    elif (
        _strict_bool(
            record.get("development_only"),
            "development_only",
            default=item.development_only,
        )
        != item.development_only
    ):
        raise BankImportError("An import cannot change an item's development-only classification")

    version = ItemVersion.objects.create(
        item=item,
        version_number=(last_version.version_number if last_version else 0) + 1,
        status=ItemVersion.Status.DRAFT,
        is_current=False,
        stem=_required_text(record, "stem"),
        explanation=_required_text(record, "explanation"),
        source=source,
        source_citation=_required_text(record, "source_citation"),
        evidence_citations=_evidence_citations(record),
        media_assets=_media_assets(record),
        question_style=_choice(
            record.get("question_style"),
            ItemVersion.QuestionStyle,
            "question_style",
            ItemVersion.QuestionStyle.DIRECT,
        ),
        cognitive_level=_choice(
            record.get("cognitive_level"),
            ItemVersion.CognitiveLevel,
            "cognitive_level",
            ItemVersion.CognitiveLevel.UNDERSTANDING,
        ),
        difficulty=difficulty,
        estimated_seconds=estimated_seconds,
        content_hash=digest,
        rights_holder=_required_text(record, "rights_holder"),
        license_name=_required_text(record, "license_name"),
        license_url=str(record.get("license_url", "")).strip(),
        rights_notes=str(record.get("rights_notes", "")).strip(),
        **review_values,
    )
    ItemOption.objects.bulk_create(
        [
            ItemOption(
                version=version,
                position=index,
                label=str(option.get("label", "")).strip().upper(),
                text=str(option.get("text", "")).strip(),
                is_correct=_strict_bool(option.get("is_correct"), f"options[{index}].is_correct"),
                rationale=str(option.get("rationale", "")).strip(),
            )
            for index, option in enumerate(options, start=1)
        ]
    )
    ItemConcept.objects.bulk_create(
        [
            ItemConcept(
                version=version,
                concept=_resolve_concept(link),
                role=_choice(
                    link.get("role") if isinstance(link, dict) else None,
                    ItemConcept.Role,
                    "concept role",
                    ItemConcept.Role.SECONDARY,
                ),
                weight=(link.get("weight", "1.000") if isinstance(link, dict) else "1.000"),
            )
            for link in concepts
        ]
    )

    report = validate_item_version(version)
    if not report.is_structurally_valid:
        raise BankImportError(
            "; ".join(f"{issue.code}: {issue.message}" for issue in report.structural_errors)
        )
    requested_serving_state = requested_status != ItemVersion.Status.DRAFT
    return ("created" if created_item else "revised"), bool(
        report.gate_failures or requested_serving_state
    )


def import_records(
    records: Iterable[Mapping[str, Any]],
    *,
    stop_on_error: bool = False,
    dry_run: bool = False,
) -> ImportResult:
    result = ImportResult(dry_run=dry_run)

    def process() -> None:
        for index, record in enumerate(records, start=1):
            try:
                with transaction.atomic():
                    action, gate_blocked = _import_record(record)
            except (BankImportError, IntegrityError, ValidationError, ValueError, TypeError) as exc:
                result.failed += 1
                result.errors.append(
                    {
                        "index": index,
                        "external_id": record.get("external_id")
                        if isinstance(record, Mapping)
                        else None,
                        "error": str(exc),
                    }
                )
                if stop_on_error:
                    raise BankImportError(str(exc)) from exc
                continue
            setattr(result, action, getattr(result, action) + 1)
            if gate_blocked:
                result.gate_blocked += 1

    if dry_run:
        with transaction.atomic():
            process()
            transaction.set_rollback(True)
    else:
        process()
    return result


def import_question_bank(
    path: str | Path,
    *,
    stop_on_error: bool = False,
    dry_run: bool = False,
) -> ImportResult:
    return import_records(
        iter_bank_records(path),
        stop_on_error=stop_on_error,
        dry_run=dry_run,
    )
