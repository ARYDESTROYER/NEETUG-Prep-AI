from __future__ import annotations

import copy
import json
from dataclasses import replace
from io import StringIO
from pathlib import Path
from types import SimpleNamespace

import pytest
from django.core.management import call_command

import question_bank.services.content_access as content_access
import tutor.services as tutor_services
from config.content_preview import (
    COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE,
    local_draft_preview_configuration_issues,
)
from curriculum.models import Concept, ExamFamily
from question_bank.data.neetpg_high_weightage_v1.catalog import (
    EXTERNAL_ID_PREFIX as HIGH_WEIGHTAGE_EXTERNAL_ID_PREFIX,
)
from question_bank.data.neetpg_high_weightage_v1.catalog import (
    question_records as high_weightage_question_records,
)
from question_bank.data.neetpg_image_v1.catalog import (
    EXTERNAL_ID_PREFIX as IMAGE_EXTERNAL_ID_PREFIX,
)
from question_bank.data.neetpg_image_v1.catalog import (
    question_records as image_question_records,
)
from question_bank.data.neetpg_mock_v1.catalog import EXTERNAL_ID_PREFIX as BASE_EXTERNAL_ID_PREFIX
from question_bank.data.neetpg_mock_v1.catalog import MOCK_V1_QUESTIONS
from question_bank.data.neetpg_requested_concepts_v1.catalog import (
    EXPECTED_CATALOG_MANIFEST_SHA256 as SUPPLEMENT_MANIFEST_SHA256,
)
from question_bank.data.neetpg_requested_concepts_v1.catalog import (
    EXTERNAL_ID_PREFIX as SUPPLEMENT_EXTERNAL_ID_PREFIX,
)
from question_bank.data.neetpg_requested_concepts_v1.catalog import (
    QUESTIONS as SUPPLEMENT_QUESTIONS,
)
from question_bank.management.commands.seed_neetpg_high_weightage_v1 import (
    _ensure_taxonomy as ensure_high_weightage_taxonomy,
)
from question_bank.management.commands.seed_neetpg_image_v1 import (
    _ensure_taxonomy as ensure_image_taxonomy,
)
from question_bank.models import ItemVersion
from question_bank.services.content_access import (
    LocalDraftPreviewUnavailable,
    assert_local_preview_catalog_ready,
    assessment_item_versions,
    current_content_access_snapshot,
    frozen_content_access,
    local_draft_preview_lesson_grounding,
)
from question_bank.services.importer import _canonical_hash, import_records

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded_composite_preview(settings):
    settings.DEBUG = True
    settings.LOCAL_DRAFT_PREVIEW_RELEASE = COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
    call_command("seed_neetpg_curriculum", stdout=StringIO(), verbosity=0)
    ensure_high_weightage_taxonomy()
    ensure_image_taxonomy()
    pinned_record = copy.deepcopy(next(high_weightage_question_records()))
    pinned_image_record = copy.deepcopy(next(image_question_records()))
    historical_records = []
    for record in (pinned_record, pinned_image_record):
        historical_record = copy.deepcopy(record)
        historical_record["estimated_seconds"] = int(historical_record["estimated_seconds"]) + 1
        historical_records.append(historical_record)
    historical_result = import_records(historical_records, stop_on_error=True)
    assert historical_result.created == 2
    call_command("seed_neetpg_local_preview", stdout=StringIO(), verbosity=0)
    return {
        "external_id": str(pinned_record["external_id"]),
        "concept_code": str(pinned_record["concepts"][0]["code"]),
        "historical_hash": _canonical_hash(historical_records[0]),
        "pinned_hash": _canonical_hash(pinned_record),
        "image_external_id": str(pinned_image_record["external_id"]),
        "image_concept_code": str(pinned_image_record["concepts"][0]["code"]),
        "image_historical_hash": _canonical_hash(historical_records[1]),
        "image_pinned_hash": _canonical_hash(pinned_image_record),
    }


def test_local_compose_overlay_enables_the_finalized_composite_release_explicitly():
    root = Path(__file__).resolve().parents[2]
    compose = (root / "compose.yaml").read_text()
    local_overlay = (root / "compose.local.yaml").read_text()
    expected = "NEETPG_LOCAL_DRAFT_PREVIEW_RELEASE: 2026-V2+2026-S1+2026-C1+2026-I1"
    attestation = "NEETPG_LOCAL_PERSONAL_USE_ATTESTATION: INDEPENDENT_CLINICIANS"
    disabled_release = 'NEETPG_LOCAL_DRAFT_PREVIEW_RELEASE: ""'
    disabled_attestation = 'NEETPG_LOCAL_PERSONAL_USE_ATTESTATION: ""'

    assert compose.count(disabled_release) == 4
    assert compose.count(disabled_attestation) == 4
    assert expected not in compose
    assert attestation not in compose
    assert local_overlay.count(expected) == 4
    assert local_overlay.count(attestation) == 4
    assert "NEETPG_LOCAL_DRAFT_PREVIEW_RELEASE: 2026-V2\n" not in local_overlay


def test_composite_seed_dry_run_reconciles_then_rolls_back_every_component():
    output = StringIO()
    call_command("seed_neetpg_local_preview", dry_run=True, stdout=output, verbosity=0)

    payload = json.loads(output.getvalue())
    assert payload["release"] == COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
    assert payload["expected_items"] == 3234
    assert payload["database_reconciled"] is True
    assert payload["writes_committed"] is False
    assert [component["expected_items"] for component in payload["catalogs"]] == [
        360,
        150,
        2700,
        24,
    ]
    assert ExamFamily.objects.count() == 0
    assert not ItemVersion.objects.filter(
        item__external_id__startswith=BASE_EXTERNAL_ID_PREFIX
    ).exists()
    assert not ItemVersion.objects.filter(
        item__external_id__startswith=SUPPLEMENT_EXTERNAL_ID_PREFIX
    ).exists()
    assert not ItemVersion.objects.filter(
        item__external_id__startswith=HIGH_WEIGHTAGE_EXTERNAL_ID_PREFIX
    ).exists()
    assert not ItemVersion.objects.filter(
        item__external_id__startswith=IMAGE_EXTERNAL_ID_PREFIX
    ).exists()


def test_composite_release_is_an_explicit_loopback_only_configuration():
    assert (
        local_draft_preview_configuration_issues(
            release=COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE,
            debug=True,
            allowed_hosts=("localhost", "127.0.0.1", "testserver", "api"),
            public_base_url="http://localhost:8000",
        )
        == ()
    )
    issues = local_draft_preview_configuration_issues(
        release=COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE,
        debug=False,
        allowed_hosts=("localhost",),
        public_base_url="http://localhost:8000",
    )
    assert "Local draft preview requires DJANGO_DEBUG=true." in issues


def test_composite_release_is_exact_union_with_component_bound_grounding(
    seeded_composite_preview,
    settings,
):
    assert_local_preview_catalog_ready()
    assert assessment_item_versions().count() == 3234

    revision_versions = tuple(
        ItemVersion.objects.filter(
            item__external_id=seeded_composite_preview["external_id"]
        ).order_by("version_number")
    )
    assert [version.version_number for version in revision_versions] == [1, 2]
    assert revision_versions[0].content_hash == seeded_composite_preview["historical_hash"]
    assert revision_versions[1].content_hash == seeded_composite_preview["pinned_hash"]
    assert content_access._canonical_record_hash(
        next(high_weightage_question_records())
    ) == _canonical_hash(next(high_weightage_question_records()))
    selected_revision_ids = set(
        assessment_item_versions()
        .filter(item__external_id=seeded_composite_preview["external_id"])
        .values_list("pk", flat=True)
    )
    assert selected_revision_ids == {revision_versions[1].pk}

    image_revision_versions = tuple(
        ItemVersion.objects.filter(
            item__external_id=seeded_composite_preview["image_external_id"]
        ).order_by("version_number")
    )
    assert [version.version_number for version in image_revision_versions] == [1, 2]
    assert (
        image_revision_versions[0].content_hash == seeded_composite_preview["image_historical_hash"]
    )
    assert image_revision_versions[1].content_hash == seeded_composite_preview["image_pinned_hash"]
    selected_image_revision_ids = set(
        assessment_item_versions()
        .filter(item__external_id=seeded_composite_preview["image_external_id"])
        .values_list("pk", flat=True)
    )
    assert selected_image_revision_ids == {image_revision_versions[1].pk}

    snapshot = current_content_access_snapshot()
    assert snapshot["release"] == COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
    assert snapshot["catalog_version"] == content_access.COMPOSITE_CATALOG_VERSION
    assert len(snapshot["manifest_sha256"]) == 64
    assert [catalog["release"] for catalog in snapshot["catalogs"]] == [
        "2026-V2",
        "2026-S1",
        "2026-C1",
        "2026-I1",
    ]
    assert [catalog["expected_items"] for catalog in snapshot["catalogs"]] == [
        360,
        150,
        2700,
        24,
    ]

    base_concept = Concept.objects.get(code=MOCK_V1_QUESTIONS[0].taxonomy.concept_code)
    supplement_concept = Concept.objects.get(code=SUPPLEMENT_QUESTIONS[0].taxonomy.concept_code)
    revised_concept = Concept.objects.get(code=seeded_composite_preview["image_concept_code"])
    base_grounding = local_draft_preview_lesson_grounding(concept_id=base_concept.pk)
    supplement_grounding = local_draft_preview_lesson_grounding(concept_id=supplement_concept.pk)
    revised_grounding = local_draft_preview_lesson_grounding(concept_id=revised_concept.pk)

    assert len(base_grounding.versions) == 2
    assert base_grounding.component_release == "2026-V2"
    assert len(supplement_grounding.versions) == 3
    assert supplement_grounding.component_release == "2026-S1"
    assert len(revised_grounding.versions) == 3
    assert revised_grounding.component_release == "2026-I1"
    assert image_revision_versions[1].pk in {version.pk for version in revised_grounding.versions}
    assert image_revision_versions[0].pk not in {
        version.pk for version in revised_grounding.versions
    }
    assert supplement_grounding.snapshot()["release"] == COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
    assert supplement_grounding.snapshot()["grounding_component_release"] == "2026-S1"

    tutor_input, links = tutor_services._draft_preview_lesson_input(
        activity=SimpleNamespace(
            concept=supplement_concept,
            rationale="Measure and teach this independently identified concept gap.",
        ),
        grounding=supplement_grounding,
    )
    assert [draft["paired_draft_label"] for draft in tutor_input["paired_original_drafts"]] == [
        "A",
        "B",
        "C",
    ]
    assert links

    form = SimpleNamespace(assembly_policy={"content_access": snapshot})
    settings.LOCAL_DRAFT_PREVIEW_RELEASE = ""
    assert frozen_content_access(form) == snapshot
    assert assessment_item_versions().count() == 0


def test_composite_release_fails_closed_while_any_component_manifest_is_unfinalized(
    seeded_composite_preview,
    monkeypatch,
):
    assert SUPPLEMENT_MANIFEST_SHA256 != content_access.UNFINALIZED_MANIFEST_SENTINEL
    supplement = content_access._supplement_component()
    monkeypatch.setattr(
        content_access,
        "_supplement_component",
        lambda: replace(
            supplement,
            manifest_sha256=content_access.UNFINALIZED_MANIFEST_SENTINEL,
        ),
    )

    with pytest.raises(LocalDraftPreviewUnavailable, match="does not have a finalized manifest"):
        assert_local_preview_catalog_ready()


def test_personal_use_composite_requires_explicit_repin_after_component_change(
    monkeypatch,
):
    expected = content_access.personal_use_composite_manifest_sha256()
    assert expected == content_access.PERSONAL_USE_COMPOSITE_MANIFEST_SHA256

    monkeypatch.setattr(
        content_access,
        "PERSONAL_USE_COMPOSITE_MANIFEST_SHA256",
        "0" * 64,
    )

    with pytest.raises(LocalDraftPreviewUnavailable, match="explicit repinning is required"):
        content_access.personal_use_composite_manifest_sha256()


def test_successful_catalog_audit_is_reused_only_for_the_same_database_generation(
    monkeypatch,
):
    component = content_access._base_component()
    generations = iter(("generation-a", "generation-a", "generation-b"))
    cache_values: dict[str, str] = {}
    audit_calls: list[str] = []

    class StubCache:
        def get(self, key: str):
            return cache_values.get(key)

        def set(self, key: str, value: str, *, timeout: int):
            assert timeout == content_access.LOCAL_PREVIEW_AUDIT_CACHE_SECONDS
            cache_values[key] = value

    monkeypatch.setattr(content_access, "local_draft_preview_enabled", lambda: True)
    monkeypatch.setattr(content_access, "_selected_release", lambda: component.release)
    monkeypatch.setattr(content_access, "_components_for_release", lambda release: (component,))
    monkeypatch.setattr(
        content_access,
        "_catalog_database_generation",
        lambda components: next(generations),
    )
    monkeypatch.setattr(content_access, "shared_cache", StubCache())
    monkeypatch.setattr(
        content_access,
        "call_command",
        lambda command, **kwargs: audit_calls.append(command),
    )

    content_access.assert_local_preview_catalog_ready()
    content_access.assert_local_preview_catalog_ready()
    content_access.assert_local_preview_catalog_ready()

    assert audit_calls == [component.audit_command, component.audit_command]


def test_catalog_audit_still_runs_when_cache_read_is_unavailable(monkeypatch):
    component = content_access._base_component()
    audit_calls: list[str] = []
    cache_receipts: list[tuple[str, str, int]] = []

    class UnavailableReadCache:
        def get(self, key: str):
            raise RuntimeError("cache unavailable")

        def set(self, key: str, value: str, *, timeout: int):
            cache_receipts.append((key, value, timeout))

    monkeypatch.setattr(content_access, "local_draft_preview_enabled", lambda: True)
    monkeypatch.setattr(content_access, "_selected_release", lambda: component.release)
    monkeypatch.setattr(content_access, "_components_for_release", lambda release: (component,))
    monkeypatch.setattr(
        content_access,
        "_catalog_database_generation",
        lambda components: "generation-a",
    )
    monkeypatch.setattr(content_access, "shared_cache", UnavailableReadCache())
    monkeypatch.setattr(
        content_access,
        "call_command",
        lambda command, **kwargs: audit_calls.append(command),
    )

    content_access.assert_local_preview_catalog_ready()

    assert audit_calls == [component.audit_command]
    assert len(cache_receipts) == 1
    assert cache_receipts[0][1:] == (
        "generation-a",
        content_access.LOCAL_PREVIEW_AUDIT_CACHE_SECONDS,
    )


def test_successful_catalog_audit_is_not_reused_after_static_manifest_change(
    monkeypatch,
):
    component = content_access._base_component()
    changed_component = replace(component, manifest_sha256="f" * 64)
    component_sets = iter(((component,), (component,), (changed_component,)))
    cache_values: dict[str, str] = {}
    audit_calls: list[str] = []

    class StubCache:
        def get(self, key: str):
            return cache_values.get(key)

        def set(self, key: str, value: str, *, timeout: int):
            assert timeout == content_access.LOCAL_PREVIEW_AUDIT_CACHE_SECONDS
            cache_values[key] = value

    monkeypatch.setattr(content_access, "local_draft_preview_enabled", lambda: True)
    monkeypatch.setattr(content_access, "_selected_release", lambda: component.release)
    monkeypatch.setattr(
        content_access,
        "_components_for_release",
        lambda release: next(component_sets),
    )
    monkeypatch.setattr(
        content_access,
        "_catalog_database_generation",
        lambda components: "unchanged-database-generation",
    )
    monkeypatch.setattr(content_access, "shared_cache", StubCache())
    monkeypatch.setattr(
        content_access,
        "call_command",
        lambda command, **kwargs: audit_calls.append(command),
    )

    content_access.assert_local_preview_catalog_ready()
    content_access.assert_local_preview_catalog_ready()
    content_access.assert_local_preview_catalog_ready()

    assert audit_calls == [component.audit_command, component.audit_command]


def test_failed_catalog_audit_never_creates_a_reusable_receipt(monkeypatch):
    component = content_access._base_component()
    cache_values: dict[str, str] = {}

    class StubCache:
        def get(self, key: str):
            return cache_values.get(key)

        def set(self, key: str, value: str, *, timeout: int):
            cache_values[key] = value

    monkeypatch.setattr(content_access, "local_draft_preview_enabled", lambda: True)
    monkeypatch.setattr(content_access, "_selected_release", lambda: component.release)
    monkeypatch.setattr(content_access, "_components_for_release", lambda release: (component,))
    monkeypatch.setattr(
        content_access,
        "_catalog_database_generation",
        lambda components: "generation-a",
    )
    monkeypatch.setattr(content_access, "shared_cache", StubCache())

    def fail_audit(command: str, **kwargs):
        raise RuntimeError("audit failed")

    monkeypatch.setattr(content_access, "call_command", fail_audit)

    with pytest.raises(LocalDraftPreviewUnavailable, match="exact integrity audit"):
        content_access.assert_local_preview_catalog_ready()

    assert cache_values == {}
