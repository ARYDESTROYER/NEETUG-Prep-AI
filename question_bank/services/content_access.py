from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from contextlib import suppress
from dataclasses import dataclass
from functools import cache
from importlib import import_module
from io import StringIO
from typing import Any

from django.conf import settings
from django.core.cache import cache as shared_cache
from django.core.management import call_command
from django.db.models import Count, Max, Q

from common.content_access import (
    LOCAL_DRAFT_PREVIEW_MODE,
    LOCAL_DRAFT_PREVIEW_NOTICE,
    LOCAL_PERSONAL_USE_MODE,
    LOCAL_PERSONAL_USE_REVIEW_STATUS,
    current_content_disclosure,
    governed_content_disclosure,
    local_draft_preview_enabled,
    local_personal_use_disclosure,
    local_personal_use_enabled,
)
from config.content_preview import (
    BASE_LOCAL_DRAFT_PREVIEW_RELEASE,
    COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE,
    CORE_LOCAL_DRAFT_PREVIEW_RELEASE,
)
from question_bank.data.neetpg_mock_v1.catalog import (
    CATALOG_RELEASE_ID as BASE_CATALOG_RELEASE_ID,
)
from question_bank.data.neetpg_mock_v1.catalog import (
    CATALOG_VERSION as BASE_CATALOG_VERSION,
)
from question_bank.data.neetpg_mock_v1.catalog import (
    EXPECTED_CATALOG_MANIFEST_SHA256 as BASE_CATALOG_MANIFEST_SHA256,
)
from question_bank.data.neetpg_mock_v1.catalog import (
    EXTERNAL_ID_PREFIX as BASE_EXTERNAL_ID_PREFIX,
)
from question_bank.data.neetpg_mock_v1.catalog import (
    SOURCE_EXTERNAL_ID as BASE_SOURCE_EXTERNAL_ID,
)
from question_bank.models import (
    ContentReviewDecision,
    ContentSource,
    Item,
    ItemConcept,
    ItemOption,
    ItemVersion,
    ReviewStatus,
)

LOCAL_DRAFT_LESSON_GROUNDING_METADATA_KEY = "local_draft_lesson_grounding"
LOCAL_DRAFT_LESSON_KIND_METADATA_KEY = "lesson_content_kind"
LOCAL_DRAFT_LESSON_CANDIDATE_KIND = "LOCAL_DRAFT_PREVIEW_CANDIDATE"
CORE_COMPOSITE_CATALOG_VERSION = "neetpg-local-draft-preview-2026-v2-plus-2026-s1"
COMPOSITE_CATALOG_VERSION = (
    "neetpg-local-draft-preview-2026-v2-plus-2026-s1-plus-2026-c1-plus-2026-i1"
)
COMPOSITE_MANIFEST_SCHEMA = "neetpg-local-draft-preview-composite-v1"
PERSONAL_USE_COMPOSITE_MANIFEST_SHA256 = (
    "0bb5f9280f825409cbb477a28f39e5785ac79d6d00ee97a70ffe5ddfa7b516d1"
)
UNFINALIZED_MANIFEST_SENTINEL = "UPDATE_AFTER_AUTHORING"
LOCAL_PREVIEW_AUDIT_CACHE_VERSION = "v1"
LOCAL_PREVIEW_AUDIT_CACHE_SECONDS = 24 * 60 * 60


class LocalDraftPreviewUnavailable(RuntimeError):
    """The explicitly selected local draft release failed its integrity boundary."""


@dataclass(frozen=True)
class LocalDraftLessonGrounding:
    """Exact same-concept draft grounding for one provisional concept lesson."""

    versions: tuple[ItemVersion, ...]
    concept_code: str
    grounding_sha256: str
    release: str = BASE_LOCAL_DRAFT_PREVIEW_RELEASE
    catalog_version: str = BASE_CATALOG_VERSION
    manifest_sha256: str = BASE_CATALOG_MANIFEST_SHA256
    component_release: str = BASE_CATALOG_RELEASE_ID
    catalogs: tuple[tuple[str, str, str, int], ...] = ()

    def snapshot(self) -> dict[str, Any]:
        personal_use = _personal_use_applies_to_lesson_grounding(self)
        snapshot: dict[str, Any] = {
            "mode": LOCAL_DRAFT_PREVIEW_MODE,
            "label": ("Provisional AI-generated lesson" if personal_use else "Local draft preview"),
            "release": self.release,
            "catalog_version": self.catalog_version,
            "manifest_sha256": self.manifest_sha256,
            "concept_code": self.concept_code,
            "grounding_sha256": self.grounding_sha256,
            "unreviewed_content": True,
            "human_review_status": "NOT_COMPLETED",
            "notice": (
                "This AI-generated lesson has not been independently reviewed. Its source "
                "questions were reviewed by independent clinicians for personal use."
                if personal_use
                else LOCAL_DRAFT_PREVIEW_NOTICE
            ),
        }
        if personal_use:
            snapshot.update(
                {
                    "lesson_review_status": "NOT_INDEPENDENTLY_REVIEWED",
                    "grounding_question_review_status": LOCAL_PERSONAL_USE_REVIEW_STATUS,
                    "scope": "CLOSED_PERSONAL_USE",
                }
            )
        if self.catalogs:
            snapshot["catalogs"] = [
                {
                    "release": release,
                    "catalog_version": catalog_version,
                    "manifest_sha256": manifest_sha256,
                    "expected_items": expected_items,
                }
                for release, catalog_version, manifest_sha256, expected_items in self.catalogs
            ]
            snapshot["grounding_component_release"] = self.component_release
        return snapshot


@dataclass(frozen=True)
class _CatalogComponent:
    release: str
    catalog_version: str
    manifest_sha256: str
    external_id_prefix: str
    source_external_id: str
    audit_command: str
    records_module: str
    expected_items: int
    variants_per_concept: int

    def manifest_snapshot(self) -> dict[str, Any]:
        return {
            "release": self.release,
            "catalog_version": self.catalog_version,
            "manifest_sha256": self.manifest_sha256,
            "expected_items": self.expected_items,
        }


def _base_component() -> _CatalogComponent:
    return _CatalogComponent(
        release=BASE_CATALOG_RELEASE_ID,
        catalog_version=BASE_CATALOG_VERSION,
        manifest_sha256=BASE_CATALOG_MANIFEST_SHA256,
        external_id_prefix=BASE_EXTERNAL_ID_PREFIX,
        source_external_id=BASE_SOURCE_EXTERNAL_ID,
        audit_command="audit_neetpg_mock_v1",
        records_module="question_bank.data.neetpg_mock_v1.catalog",
        expected_items=360,
        variants_per_concept=2,
    )


def _supplement_component() -> _CatalogComponent:
    """Load the supplement only when the composite capability is explicitly selected."""

    catalog = import_module("question_bank.data.neetpg_requested_concepts_v1.catalog")
    return _CatalogComponent(
        release=str(catalog.CATALOG_RELEASE_ID),
        catalog_version=str(catalog.CATALOG_VERSION),
        manifest_sha256=str(catalog.EXPECTED_CATALOG_MANIFEST_SHA256),
        external_id_prefix=str(catalog.EXTERNAL_ID_PREFIX),
        source_external_id=str(catalog.SOURCE_EXTERNAL_ID),
        audit_command="audit_neetpg_requested_concepts_v1",
        records_module="question_bank.data.neetpg_requested_concepts_v1.catalog",
        expected_items=int(catalog.EXPECTED_ITEMS),
        variants_per_concept=int(catalog.VARIANTS_PER_CONCEPT),
    )


def _high_weightage_component() -> _CatalogComponent:
    """Load the pinned C1 catalog only for the complete personal-use composite."""

    catalog = import_module("question_bank.data.neetpg_high_weightage_v1.catalog")
    return _CatalogComponent(
        release=str(catalog.CATALOG_RELEASE_ID),
        catalog_version=str(catalog.CATALOG_VERSION),
        manifest_sha256=str(catalog.EXPECTED_CATALOG_MANIFEST_SHA256),
        external_id_prefix=str(catalog.EXTERNAL_ID_PREFIX),
        source_external_id=str(catalog.SOURCE_EXTERNAL_ID),
        audit_command="audit_neetpg_high_weightage_v1",
        records_module="question_bank.data.neetpg_high_weightage_v1.catalog",
        expected_items=int(catalog.EXPECTED_ITEMS),
        variants_per_concept=int(catalog.ITEMS_PER_CONCEPT),
    )


def _image_component() -> _CatalogComponent:
    """Load the pinned I1 catalog only for the complete personal-use composite."""

    catalog = import_module("question_bank.data.neetpg_image_v1.catalog")
    return _CatalogComponent(
        release=str(catalog.CATALOG_RELEASE_ID),
        catalog_version=str(catalog.CATALOG_VERSION),
        manifest_sha256=str(catalog.EXPECTED_CATALOG_MANIFEST_SHA256),
        external_id_prefix=str(catalog.EXTERNAL_ID_PREFIX),
        source_external_id=str(catalog.SOURCE_EXTERNAL_ID),
        audit_command="audit_neetpg_image_v1",
        records_module="question_bank.data.neetpg_image_v1.catalog",
        expected_items=int(catalog.EXPECTED_ITEMS),
        variants_per_concept=int(catalog.ITEMS_PER_ASSET),
    )


def _components_for_release(release: str) -> tuple[_CatalogComponent, ...]:
    normalized = release.strip().upper()
    base = _base_component()
    if base.release != BASE_LOCAL_DRAFT_PREVIEW_RELEASE:
        raise LocalDraftPreviewUnavailable(
            "The bundled base catalog identity does not match preview release 2026-V2."
        )
    if normalized == BASE_LOCAL_DRAFT_PREVIEW_RELEASE:
        return (base,)
    if normalized in {
        CORE_LOCAL_DRAFT_PREVIEW_RELEASE,
        COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE,
    }:
        try:
            supplement = _supplement_component()
        except (AttributeError, ImportError) as exc:
            raise LocalDraftPreviewUnavailable(
                "The requested-concept supplement is not installed completely."
            ) from exc
        if supplement.release != "2026-S1":
            raise LocalDraftPreviewUnavailable(
                "The bundled supplement identity does not match composite release 2026-S1."
            )
        if normalized == CORE_LOCAL_DRAFT_PREVIEW_RELEASE:
            return (base, supplement)
        try:
            high_weightage = _high_weightage_component()
            image = _image_component()
        except (AttributeError, ImportError) as exc:
            raise LocalDraftPreviewUnavailable(
                "The high-weightage or image component is not installed completely."
            ) from exc
        if high_weightage.release != "2026-C1" or image.release != "2026-I1":
            raise LocalDraftPreviewUnavailable(
                "The bundled C1/I1 identities do not match the complete composite release."
            )
        return (base, supplement, high_weightage, image)
    raise LocalDraftPreviewUnavailable(
        "The configured local draft release does not match a bundled preview capability."
    )


def _assert_finalized_manifest(component: _CatalogComponent) -> None:
    digest = component.manifest_sha256
    if digest == UNFINALIZED_MANIFEST_SENTINEL or len(digest) != 64:
        raise LocalDraftPreviewUnavailable(
            f"Local draft component {component.release} does not have a finalized manifest."
        )
    try:
        int(digest, 16)
    except ValueError as exc:
        raise LocalDraftPreviewUnavailable(
            f"Local draft component {component.release} has an invalid manifest digest."
        ) from exc


def _composite_manifest_sha256(
    components: tuple[_CatalogComponent, ...],
    *,
    release: str,
) -> str:
    payload = {
        "schema": COMPOSITE_MANIFEST_SCHEMA,
        "release": release,
        "catalogs": [component.manifest_snapshot() for component in components],
    }
    return hashlib.sha256(
        json.dumps(
            payload,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()


def _release_identity_snapshot(release: str) -> dict[str, Any]:
    normalized = release.strip().upper()
    components = _components_for_release(normalized)
    for component in components:
        _assert_finalized_manifest(component)
    if normalized == BASE_LOCAL_DRAFT_PREVIEW_RELEASE:
        component = components[0]
        return {
            "release": component.release,
            "catalog_version": component.catalog_version,
            "manifest_sha256": component.manifest_sha256,
        }
    catalog_version = (
        CORE_COMPOSITE_CATALOG_VERSION
        if normalized == CORE_LOCAL_DRAFT_PREVIEW_RELEASE
        else COMPOSITE_CATALOG_VERSION
    )
    return {
        "release": normalized,
        "catalog_version": catalog_version,
        "manifest_sha256": _composite_manifest_sha256(components, release=normalized),
        "catalogs": [component.manifest_snapshot() for component in components],
    }


def personal_use_composite_manifest_sha256() -> str:
    """Verify and return the separately pinned four-component personal-use digest."""

    derived = str(
        _release_identity_snapshot(COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE)["manifest_sha256"]
    )
    if derived != PERSONAL_USE_COMPOSITE_MANIFEST_SHA256:
        raise LocalDraftPreviewUnavailable(
            "The four-component personal-use composite manifest changed; explicit repinning is "
            "required."
        )
    return PERSONAL_USE_COMPOSITE_MANIFEST_SHA256


def _selected_release() -> str:
    return str(getattr(settings, "LOCAL_DRAFT_PREVIEW_RELEASE", "")).strip().upper()


def _personal_use_applies_to_lesson_grounding(
    grounding: LocalDraftLessonGrounding,
) -> bool:
    """Bind the source-question review claim to the exact composite grounding identity."""

    if not local_personal_use_enabled():
        return False
    try:
        components = _components_for_release(COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE)
        expected_manifest = personal_use_composite_manifest_sha256()
    except LocalDraftPreviewUnavailable:
        return False
    expected_catalogs = tuple(
        (
            component.release,
            component.catalog_version,
            component.manifest_sha256,
            component.expected_items,
        )
        for component in components
    )
    return bool(
        grounding.release == COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
        and grounding.catalog_version == COMPOSITE_CATALOG_VERSION
        and grounding.manifest_sha256 == expected_manifest
        and grounding.catalogs == expected_catalogs
    )


def is_local_draft_preview_lesson_candidate(activity: Any) -> bool:
    """Recognize only planner-authored resource-less preview candidates.

    A governed lesson whose resource is later deleted also becomes resource-less because the
    foreign key uses ``SET_NULL``. The explicit marker prevents that lifecycle event from silently
    changing the lesson's content authority.
    """

    metadata = activity.metadata if isinstance(activity.metadata, dict) else {}
    return bool(
        activity.resource_id is None
        and metadata.get(LOCAL_DRAFT_LESSON_KIND_METADATA_KEY) == LOCAL_DRAFT_LESSON_CANDIDATE_KIND
        and metadata.get("source_review_required") is True
    )


def _canonical_record_hash(record: Mapping[str, Any]) -> str:
    """Match the immutable importer's canonical record fingerprint exactly."""

    payload = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@cache
def _catalog_record_hashes(
    *,
    records_module: str,
    manifest_sha256: str,
    expected_items: int,
) -> tuple[str, ...]:
    """Load one finalized static catalog and freeze its exact import-record allowlist."""

    try:
        catalog = import_module(records_module)
        bundled_manifest = str(catalog.EXPECTED_CATALOG_MANIFEST_SHA256)
        records = tuple(catalog.question_records())
    except Exception as exc:
        raise LocalDraftPreviewUnavailable(
            f"Local draft catalog records could not be loaded from {records_module}."
        ) from exc
    if bundled_manifest != manifest_sha256:
        raise LocalDraftPreviewUnavailable(
            f"Local draft catalog {records_module} does not match its selected manifest."
        )
    if len(records) != expected_items or any(not isinstance(record, Mapping) for record in records):
        raise LocalDraftPreviewUnavailable(
            f"Local draft catalog {records_module} does not contain its expected record set."
        )
    hashes = tuple(_canonical_record_hash(record) for record in records)
    if len(set(hashes)) != expected_items:
        raise LocalDraftPreviewUnavailable(
            f"Local draft catalog {records_module} contains duplicate canonical records."
        )
    return hashes


def _pinned_record_hashes(component: _CatalogComponent) -> tuple[str, ...]:
    return _catalog_record_hashes(
        records_module=component.records_module,
        manifest_sha256=component.manifest_sha256,
        expected_items=component.expected_items,
    )


def _local_preview_versions(*, release: str | None = None):
    """Exact pinned-record allowlist for the selected review-pending component set."""

    components = _components_for_release(release or _selected_release())
    for component in components:
        _assert_finalized_manifest(component)
    component_scope = Q()
    for component in components:
        component_scope |= Q(
            item__external_id__startswith=component.external_id_prefix,
            source__external_id=component.source_external_id,
            content_hash__in=_pinned_record_hashes(component),
        )
    return (
        ItemVersion.objects.filter(
            item__development_only=False,
            item__is_active=True,
            status=ItemVersion.Status.DRAFT,
            is_current=False,
            source__source_type=ContentSource.SourceType.INTERNAL,
            source__provenance=ContentSource.Provenance.ORIGINAL,
            source__rights_status=ContentSource.RightsStatus.PENDING,
            source__approval_status=ReviewStatus.PENDING,
            source__reviewed_by="",
            source__reviewed_at__isnull=True,
            source__review_target_fingerprint="",
            source__review_decisions__isnull=True,
            external_provenance__isnull=True,
            external_adaptation__isnull=True,
            external_rights_decision__isnull=True,
            external_candidate__isnull=True,
            medical_review_status=ReviewStatus.PENDING,
            medical_reviewer="",
            medical_reviewed_at__isnull=True,
            item_writing_review_status=ReviewStatus.PENDING,
            item_writing_reviewer="",
            item_writing_reviewed_at__isnull=True,
            source_review_status=ReviewStatus.PENDING,
            source_reviewer="",
            source_reviewed_at__isnull=True,
            rights_review_status=ReviewStatus.PENDING,
            rights_reviewer="",
            rights_reviewed_at__isnull=True,
            review_target_fingerprint="",
            review_decisions__isnull=True,
        )
        .filter(component_scope)
        .order_by()
        .distinct()
    )


def _catalog_database_generation(components: tuple[_CatalogComponent, ...]) -> str:
    """Fingerprint every governed row whose mutation can change a component audit.

    The full component auditors deliberately reconcile every immutable payload and governance
    projection. Running all four auditors on every status request is unnecessarily expensive,
    though. This cheap generation changes when a selected source, item, revision, option,
    concept link, or review decision is created, updated, or removed, so only an unchanged
    database generation may reuse a previous successful audit.
    """

    item_scope = Q()
    version_scope = Q()
    for component in components:
        item_scope |= Q(external_id__startswith=component.external_id_prefix)
        version_scope |= Q(
            item__external_id__startswith=component.external_id_prefix,
            source__external_id=component.source_external_id,
        )
    source_ids = tuple(component.source_external_id for component in components)

    def aggregate(queryset: Any) -> dict[str, Any]:
        result = queryset.aggregate(rows=Count("pk"), newest=Max("updated_at"))
        newest = result.get("newest")
        return {
            "rows": int(result.get("rows") or 0),
            "newest": newest.isoformat() if newest is not None else None,
        }

    version_ids = ItemVersion.objects.filter(version_scope).order_by().values("pk")
    payload = {
        "sources": aggregate(ContentSource.objects.filter(external_id__in=source_ids)),
        "items": aggregate(Item.objects.filter(item_scope)),
        "versions": aggregate(ItemVersion.objects.filter(version_scope)),
        "options": aggregate(ItemOption.objects.filter(version_id__in=version_ids)),
        "concept_links": aggregate(ItemConcept.objects.filter(version_id__in=version_ids)),
        "review_decisions": aggregate(
            ContentReviewDecision.objects.filter(
                Q(source__external_id__in=source_ids) | Q(item_version_id__in=version_ids)
            )
        ),
    }
    return hashlib.sha256(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    ).hexdigest()


def _catalog_identity_digest(components: tuple[_CatalogComponent, ...]) -> str:
    """Bind an audit receipt to the exact pinned static catalog identities.

    The shared cache can survive an application restart or deployment. Database counts and
    timestamps alone therefore cannot distinguish an old successful audit from a newly deployed
    catalog manifest that uses the same release label against the same rows.
    """

    payload = [
        {
            **component.manifest_snapshot(),
            "external_id_prefix": component.external_id_prefix,
            "source_external_id": component.source_external_id,
        }
        for component in components
    ]
    return hashlib.sha256(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    ).hexdigest()


def _catalog_audit_cache_key(
    *,
    release: str,
    catalog_identity: str,
    generation: str,
) -> str:
    return (
        f"neetpg:local-preview-audit:{LOCAL_PREVIEW_AUDIT_CACHE_VERSION}:"
        f"{release}:{catalog_identity}:{generation}"
    )


def assert_local_preview_catalog_ready() -> None:
    """Reconcile the entire selected release before assembling any new preview form."""

    if not local_draft_preview_enabled():
        return
    release = _selected_release()
    components = _components_for_release(release)
    for component in components:
        _assert_finalized_manifest(component)

    generation = _catalog_database_generation(components)
    cache_key = _catalog_audit_cache_key(
        release=release,
        catalog_identity=_catalog_identity_digest(components),
        generation=generation,
    )
    try:
        cached_generation = shared_cache.get(cache_key)
    except Exception:
        # Cache availability is a performance concern, never an integrity dependency.
        cached_generation = None
    if cached_generation == generation:
        return

    for component in components:
        try:
            call_command(
                component.audit_command,
                database=True,
                stdout=StringIO(),
                stderr=StringIO(),
                verbosity=0,
            )
        except Exception as exc:
            raise LocalDraftPreviewUnavailable(
                "The local draft preview failed the exact integrity audit for component "
                f"{component.release}."
            ) from exc
    with suppress(Exception):
        shared_cache.set(
            cache_key,
            generation,
            timeout=LOCAL_PREVIEW_AUDIT_CACHE_SECONDS,
        )
    # A successful audit remains authoritative even when the cache cannot retain it.


def local_draft_preview_lesson_grounding(
    *,
    concept_id: Any,
) -> LocalDraftLessonGrounding:
    """Resolve the exact same-concept drafts for a primary concept or fail closed.

    Unlike the assessment-pool helper, this resolver never degrades to an empty governed
    queryset. A provisional lesson is an explicit preview capability and therefore requires the
    safe loopback switch, successful component audits, an exact primary-concept match, and the
    component's exact two- or three-variant set.
    """

    if not local_draft_preview_enabled():
        raise LocalDraftPreviewUnavailable("The local draft preview is not enabled.")
    if concept_id is None:
        raise LocalDraftPreviewUnavailable(
            "A local draft lesson requires one explicit primary concept."
        )
    assert_local_preview_catalog_ready()
    release = _selected_release()
    components = _components_for_release(release)
    eligible_versions = tuple(
        _local_preview_versions(release=release)
        .filter(
            concept_links__concept_id=concept_id,
            concept_links__role=ItemConcept.Role.PRIMARY,
        )
        .select_related("item", "source")
        .prefetch_related(
            "options",
            "concept_links__concept__topic__domain",
            "concept_links__concept__topic__subject",
        )
        .order_by("item__external_id")
    )
    matched_component: _CatalogComponent | None = None
    versions: tuple[ItemVersion, ...] = ()
    for candidate_component in components:
        candidate_versions = tuple(
            version
            for version in eligible_versions
            if version.source.external_id == candidate_component.source_external_id
            and version.item.external_id.startswith(candidate_component.external_id_prefix)
        )
        if candidate_versions:
            matched_component = candidate_component
            versions = candidate_versions
            break
    if matched_component is None:
        raise LocalDraftPreviewUnavailable(
            "The exact local draft concept does not belong to one selected catalog component."
        )
    component = matched_component
    if len(versions) != component.variants_per_concept:
        raise LocalDraftPreviewUnavailable(
            "The exact local draft component does not contain its required same-concept "
            f"variant count ({component.variants_per_concept})."
        )
    concept_links = []
    for version in versions:
        primary_links = [
            link
            for link in version.concept_links.all()
            if link.role == ItemConcept.Role.PRIMARY and link.concept_id == concept_id
        ]
        if len(primary_links) != 1:
            raise LocalDraftPreviewUnavailable(
                "The exact local draft lesson has an invalid primary-concept binding."
            )
        concept_links.append(primary_links[0])
    concept_codes = {link.concept.code for link in concept_links}
    if len(concept_codes) != 1:
        raise LocalDraftPreviewUnavailable(
            "The paired local draft items do not share one stable primary concept."
        )
    concept_code = concept_codes.pop()
    release_identity = _release_identity_snapshot(release)
    digest_payload = {
        **release_identity,
        "grounding_component_release": component.release,
        "concept_code": concept_code,
        "items": [
            {
                "external_id": version.item.external_id,
                "version_number": version.version_number,
                "content_hash": version.content_hash,
                "source_external_id": version.source.external_id,
            }
            for version in versions
        ],
    }
    grounding_sha256 = hashlib.sha256(
        json.dumps(
            digest_payload,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    return LocalDraftLessonGrounding(
        versions=versions,
        concept_code=concept_code,
        grounding_sha256=grounding_sha256,
        release=str(release_identity["release"]),
        catalog_version=str(release_identity["catalog_version"]),
        manifest_sha256=str(release_identity["manifest_sha256"]),
        component_release=component.release,
        catalogs=(
            tuple(
                (
                    selected.release,
                    selected.catalog_version,
                    selected.manifest_sha256,
                    selected.expected_items,
                )
                for selected in components
            )
            if len(components) > 1
            else ()
        ),
    )


def assessment_item_versions():
    """Return the governed pool plus the exact local preview release when safely enabled."""

    operational = ItemVersion.objects.operational()
    if not local_draft_preview_enabled():
        return operational
    preview = _local_preview_versions()
    return ItemVersion.objects.filter(
        Q(pk__in=operational.order_by().values("pk")) | Q(pk__in=preview.order_by().values("pk"))
    )


def historical_assessment_item_versions():
    """Return content currently eligible for learner-facing post-assessment disclosure."""

    historical = ItemVersion.objects.historical_review_eligible()
    if not local_draft_preview_enabled():
        return historical
    preview = _local_preview_versions()
    return ItemVersion.objects.filter(
        Q(pk__in=historical.order_by().values("pk")) | Q(pk__in=preview.order_by().values("pk"))
    )


def current_content_access_snapshot(*, catalog_verified: bool = False) -> dict[str, Any]:
    disclosure = current_content_disclosure()
    if disclosure["mode"] != LOCAL_DRAFT_PREVIEW_MODE:
        return disclosure
    if not catalog_verified:
        assert_local_preview_catalog_ready()
    disclosure = current_content_disclosure(personal_use_catalog_verified=True)
    identity = _release_identity_snapshot(_selected_release())
    if disclosure["mode"] == LOCAL_PERSONAL_USE_MODE and (
        identity.get("release") != COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
        or identity.get("manifest_sha256") != personal_use_composite_manifest_sha256()
    ):
        raise LocalDraftPreviewUnavailable(
            "The personal-use clinician attestation does not match its pinned 3,234-question "
            "catalog."
        )
    return disclosure | identity


def frozen_content_access(form: Any) -> dict[str, Any]:
    """Read disclosure metadata from a form without using it as serving authorization."""

    policy = form.assembly_policy if isinstance(form.assembly_policy, dict) else {}
    candidate = policy.get("content_access")
    if not isinstance(candidate, dict) or candidate.get("mode") not in {
        LOCAL_DRAFT_PREVIEW_MODE,
        LOCAL_PERSONAL_USE_MODE,
    }:
        return governed_content_disclosure()
    candidate_mode = candidate.get("mode")
    candidate_release = str(candidate.get("release", "")).strip().upper()
    try:
        expected_identity = _release_identity_snapshot(candidate_release)
        expected_personal_manifest = personal_use_composite_manifest_sha256()
    except (ImportError, LocalDraftPreviewUnavailable):
        expected_identity = {}
        expected_personal_manifest = ""
    valid_snapshot = bool(expected_identity)
    valid_snapshot = valid_snapshot and all(
        candidate.get(key) == value for key, value in expected_identity.items()
    )
    if candidate_mode == LOCAL_DRAFT_PREVIEW_MODE:
        valid_snapshot = valid_snapshot and candidate.get("unreviewed_content") is True
    else:
        expected_disclosure = local_personal_use_disclosure(release=candidate_release)
        valid_snapshot = (
            valid_snapshot and candidate_release == COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
        )
        valid_snapshot = (
            valid_snapshot
            and expected_identity.get("manifest_sha256") == expected_personal_manifest
        )
        valid_snapshot = valid_snapshot and all(
            candidate.get(key) == value for key, value in expected_disclosure.items()
        )
    if not valid_snapshot:
        # A malformed server-owned snapshot must never suppress the conservative warning.
        return {
            "mode": LOCAL_DRAFT_PREVIEW_MODE,
            "label": "Local draft preview",
            "unreviewed_content": True,
            "notice": LOCAL_DRAFT_PREVIEW_NOTICE,
            "human_review_status": "NOT_COMPLETED",
        }
    if (
        candidate_mode == LOCAL_DRAFT_PREVIEW_MODE
        and local_personal_use_enabled()
        and candidate_release == COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
        and expected_identity.get("manifest_sha256") == expected_personal_manifest
    ):
        # Apply the owner's later personal-use attestation to an older frozen form only when its
        # server-owned identity proves it contains the exact same pinned 3,234-question composite.
        return local_personal_use_disclosure(release=candidate_release) | expected_identity
    if candidate_mode == LOCAL_PERSONAL_USE_MODE:
        return local_personal_use_disclosure(release=candidate_release) | expected_identity
    return {
        "mode": LOCAL_DRAFT_PREVIEW_MODE,
        "label": "Local draft preview",
        "unreviewed_content": True,
        "notice": LOCAL_DRAFT_PREVIEW_NOTICE,
        "human_review_status": "NOT_COMPLETED",
    } | expected_identity
