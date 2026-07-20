import json
from datetime import date
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.models import ExternalDatasetSnapshot
from question_bank.services.external_candidates import (
    ExternalCandidateImportError,
    record_dataset_rights_review,
)


class Command(BaseCommand):
    help = "Record an explicit human rights decision for one external dataset snapshot."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("snapshot_id", type=UUID)
        parser.add_argument("--decision", choices=("APPROVED", "REJECTED"), required=True)
        parser.add_argument("--reviewer", required=True)
        parser.add_argument("--notes", required=True)
        parser.add_argument("--idempotency-key", required=True)
        parser.add_argument(
            "--provenance-basis",
            choices=("LICENSED", "OPEN_LICENSE", "PUBLIC_DOMAIN"),
            default="",
        )
        parser.add_argument("--rights-holder", default="")
        parser.add_argument("--license-name", default="")
        parser.add_argument("--license-url", default="")
        parser.add_argument("--publisher", default="")
        parser.add_argument("--attribution", default="")
        parser.add_argument("--change-disclosure", default="")
        parser.add_argument("--approved-scope", default="")
        parser.add_argument("--permit-internal-review-storage", action="store_true")
        parser.add_argument("--permit-derivative-creation", action="store_true")
        parser.add_argument("--permit-translation", action="store_true")
        parser.add_argument("--permit-commercial-learner-delivery", action="store_true")
        parser.add_argument("--permit-external-processor", action="store_true")
        parser.add_argument("--expires-at", type=date.fromisoformat)
        parser.add_argument("--recheck-at", type=date.fromisoformat)
        parser.add_argument("--source-updated-at", type=date.fromisoformat)
        parser.add_argument("--takedown-contact", default="")

    def handle(self, *args, **options):
        snapshot = ExternalDatasetSnapshot.objects.filter(pk=options["snapshot_id"]).first()
        if snapshot is None:
            raise CommandError("External dataset snapshot was not found")
        try:
            record_dataset_rights_review(
                snapshot=snapshot,
                decision=options["decision"],
                reviewer=options["reviewer"],
                notes=options["notes"],
                idempotency_key=options["idempotency_key"],
                provenance_basis=options["provenance_basis"],
                rights_holder=options["rights_holder"],
                license_name=options["license_name"],
                license_url=options["license_url"],
                publisher=options["publisher"],
                attribution=options["attribution"],
                change_disclosure=options["change_disclosure"],
                approved_scope=options["approved_scope"],
                permits_internal_review_storage=options["permit_internal_review_storage"],
                permits_derivative_creation=options["permit_derivative_creation"],
                permits_translation=options["permit_translation"],
                permits_commercial_learner_delivery=options["permit_commercial_learner_delivery"],
                permits_external_processor=options["permit_external_processor"],
                expires_at=options.get("expires_at"),
                recheck_at=options.get("recheck_at"),
                source_updated_at=options.get("source_updated_at"),
                takedown_contact=options["takedown_contact"],
            )
        except ExternalCandidateImportError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(
            json.dumps(
                {
                    "snapshot_id": str(snapshot.pk),
                    "rights_status": snapshot.rights_status,
                    "rights_verified_by": snapshot.rights_verified_by,
                    "capabilities": {
                        "internal_review_storage": options["permit_internal_review_storage"],
                        "derivative_creation": options["permit_derivative_creation"],
                        "translation": options["permit_translation"],
                        "commercial_learner_delivery": options[
                            "permit_commercial_learner_delivery"
                        ],
                        "external_processor": options["permit_external_processor"],
                    },
                },
                indent=2,
            )
        )
