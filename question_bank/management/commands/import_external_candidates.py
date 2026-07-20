import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.services.external_candidates import (
    ExternalCandidateImportError,
    iter_json_records,
    load_taxonomy_map,
    preflight_external_records,
    resolve_allowed_partition,
    sha256_file,
    stage_external_records,
)


class Command(BaseCommand):
    help = (
        "Stage one allowlisted external dataset partition from local JSON/JSONL. "
        "Rows stay quarantined and cannot enter assessment delivery."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("path", type=Path)
        parser.add_argument("--dataset", required=True)
        parser.add_argument("--revision", required=True)
        parser.add_argument("--config", required=True)
        parser.add_argument("--split", required=True)
        parser.add_argument("--batch-size", type=int, default=500)
        parser.add_argument("--taxonomy-map", type=Path)
        parser.add_argument(
            "--source-file",
            type=Path,
            help=(
                "Original pinned source file to hash when PATH is a lossless JSON conversion; "
                "defaults to PATH."
            ),
        )
        parser.add_argument(
            "--source-file-locator",
            help="Canonical pinned URL or repository path for the hashed original source file.",
        )
        parser.add_argument(
            "--normalization-method",
            help=(
                "Versioned lossless conversion/exclusion procedure. Required when --source-file "
                "differs from PATH."
            ),
        )
        parser.add_argument("--allow-count-mismatch", action="store_true")
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--stop-on-error", action="store_true")

    def handle(self, *args, **options):
        try:
            _, partition = resolve_allowed_partition(
                options["dataset"],
                options["revision"],
                options["config"],
                options["split"],
            )
            path = options["path"].resolve()
            source_file = (options.get("source_file") or path).resolve()
            normalization_method = (options.get("normalization_method") or "").strip()
            if source_file != path and not normalization_method:
                raise ExternalCandidateImportError(
                    "--normalization-method is required when --source-file differs from PATH"
                )
            normalization_method = normalization_method or "identity-json-v1"
            records = preflight_external_records(
                iter_json_records(path),
                partition=partition,
                expected_rows=partition.expected_rows,
                allow_count_mismatch=options["allow_count_mismatch"],
            )
            result = stage_external_records(
                records,
                dataset_id=options["dataset"],
                revision=options["revision"],
                config=options["config"],
                split=options["split"],
                batch_size=options["batch_size"],
                dry_run=options["dry_run"],
                stop_on_error=options["stop_on_error"],
                taxonomy_map=load_taxonomy_map(options.get("taxonomy_map")),
                source_file_sha256=sha256_file(source_file),
                source_file_locator=options.get("source_file_locator") or source_file.as_uri(),
                normalized_file_sha256=sha256_file(path),
                normalization_method=normalization_method,
            )
        except (OSError, json.JSONDecodeError, ExternalCandidateImportError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps(result.as_dict(), indent=2, default=str))
        if result.failed:
            raise CommandError(f"{result.failed} external candidate row(s) failed validation")
