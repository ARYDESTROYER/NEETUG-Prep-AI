import json
from uuid import UUID

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError, CommandParser

from curriculum.models import Concept
from question_bank.models import ExternalQuestionCandidate
from question_bank.services.external_candidates import (
    ExternalCandidateImportError,
    mark_mapping_human_reviewed,
)


class Command(BaseCommand):
    help = "Record a human-reviewed local concept mapping for one quarantined candidate."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("candidate_id", type=UUID)
        parser.add_argument("--concept", required=True, help="Current NEET-PG concept code")
        parser.add_argument("--reviewer", required=True)
        parser.add_argument("--notes", required=True)

    def handle(self, *args, **options):
        candidate = ExternalQuestionCandidate.objects.filter(pk=options["candidate_id"]).first()
        if candidate is None:
            raise CommandError("External candidate was not found")
        concepts = Concept.objects.filter(
            code=options["concept"],
            is_current=True,
            topic__is_current=True,
            topic__subject__exam_family__code="neet-pg",
            topic__subject__exam_family__is_current=True,
        )
        if concepts.count() != 1:
            raise CommandError("Concept code is missing or ambiguous")
        try:
            mark_mapping_human_reviewed(
                candidate=candidate,
                concept=concepts.get(),
                reviewer=options["reviewer"],
                notes=options["notes"],
            )
        except (ExternalCandidateImportError, ValidationError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(
            json.dumps(
                {
                    "candidate_id": str(candidate.pk),
                    "mapping_status": candidate.mapping_status,
                    "concept": candidate.mapped_concept.code,
                },
                indent=2,
            )
        )
