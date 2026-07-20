import json

from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.services.external_classification import (
    ExternalClassificationError,
    classify_external_candidate_provenance,
)


class Command(BaseCommand):
    help = (
        "Append deterministic, typed per-provenance source classifications and emit only "
        "safe aggregate counts (never question text or answer keys)."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--batch-size", type=int, default=500)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        try:
            result = classify_external_candidate_provenance(
                batch_size=options["batch_size"],
                dry_run=options["dry_run"],
            )
        except ExternalClassificationError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps(result, indent=2, default=str))
