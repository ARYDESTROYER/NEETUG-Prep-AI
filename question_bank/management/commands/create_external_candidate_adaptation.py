import json
from pathlib import Path
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.models import ExternalCandidateProvenance, ExternalQuestionCandidate
from question_bank.services.external_candidates import (
    ExternalCandidateImportError,
    create_candidate_adaptation,
)


class Command(BaseCommand):
    help = (
        "Create an immutable adapted question revision linked to one exact staged source row. "
        "This does not approve or publish the adaptation."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("candidate_id", type=UUID)
        parser.add_argument("payload", type=Path)
        parser.add_argument("--provenance", type=UUID, required=True)
        parser.add_argument("--authored-by", required=True)
        parser.add_argument(
            "--transformation-method",
            choices=("RATIONALE", "TRANSLATION", "FOUR_OPTION", "COMBINED"),
            required=True,
        )
        parser.add_argument("--transformation-version", required=True)
        parser.add_argument("--transformation-notes", required=True)
        parser.add_argument("--idempotency-key", required=True)

    def handle(self, *args, **options):
        candidate = ExternalQuestionCandidate.objects.filter(pk=options["candidate_id"]).first()
        provenance = ExternalCandidateProvenance.objects.filter(pk=options["provenance"]).first()
        if candidate is None or provenance is None:
            raise CommandError("Candidate or provenance was not found")
        try:
            payload = json.loads(options["payload"].read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                raise ExternalCandidateImportError("Adaptation payload must be a JSON object")
            adaptation = create_candidate_adaptation(
                candidate=candidate,
                provenance=provenance,
                payload=payload,
                authored_by=options["authored_by"],
                transformation_method=options["transformation_method"],
                transformation_version=options["transformation_version"],
                transformation_notes=options["transformation_notes"],
                idempotency_key=options["idempotency_key"],
            )
        except (OSError, json.JSONDecodeError, ExternalCandidateImportError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(
            json.dumps(
                {
                    "adaptation_id": str(adaptation.pk),
                    "candidate_id": str(candidate.pk),
                    "revision_number": adaptation.revision_number,
                    "payload_hash": adaptation.payload_hash,
                    "approved": False,
                    "operational": False,
                },
                indent=2,
            )
        )
