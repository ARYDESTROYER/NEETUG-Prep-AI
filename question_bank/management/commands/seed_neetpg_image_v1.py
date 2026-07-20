from __future__ import annotations

import json
from io import StringIO
from typing import Any

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction

from curriculum.models import Concept, Domain, Subject, Topic
from question_bank.data.neetpg_image_v1.catalog import (
    catalog_summary,
    question_records,
    taxonomy_definitions,
)
from question_bank.services.importer import BankImportError, import_records

TAXONOMY_SOURCE_TITLE = "Internal original synthetic image-question I1 taxonomy"
TAXONOMY_SOURCE_NOTES = (
    "Fine-grained taxonomy for review-pending original synthetic image questions. It is an "
    "internal diagnostic model, not an official NBEMS syllabus partition."
)


def _assert_fields(instance: Any, expected: dict[str, object], *, label: str) -> None:
    conflicts = [field for field, value in expected.items() if getattr(instance, field) != value]
    if conflicts:
        raise CommandError(f"Existing {label} conflicts in: {', '.join(sorted(conflicts))}")


def _ensure_taxonomy() -> dict[str, int]:
    created = {"domains": 0, "topics": 0, "concepts": 0}
    subjects = {
        subject.code: subject
        for subject in Subject.objects.filter(
            exam_family__code="neet-pg",
            exam_family__is_current=True,
            is_current=True,
            is_active=True,
        )
    }
    for subject_code, taxonomy in taxonomy_definitions():
        subject = subjects.get(subject_code)
        if subject is None:
            raise CommandError(f"Current NEET-PG subject {subject_code!r} is missing")

        domain_expected = {"name": taxonomy.domain_name, "is_active": True, "is_current": True}
        domain, was_created = Domain.objects.get_or_create(
            subject=subject,
            code=taxonomy.domain_code,
            version=1,
            defaults={
                **domain_expected,
                "description": "Fine-grained original image-question authoring domain.",
                "display_order": 60,
                "source_title": TAXONOMY_SOURCE_TITLE,
                "source_notes": TAXONOMY_SOURCE_NOTES,
            },
        )
        if was_created:
            created["domains"] += 1
        else:
            _assert_fields(domain, domain_expected, label=f"domain {taxonomy.domain_code!r}")

        topic_expected = {
            "domain_id": domain.pk,
            "name": taxonomy.topic_name,
            "is_active": True,
            "is_current": True,
        }
        topic, was_created = Topic.objects.get_or_create(
            subject=subject,
            code=taxonomy.topic_code,
            version=1,
            defaults={
                "domain": domain,
                "name": taxonomy.topic_name,
                "description": "Fine-grained original image-question authoring topic.",
                "display_order": 60,
                "is_active": True,
                "is_current": True,
                "source_title": TAXONOMY_SOURCE_TITLE,
                "source_notes": TAXONOMY_SOURCE_NOTES,
            },
        )
        if was_created:
            created["topics"] += 1
        else:
            _assert_fields(topic, topic_expected, label=f"topic {taxonomy.topic_code!r}")

        concept_expected = {
            "name": taxonomy.concept_name,
            "learning_objectives": [taxonomy.learning_objective],
            "is_active": True,
            "is_current": True,
        }
        concept, was_created = Concept.objects.get_or_create(
            topic=topic,
            code=taxonomy.concept_code,
            version=1,
            defaults={
                **concept_expected,
                "description": "Primary diagnostic target for original image-question candidates.",
                "display_order": 1,
                "source_title": TAXONOMY_SOURCE_TITLE,
                "source_notes": TAXONOMY_SOURCE_NOTES,
            },
        )
        if was_created:
            created["concepts"] += 1
        else:
            _assert_fields(
                concept,
                concept_expected,
                label=f"concept {taxonomy.concept_code!r}",
            )

        ambiguous = Concept.objects.filter(
            code=taxonomy.concept_code,
            is_current=True,
            topic__is_current=True,
            topic__subject__is_current=True,
            topic__subject__exam_family__code="neet-pg",
            topic__subject__exam_family__is_current=True,
        ).count()
        if ambiguous != 1:
            raise CommandError(
                f"Concept code {taxonomy.concept_code!r} must resolve uniquely; found {ambiguous}"
            )
    return created


class Command(BaseCommand):
    help = (
        "Atomically seed the 24-item original synthetic NEET-PG image catalog as review-pending, "
        "non-serving drafts."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate, import, and database-audit the complete projection, then roll back.",
        )
        parser.add_argument(
            "--skip-curriculum-seed",
            action="store_true",
            help="Fail if the current NEET-PG curriculum is absent.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        dry_run = bool(options["dry_run"])
        try:
            with transaction.atomic():
                has_subjects = Subject.objects.filter(
                    exam_family__code="neet-pg",
                    exam_family__is_current=True,
                    is_current=True,
                    is_active=True,
                ).exists()
                if not has_subjects:
                    if options["skip_curriculum_seed"]:
                        raise CommandError("The current NEET-PG curriculum is missing")
                    call_command("seed_neetpg_curriculum", verbosity=0)
                taxonomy_created = _ensure_taxonomy()
                result = import_records(question_records(), stop_on_error=True, dry_run=False)
                if result.failed:
                    raise CommandError(f"{result.failed} image candidate(s) failed import")
                call_command(
                    "audit_neetpg_image_v1",
                    database=True,
                    stdout=StringIO(),
                    verbosity=0,
                )
                if dry_run:
                    transaction.set_rollback(True)
        except BankImportError as exc:
            raise CommandError(str(exc)) from exc

        payload = {
            **result.as_dict(),
            "database_reconciled": True,
            "dry_run": dry_run,
            "taxonomy_created": taxonomy_created,
            "catalog": catalog_summary(),
        }
        self.stdout.write(json.dumps(payload, indent=2, sort_keys=True, default=str))
