from __future__ import annotations

import hashlib
import json
import threading
from collections import Counter, defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, cast

from django.db import transaction
from django.db.models.query import QuerySet

from question_bank.models import (
    ExternalCandidateClassification,
    ExternalCandidateProvenance,
)
from question_bank.services.external_candidates import (
    ExternalCandidateImportError,
    _snapshot_values,
    resolve_allowed_partition,
)

CLASSIFICATION_VERSION = "external-source-classification-v1"
SUPPORTED_DATASET_IDS = frozenset(
    {
        "HPAI-BSC/CareQA",
        "EleutherAI/headqa",
        "ANR-MALADES/MediQAl",
        "abachaa/MedQuAD",
    }
)
_CLASSIFICATION_RUN_LOCK = threading.Lock()


class ExternalClassificationError(ValueError):
    """A safe classification error that never includes question text or answer keys."""


class ExternalSourceContractError(ExternalClassificationError):
    """The stored snapshot does not match its reviewed allowlisted partition."""


@dataclass(slots=True)
class ExternalClassificationResult:
    dry_run: bool
    scanned: int = 0
    supported: int = 0
    unsupported: int = 0
    would_create: int = 0
    created: int = 0
    existing: int = 0
    conflicts: int = 0
    source_contract_mismatches: int = 0
    invalid_metadata: int = 0
    by_dataset: dict[str, dict[str, int]] = field(
        default_factory=lambda: defaultdict(
            lambda: {
                "scanned": 0,
                "supported": 0,
                "unsupported": 0,
                "would_create": 0,
                "created": 0,
                "existing": 0,
                "conflicts": 0,
                "source_contract_mismatches": 0,
                "invalid_metadata": 0,
            }
        )
    )

    @property
    def blocked(self) -> bool:
        return bool(self.conflicts or self.source_contract_mismatches or self.invalid_metadata)

    def count(self, dataset_id: str, field_name: str, amount: int = 1) -> None:
        setattr(self, field_name, getattr(self, field_name) + amount)
        self.by_dataset[dataset_id][field_name] += amount

    def as_dict(self) -> dict[str, Any]:
        return {
            "dry_run": self.dry_run,
            "classification_method": (
                ExternalCandidateClassification.ClassificationMethod.PINNED_SOURCE_RULES
            ),
            "classification_version": CLASSIFICATION_VERSION,
            "blocked": self.blocked,
            "scanned": self.scanned,
            "supported": self.supported,
            "unsupported": self.unsupported,
            "would_create": self.would_create,
            "created": self.created,
            "existing": self.existing,
            "conflicts": self.conflicts,
            "source_contract_mismatches": self.source_contract_mismatches,
            "invalid_metadata": self.invalid_metadata,
            "by_dataset": [
                {"dataset_id": dataset_id, **dict(self.by_dataset[dataset_id])}
                for dataset_id in sorted(self.by_dataset)
            ],
            "contains_question_text": False,
            "contains_answer_keys": False,
        }


def _canonical_fingerprint(value: Mapping[str, Any]) -> str:
    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _metadata_text(
    metadata: Mapping[str, Any],
    field_name: str,
    *,
    maximum: int,
) -> str:
    value = metadata.get(field_name)
    if value is None:
        return ""
    if isinstance(value, bool) or not isinstance(value, str | int):
        raise ExternalClassificationError(
            "A supported source contains invalid typed classification metadata."
        )
    normalized = str(value).strip()
    if len(normalized) > maximum:
        raise ExternalClassificationError(
            "A supported source contains oversized classification metadata."
        )
    return normalized


def _common_values() -> dict[str, Any]:
    return {
        "modality": ExternalCandidateClassification.Modality.TEXT_ONLY,
        "neetpg_relationship": (
            ExternalCandidateClassification.NeetPgRelationship.NOT_NEETPG_SOURCE
        ),
        "neetpg_relationship_basis": (
            ExternalCandidateClassification.RelationshipBasis.PINNED_SOURCE_DOCUMENTATION
        ),
        "neetpg_occurrence_status": (
            ExternalCandidateClassification.NeetPgOccurrenceStatus.NO_PUBLIC_OCCURRENCE_CLAIM
        ),
        "classification_method": (
            ExternalCandidateClassification.ClassificationMethod.PINNED_SOURCE_RULES
        ),
        "classification_version": CLASSIFICATION_VERSION,
    }


def _assert_allowlisted_source_contract(
    provenance: ExternalCandidateProvenance,
    *,
    actual_provenance_count: int,
) -> None:
    """Require the complete reviewed partition contract before applying a rule.

    Dataset identifiers alone are not sufficient evidence for a pinned source. The
    snapshot must still match the exact allowlisted revision and partition, staging
    adapter, language, content role, admission policy, normalization procedure, and
    every artifact digest that the allowlist pins.
    """

    snapshot = provenance.snapshot
    try:
        dataset, partition = resolve_allowed_partition(
            snapshot.dataset_id,
            snapshot.revision,
            snapshot.config,
            snapshot.split,
        )
    except ExternalCandidateImportError as exc:
        raise ExternalSourceContractError(
            "A supported source snapshot is outside the reviewed allowlist contract."
        ) from exc

    canonical_snapshot = _snapshot_values(dataset, partition)
    expected_fields = {
        field_name: canonical_snapshot[field_name]
        for field_name in (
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
            "admission_report",
        )
    }
    if any(
        getattr(snapshot, field_name) != expected
        for field_name, expected in expected_fields.items()
    ):
        raise ExternalSourceContractError(
            "A supported source snapshot does not match its reviewed partition metadata."
        )
    if partition.expected_rows is None or actual_provenance_count != partition.expected_rows:
        raise ExternalSourceContractError(
            "A supported source snapshot does not contain its complete reviewed admission."
        )
    admission_report = dict(partition.admission_report)
    if admission_report:
        required_counts = (
            "source_rows_observed",
            "admitted_rows",
            "excluded_rows",
        )
        counts = tuple(admission_report.get(name) for name in required_counts)
        if any(isinstance(value, bool) or not isinstance(value, int) for value in counts):
            raise ExternalSourceContractError(
                "A supported source partition has invalid reviewed admission evidence."
            )
        source_rows, admitted_rows, excluded_rows = (
            cast(int, counts[0]),
            cast(int, counts[1]),
            cast(int, counts[2]),
        )
        if (
            admitted_rows != partition.expected_rows
            or admitted_rows != actual_provenance_count
            or source_rows != admitted_rows + excluded_rows
        ):
            raise ExternalSourceContractError(
                "A supported source snapshot does not match its reviewed admission evidence."
            )
    if snapshot.normalization_method not in partition.allowed_normalization_methods:
        raise ExternalSourceContractError(
            "A supported source snapshot does not use a reviewed normalization procedure."
        )
    if (
        partition.expected_source_file_sha256 is not None
        and snapshot.source_file_sha256 != partition.expected_source_file_sha256
    ):
        raise ExternalSourceContractError(
            "A supported source snapshot does not match its pinned source artifact."
        )
    if (
        partition.expected_normalized_file_sha256 is not None
        and snapshot.normalized_file_sha256 != partition.expected_normalized_file_sha256
    ):
        raise ExternalSourceContractError(
            "A supported source snapshot does not match its pinned normalized artifact."
        )


def _careqa_values(provenance: ExternalCandidateProvenance) -> dict[str, Any]:
    metadata = cast(Mapping[str, Any], provenance.source_metadata)
    question_number = _metadata_text(metadata, "exam_id", maximum=64)
    year = str(provenance.source_year or "").strip()
    exam_name = "Formación Sanitaria Especializada (FSE)"
    if year:
        exam_name = f"{exam_name} {year}"
    return {
        **_common_values(),
        "source_exam_family": ExternalCandidateClassification.SourceExamFamily.SPANISH_FSE,
        "source_exam_name": exam_name,
        "source_authority": "Ministerio de Sanidad (Spain)",
        "source_jurisdiction": "ES",
        "original_language": ExternalCandidateClassification.Language.SPANISH,
        "staged_language": ExternalCandidateClassification.Language.ENGLISH,
        "translation_method": (
            ExternalCandidateClassification.TranslationMethod.GPT4_0314_SAMPLED_VALIDATION
        ),
        "translation_model": "gpt-4-0314",
        "source_question_number": question_number,
        "source_category": str(provenance.source_subject or "").strip(),
        "cognitive_type": ExternalCandidateClassification.CognitiveType.UNSPECIFIED,
        "classification_confidence": Decimal("0.950"),
    }


def _headqa_values(provenance: ExternalCandidateProvenance) -> dict[str, Any]:
    metadata = cast(Mapping[str, Any], provenance.source_metadata)
    exam_name = _metadata_text(metadata, "exam_name", maximum=255)
    question_number = _metadata_text(metadata, "qid", maximum=64)
    if not exam_name:
        year = str(provenance.source_year or "").strip()
        exam_name = "Formación Sanitaria Especializada (FSE)"
        if year:
            exam_name = f"{exam_name} {year}"
    return {
        **_common_values(),
        "source_exam_family": ExternalCandidateClassification.SourceExamFamily.SPANISH_FSE,
        "source_exam_name": exam_name,
        "source_authority": "Ministerio de Sanidad (Spain)",
        "source_jurisdiction": "ES",
        "original_language": ExternalCandidateClassification.Language.SPANISH,
        "staged_language": ExternalCandidateClassification.Language.ENGLISH,
        "translation_method": (
            ExternalCandidateClassification.TranslationMethod.DATASET_AUTHOR_TRANSLATION
        ),
        "translation_model": "",
        "source_question_number": question_number,
        "source_category": str(provenance.source_subject or "").strip(),
        "cognitive_type": ExternalCandidateClassification.CognitiveType.UNSPECIFIED,
        "classification_confidence": Decimal("0.900"),
    }


def _mediqal_values(provenance: ExternalCandidateProvenance) -> dict[str, Any]:
    metadata = cast(Mapping[str, Any], provenance.source_metadata)
    question_number = _metadata_text(metadata, "cc_question_number", maximum=64)
    question_type = _metadata_text(metadata, "question_type", maximum=64).casefold()
    cognitive_type = ExternalCandidateClassification.CognitiveType.UNSPECIFIED
    if question_type == "understanding":
        cognitive_type = ExternalCandidateClassification.CognitiveType.UNDERSTANDING
    elif question_type == "reasoning":
        cognitive_type = ExternalCandidateClassification.CognitiveType.REASONING
    return {
        **_common_values(),
        "source_exam_family": (
            ExternalCandidateClassification.SourceExamFamily.FRENCH_NATIONAL_MEDICAL
        ),
        "source_exam_name": "MediQAl French national medical examination collection",
        "source_authority": (
            "French national medical examination sources; row-level authority unresolved"
        ),
        "source_jurisdiction": "FR",
        "original_language": ExternalCandidateClassification.Language.FRENCH,
        "staged_language": ExternalCandidateClassification.Language.FRENCH,
        "translation_method": ExternalCandidateClassification.TranslationMethod.NONE,
        "translation_model": "",
        "source_question_number": question_number,
        "source_category": str(provenance.source_subject or "").strip(),
        "cognitive_type": cognitive_type,
        "classification_confidence": Decimal("0.800"),
    }


def _medquad_values(provenance: ExternalCandidateProvenance) -> dict[str, Any]:
    metadata = cast(Mapping[str, Any], provenance.source_metadata)
    authority = _metadata_text(metadata, "document_source", maximum=255)
    if not authority:
        authority = "United States government health agencies; row-level source preserved"
    return {
        **_common_values(),
        "source_exam_family": (ExternalCandidateClassification.SourceExamFamily.CONSUMER_HEALTH_QA),
        "source_exam_name": "MedQuAD consumer-health question-answer collection",
        "source_authority": authority,
        "source_jurisdiction": "US",
        "original_language": ExternalCandidateClassification.Language.ENGLISH,
        "staged_language": ExternalCandidateClassification.Language.ENGLISH,
        "translation_method": ExternalCandidateClassification.TranslationMethod.NONE,
        "translation_model": "",
        "source_question_number": str(provenance.source_row_id or "").strip(),
        "source_category": str(provenance.source_domain or provenance.source_subject or "").strip(),
        "cognitive_type": ExternalCandidateClassification.CognitiveType.UNSPECIFIED,
        "classification_confidence": Decimal("0.900"),
    }


def _classification_values(provenance: ExternalCandidateProvenance) -> dict[str, Any]:
    dataset_id = provenance.snapshot.dataset_id
    if not isinstance(provenance.source_metadata, Mapping):
        raise ExternalClassificationError(
            "A supported source contains invalid typed classification metadata."
        )
    if dataset_id == "HPAI-BSC/CareQA":
        return _careqa_values(provenance)
    if dataset_id == "EleutherAI/headqa":
        return _headqa_values(provenance)
    if dataset_id == "ANR-MALADES/MediQAl":
        return _mediqal_values(provenance)
    if dataset_id == "abachaa/MedQuAD":
        return _medquad_values(provenance)
    raise ExternalClassificationError("The external dataset has no classification rule.")


def _fingerprint_payload(
    provenance: ExternalCandidateProvenance,
    values: Mapping[str, Any],
) -> dict[str, Any]:
    snapshot = provenance.snapshot
    return {
        "source_observation": {
            "dataset_id": snapshot.dataset_id,
            "revision": snapshot.revision,
            "config": snapshot.config,
            "split": snapshot.split,
            "adapter": snapshot.adapter,
            "adapter_version": snapshot.adapter_version,
            "snapshot_language": snapshot.language,
            "source_row_id": provenance.source_row_id,
            "source_row_index": provenance.source_row_index,
            "source_record_hash": provenance.source_record_hash,
            "source_subject": provenance.source_subject,
            "source_domain": provenance.source_domain,
            "source_topic": provenance.source_topic,
            "source_concept": provenance.source_concept,
            "source_year": provenance.source_year,
            "source_metadata": provenance.source_metadata,
        },
        "classification": {
            key: str(value) if isinstance(value, Decimal) else value
            for key, value in sorted(values.items())
        },
    }


def _matches_existing(
    existing: ExternalCandidateClassification,
    *,
    expected_values: Mapping[str, Any],
    expected_fingerprint: str,
) -> bool:
    if existing.payload_fingerprint != expected_fingerprint:
        return False
    for field_name, expected in expected_values.items():
        actual = getattr(existing, field_name)
        if isinstance(expected, Decimal):
            if Decimal(actual) != expected:
                return False
        elif actual != expected:
            return False
    return True


def _provenance_queryset(*, lock: bool) -> QuerySet[ExternalCandidateProvenance]:
    queryset = ExternalCandidateProvenance.objects.select_related("snapshot").only(
        "id",
        "snapshot_id",
        "snapshot__dataset_id",
        "snapshot__revision",
        "snapshot__config",
        "snapshot__split",
        "snapshot__adapter",
        "snapshot__adapter_version",
        "snapshot__language",
        "snapshot__content_role",
        "snapshot__dataset_url",
        "snapshot__dataset_card_url",
        "snapshot__dataset_card_license_name",
        "snapshot__dataset_card_license_url",
        "snapshot__dataset_card_license_assertion",
        "snapshot__manifest_hash",
        "snapshot__expected_rows",
        "snapshot__source_file_sha256",
        "snapshot__normalized_file_sha256",
        "snapshot__normalization_method",
        "snapshot__admission_report",
        "source_row_id",
        "source_row_index",
        "source_record_hash",
        "source_subject",
        "source_domain",
        "source_topic",
        "source_concept",
        "source_year",
        "source_metadata",
    )
    if lock:
        queryset = queryset.select_for_update()
    return queryset.order_by("snapshot__dataset_id", "snapshot_id", "source_row_index", "id")


def _classify(*, dry_run: bool, batch_size: int, lock: bool) -> ExternalClassificationResult:
    result = ExternalClassificationResult(dry_run=dry_run)
    # Materialize every row lock before loading existing projections. A concurrent
    # run therefore resumes only after the first append commits, then reloads the
    # newly committed classifications instead of attempting duplicate inserts.
    provenances = list(_provenance_queryset(lock=lock).iterator(chunk_size=batch_size))
    provenance_counts = Counter(value.snapshot_id for value in provenances)
    existing_by_provenance = {
        value.provenance_id: value
        for value in ExternalCandidateClassification.objects.filter(
            classification_version=CLASSIFICATION_VERSION
        )
    }
    pending: list[ExternalCandidateClassification] = []
    pending_dataset_ids: list[str] = []
    valid_contracts: dict[Any, bool] = {}
    for provenance in provenances:
        dataset_id = provenance.snapshot.dataset_id
        result.count(dataset_id, "scanned")
        if dataset_id not in SUPPORTED_DATASET_IDS:
            result.count(dataset_id, "unsupported")
            continue
        if provenance.snapshot_id not in valid_contracts:
            try:
                _assert_allowlisted_source_contract(
                    provenance,
                    actual_provenance_count=provenance_counts[provenance.snapshot_id],
                )
            except ExternalSourceContractError:
                valid_contracts[provenance.snapshot_id] = False
            else:
                valid_contracts[provenance.snapshot_id] = True
        if not valid_contracts[provenance.snapshot_id]:
            result.count(dataset_id, "source_contract_mismatches")
            continue
        result.count(dataset_id, "supported")
        try:
            values = _classification_values(provenance)
            fingerprint = _canonical_fingerprint(_fingerprint_payload(provenance, values))
        except (ExternalClassificationError, TypeError, ValueError):
            result.count(dataset_id, "invalid_metadata")
            continue
        existing = existing_by_provenance.get(provenance.pk)
        if existing is not None:
            if _matches_existing(
                existing,
                expected_values=values,
                expected_fingerprint=fingerprint,
            ):
                result.count(dataset_id, "existing")
            else:
                result.count(dataset_id, "conflicts")
            continue
        pending.append(
            ExternalCandidateClassification(
                provenance=provenance,
                payload_fingerprint=fingerprint,
                **values,
            )
        )
        pending_dataset_ids.append(dataset_id)
        result.count(dataset_id, "would_create")

    if dry_run or result.blocked or not pending:
        return result

    classification_queryset: QuerySet[ExternalCandidateClassification] = QuerySet(
        model=ExternalCandidateClassification,
        using=pending[0]._state.db or "default",
    )
    classification_queryset.bulk_create(pending, batch_size=batch_size)
    result.created = len(pending)
    for dataset_id in pending_dataset_ids:
        result.by_dataset[dataset_id]["created"] += 1
    return result


def classify_external_candidate_provenance(
    *,
    dry_run: bool = False,
    batch_size: int = 500,
) -> dict[str, Any]:
    """Create deterministic v1 classifications without reading candidate content.

    Any existing row whose fingerprint or typed fields differ blocks the complete
    append. No prior classification is updated or deleted.
    """

    if not 1 <= batch_size <= 5_000:
        raise ExternalClassificationError("Batch size must be between 1 and 5000.")
    # SQLite and other databases without row-level SELECT FOR UPDATE semantics are
    # still deterministic for concurrent callers in this process. PostgreSQL also
    # gets durable cross-process serialization from the ordered provenance locks.
    with _CLASSIFICATION_RUN_LOCK:
        if dry_run:
            return _classify(dry_run=True, batch_size=batch_size, lock=False).as_dict()
        with transaction.atomic():
            return _classify(dry_run=False, batch_size=batch_size, lock=True).as_dict()
