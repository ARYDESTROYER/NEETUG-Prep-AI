from __future__ import annotations

import copy
import json

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from question_bank.data.sample_catalog import sample_records
from question_bank.models import Item, ItemVersion
from question_bank.services.importer import import_question_bank, import_records

pytestmark = pytest.mark.django_db


def first_sample() -> dict:
    return copy.deepcopy(next(sample_records()))


def test_import_is_idempotent_and_defaults_to_draft(seeded_curriculum):
    record = first_sample()
    record["status"] = "OPERATIONAL"

    first = import_records([record])
    second = import_records([record])

    assert first.created == 1
    assert first.gate_blocked == 1
    assert second.skipped == 1
    assert Item.objects.count() == 1
    version = ItemVersion.objects.get()
    assert version.status == ItemVersion.Status.DRAFT
    assert version.is_current is False
    assert version.options.count() == 4
    assert version.options.filter(is_correct=True).count() == 1


def test_import_cannot_fabricate_human_approvals_or_operational_content(seeded_curriculum):
    record = first_sample()
    reviewed_at = "2026-07-12T10:00:00+05:30"
    record["status"] = "OPERATIONAL"
    record["source"].update(
        {
            "approval_status": "APPROVED",
            "rights_status": "APPROVED",
            "reviewed_by": "Source reviewer",
            "reviewed_at": reviewed_at,
        }
    )
    record["reviews"] = {
        gate: {
            "status": "APPROVED",
            "reviewer": f"{gate} reviewer",
            "reviewed_at": reviewed_at,
        }
        for gate in ("medical", "item_writing", "source", "rights")
    }

    result = import_records([record])

    assert result.failed == 1
    assert "Source approvals cannot be imported" in result.errors[0]["error"]
    assert Item.objects.count() == 0
    assert ItemVersion.objects.operational().count() == 0


def test_review_metadata_cannot_create_a_revision_or_change_review_state(seeded_curriculum):
    draft = first_sample()
    assert import_records([draft]).created == 1
    reviewed = copy.deepcopy(draft)
    reviewed_at = "2026-07-12T10:00:00+05:30"
    reviewed["status"] = "OPERATIONAL"
    reviewed["source"].update(
        {
            "approval_status": "APPROVED",
            "rights_status": "APPROVED",
            "reviewed_by": "Source reviewer",
            "reviewed_at": reviewed_at,
        }
    )
    reviewed["reviews"] = {
        gate: {
            "status": "APPROVED",
            "reviewer": f"{gate} reviewer",
            "reviewed_at": reviewed_at,
        }
        for gate in ("medical", "item_writing", "source", "rights")
    }

    result = import_records([reviewed])

    assert result.failed == 1
    assert ItemVersion.objects.count() == 1
    version = ItemVersion.objects.get()
    assert version.status == ItemVersion.Status.DRAFT
    assert version.medical_review_status == "PENDING"


def test_item_review_metadata_is_rejected_even_when_source_is_pending(seeded_curriculum):
    record = first_sample()
    record["reviews"] = {
        "medical": {
            "status": "APPROVED",
            "reviewer": "Untrusted payload identity",
            "reviewed_at": "2026-07-12T10:00:00+05:30",
        }
    }

    result = import_records([record])

    assert result.failed == 1
    assert "Human review decisions cannot be imported" in result.errors[0]["error"]
    assert Item.objects.count() == 0


def test_importer_rejects_string_booleans_and_out_of_range_difficulty(seeded_curriculum):
    invalid_boolean = first_sample()
    invalid_boolean["options"][0]["is_correct"] = "true"
    invalid_difficulty = first_sample()
    invalid_difficulty["external_id"] = "SAMPLE-INVALID-DIFFICULTY"
    invalid_difficulty["difficulty"] = "1.25"

    result = import_records([invalid_boolean, invalid_difficulty])

    assert result.failed == 2
    assert Item.objects.count() == 0


def test_changed_import_creates_revision_without_mutating_first(seeded_curriculum):
    record = first_sample()
    assert import_records([record]).created == 1
    original = ItemVersion.objects.get()
    revised_record = copy.deepcopy(record)
    revised_record["explanation"] += " Additional original editorial note."

    result = import_records([revised_record])

    assert result.revised == 1
    assert original.item.versions.count() == 2
    original.refresh_from_db()
    assert original.version_number == 1
    assert "Additional original" not in original.explanation
    assert original.item.versions.get(version_number=2).status == ItemVersion.Status.DRAFT


@pytest.mark.parametrize(
    "mutation, expected_code",
    [
        (
            lambda record: record["options"][1].update({"text": record["options"][0]["text"]}),
            "DUPLICATE_OPTION",
        ),
        (
            lambda record: record["options"][1].update({"is_correct": True}),
            "CORRECT_OPTION_COUNT",
        ),
        (
            lambda record: record["concepts"].clear(),
            "PRIMARY_CONCEPT_COUNT",
        ),
        (
            lambda record: record["source"].update({"provenance": "RECALLED_EXAM"}),
            "PROHIBITED_EXAM_RECALL",
        ),
    ],
)
def test_structurally_invalid_records_roll_back(seeded_curriculum, mutation, expected_code):
    record = first_sample()
    mutation(record)

    result = import_records([record])

    assert result.failed == 1
    assert expected_code in result.errors[0]["error"]
    assert Item.objects.count() == 0


def test_duplicate_normalized_stem_across_items_is_rejected(seeded_curriculum):
    first = first_sample()
    second = copy.deepcopy(first)
    second["external_id"] = "SAMPLE-DUPLICATE-STEM"
    assert import_records([first]).created == 1

    result = import_records([second])

    assert result.failed == 1
    assert "DUPLICATE_STEM" in result.errors[0]["error"]
    assert Item.objects.count() == 1


def test_jsonl_import_streams_and_is_idempotent(seeded_curriculum, tmp_path):
    path = tmp_path / "bank.jsonl"
    record = first_sample()
    path.write_text(json.dumps(record) + "\n", encoding="utf-8")

    first = import_question_bank(path)
    second = import_question_bank(path)

    assert first.created == 1
    assert second.skipped == 1


def test_dry_run_reports_row_outcomes_without_writing_any_content(seeded_curriculum):
    valid = first_sample()
    invalid = first_sample()
    invalid["external_id"] = "SAMPLE-INVALID-DRY-RUN"
    invalid["options"][1]["is_correct"] = True

    result = import_records([valid, invalid], dry_run=True)

    assert result.dry_run is True
    assert result.created == 1
    assert result.failed == 1
    assert result.errors[0]["index"] == 2
    assert "CORRECT_OPTION_COUNT" in result.errors[0]["error"]
    assert Item.objects.count() == 0
    assert ItemVersion.objects.count() == 0


def test_dry_run_preserves_within_batch_idempotency_semantics(seeded_curriculum):
    record = first_sample()

    result = import_records([record, copy.deepcopy(record)], dry_run=True)

    assert result.created == 1
    assert result.skipped == 1
    assert Item.objects.count() == 0


def test_json_management_command_imports_and_reports_failures(seeded_curriculum, tmp_path, capsys):
    valid_path = tmp_path / "bank.json"
    valid_path.write_text(json.dumps([first_sample()]), encoding="utf-8")

    call_command("import_question_bank", valid_path, verbosity=0)
    first_output = capsys.readouterr().out
    call_command("import_question_bank", valid_path, verbosity=0)
    second_output = capsys.readouterr().out

    assert '"created": 1' in first_output
    assert '"skipped": 1' in second_output
    invalid = first_sample()
    invalid["options"][1]["is_correct"] = True
    invalid_path = tmp_path / "invalid.json"
    invalid_path.write_text(json.dumps([invalid]), encoding="utf-8")
    with pytest.raises(CommandError, match="failed validation"):
        call_command("import_question_bank", invalid_path, verbosity=0)


def test_json_management_command_dry_run_writes_nothing(seeded_curriculum, tmp_path, capsys):
    path = tmp_path / "bank.json"
    path.write_text(json.dumps([first_sample()]), encoding="utf-8")

    call_command("import_question_bank", path, dry_run=True, verbosity=0)

    assert '"dry_run": true' in capsys.readouterr().out
    assert Item.objects.count() == 0


def test_sample_catalog_imports_one_draft_per_subject():
    call_command("import_sample_question_bank", verbosity=0)

    assert Item.objects.count() == 19
    assert ItemVersion.objects.filter(status=ItemVersion.Status.DRAFT).count() == 19
    subjects = set(
        ItemVersion.objects.values_list("concept_links__concept__topic__subject__code", flat=True)
    )
    assert len(subjects) == 19
    assert ItemVersion.objects.operational().count() == 0
