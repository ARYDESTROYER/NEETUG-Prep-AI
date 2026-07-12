from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandParser

from question_bank.models import Item, ItemVersion


class Command(BaseCommand):
    help = (
        "Idempotently seed the NEET-PG 2026 curriculum, 19 editorial samples, and the "
        "large development-only infrastructure bank."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--items-per-subject",
            type=int,
            default=100,
            help="Synthetic development scaffolds per subject (default: 100; 1,900 total).",
        )
        parser.add_argument(
            "--skip-development-bank",
            action="store_true",
            help="Seed only curriculum and the 19 original editorial drafts.",
        )

    def handle(self, *args, **options) -> None:
        call_command("seed_neetpg_curriculum", verbosity=0)
        call_command("import_sample_question_bank", skip_curriculum_seed=True, verbosity=0)
        if not options["skip_development_bank"]:
            call_command(
                "seed_development_question_bank",
                skip_curriculum_seed=True,
                items_per_subject=options["items_per_subject"],
                verbosity=0,
            )
        self.stdout.write(
            self.style.SUCCESS(
                f"NEET-PG seed complete: items={Item.objects.count()}, "
                f"operational={ItemVersion.objects.operational().count()}. "
                "Development scaffolds and editorial samples remain non-operational until "
                "independent review gates pass."
            )
        )
