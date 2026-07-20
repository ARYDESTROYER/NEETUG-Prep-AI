import json

from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.services.external_candidates import (
    ExternalCandidateImportError,
    remap_external_candidates,
)


class Command(BaseCommand):
    help = (
        "Re-run deterministic subject/domain/topic/concept/weightage mapping for quarantined "
        "external candidates without modifying source content or promotion status."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--batch-size", type=int, default=500)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        try:
            result = remap_external_candidates(
                batch_size=options["batch_size"],
                dry_run=options["dry_run"],
            )
        except ExternalCandidateImportError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps(result, indent=2, default=str))
