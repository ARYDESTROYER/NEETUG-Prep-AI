import json

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.models import ItemVersion
from question_bank.services.validation import promote_to_operational


class Command(BaseCommand):
    help = "Promote one fully reviewed item revision; never creates or fabricates approvals."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("item_version_id")

    def handle(self, *args, **options):
        try:
            version = ItemVersion.objects.get(pk=options["item_version_id"])
            promoted = promote_to_operational(version)
        except (ItemVersion.DoesNotExist, ValidationError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(
            json.dumps(
                {
                    "item_version_id": str(promoted.pk),
                    "external_id": promoted.item.external_id,
                    "version_number": promoted.version_number,
                    "status": promoted.status,
                    "is_current": promoted.is_current,
                }
            )
        )
