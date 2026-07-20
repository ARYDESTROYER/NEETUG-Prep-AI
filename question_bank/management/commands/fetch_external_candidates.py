import json
from pathlib import Path

import httpx
from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.services.external_candidates import (
    ALLOWED_DATASETS,
    ExternalCandidateImportError,
    ExternalImportResult,
    collegedunia_blocked_question_origin,
    load_pinned_hf_records,
    load_taxonomy_map,
    preflight_external_records,
    resolve_allowed_partition,
    stage_external_records,
)


class Command(BaseCommand):
    help = (
        "Fetch pinned allowlisted HF JSON partitions and stage them as quarantined candidates. "
        "Remote redirects and commit headers are verified before content is read."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--dataset", required=True)
        parser.add_argument("--revision", required=True)
        parser.add_argument("--config", action="append")
        parser.add_argument("--split", action="append")
        parser.add_argument("--batch-size", type=int, default=500)
        parser.add_argument("--timeout", type=float, default=60)
        parser.add_argument("--max-rows", type=int)
        parser.add_argument("--taxonomy-map", type=Path)
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--stop-on-error", action="store_true")
        parser.add_argument("--allow-count-mismatch", action="store_true")

    def handle(self, *args, **options):
        if collegedunia_blocked_question_origin(options["dataset"]) is not None:
            raise CommandError(
                "The Collegedunia NEET-PG question-paper collection is blocked from "
                "network fetch and ingestion"
            )
        dataset = ALLOWED_DATASETS.get(options["dataset"])
        if dataset is None:
            raise CommandError(f"Dataset '{options['dataset']}' is not allowlisted")
        if options["revision"] != dataset.revision:
            raise CommandError("Revision does not match the reviewed allowlist pin")
        partitions = [
            partition
            for partition in dataset.partitions
            if partition.remote_path
            and (not options["config"] or partition.config in options["config"])
            and (not options["split"] or partition.split in options["split"])
        ]
        if not partitions:
            raise CommandError("No fetchable allowlisted partition matches those filters")

        total = ExternalImportResult(dry_run=options["dry_run"])
        summaries = []
        taxonomy_map = load_taxonomy_map(options.get("taxonomy_map"))
        try:
            for partition in partitions:
                resolve_allowed_partition(
                    dataset.dataset_id,
                    dataset.revision,
                    partition.config,
                    partition.split,
                )
                records, source_file_sha256, source_file_locator = load_pinned_hf_records(
                    dataset_id=dataset.dataset_id,
                    revision=dataset.revision,
                    config=partition.config,
                    split=partition.split,
                    timeout=options["timeout"],
                )
                if options["max_rows"] is not None:
                    records = records[: options["max_rows"]]
                expected = (
                    options["max_rows"]
                    if options["max_rows"] is not None
                    else partition.expected_rows
                )
                records = preflight_external_records(
                    records,
                    partition=partition,
                    expected_rows=expected,
                    allow_count_mismatch=options["allow_count_mismatch"],
                )
                result = stage_external_records(
                    records,
                    dataset_id=dataset.dataset_id,
                    revision=dataset.revision,
                    config=partition.config,
                    split=partition.split,
                    batch_size=options["batch_size"],
                    dry_run=options["dry_run"],
                    stop_on_error=options["stop_on_error"],
                    taxonomy_map=taxonomy_map,
                    source_file_sha256=source_file_sha256,
                    source_file_locator=source_file_locator,
                    normalized_file_sha256=source_file_sha256,
                    normalization_method="identity-json-v1",
                )
                count_matches = expected is None or result.processed == expected
                summaries.append(
                    {
                        "config": partition.config,
                        "split": partition.split,
                        "expected_rows": expected,
                        "count_matches": count_matches,
                        **result.as_dict(),
                    }
                )
                total.merge(result)
        except (
            OSError,
            json.JSONDecodeError,
            httpx.HTTPError,
            ExternalCandidateImportError,
        ) as exc:
            raise CommandError(str(exc)) from exc
        payload = {
            "dataset": dataset.dataset_id,
            "revision": dataset.revision,
            "staging_only": True,
            "rights_status": "PENDING",
            "partitions": summaries,
            "total": total.as_dict(),
        }
        self.stdout.write(json.dumps(payload, indent=2, default=str))
        if total.failed:
            raise CommandError(f"{total.failed} external candidate row(s) failed validation")
