from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from curriculum.management.commands.seed_neetpg_curriculum import (
    DOMAIN_ALLOCATIONS,
    VERIFIED_AT,
)
from question_bank.data.neetpg_original_drills_v1.catalog import (
    EXTERNAL_ID_PREFIX,
    QUESTIONS,
    SOURCE_EXTERNAL_ID,
    catalog_summary,
    external_id,
    question_records,
)
from question_bank.management.commands.seed_neetpg_mock_v1 import (
    TAXONOMY_SOURCE_NOTES,
    TAXONOMY_SOURCE_TITLE,
)
from question_bank.models import ContentSource, Item, ItemVersion, ReviewStatus
from question_bank.services.pinned_catalog_audit import (
    concept_link_payload,
    option_payload,
    pinned_payload_drift,
    safe_draft_revision_drift,
)

TAXONOMY_SOURCE_FIELDS: tuple[tuple[str, object], ...] = (
    ("source_title", TAXONOMY_SOURCE_TITLE),
    ("source_url", ""),
    ("source_published_at", None),
    ("source_verified_at", None),
    ("source_notes", TAXONOMY_SOURCE_NOTES),
)
TAXONOMY_DOMAIN_DESCRIPTION = "Fine-grained original-mock authoring domain."
TAXONOMY_TOPIC_DESCRIPTION = "Fine-grained original-mock authoring topic."
TAXONOMY_CONCEPT_DESCRIPTION = "Primary diagnostic target for the original two-form mock bank."
TAXONOMY_DOMAIN_DISPLAY_ORDER = 50
TAXONOMY_TOPIC_DISPLAY_ORDER = 50
TAXONOMY_CONCEPT_DISPLAY_ORDER = 1
CURRICULUM_TAXONOMY_SOURCE_TITLE = "Internal NEET-PG curriculum taxonomy scaffold"
CURRICULUM_TAXONOMY_SOURCE_NOTES = (
    "Initial navigation taxonomy only; medical teaching content requires sourced review."
)
CURRICULUM_DOMAIN_DESCRIPTION = (
    "Internal candidate-mapping domain; requires editorial taxonomy review."
)


def _expected_domain_metadata(question: Any) -> dict[str, object]:
    for display_order, (domain_code, _domain_name) in enumerate(
        DOMAIN_ALLOCATIONS[question.subject_code], start=2
    ):
        if domain_code == question.taxonomy.domain_code:
            return {
                "description": CURRICULUM_DOMAIN_DESCRIPTION,
                "display_order": display_order,
                "source_title": CURRICULUM_TAXONOMY_SOURCE_TITLE,
                "source_url": "",
                "source_published_at": None,
                "source_verified_at": VERIFIED_AT,
                "source_notes": CURRICULUM_TAXONOMY_SOURCE_NOTES,
            }
    return {
        "description": TAXONOMY_DOMAIN_DESCRIPTION,
        "display_order": TAXONOMY_DOMAIN_DISPLAY_ORDER,
        **dict(TAXONOMY_SOURCE_FIELDS),
    }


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

    first_record = next(iter(expected_records.values()), None)
    if first_record is None:
        raise CommandError("Static O1 source payload is empty or malformed.")
    expected_source = first_record.get("source")
    if not isinstance(expected_source, dict):
        raise CommandError("Static O1 source payload is empty or malformed.")
    source = ContentSource.objects.filter(external_id=SOURCE_EXTERNAL_ID).first()
    if source is None:
        issue(f"missing content source {SOURCE_EXTERNAL_ID}")
    else:
        expected_source_fields = {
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
        for field_name, expected in expected_source_fields.items():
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
            "concept_links__concept__topic__subject__exam_family",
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
        issue(f"{operational_status_rows} O1 version(s) have OPERATIONAL status")
    if operational_eligible_rows:
        issue(f"{operational_eligible_rows} O1 version(s) are learner-serving eligible")

    content_quality = {
        "versions_with_exactly_one_keyed_answer": 0,
        "versions_with_complete_learner_explanation": 0,
        "versions_with_four_option_specific_rationales": 0,
        "versions_with_evidence_citations": 0,
        "versions_with_primary_taxonomy": 0,
        "versions_matching_pinned_payload": 0,
    }

    for item_id in sorted(expected_ids & actual_ids):
        record = expected_records[item_id]
        question = expected_questions[item_id]
        item = actual_items[item_id]
        expected_item_fields = {
            "title": record["title"],
            "item_type": Item.ItemType.SINGLE_BEST_ANSWER,
            "development_only": False,
            "development_label": "",
            "is_active": True,
        }
        for field_name, expected in expected_item_fields.items():
            if getattr(item, field_name) != expected:
                issue(f"{item_id}: item field drift: {field_name}")

        item_versions = sorted(
            versions_by_external_id[item_id], key=lambda version: version.version_number
        )
        if not item_versions:
            issue(f"{item_id}: no immutable revision exists")
            continue
        expected_source_id = source.pk if source is not None else None
        safe_drift = {
            version.pk: safe_draft_revision_drift(
                version,
                expected_source_id=expected_source_id,
            )
            for version in item_versions
        }
        for revision in item_versions:
            for field_name in safe_drift[revision.pk]:
                issue(
                    f"{item_id}: revision {revision.version_number} unsafe field drift: "
                    f"{field_name}"
                )

        expected_hash = _canonical_record_hash(record)
        payload_drift = {
            version.pk: pinned_payload_drift(version, record, canonical_hash=expected_hash)
            for version in item_versions
        }
        pinned_matches = [
            version
            for version in item_versions
            if not safe_drift[version.pk] and not payload_drift[version.pk]
        ]
        latest = item_versions[-1]
        if len(pinned_matches) != 1:
            issue(
                f"{item_id}: expected exactly one safe revision matching pinned payload; "
                f"found {len(pinned_matches)}"
            )
            continue
        if pinned_matches[0].pk != latest.pk:
            issue(f"{item_id}: pinned payload is not the latest immutable revision")
            continue

        version = pinned_matches[0]
        content_quality["versions_matching_pinned_payload"] += 1
        options = option_payload(version)
        if len(options) == 4 and sum(bool(option["is_correct"]) for option in options) == 1:
            content_quality["versions_with_exactly_one_keyed_answer"] += 1
        rationales = [str(option["rationale"]).strip() for option in options]
        if (
            len(rationales) == 4
            and all(len(rationale) >= 32 for rationale in rationales)
            and len({" ".join(rationale.casefold().split()) for rationale in rationales}) == 4
        ):
            content_quality["versions_with_four_option_specific_rationales"] += 1
        if len(version.explanation.strip()) >= 120:
            content_quality["versions_with_complete_learner_explanation"] += 1
        if version.source_citation.strip() and version.evidence_citations:
            content_quality["versions_with_evidence_citations"] += 1

        links = list(version.concept_links.all())
        if concept_link_payload(version) != record["concepts"]:
            issue(f"{item_id}: pinned revision concept-link drift")
        if len(links) == 1:
            link = links[0]
            concept = link.concept
            topic = concept.topic
            domain = topic.domain
            subject = topic.subject
            taxonomy_expected_fields = (
                (link.role, "PRIMARY", "concept-link role"),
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
                (concept.description, TAXONOMY_CONCEPT_DESCRIPTION, "concept description"),
                (
                    concept.display_order,
                    TAXONOMY_CONCEPT_DISPLAY_ORDER,
                    "concept display order",
                ),
                (topic.code, question.taxonomy.topic_code, "topic code"),
                (topic.name, question.taxonomy.topic_name, "topic name"),
                (topic.version, 1, "topic version"),
                (topic.is_current, True, "topic current flag"),
                (topic.is_active, True, "topic active flag"),
                (topic.description, TAXONOMY_TOPIC_DESCRIPTION, "topic description"),
                (topic.display_order, TAXONOMY_TOPIC_DISPLAY_ORDER, "topic display order"),
                (subject.code, question.subject_code, "subject code"),
                (subject.is_current, True, "subject current flag"),
                (subject.is_active, True, "subject active flag"),
                (subject.exam_family.code, "neet-pg", "exam-family code"),
                (subject.exam_family.is_current, True, "exam-family current flag"),
            )
            taxonomy_matches = True
            for actual, expected, label in taxonomy_expected_fields:
                if actual != expected:
                    taxonomy_matches = False
                    issue(f"{item_id}: taxonomy drift: {label}")

            source_fields = dict(TAXONOMY_SOURCE_FIELDS)
            for instance, instance_label in ((concept, "concept"), (topic, "topic")):
                for field_name, expected in source_fields.items():
                    if getattr(instance, field_name) != expected:
                        taxonomy_matches = False
                        issue(
                            f"{item_id}: taxonomy drift: {instance_label} "
                            f"{field_name.replace('_', ' ')}"
                        )

            if domain is None:
                taxonomy_matches = False
                issue(f"{item_id}: taxonomy drift: missing domain")
            else:
                domain_expected_fields = (
                    (domain.code, question.taxonomy.domain_code, "domain code"),
                    (domain.name, question.taxonomy.domain_name, "domain name"),
                    (domain.version, 1, "domain version"),
                    (domain.is_current, True, "domain current flag"),
                    (domain.is_active, True, "domain active flag"),
                    (domain.subject_id, subject.pk, "domain subject binding"),
                )
                for actual, expected, label in domain_expected_fields:
                    if actual != expected:
                        taxonomy_matches = False
                        issue(f"{item_id}: taxonomy drift: {label}")
                for field_name, expected in _expected_domain_metadata(question).items():
                    if getattr(domain, field_name) != expected:
                        taxonomy_matches = False
                        issue(f"{item_id}: taxonomy drift: domain {field_name.replace('_', ' ')}")

            if taxonomy_matches:
                content_quality["versions_with_primary_taxonomy"] += 1

    for label, count in content_quality.items():
        if count != len(expected_ids):
            issue(f"content completeness mismatch: {label}={count}/{len(expected_ids)}")

    return {
        "ok": issue_count == 0,
        "expected_items": len(expected_ids),
        "actual_items": len(actual_ids),
        "actual_versions": len(versions),
        "operational_status_rows": operational_status_rows,
        "operational_eligible_rows": operational_eligible_rows,
        "content_quality": content_quality,
        "issue_count": issue_count,
        "issues": issues,
        "issues_truncated": issue_count > len(issues),
    }


class Command(BaseCommand):
    help = (
        "Validate the O1 original application bank and optionally require its exact "
        "review-pending database projection."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--database",
            action="store_true",
            help="Fail on missing, drifted, reviewed, current, or operational O1 rows.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        payload: dict[str, object] = {
            "mode": "static-only",
            "database_checked": False,
            "catalog": catalog_summary(),
        }
        if options["database"]:
            database = _database_reconciliation()
            payload.update(
                mode="database-reconciliation",
                database_checked=True,
                database=database,
            )
            if not database["ok"]:
                raise CommandError(json.dumps(payload, indent=2, sort_keys=True, default=str))
        self.stdout.write(json.dumps(payload, indent=2, sort_keys=True, default=str))
