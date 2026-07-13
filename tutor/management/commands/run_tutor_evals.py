from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError, CommandParser

from tutor.evals.runner import LiveTutorEvalNotEnabled, run_tutor_eval_suite


class Command(BaseCommand):
    help = "Run the credential-free tutor eval suite, or an explicitly authorized live suite."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--live", action="store_true")
        parser.add_argument("--model", default="")
        parser.add_argument("--fixture", type=Path)
        parser.add_argument("--output", type=Path)

    def handle(self, *args, **options):
        try:
            report = run_tutor_eval_suite(
                live=bool(options["live"]),
                fixture_path=options["fixture"],
                model=str(options["model"] or "").strip() or None,
            )
        except (LiveTutorEvalNotEnabled, OSError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        serialized = json.dumps(report, indent=2, sort_keys=True)
        output_path = options["output"]
        if output_path:
            output_path.write_text(f"{serialized}\n", encoding="utf-8")
        self.stdout.write(serialized)
        if not report["passed"]:
            raise CommandError("One or more tutor evaluation cases failed.")
