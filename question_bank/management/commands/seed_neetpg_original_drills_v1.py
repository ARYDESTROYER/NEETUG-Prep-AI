from __future__ import annotations

import json
from io import StringIO
from typing import Any

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction

from curriculum.models import Subject
from question_bank.data.neetpg_original_drills_v1.catalog import (
    catalog_summary,
    question_records,
)
from question_bank.management.commands.seed_neetpg_mock_v1 import _ensure_taxonomy
from question_bank.services.importer import BankImportError, import_records


class Command(BaseCommand):
    help = (
        "Atomically seed the 180-item O1 original application bank as review-pending, "
        "non-serving drafts."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate, import, and database-audit the complete bank, then roll back.",
        )
        parser.add_argument(
            "--skip-curriculum-seed",
            action="store_true",
            help="Fail if the current NEET-PG curriculum is absent.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        dry_run = bool(options["dry_run"])
        try:
            with transaction.atomic():
                has_subjects = Subject.objects.filter(
                    exam_family__code="neet-pg",
                    exam_family__is_current=True,
                    is_current=True,
                    is_active=True,
                ).exists()
                if not has_subjects:
                    if options["skip_curriculum_seed"]:
                        raise CommandError("The current NEET-PG curriculum is missing")
                    call_command("seed_neetpg_curriculum", verbosity=0)
                taxonomy_created = _ensure_taxonomy()
                result = import_records(question_records(), stop_on_error=True, dry_run=False)
                if result.failed:
                    raise CommandError(f"{result.failed} original application record(s) failed")
                call_command(
                    "audit_neetpg_original_drills_v1",
                    database=True,
                    stdout=StringIO(),
                    verbosity=0,
                )
                if dry_run:
                    transaction.set_rollback(True)
        except BankImportError as exc:
            raise CommandError(str(exc)) from exc

        payload = {
            **result.as_dict(),
            "database_reconciled": True,
            "dry_run": dry_run,
            "taxonomy_created": taxonomy_created,
            "catalog": catalog_summary(),
        }
        self.stdout.write(json.dumps(payload, indent=2, sort_keys=True, default=str))
