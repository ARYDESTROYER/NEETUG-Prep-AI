from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from decimal import Decimal
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from question_bank.data.neetpg_mock_v1.catalog import (
    EXTERNAL_ID_PREFIX,
    QUESTIONS,
    SOURCE_EXTERNAL_ID,
    catalog_summary,
    external_id,
    question_records,
)
from question_bank.models import ContentSource, Item, ItemVersion, ReviewStatus, stem_fingerprint


def _canonical_record_hash(record: dict[str, object]) -> str:
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _database_reconciliation() -> dict[str, object]:
    expected_records = {str(record["external_id"]): record for record in question_records()}
    expected_questions = {external_id(question): question for question in QUESTIONS}
    expected_ids = set(expected_records)
    actual_items = {
        item.external_id: item
        for item in Item.objects.filter(external_id__startswith=EXTERNAL_ID_PREFIX)
    }
    actual_ids = set(actual_items)
    issues: list[str] = []
    issue_count = 0

    def issue(message: str) -> None:
        nonlocal issue_count
        issue_count += 1
        if len(issues) < 50:
            issues.append(message)

    for missing in sorted(expected_ids - actual_ids):
        issue(f"missing item {missing}")
    for unexpected in sorted(actual_ids - expected_ids):
        issue(f"unexpected item {unexpected}")

    expected_source = next(iter(expected_records.values()))["source"]
    if not isinstance(expected_source, dict):
        raise CommandError("Static catalog source payload is malformed.")
    source = ContentSource.objects.filter(external_id=SOURCE_EXTERNAL_ID).first()
    if source is None:
        issue(f"missing content source {SOURCE_EXTERNAL_ID}")
    else:
        source_expected_fields = {
            "title": expected_source["title"],
            "source_type": expected_source["source_type"],
            "provenance": expected_source["provenance"],
            "citation": expected_source["citation"],
            "url": expected_source.get("url", ""),
            "publisher": expected_source.get("publisher", ""),
            "publication_year": expected_source.get("publication_year"),
            "license_name": expected_source.get("license_name", ""),
            "license_url": expected_source.get("license_url", ""),
            "rights_holder": expected_source.get("rights_holder", ""),
            "rights_notes": expected_source.get("rights_notes", ""),
            "rights_status": ContentSource.RightsStatus.PENDING,
            "approval_status": ReviewStatus.PENDING,
            "reviewed_by": "",
            "reviewed_at": None,
            "review_target_fingerprint": "",
        }
        for field_name, expected in source_expected_fields.items():
            if getattr(source, field_name) != expected:
                issue(f"content source field drift: {field_name}")
        if source.review_decisions.exists():
            issue("content source unexpectedly has review decisions")

    versions = list(
        ItemVersion.objects.filter(item__external_id__startswith=EXTERNAL_ID_PREFIX)
        .select_related("item", "source")
        .prefetch_related(
            "options",
            "concept_links__concept__topic__domain",
            "concept_links__concept__topic__subject",
            "review_decisions",
        )
    )
    versions_by_external_id: defaultdict[str, list[ItemVersion]] = defaultdict(list)
    for version in versions:
        versions_by_external_id[version.item.external_id].append(version)

    operational_status_rows = sum(
        version.status == ItemVersion.Status.OPERATIONAL for version in versions
    )
    operational_eligible_rows = (
        ItemVersion.objects.filter(item__external_id__startswith=EXTERNAL_ID_PREFIX)
        .operational()
        .count()
    )
    if operational_status_rows:
        issue(f"{operational_status_rows} catalog version(s) have OPERATIONAL lifecycle status")
    if operational_eligible_rows:
        issue(f"{operational_eligible_rows} catalog version(s) are learner-serving eligible")

    for item_id in sorted(expected_ids & actual_ids):
        record = expected_records[item_id]
        question = expected_questions[item_id]
        item = actual_items[item_id]
        item_expected_fields = {
            "title": record["title"],
            "item_type": Item.ItemType.SINGLE_BEST_ANSWER,
            "development_only": record["development_only"],
            "development_label": record.get("development_label", ""),
            "is_active": True,
        }
        for field_name, expected in item_expected_fields.items():
            if getattr(item, field_name) != expected:
                issue(f"{item_id}: item field drift: {field_name}")

        item_versions = versions_by_external_id[item_id]
        if len(item_versions) != 1:
            issue(f"{item_id}: expected exactly one version; found {len(item_versions)}")
            continue
        version = item_versions[0]
        version_expected_fields = {
            "version_number": 1,
            "status": ItemVersion.Status.DRAFT,
            "is_current": False,
            "stem": record["stem"],
            "stem_fingerprint": stem_fingerprint(str(record["stem"])),
            "explanation": record["explanation"],
            "source_citation": record["source_citation"],
            "evidence_citations": record["evidence_citations"],
            "question_style": record["question_style"],
            "cognitive_level": record["cognitive_level"],
            "difficulty": Decimal(str(record["difficulty"])),
            "estimated_seconds": record["estimated_seconds"],
            "content_hash": _canonical_record_hash(record),
            "rights_holder": record["rights_holder"],
            "license_name": record["license_name"],
            "license_url": record.get("license_url", ""),
            "rights_notes": record.get("rights_notes", ""),
            "medical_review_status": ReviewStatus.PENDING,
            "medical_reviewer": "",
            "medical_reviewed_at": None,
            "item_writing_review_status": ReviewStatus.PENDING,
            "item_writing_reviewer": "",
            "item_writing_reviewed_at": None,
            "source_review_status": ReviewStatus.PENDING,
            "source_reviewer": "",
            "source_reviewed_at": None,
            "rights_review_status": ReviewStatus.PENDING,
            "rights_reviewer": "",
            "rights_reviewed_at": None,
            "review_target_fingerprint": "",
        }
        for field_name, expected in version_expected_fields.items():
            if getattr(version, field_name) != expected:
                issue(f"{item_id}: version field drift: {field_name}")
        if source is None or version.source_id != source.pk:
            issue(f"{item_id}: unexpected content source binding")
        if version.review_decisions.exists():
            issue(f"{item_id}: unexpectedly has review decisions")

        actual_options = [
            {
                "label": option.label,
                "text": option.text,
                "is_correct": option.is_correct,
                "rationale": option.rationale,
            }
            for option in version.options.all().order_by("position")
        ]
        if actual_options != record["options"]:
            issue(f"{item_id}: option or answer-key drift")

        links = list(version.concept_links.all())
        actual_links = [
            {
                "code": link.concept.code,
                "role": link.role,
                "weight": format(link.weight, "f"),
            }
            for link in sorted(
                links, key=lambda candidate: (candidate.role, candidate.concept.code)
            )
        ]
        if actual_links != record["concepts"]:
            issue(f"{item_id}: concept-link drift")
        if len(links) != 1:
            continue
        concept = links[0].concept
        topic = concept.topic
        domain = topic.domain
        taxonomy_expected_fields = (
            (concept.code, question.taxonomy.concept_code, "concept code"),
            (concept.name, question.taxonomy.concept_name, "concept name"),
            (
                concept.learning_objectives,
                [question.taxonomy.learning_objective],
                "learning objective",
            ),
            (concept.version, 1, "concept version"),
            (concept.is_current, True, "concept current flag"),
            (concept.is_active, True, "concept active flag"),
            (topic.code, question.taxonomy.topic_code, "topic code"),
            (topic.name, question.taxonomy.topic_name, "topic name"),
            (topic.version, 1, "topic version"),
            (topic.is_current, True, "topic current flag"),
            (topic.is_active, True, "topic active flag"),
            (topic.subject.code, question.subject_code, "subject code"),
            (
                domain.code if domain is not None else None,
                question.taxonomy.domain_code,
                "domain code",
            ),
            (
                domain.name if domain is not None else None,
                question.taxonomy.domain_name,
                "domain name",
            ),
        )
        for actual, expected, label in taxonomy_expected_fields:
            if actual != expected:
                issue(f"{item_id}: taxonomy drift: {label}")

    return {
        "ok": issue_count == 0,
        "expected_items": len(expected_ids),
        "actual_items": len(actual_ids),
        "actual_versions": len(versions),
        "operational_status_rows": operational_status_rows,
        "operational_eligible_rows": operational_eligible_rows,
        "issue_count": issue_count,
        "issues": issues,
        "issues_truncated": issue_count > len(issues),
    }


class Command(BaseCommand):
    help = (
        "Validate the static two-form original mock catalog, optionally reconciling its "
        "database seed."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--database",
            action="store_true",
            help=(
                "Require an exact review-pending database seed and fail on missing, drifted, "
                "reviewed, or operational catalog rows."
            ),
        )

    def handle(self, *args: Any, **options: Any) -> None:
        static_catalog = catalog_summary()
        if not options["database"]:
            self.stdout.write(
                json.dumps(
                    {
                        "mode": "static-only",
                        "database_checked": False,
                        "catalog": static_catalog,
                    },
                    indent=2,
                    sort_keys=True,
                    default=str,
                )
            )
            return

        reconciliation = _database_reconciliation()
        payload = {
            "mode": "database-reconciliation",
            "database_checked": True,
            "catalog": static_catalog,
            "database": reconciliation,
        }
        rendered = json.dumps(payload, indent=2, sort_keys=True, default=str)
        if not reconciliation["ok"]:
            raise CommandError(rendered)
        self.stdout.write(rendered)
