from __future__ import annotations

import hashlib
import json
from typing import Any

from question_bank.models import ContentSource, ItemVersion

SOURCE_REVIEW_FINGERPRINT_SCHEMA = "content-source-review-v1"
ITEM_REVIEW_FINGERPRINT_SCHEMA = "item-version-review-v3"


def _sha256(payload: dict[str, Any]) -> str:
    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def content_source_review_payload(source: ContentSource) -> dict[str, Any]:
    """Return the exact, workflow-state-free source record reviewed by a human."""

    return {
        "schema": SOURCE_REVIEW_FINGERPRINT_SCHEMA,
        "source": {
            "citation": source.citation,
            "external_id": source.external_id,
            "id": str(source.pk),
            "license_name": source.license_name,
            "license_url": source.license_url,
            "provenance": source.provenance,
            "publication_year": source.publication_year,
            "publisher": source.publisher,
            "rights_holder": source.rights_holder,
            "rights_notes": source.rights_notes,
            "source_type": source.source_type,
            "title": source.title,
            "url": source.url,
        },
    }


def content_source_review_fingerprint(source: ContentSource) -> str:
    return _sha256(content_source_review_payload(source))


def _external_lineage_payload(version: ItemVersion) -> dict[str, Any] | None:
    if not version.external_provenance_id:
        return None
    provenance = version.external_provenance
    snapshot = provenance.snapshot
    candidate = provenance.candidate
    adaptation = version.external_adaptation if version.external_adaptation_id else None
    return {
        "adaptation": (
            {
                "candidate_id": str(adaptation.candidate_id),
                "id": str(adaptation.pk),
                "mapped_concept_id": str(adaptation.mapped_concept_id),
                "mapped_weightage_entry_id": str(adaptation.mapped_weightage_entry_id),
                "payload_hash": adaptation.payload_hash,
                "provenance_id": str(adaptation.provenance_id),
                "revision_number": adaptation.revision_number,
                "source_candidate_hash": adaptation.source_candidate_hash,
                "source_record_hash": adaptation.source_record_hash,
                "taxonomy_map_version": adaptation.taxonomy_map_version,
            }
            if adaptation is not None
            else None
        ),
        "candidate_content_hash": candidate.content_hash,
        "candidate_id": str(candidate.pk),
        "provenance_id": str(provenance.pk),
        "rights_binding": {
            "approved_scope": version.external_rights_approved_scope,
            "attribution": version.external_rights_attribution,
            "change_disclosure": version.external_rights_change_disclosure,
            "decision_id": str(version.external_rights_decision_id or ""),
            "license_name": version.license_name,
            "license_url": version.license_url,
            "material_terms": version.external_rights_material_terms,
            "notes": version.external_rights_notes,
            "permits_commercial_learner_delivery": (
                version.external_rights_permits_commercial_learner_delivery
            ),
            "permits_derivative_creation": (version.external_rights_permits_derivative_creation),
            "permits_external_processor": (version.external_rights_permits_external_processor),
            "permits_internal_review_storage": (
                version.external_rights_permits_internal_review_storage
            ),
            "permits_translation": version.external_rights_permits_translation,
            "provenance_basis": version.external_rights_provenance_basis,
            "publisher": version.external_rights_publisher,
            "rights_holder": version.rights_holder,
            "source_updated_at": (
                version.external_rights_source_updated_at.isoformat()
                if version.external_rights_source_updated_at
                else ""
            ),
            "takedown_contact": version.external_rights_takedown_contact,
        },
        "snapshot": {
            "config": snapshot.config,
            "dataset_id": snapshot.dataset_id,
            "id": str(snapshot.pk),
            "manifest_hash": snapshot.manifest_hash,
            "normalized_file_sha256": snapshot.normalized_file_sha256,
            "revision": snapshot.revision,
            "source_file_sha256": snapshot.source_file_sha256,
            "split": snapshot.split,
        },
        "source_record_hash": provenance.source_record_hash,
        "source_row_id": provenance.source_row_id,
        "source_row_index": provenance.source_row_index,
    }


def item_version_review_payload(version: ItemVersion) -> dict[str, Any]:
    """Return the exact content, answer key, mapping, and lineage under review."""

    item = version.item
    options = [
        {
            "id": str(option.pk),
            "is_correct": option.is_correct,
            "label": option.label,
            "position": option.position,
            "rationale": option.rationale,
            "text": option.text,
        }
        for option in version.options.order_by("position", "label", "pk")
    ]
    concept_links = []
    links = version.concept_links.select_related(
        "concept__topic__domain",
        "concept__topic__subject",
    ).order_by("role", "concept_id", "pk")
    for link in links:
        concept = link.concept
        topic = concept.topic
        concept_links.append(
            {
                "concept": {
                    "code": concept.code,
                    "id": str(concept.pk),
                    "is_current": concept.is_current,
                    "name": concept.name,
                    "topic": {
                        "code": topic.code,
                        "domain_id": str(topic.domain_id or ""),
                        "id": str(topic.pk),
                        "subject_id": str(topic.subject_id),
                        "version": topic.version,
                    },
                    "version": concept.version,
                },
                "id": str(link.pk),
                "role": link.role,
                "weight": format(link.weight, "f"),
            }
        )

    return {
        "schema": ITEM_REVIEW_FINGERPRINT_SCHEMA,
        "item": {
            "development_label": item.development_label,
            "development_only": item.development_only,
            "external_id": item.external_id,
            "id": str(item.pk),
            "item_type": item.item_type,
            "title": item.title,
        },
        "version": {
            "cognitive_level": version.cognitive_level,
            "concept_links": concept_links,
            "difficulty": format(version.difficulty, "f"),
            "evidence_citations": version.evidence_citations,
            "estimated_seconds": version.estimated_seconds,
            "explanation": version.explanation,
            "external_lineage": _external_lineage_payload(version),
            "id": str(version.pk),
            "license_name": version.license_name,
            "license_url": version.license_url,
            "media_assets": version.media_assets,
            "options": options,
            "question_style": version.question_style,
            "rights_holder": version.rights_holder,
            "rights_notes": version.rights_notes,
            "source_citation": version.source_citation,
            "source_id": str(version.source_id),
            "stem": version.stem,
            "version_number": version.version_number,
        },
    }


def item_version_review_fingerprint(version: ItemVersion) -> str:
    return _sha256(item_version_review_payload(version))
