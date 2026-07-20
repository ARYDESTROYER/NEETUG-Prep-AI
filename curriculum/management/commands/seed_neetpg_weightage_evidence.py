from django.core.management.base import BaseCommand, CommandError

from curriculum.models import WeightageProfile
from curriculum.weightage_evidence import seed_weightage_evidence


class Command(BaseCommand):
    help = (
        "Idempotently append the reviewed NEET-PG weightage research manifest. "
        "This command performs no web requests or scraping."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--profile-code",
            default="neet-pg-2026-editorial-allocation-v1",
            help="Current WeightageProfile code to which evidence should be linked.",
        )

    def handle(self, *args, **options):
        try:
            profile = WeightageProfile.objects.select_related(
                "blueprint__exam_cycle__exam_family"
            ).get(
                code=options["profile_code"],
                version=1,
                is_current=True,
                blueprint__code="neet-pg-2026-official",
                blueprint__version=1,
                blueprint__exam_cycle__code="neet-pg-2026",
                blueprint__exam_cycle__version=1,
                blueprint__exam_cycle__exam_family__code="neet-pg",
                blueprint__exam_cycle__exam_family__version=1,
            )
        except WeightageProfile.DoesNotExist as exc:
            raise CommandError(
                f"Current weightage profile {options['profile_code']!r} does not exist."
            ) from exc
        except WeightageProfile.MultipleObjectsReturned as exc:
            raise CommandError(
                f"Profile code {options['profile_code']!r} is ambiguous across blueprints."
            ) from exc

        stats = seed_weightage_evidence(profile)
        self.stdout.write(
            self.style.SUCCESS(
                "Weightage evidence ledger ready: "
                f"{stats['sources_created']} source(s) and "
                f"{stats['observations_created']} observation(s) appended; "
                f"{stats['sources_existing']} source(s) and "
                f"{stats['observations_existing']} observation(s) already matched; "
                f"{stats['artifacts_created']} artifact receipt(s) and "
                f"{stats['memberships_created']} grouped membership(s) appended."
            )
        )
