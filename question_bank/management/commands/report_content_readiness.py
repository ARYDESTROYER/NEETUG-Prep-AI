import json

from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.services.reporting import content_readiness_report


class Command(BaseCommand):
    help = "Report governed content-serving coverage without claiming psychometric launch safety."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--fail-not-ready", action="store_true")

    def handle(self, *args, **options):
        report = content_readiness_report()
        self.stdout.write(json.dumps(report, indent=2, default=str))
        if options["fail_not_ready"] and not report["content_serving_ready"]:
            raise CommandError("Content-serving readiness gates are not satisfied.")
