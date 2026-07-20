import json
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.models import ExternalCandidateAdaptation
from question_bank.services.external_candidates import (
    ExternalCandidateImportError,
    record_adaptation_decision,
)


class Command(BaseCommand):
    help = "Append one terminal, payload-bound review decision to an external adaptation revision."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("adaptation_id", type=UUID)
        parser.add_argument("--gate", choices=("EDITOR", "INDEPENDENT"), required=True)
        parser.add_argument("--decision", choices=("APPROVED", "REJECTED"), required=True)
        parser.add_argument("--reviewer", required=True)
        parser.add_argument("--notes", required=True)
        parser.add_argument("--idempotency-key", required=True)

    def handle(self, *args, **options):
        adaptation = ExternalCandidateAdaptation.objects.filter(pk=options["adaptation_id"]).first()
        if adaptation is None:
            raise CommandError("External adaptation was not found")
        try:
            recorded = record_adaptation_decision(
                adaptation=adaptation,
                gate=options["gate"],
                decision=options["decision"],
                reviewer=options["reviewer"],
                notes=options["notes"],
                idempotency_key=options["idempotency_key"],
            )
        except ExternalCandidateImportError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(
            json.dumps(
                {
                    "decision_id": str(recorded.pk),
                    "adaptation_id": str(adaptation.pk),
                    "gate": recorded.gate,
                    "decision": recorded.decision,
                    "content_hash_snapshot": recorded.content_hash_snapshot,
                    "operational": False,
                },
                indent=2,
            )
        )
