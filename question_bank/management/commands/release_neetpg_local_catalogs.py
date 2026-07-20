from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction

from question_bank.data.neetpg_mock_v1 import catalog as mock_catalog
from question_bank.data.neetpg_requested_concepts_v1 import catalog as supplement_catalog
from question_bank.models import (
    ContentReviewDecision,
    ContentSource,
    ExternalQuestionCandidate,
    Item,
    ItemConcept,
    ItemOption,
    ItemVersion,
    ReviewStatus,
    stem_fingerprint,
)
from question_bank.services.review import (
    ContentReviewConflict,
    ContentReviewError,
    review_content_source,
    review_item_version,
)
from question_bank.services.validation import promote_to_operational, validate_item_version

RELEASE_ID = "2026-V2+2026-S1"
WORKFLOW_VERSION = "neetpg-local-catalog-release-v1"
EXPECTED_TOTAL_ITEMS = 510

ITEM_GATE_REVIEWER = {
    ContentReviewDecision.Gate.MEDICAL: "medical",
    ContentReviewDecision.Gate.ITEM_WRITING: "item_writing",
    ContentReviewDecision.Gate.ITEM_SOURCE: "owner",
    ContentReviewDecision.Gate.ITEM_RIGHTS: "owner",
}
SOURCE_GATE_REVIEWER = {
    ContentReviewDecision.Gate.SOURCE_EDITORIAL: "owner",
    ContentReviewDecision.Gate.SOURCE_RIGHTS: "owner",
}
GATE_NOTES = {
    ContentReviewDecision.Gate.MEDICAL: (
        "Explicit clinical approval attestation for the pinned local NEET-PG catalog release "
        f"{RELEASE_ID}."
    ),
    ContentReviewDecision.Gate.ITEM_WRITING: (
        "Explicit independent item-writing approval for the pinned local NEET-PG catalog "
        f"release {RELEASE_ID}."
    ),
    ContentReviewDecision.Gate.ITEM_SOURCE: (
        "Explicit product-owner approval of the item citation and provenance for the pinned "
        f"local NEET-PG catalog release {RELEASE_ID}."
    ),
    ContentReviewDecision.Gate.ITEM_RIGHTS: (
        "Explicit product-owner approval of the item rights basis for the pinned local NEET-PG "
        f"catalog release {RELEASE_ID}."
    ),
    ContentReviewDecision.Gate.SOURCE_EDITORIAL: (
        "Explicit product-owner approval of the source provenance for the pinned local NEET-PG "
        f"catalog release {RELEASE_ID}."
    ),
    ContentReviewDecision.Gate.SOURCE_RIGHTS: (
        "Explicit product-owner approval of the source rights basis for the pinned local "
        f"NEET-PG catalog release {RELEASE_ID}."
    ),
}


@dataclass(frozen=True, slots=True)
class CatalogSpec:
    release: str
    catalog_version: str
    manifest_sha256: str
    expected_manifest_sha256: str
    source_external_id: str
    external_id_prefix: str
    expected_items: int
    question_records: Callable[[], Iterator[dict[str, object]]]


@dataclass(slots=True)
class DecisionCounts:
    created: int = 0
    reused: int = 0


def _catalog_specs() -> tuple[CatalogSpec, CatalogSpec]:
    return (
        CatalogSpec(
            release=mock_catalog.CATALOG_RELEASE_ID,
            catalog_version=mock_catalog.CATALOG_VERSION,
            manifest_sha256=mock_catalog.catalog_manifest_digest(),
            expected_manifest_sha256=mock_catalog.EXPECTED_CATALOG_MANIFEST_SHA256,
            source_external_id=mock_catalog.SOURCE_EXTERNAL_ID,
            external_id_prefix=mock_catalog.EXTERNAL_ID_PREFIX,
            expected_items=360,
            question_records=mock_catalog.question_records,
        ),
        CatalogSpec(
            release=supplement_catalog.CATALOG_RELEASE_ID,
            catalog_version=supplement_catalog.CATALOG_VERSION,
            manifest_sha256=supplement_catalog.catalog_manifest_digest(),
            expected_manifest_sha256=supplement_catalog.EXPECTED_CATALOG_MANIFEST_SHA256,
            source_external_id=supplement_catalog.SOURCE_EXTERNAL_ID,
            external_id_prefix=supplement_catalog.EXTERNAL_ID_PREFIX,
            expected_items=supplement_catalog.EXPECTED_ITEMS,
            question_records=supplement_catalog.question_records,
        ),
    )


def _canonical_record_hash(record: Mapping[str, object]) -> str:
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _idempotency_key(*, target_type: str, external_id: str, gate: str) -> str:
    digest = hashlib.sha256(
        f"{WORKFLOW_VERSION}|{target_type}|{external_id}|{gate}".encode()
    ).hexdigest()
    key = f"{WORKFLOW_VERSION}:{target_type}:{gate.casefold()}:{digest}"
    if len(key) > 128:  # Defensive guard for the model field and review service contract.
        raise CommandError("The deterministic review idempotency key exceeds 128 characters.")
    return key


def _reviewers(options: Mapping[str, Any]) -> dict[str, str]:
    reviewers = {
        "medical": str(options["medical_reviewer"]).strip(),
        "item_writing": str(options["item_writing_reviewer"]).strip(),
        "owner": str(options["owner_reviewer"]).strip(),
    }
    for role, reviewer in reviewers.items():
        if not reviewer:
            raise CommandError(f"--{role.replace('_', '-')}-reviewer cannot be blank.")
        if len(reviewer) > 255:
            raise CommandError(f"--{role.replace('_', '-')}-reviewer exceeds 255 characters.")
    if reviewers["medical"].casefold() == reviewers["item_writing"].casefold():
        raise CommandError(
            "--medical-reviewer and --item-writing-reviewer must name different reviewers."
        )
    return reviewers


def _expected_catalog_records(
    specs: tuple[CatalogSpec, ...],
) -> dict[str, tuple[CatalogSpec, dict[str, object]]]:
    expected: dict[str, tuple[CatalogSpec, dict[str, object]]] = {}
    for spec in specs:
        if spec.manifest_sha256 != spec.expected_manifest_sha256:
            raise CommandError(
                f"Pinned manifest mismatch for {spec.release}: expected "
                f"{spec.expected_manifest_sha256}, found {spec.manifest_sha256}."
            )
        records = list(spec.question_records())
        if len(records) != spec.expected_items:
            raise CommandError(
                f"Static catalog {spec.release} has {len(records)} records; "
                f"expected {spec.expected_items}."
            )
        for record in records:
            external_id = str(record.get("external_id", "")).strip()
            if not external_id.startswith(spec.external_id_prefix):
                raise CommandError(
                    f"Static catalog {spec.release} contains an out-of-scope external ID."
                )
            if external_id in expected:
                raise CommandError(f"Duplicate static catalog external ID: {external_id}")
            expected[external_id] = (spec, record)
    if len(expected) != EXPECTED_TOTAL_ITEMS:
        raise CommandError(
            f"Pinned catalogs resolve to {len(expected)} items; expected {EXPECTED_TOTAL_ITEMS}."
        )
    return expected


def _assert_fields(instance: Any, expected: Mapping[str, object], *, label: str) -> None:
    conflicts = [name for name, value in expected.items() if getattr(instance, name) != value]
    if conflicts:
        raise CommandError(f"{label} has field drift: {', '.join(sorted(conflicts))}.")


def _assert_source_material(
    *, source: ContentSource, record: Mapping[str, object], spec: CatalogSpec
) -> None:
    source_payload = record.get("source")
    if not isinstance(source_payload, dict):
        raise CommandError(f"Static source payload for {spec.release} is malformed.")
    _assert_fields(
        source,
        {
            "external_id": spec.source_external_id,
            "title": source_payload["title"],
            "source_type": source_payload["source_type"],
            "provenance": source_payload["provenance"],
            "citation": source_payload["citation"],
            "url": source_payload.get("url", ""),
            "publisher": source_payload.get("publisher", ""),
            "publication_year": source_payload.get("publication_year"),
            "license_name": source_payload.get("license_name", ""),
            "license_url": source_payload.get("license_url", ""),
            "rights_holder": source_payload.get("rights_holder", ""),
            "rights_notes": source_payload.get("rights_notes", ""),
        },
        label=f"Content source {spec.source_external_id}",
    )
    if source.approval_status == ReviewStatus.REJECTED:
        raise CommandError(f"Content source {spec.source_external_id} has editorial rejection.")
    if source.rights_status == ContentSource.RightsStatus.REJECTED:
        raise CommandError(f"Content source {spec.source_external_id} has rights rejection.")


def _assert_item_material(
    *,
    item: Item,
    version: ItemVersion,
    record: Mapping[str, object],
    source: ContentSource,
) -> None:
    external_id = item.external_id
    _assert_fields(
        item,
        {
            "title": record["title"],
            "item_type": Item.ItemType.SINGLE_BEST_ANSWER,
            "development_only": False,
            "development_label": record.get("development_label", ""),
            "is_active": True,
        },
        label=f"Item {external_id}",
    )
    _assert_fields(
        version,
        {
            "version_number": 1,
            "stem": record["stem"],
            "stem_fingerprint": stem_fingerprint(str(record["stem"])),
            "explanation": record["explanation"],
            "source_id": source.pk,
            "source_citation": record["source_citation"],
            "evidence_citations": record["evidence_citations"],
            "question_style": record["question_style"],
            "cognitive_level": record["cognitive_level"],
            "difficulty": Decimal(str(record["difficulty"])),
            "estimated_seconds": record["estimated_seconds"],
            "content_hash": _canonical_record_hash(record),
            "rights_holder": record["rights_holder"],
            "license_name": record["license_name"],
            "license_url": record.get("license_url", ""),
            "rights_notes": record.get("rights_notes", ""),
            "external_provenance_id": None,
            "external_adaptation_id": None,
            "external_rights_decision_id": None,
        },
        label=f"Item version {external_id} v1",
    )
    if version.status not in {
        ItemVersion.Status.DRAFT,
        ItemVersion.Status.MEDICAL_REVIEW,
        ItemVersion.Status.OPERATIONAL,
    }:
        raise CommandError(
            f"Item version {external_id} v1 has unsupported lifecycle {version.status}."
        )
    if version.is_current != (version.status == ItemVersion.Status.OPERATIONAL):
        raise CommandError(f"Item version {external_id} v1 has inconsistent current status.")
    gate_statuses = (
        version.medical_review_status,
        version.item_writing_review_status,
        version.source_review_status,
        version.rights_review_status,
    )
    if ReviewStatus.REJECTED in gate_statuses:
        raise CommandError(f"Item version {external_id} v1 has a rejected review gate.")

    actual_options = [
        {
            "label": option.label,
            "text": option.text,
            "is_correct": option.is_correct,
            "rationale": option.rationale,
        }
        for option in sorted(version.options.all(), key=lambda candidate: candidate.position)
    ]
    if actual_options != record["options"]:
        raise CommandError(f"Item version {external_id} v1 has option or answer-key drift.")
    actual_concepts = [
        {
            "code": link.concept.code,
            "role": link.role,
            "weight": format(link.weight, "f"),
        }
        for link in sorted(
            version.concept_links.all(),
            key=lambda candidate: (candidate.role, candidate.concept.code),
        )
    ]
    if actual_concepts != record["concepts"]:
        raise CommandError(f"Item version {external_id} v1 has concept-link drift.")


def _lock_and_validate_database(
    specs: tuple[CatalogSpec, ...],
    expected: Mapping[str, tuple[CatalogSpec, dict[str, object]]],
) -> tuple[dict[str, ContentSource], list[ItemVersion]]:
    expected_ids = set(expected)
    actual_items: dict[str, Item] = {}
    for spec in specs:
        component_items = list(
            Item.objects.select_for_update().filter(external_id__startswith=spec.external_id_prefix)
        )
        component_ids = {item.external_id for item in component_items}
        expected_component_ids = {
            external_id
            for external_id, (candidate, _record) in expected.items()
            if candidate == spec
        }
        missing = sorted(expected_component_ids - component_ids)
        unexpected = sorted(component_ids - expected_component_ids)
        if missing or unexpected:
            raise CommandError(
                f"Database catalog {spec.release} does not match its exact external-ID set "
                f"(missing={len(missing)}, unexpected={len(unexpected)})."
            )
        actual_items.update({item.external_id: item for item in component_items})
    if set(actual_items) != expected_ids:
        raise CommandError("Database items do not reconcile to the exact two pinned catalogs.")

    sources = {
        source.external_id: source
        for source in ContentSource.objects.select_for_update().filter(
            external_id__in=[spec.source_external_id for spec in specs]
        )
    }
    if set(sources) != {spec.source_external_id for spec in specs}:
        raise CommandError("The exact two pinned content sources are not present.")

    versions = list(
        ItemVersion.objects.select_for_update()
        .filter(item_id__in=[item.pk for item in actual_items.values()])
        .select_related("item", "source")
        .prefetch_related("options", "concept_links__concept", "review_decisions")
        .order_by("item__external_id", "version_number")
    )
    if len(versions) != EXPECTED_TOTAL_ITEMS:
        raise CommandError(
            f"The pinned items have {len(versions)} versions; expected exactly "
            f"{EXPECTED_TOTAL_ITEMS} version-1 rows."
        )
    if len({version.item_id for version in versions}) != EXPECTED_TOTAL_ITEMS:
        raise CommandError("Every pinned item must have exactly one version.")
    version_ids = [version.pk for version in versions]
    if ExternalQuestionCandidate.objects.filter(promoted_version_id__in=version_ids).exists():
        raise CommandError("Pinned original catalogs cannot have external-candidate lineage.")
    list(
        ItemOption.objects.select_for_update()
        .filter(version_id__in=version_ids)
        .order_by("pk")
        .values_list("pk", flat=True)
    )
    list(
        ItemConcept.objects.select_for_update()
        .filter(version_id__in=version_ids)
        .order_by("pk")
        .values_list("pk", flat=True)
    )

    for spec in specs:
        component_records = [record for candidate, record in expected.values() if candidate == spec]
        _assert_source_material(
            source=sources[spec.source_external_id],
            record=component_records[0],
            spec=spec,
        )
    for version in versions:
        spec, record = expected[version.item.external_id]
        _assert_item_material(
            item=version.item,
            version=version,
            record=record,
            source=sources[spec.source_external_id],
        )
        if version.status == ItemVersion.Status.OPERATIONAL:
            report = validate_item_version(version)
            if not report.is_publishable:
                raise CommandError(
                    f"Existing operational item {version.item.external_id} no longer passes "
                    "the governed validation gates."
                )
    return sources, versions


def _record_source_reviews(
    *,
    specs: tuple[CatalogSpec, ...],
    sources: Mapping[str, ContentSource],
    reviewers: Mapping[str, str],
    versions: list[ItemVersion],
    counts: DecisionCounts,
) -> None:
    # A source cannot receive a fresh approval once any linked item is locked. In that state the
    # existing operational item's full validation above proves current append-only source gates.
    any_operational_by_source = {
        source_id: any(
            version.source_id == source_id and version.status == ItemVersion.Status.OPERATIONAL
            for version in versions
        )
        for source_id in (source.pk for source in sources.values())
    }
    for spec in specs:
        source = sources[spec.source_external_id]
        if any_operational_by_source[source.pk]:
            if (
                source.approval_status != ReviewStatus.APPROVED
                or source.rights_status != ContentSource.RightsStatus.APPROVED
            ):
                raise CommandError(
                    f"Locked source {source.external_id} is missing an approved source gate."
                )
            continue
        for gate, reviewer_role in SOURCE_GATE_REVIEWER.items():
            key = _idempotency_key(
                target_type="source",
                external_id=source.external_id,
                gate=gate,
            )
            existed = ContentReviewDecision.objects.filter(idempotency_key=key).exists()
            review_content_source(
                source_id=source.pk,
                gate=gate,
                decision=ReviewStatus.APPROVED,
                reviewer=reviewers[reviewer_role],
                notes=GATE_NOTES[gate],
                idempotency_key=key,
            )
            counts.reused += int(existed)
            counts.created += int(not existed)


def _review_and_promote_items(
    *,
    versions: list[ItemVersion],
    reviewers: Mapping[str, str],
    counts: DecisionCounts,
) -> tuple[int, int]:
    promoted = 0
    already_operational = 0
    for version in versions:
        if version.status == ItemVersion.Status.OPERATIONAL:
            already_operational += 1
            continue
        for gate, reviewer_role in ITEM_GATE_REVIEWER.items():
            key = _idempotency_key(
                target_type="item",
                external_id=version.item.external_id,
                gate=gate,
            )
            existed = ContentReviewDecision.objects.filter(idempotency_key=key).exists()
            review_item_version(
                item_version_id=version.pk,
                gate=gate,
                decision=ReviewStatus.APPROVED,
                reviewer=reviewers[reviewer_role],
                notes=GATE_NOTES[gate],
                idempotency_key=key,
            )
            counts.reused += int(existed)
            counts.created += int(not existed)
        promote_to_operational(version)
        promoted += 1
    return promoted, already_operational


class Command(BaseCommand):
    help = (
        "Record explicit append-only approvals and promote only the pinned 2026-V2 and "
        "2026-S1 local NEET-PG catalogs (510 questions)."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--medical-reviewer", required=True)
        parser.add_argument("--item-writing-reviewer", required=True)
        parser.add_argument("--owner-reviewer", required=True)
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Execute every validation/review/promotion step and roll back the transaction.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        reviewers = _reviewers(options)
        dry_run = bool(options["dry_run"])
        try:
            specs = _catalog_specs()
            expected = _expected_catalog_records(specs)
            with transaction.atomic():
                sources, versions = _lock_and_validate_database(specs, expected)
                decision_counts = DecisionCounts()
                _record_source_reviews(
                    specs=specs,
                    sources=sources,
                    reviewers=reviewers,
                    versions=versions,
                    counts=decision_counts,
                )
                promoted, already_operational = _review_and_promote_items(
                    versions=versions,
                    reviewers=reviewers,
                    counts=decision_counts,
                )
                version_ids = [version.pk for version in versions]
                operational = ItemVersion.objects.filter(pk__in=version_ids).operational().count()
                if operational != EXPECTED_TOTAL_ITEMS:
                    raise CommandError(
                        f"Post-promotion serving reconciliation found {operational} eligible "
                        f"items; expected {EXPECTED_TOTAL_ITEMS}."
                    )
                payload = {
                    "release": RELEASE_ID,
                    "workflow_version": WORKFLOW_VERSION,
                    "dry_run": dry_run,
                    "changes_committed": not dry_run,
                    "expected_items": EXPECTED_TOTAL_ITEMS,
                    "operational_eligible_items": operational,
                    "promoted_now": promoted,
                    "already_operational": already_operational,
                    "review_decisions_created": decision_counts.created,
                    "review_decisions_reused": decision_counts.reused,
                    "catalogs": [
                        {
                            "release": spec.release,
                            "catalog_version": spec.catalog_version,
                            "manifest_sha256": spec.manifest_sha256,
                            "source_external_id": spec.source_external_id,
                            "items": spec.expected_items,
                        }
                        for spec in specs
                    ],
                }
                if dry_run:
                    transaction.set_rollback(True)
        except (
            ContentReviewConflict,
            ContentReviewError,
            ObjectDoesNotExist,
            ValidationError,
            ValueError,
        ) as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(json.dumps(payload, indent=2, sort_keys=True, default=str))
