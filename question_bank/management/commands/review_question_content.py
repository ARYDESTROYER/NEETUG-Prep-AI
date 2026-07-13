import json

from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.services.review import (
    ContentReviewConflict,
    ContentReviewError,
    review_content_source,
    review_item_version,
)


class Command(BaseCommand):
    help = "Record an append-only, idempotent human review decision for question content."

    def add_arguments(self, parser: CommandParser) -> None:
        target = parser.add_mutually_exclusive_group(required=True)
        target.add_argument("--item-version-id")
        target.add_argument("--source-id")
        parser.add_argument("--gate", required=True)
        parser.add_argument("--decision", required=True, choices=("APPROVED", "REJECTED"))
        parser.add_argument("--reviewer", required=True)
        parser.add_argument("--notes", required=True)
        parser.add_argument("--idempotency-key", required=True)

    def handle(self, *args, **options):
        kwargs = {
            "gate": options["gate"],
            "decision": options["decision"],
            "reviewer": options["reviewer"],
            "notes": options["notes"],
            "idempotency_key": options["idempotency_key"],
        }
        try:
            if options.get("item_version_id"):
                result = review_item_version(
                    item_version_id=options["item_version_id"],
                    **kwargs,
                )
            else:
                result = review_content_source(source_id=options["source_id"], **kwargs)
        except (
            ContentReviewError,
            ContentReviewConflict,
            ObjectDoesNotExist,
            ValidationError,
            ValueError,
        ) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(
            json.dumps(
                {
                    "decision_id": result.decision_id,
                    "target_id": result.target_id,
                    "gate": result.gate,
                    "decision": result.decision,
                    "reviewer": result.reviewer,
                    "decided_at": result.decided_at,
                },
                default=str,
            )
        )
