from __future__ import annotations

from decimal import Decimal
from typing import Any

from question_bank.models import ItemVersion, ReviewStatus, stem_fingerprint


def option_payload(version: ItemVersion) -> list[dict[str, object]]:
    return [
        {
            "label": option.label,
            "text": option.text,
            "is_correct": option.is_correct,
            "rationale": option.rationale,
        }
        for option in sorted(version.options.all(), key=lambda option: option.position)
    ]


def concept_link_payload(version: ItemVersion) -> list[dict[str, str]]:
    return [
        {
            "code": link.concept.code,
            "role": link.role,
            "weight": format(link.weight, "f"),
        }
        for link in sorted(
            version.concept_links.all(),
            key=lambda link: (link.role, link.concept.code),
        )
    ]


def safe_draft_revision_drift(
    version: ItemVersion,
    *,
    expected_source_id: object | None,
) -> list[str]:
    """Return governance drift that could make any immutable revision unsafe."""

    expected_fields: dict[str, object] = {
        "status": ItemVersion.Status.DRAFT,
        "is_current": False,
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
        "external_provenance_id": None,
        "external_adaptation_id": None,
        "external_rights_decision_id": None,
        "external_rights_provenance_basis": "",
        "external_rights_publisher": "",
        "external_rights_attribution": "",
        "external_rights_change_disclosure": "",
        "external_rights_approved_scope": "",
        "external_rights_permits_internal_review_storage": False,
        "external_rights_permits_derivative_creation": False,
        "external_rights_permits_translation": False,
        "external_rights_permits_commercial_learner_delivery": False,
        "external_rights_permits_external_processor": False,
        "external_rights_source_updated_at": None,
        "external_rights_takedown_contact": "",
        "external_rights_notes": "",
        "external_rights_material_terms": {},
    }
    drift = [
        field_name
        for field_name, expected in expected_fields.items()
        if getattr(version, field_name) != expected
    ]
    if expected_source_id is None or version.source_id != expected_source_id:
        drift.append("content_source_binding")
    if list(version.review_decisions.all()):
        drift.append("review_decisions")
    return drift


def pinned_payload_drift(
    version: ItemVersion,
    record: dict[str, object],
    *,
    canonical_hash: str,
) -> list[str]:
    """Compare a revision with the complete current importer projection."""

    expected_fields: dict[str, Any] = {
        "stem": record["stem"],
        "stem_fingerprint": stem_fingerprint(str(record["stem"])),
        "explanation": record["explanation"],
        "source_citation": record["source_citation"],
        "evidence_citations": record["evidence_citations"],
        "media_assets": record.get("media_assets", []),
        "question_style": record["question_style"],
        "cognitive_level": record["cognitive_level"],
        "difficulty": Decimal(str(record["difficulty"])),
        "estimated_seconds": record["estimated_seconds"],
        "content_hash": canonical_hash,
        "rights_holder": record["rights_holder"],
        "license_name": record["license_name"],
        "license_url": record.get("license_url", ""),
        "rights_notes": record.get("rights_notes", ""),
    }
    drift = [
        field_name
        for field_name, expected in expected_fields.items()
        if getattr(version, field_name) != expected
    ]
    if option_payload(version) != record["options"]:
        drift.append("options_or_answer_key")
    if concept_link_payload(version) != record["concepts"]:
        drift.append("concept_links")
    return drift
