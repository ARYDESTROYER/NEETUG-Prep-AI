from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError, CommandParser

from curriculum.models import Subject
from question_bank.data.sample_catalog import SAMPLE_CATALOG, sample_records
from question_bank.services.importer import import_records


class Command(BaseCommand):
    help = "Import 19 original, review-blocked sample items (one per seeded subject)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--skip-curriculum-seed", action="store_true")

    def handle(self, *args, **options):
        has_neetpg_subjects = Subject.objects.filter(
            exam_family__code="neet-pg",
            exam_family__is_current=True,
            is_current=True,
        ).exists()
        if not has_neetpg_subjects and not options["skip_curriculum_seed"]:
            call_command("seed_neetpg_curriculum", verbosity=0)
        result = import_records(sample_records(), stop_on_error=False)
        if result.failed:
            details = "; ".join(error["error"] for error in result.errors[:5])
            raise CommandError(f"Sample catalog import failed: {details}")
        if len(SAMPLE_CATALOG) < 19:
            raise CommandError("The bundled sample catalog must cover all 19 subjects")
        self.stdout.write(
            self.style.SUCCESS(
                f"Sample catalog ready: created={result.created}, revised={result.revised}, "
                f"skipped={result.skipped}. All examples remain DRAFT pending clinician review."
            )
        )
