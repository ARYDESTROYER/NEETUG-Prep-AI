from __future__ import annotations

import json
from io import StringIO
from typing import Any, cast

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandParser
from django.db import transaction

from config.content_preview import COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE
from question_bank.data.neetpg_high_weightage_v1.catalog import (
    catalog_summary as high_weightage_catalog_summary,
)
from question_bank.data.neetpg_image_v1.catalog import catalog_summary as image_catalog_summary
from question_bank.data.neetpg_mock_v1.catalog import catalog_summary as base_catalog_summary
from question_bank.data.neetpg_requested_concepts_v1.catalog import (
    catalog_summary as supplement_catalog_summary,
)
from question_bank.services.content_access import assert_local_preview_catalog_ready


class Command(BaseCommand):
    help = (
        "Atomically seed the NEET-PG curriculum and all four exact component catalogs required "
        "by the loopback-only composite learner preview."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate and reconcile the complete composite preview, then roll back all writes.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        dry_run = bool(options["dry_run"])
        nested_output = StringIO()

        with transaction.atomic():
            call_command("seed_neetpg_curriculum", stdout=nested_output, verbosity=0)
            call_command(
                "seed_neetpg_mock_v1",
                skip_curriculum_seed=True,
                stdout=nested_output,
                verbosity=0,
            )
            call_command(
                "seed_neetpg_requested_concepts_v1",
                skip_curriculum_seed=True,
                stdout=nested_output,
                verbosity=0,
            )
            call_command(
                "seed_neetpg_high_weightage_v1",
                skip_curriculum_seed=True,
                stdout=nested_output,
                verbosity=0,
            )
            call_command(
                "seed_neetpg_image_v1",
                skip_curriculum_seed=True,
                stdout=nested_output,
                verbosity=0,
            )
            if dry_run:
                transaction.set_rollback(True)

        # Warm the shared, generation-bound audit receipt after committed local seeding. The
        # learner API will still recompute and re-audit automatically after any catalog change.
        if not dry_run:
            assert_local_preview_catalog_ready()

        base = base_catalog_summary()
        supplement = supplement_catalog_summary()
        high_weightage = high_weightage_catalog_summary()
        image = image_catalog_summary()
        catalogs = (base, supplement, high_weightage, image)
        payload = {
            "release": COMPOSITE_LOCAL_DRAFT_PREVIEW_RELEASE,
            "dry_run": dry_run,
            "writes_committed": not dry_run,
            "database_reconciled": True,
            "expected_items": sum(int(cast(int, catalog["items"])) for catalog in catalogs),
            "catalogs": [
                {
                    "release": "2026-V2",
                    "catalog_version": base["catalog_version"],
                    "manifest_sha256": base["manifest_sha256"],
                    "expected_items": base["items"],
                },
                {
                    "release": "2026-S1",
                    "catalog_version": supplement["catalog_version"],
                    "manifest_sha256": supplement["manifest_sha256"],
                    "expected_items": supplement["items"],
                },
                {
                    "release": "2026-C1",
                    "catalog_version": high_weightage["catalog_version"],
                    "manifest_sha256": high_weightage["manifest_sha256"],
                    "expected_items": high_weightage["items"],
                },
                {
                    "release": "2026-I1",
                    "catalog_version": image["catalog_version"],
                    "manifest_sha256": image["manifest_sha256"],
                    "expected_items": image["items"],
                },
            ],
            "governance": {
                "status": "DRAFT",
                "learner_visible_in_normal_serving": False,
                "human_reviews": "PENDING",
            },
        }
        self.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
