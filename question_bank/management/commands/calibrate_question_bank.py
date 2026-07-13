import json

from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.services.calibration import calibrate_eligible_items


class Command(BaseCommand):
    help = "Create immutable psychometric snapshots without changing item serving status."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--item-version-id", action="append", dest="item_version_ids")
        parser.add_argument("--min-responses", type=int, default=30)
        parser.add_argument("--operator", required=True)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        try:
            results = calibrate_eligible_items(
                min_responses=options["min_responses"],
                operator=options["operator"],
                dry_run=options["dry_run"],
                item_version_ids=options.get("item_version_ids"),
            )
        except (ValueError, TypeError) as exc:
            raise CommandError(str(exc)) from exc
        payload = {
            "dry_run": bool(options["dry_run"]),
            "processed": len(results),
            "calibrated": sum(result.status == "CALIBRATED" for result in results),
            "unchanged": sum(result.status == "UNCHANGED" for result in results),
            "skipped": sum(result.status == "SKIPPED" for result in results),
            "results": [
                {
                    "item_version_id": result.item_version_id,
                    "status": result.status,
                    "reason": result.reason,
                    "sample_size": result.sample_size,
                    "facility": result.facility,
                    "difficulty_estimate": result.difficulty_estimate,
                    "discrimination": result.discrimination,
                    "snapshot_id": result.snapshot_id,
                }
                for result in results
            ],
        }
        self.stdout.write(json.dumps(payload, default=str, indent=2))
