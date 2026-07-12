from collections.abc import Iterator
from typing import Any

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError, CommandParser

from curriculum.models import Concept, Subject
from question_bank.models import ContentSource
from question_bank.services.importer import import_records

DEVELOPMENT_LABEL = "AI/SYNTHETIC DEVELOPMENT DRAFT — NOT MEDICALLY REVIEWED"
DEFAULT_ITEMS_PER_SUBJECT = 100


def _source_payload() -> dict[str, Any]:
    return {
        "external_id": "DEV-SYNTHETIC-SCAFFOLD-SOURCE",
        "title": "AI/Synthetic Development Draft Scaffold",
        "source_type": "INTERNAL",
        "provenance": ContentSource.Provenance.SYNTHETIC_DEVELOPMENT,
        "citation": "Internal synthetic development scaffold; clinician replacement required.",
        "publisher": "NEET-PG Prep AI development environment",
        "license_name": "Internal development-only use",
        "rights_holder": "NEET-PG Prep AI",
        "rights_notes": "Never learner-facing; blocked by development and review gates.",
        "rights_status": "PENDING",
        "approval_status": "PENDING",
    }


def development_records(
    subjects: list[Subject], *, items_per_subject: int = DEFAULT_ITEMS_PER_SUBJECT
) -> Iterator[dict[str, Any]]:
    source = _source_payload()
    for subject in subjects:
        concepts = list(
            Concept.objects.filter(
                topic__subject=subject,
                is_active=True,
                is_current=True,
                topic__is_current=True,
            ).order_by("topic__display_order", "display_order", "code")
        )
        if not concepts:
            raise CommandError(f"Subject {subject.code} has no active concepts")
        for number in range(1, items_per_subject + 1):
            concept = concepts[(number - 1) % len(concepts)]
            external_id = f"DEV-SYN-{subject.code}-{number:03d}"
            correct_position = ((number - 1) % 4) + 1
            options = []
            for position, label in enumerate(("A", "B", "C", "D"), start=1):
                options.append(
                    {
                        "label": label,
                        "text": (
                            f"{subject.name} development response {label} for scaffold {number:02d}"
                        ),
                        "is_correct": position == correct_position,
                        "rationale": (
                            "Placeholder rationale for structural testing; clinician-authored "
                            "reasoning is required before any learner use."
                        ),
                    }
                )
            yield {
                "external_id": external_id,
                "title": f"{DEVELOPMENT_LABEL}: {subject.name} {number:02d}",
                "development_only": True,
                "development_label": DEVELOPMENT_LABEL,
                "status": "DRAFT",
                "stem": (
                    f"[{DEVELOPMENT_LABEL}] {subject.name} scaffold {number:02d}: "
                    f"which candidate response is assigned to the {concept.name} learning "
                    f"objective in deterministic development record {external_id}?"
                ),
                "explanation": (
                    f"This synthetic scaffold targets the taxonomy path {subject.name} → "
                    f"{concept.topic.name} → {concept.name}. It validates delivery, option "
                    "ordering, and concept mapping only; its placeholder key and explanation "
                    "require independent clinician and item-writer replacement before use."
                ),
                "source": source,
                "source_citation": (
                    "Internal synthetic development scaffold; source verification pending."
                ),
                "difficulty": f"{0.25 + ((number - 1) % 11) * 0.05:.3f}",
                "estimated_seconds": 45 + ((number - 1) % 6) * 15,
                "rights_holder": "NEET-PG Prep AI",
                "license_name": "Internal development-only use",
                "rights_notes": "Synthetic draft; review gates intentionally pending.",
                "options": options,
                "concepts": [{"code": concept.code, "role": "PRIMARY", "weight": "1.000"}],
            }


class Command(BaseCommand):
    help = "Create a large deterministic development-only draft bank across 19 subjects."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--skip-curriculum-seed",
            action="store_true",
            help="Fail rather than invoking the idempotent curriculum seed when empty.",
        )
        parser.add_argument(
            "--items-per-subject",
            type=int,
            default=DEFAULT_ITEMS_PER_SUBJECT,
            help="Scaffolds per subject (default: 100, producing 1,900 total items).",
        )

    def handle(self, *args, **options):
        items_per_subject = options["items_per_subject"]
        if items_per_subject < 1:
            raise CommandError("--items-per-subject must be a positive integer")
        has_neetpg_subjects = Subject.objects.filter(
            exam_family__code="neet-pg",
            exam_family__is_current=True,
            is_current=True,
        ).exists()
        if not has_neetpg_subjects and not options["skip_curriculum_seed"]:
            call_command("seed_neetpg_curriculum", verbosity=0)
        subjects = list(
            Subject.objects.filter(
                exam_family__code="neet-pg",
                exam_family__is_current=True,
                is_active=True,
                is_current=True,
            ).order_by("display_order", "code")
        )
        if len(subjects) != 19:
            raise CommandError(
                f"Expected exactly 19 active seeded subjects; found {len(subjects)}. "
                "Seed or select the NEET-PG curriculum before generating the bank."
            )
        result = import_records(
            development_records(subjects, items_per_subject=items_per_subject),
            stop_on_error=False,
        )
        if result.failed:
            details = "; ".join(error["error"] for error in result.errors[:5])
            raise CommandError(f"Development bank generation failed: {details}")
        self.stdout.write(
            self.style.SUCCESS(
                f"Development bank ready: created={result.created}, revised={result.revised}, "
                f"skipped={result.skipped}, "
                f"total_expected={len(subjects) * items_per_subject}. "
                "Every item remains a synthetic development-only DRAFT."
            )
        )
