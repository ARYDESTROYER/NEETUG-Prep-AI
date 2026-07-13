import json
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.services.importer import BankImportError, import_question_bank


class Command(BaseCommand):
    help = "Import an idempotent JSON or streaming JSONL question bank."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("paths", nargs="+", type=Path)
        parser.add_argument(
            "--stop-on-error",
            action="store_true",
            help="Stop at the first invalid record instead of collecting failures.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate the complete batch and report row actions without persisting content.",
        )

    def handle(self, *args, **options):
        totals: dict[str, Any] = {
            "processed": 0,
            "created": 0,
            "revised": 0,
            "skipped": 0,
            "failed": 0,
            "gate_blocked": 0,
            "errors": [],
            "dry_run": bool(options["dry_run"]),
        }
        try:
            for path in options["paths"]:
                result = import_question_bank(
                    path,
                    stop_on_error=options["stop_on_error"],
                    dry_run=options["dry_run"],
                )
                payload = result.as_dict()
                for key in (
                    "processed",
                    "created",
                    "revised",
                    "skipped",
                    "failed",
                    "gate_blocked",
                ):
                    totals[key] += payload[key]
                totals["errors"].extend({"path": str(path), **error} for error in payload["errors"])
        except (OSError, json.JSONDecodeError, BankImportError) as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(json.dumps(totals, indent=2, default=str))
        if totals["failed"]:
            raise CommandError(f"{totals['failed']} question-bank record(s) failed validation")
