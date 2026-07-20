import json
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction

from question_bank.models import (
    ExternalCandidateAdaptation,
    ExternalCandidateProvenance,
    ExternalQuestionCandidate,
)
from question_bank.services.external_candidates import (
    ExternalCandidateImportError,
    promote_candidate_to_governed_draft,
)


class Command(BaseCommand):
    help = (
        "Promote one eligible external candidate into the normal governed DRAFT workflow. "
        "This command can never publish operational content."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("candidate_id", type=UUID)
        parser.add_argument("--provenance", type=UUID, required=True)
        parser.add_argument("--adaptation", type=UUID, required=True)

    @transaction.atomic
    def handle(self, *args, **options):
        candidate = (
            ExternalQuestionCandidate.objects.select_for_update()
            .filter(pk=options["candidate_id"])
            .first()
        )
        provenance = (
            ExternalCandidateProvenance.objects.select_related("snapshot")
            .filter(pk=options["provenance"])
            .first()
        )
        adaptation = ExternalCandidateAdaptation.objects.filter(pk=options["adaptation"]).first()
        if candidate is None or provenance is None or adaptation is None:
            raise CommandError("Candidate, provenance, or adaptation was not found")
        try:
            version = promote_candidate_to_governed_draft(
                candidate=candidate,
                provenance=provenance,
                adaptation=adaptation,
            )
        except ExternalCandidateImportError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(
            json.dumps(
                {
                    "candidate_id": str(candidate.pk),
                    "item_version_id": str(version.pk),
                    "item_status": version.status,
                    "is_current": version.is_current,
                    "operational": False,
                },
                indent=2,
            )
        )
