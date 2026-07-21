from __future__ import annotations

import json
from io import StringIO

import pytest
from django.core.management import call_command, get_commands
from django.core.management.base import CommandError

from question_bank.data.neetpg_mock_v1.catalog import (
    EXTERNAL_ID_PREFIX as MOCK_EXTERNAL_ID_PREFIX,
)
from question_bank.data.neetpg_mock_v1.catalog import (
    SOURCE_EXTERNAL_ID as MOCK_SOURCE_EXTERNAL_ID,
)
from question_bank.data.neetpg_requested_concepts_v1.catalog import (
    EXTERNAL_ID_PREFIX as SUPPLEMENT_EXTERNAL_ID_PREFIX,
)
from question_bank.data.neetpg_requested_concepts_v1.catalog import (
    SOURCE_EXTERNAL_ID as SUPPLEMENT_SOURCE_EXTERNAL_ID,
)
from question_bank.models import ContentReviewDecision, ContentSource, ItemVersion, ReviewStatus

pytestmark = pytest.mark.django_db

REVIEWERS = {
    "medical_reviewer": "Clinic Reviewer",
    "item_writing_reviewer": "Independent Item Writer",
    "owner_reviewer": "Content Owner",
}


def test_governed_pilot_release_has_a_clear_public_command_alias():
    assert get_commands()["release_neetpg_pilot_catalogs"] == "question_bank"

    from question_bank.management.commands.release_neetpg_local_catalogs import (
        Command as LegacyCommand,
    )
    from question_bank.management.commands.release_neetpg_pilot_catalogs import (
        Command as PilotCommand,
    )

    assert issubclass(PilotCommand, LegacyCommand)
    assert "governed pilot" in PilotCommand.help


def _seed_exact_catalogs() -> None:
    call_command("seed_neetpg_mock_v1", verbosity=0)
    call_command("seed_neetpg_requested_concepts_v1", verbosity=0)


def _release(
    command_name: str = "release_neetpg_local_catalogs",
    **options: object,
) -> dict[str, object]:
    output = StringIO()
    call_command(
        command_name,
        stdout=output,
        verbosity=0,
        **REVIEWERS,
        **options,
    )
    return json.loads(output.getvalue())


def _catalog_versions():
    return ItemVersion.objects.filter(
        item__external_id__startswith=MOCK_EXTERNAL_ID_PREFIX
    ) | ItemVersion.objects.filter(item__external_id__startswith=SUPPLEMENT_EXTERNAL_ID_PREFIX)


def test_release_requires_distinct_named_clinical_and_item_writing_reviewers():
    with pytest.raises(CommandError, match="must name different reviewers"):
        call_command(
            "release_neetpg_local_catalogs",
            medical_reviewer="Same Person",
            item_writing_reviewer=" same person ",
            owner_reviewer="Content Owner",
            verbosity=0,
        )
    with pytest.raises(CommandError, match="cannot be blank"):
        call_command(
            "release_neetpg_local_catalogs",
            medical_reviewer="Clinic Reviewer",
            item_writing_reviewer="Independent Item Writer",
            owner_reviewer=" ",
            verbosity=0,
        )


def test_release_fails_closed_when_both_exact_catalogs_are_not_seeded(seeded_curriculum):
    call_command("seed_neetpg_mock_v1", verbosity=0)

    with pytest.raises(CommandError, match="does not match its exact external-ID set"):
        _release()

    assert ContentReviewDecision.objects.count() == 0
    assert ItemVersion.objects.filter(status=ItemVersion.Status.OPERATIONAL).count() == 0


def test_release_dry_run_validates_full_workflow_and_rolls_back(seeded_curriculum):
    _seed_exact_catalogs()

    payload = _release("release_neetpg_pilot_catalogs", dry_run=True)

    assert payload["release"] == "2026-V2+2026-S1"
    assert payload["dry_run"] is True
    assert payload["changes_committed"] is False
    assert payload["expected_items"] == 510
    assert payload["operational_eligible_items"] == 510
    assert payload["promoted_now"] == 510
    assert payload["review_decisions_created"] == 2044
    assert ContentReviewDecision.objects.count() == 0
    versions = _catalog_versions()
    assert versions.count() == 510
    assert versions.filter(status=ItemVersion.Status.DRAFT, is_current=False).count() == 510
    assert versions.operational().count() == 0


def test_release_records_append_only_decisions_promotes_and_reruns_idempotently(
    seeded_curriculum,
):
    _seed_exact_catalogs()

    first = _release()

    assert first["changes_committed"] is True
    assert first["promoted_now"] == 510
    assert first["already_operational"] == 0
    assert first["operational_eligible_items"] == 510
    assert first["review_decisions_created"] == 2044
    assert first["review_decisions_reused"] == 0
    assert [catalog["items"] for catalog in first["catalogs"]] == [360, 150]

    versions = _catalog_versions()
    assert versions.count() == 510
    assert versions.operational().count() == 510
    assert (
        versions.filter(
            status=ItemVersion.Status.OPERATIONAL,
            is_current=True,
            medical_review_status=ReviewStatus.APPROVED,
            medical_reviewer=REVIEWERS["medical_reviewer"],
            item_writing_review_status=ReviewStatus.APPROVED,
            item_writing_reviewer=REVIEWERS["item_writing_reviewer"],
            source_review_status=ReviewStatus.APPROVED,
            source_reviewer=REVIEWERS["owner_reviewer"],
            rights_review_status=ReviewStatus.APPROVED,
            rights_reviewer=REVIEWERS["owner_reviewer"],
        ).count()
        == 510
    )
    sources = ContentSource.objects.filter(
        external_id__in=(MOCK_SOURCE_EXTERNAL_ID, SUPPLEMENT_SOURCE_EXTERNAL_ID)
    )
    assert sources.count() == 2
    assert (
        sources.filter(
            approval_status=ReviewStatus.APPROVED,
            rights_status=ContentSource.RightsStatus.APPROVED,
            reviewed_by=REVIEWERS["owner_reviewer"],
        ).count()
        == 2
    )
    assert ContentReviewDecision.objects.count() == 2044
    assert (
        ContentReviewDecision.objects.filter(
            item_version__isnull=False,
            gate=ContentReviewDecision.Gate.MEDICAL,
            reviewer=REVIEWERS["medical_reviewer"],
        ).count()
        == 510
    )
    assert (
        ContentReviewDecision.objects.filter(
            item_version__isnull=False,
            gate=ContentReviewDecision.Gate.ITEM_WRITING,
            reviewer=REVIEWERS["item_writing_reviewer"],
        ).count()
        == 510
    )

    second = _release()

    assert second["promoted_now"] == 0
    assert second["already_operational"] == 510
    assert second["operational_eligible_items"] == 510
    assert second["review_decisions_created"] == 0
    assert second["review_decisions_reused"] == 0
    assert ContentReviewDecision.objects.count() == 2044
