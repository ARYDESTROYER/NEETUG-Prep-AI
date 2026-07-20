from __future__ import annotations

import json
from collections import Counter
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from curriculum.models import WeightageEvidenceSource, WeightageProfile


def _source_payload(source: WeightageEvidenceSource) -> dict[str, Any]:
    observations = []
    for observation in (
        source.observations.select_related("subject")
        .prefetch_related("subject_memberships__subject")
        .order_by("subject__display_order", "source_subject_label")
    ):
        memberships = [
            {
                "subject_code": membership.subject.code,
                "role": membership.role,
                "receives_numeric_allocation": membership.receives_numeric_allocation,
                "evidence_fingerprint": membership.evidence_fingerprint,
            }
            for membership in observation.subject_memberships.select_related("subject").order_by(
                "role", "subject__display_order"
            )
        ]
        observations.append(
            {
                "subject_code": observation.subject.code,
                "source_subject_label": observation.source_subject_label,
                "subject_scope": observation.subject_scope,
                "estimated_questions": observation.estimated_questions,
                "minimum_questions": observation.minimum_questions,
                "maximum_questions": observation.maximum_questions,
                "confidence": observation.confidence,
                "is_included_in_profile": observation.is_included_in_profile,
                "notes": observation.notes,
                "evidence_fingerprint": observation.evidence_fingerprint,
                "group_member_subject_codes": [
                    membership["subject_code"] for membership in memberships
                ],
                "group_memberships": memberships,
            }
        )
    artifact = getattr(source, "retrieved_artifact", None)
    artifact_payload = (
        {
            "retrieved_on": artifact.retrieved_on.isoformat(),
            "artifact_sha256": artifact.artifact_sha256 or None,
            "artifact_byte_size": artifact.artifact_byte_size,
            "artifact_locator": artifact.artifact_locator or None,
            "artifact_referrer_url": artifact.artifact_referrer_url,
            "digest_unavailable_reason": artifact.digest_unavailable_reason or None,
            "has_verified_digest": artifact.has_verified_digest,
            "evidence_fingerprint": artifact.evidence_fingerprint,
        }
        if artifact is not None
        else None
    )
    return {
        "source_key": source.source_key,
        "version": source.version,
        "source_title": source.source_title,
        "source_url": source.source_url,
        "source_published_on": (
            source.source_published_on.isoformat() if source.source_published_on else None
        ),
        "accessed_on": source.accessed_on.isoformat(),
        "observation_year_start": source.observation_year_start,
        "observation_year_end": source.observation_year_end,
        "methodology": source.methodology,
        "declared_question_total": source.declared_question_total,
        "target_question_total": source.profile.blueprint.total_questions,
        "claim_scope": source.claim_scope,
        "provenance_tier": source.provenance_tier,
        "is_official_source": source.is_official_source,
        "confidence": source.confidence,
        "use_status": source.use_status,
        "is_blueprint_total_compatible": source.is_blueprint_total_compatible,
        "can_inform_planning": source.can_inform_planning,
        "exclusion_reason": source.exclusion_reason,
        "reviewer": source.reviewer,
        "notes": source.notes,
        "evidence_fingerprint": source.evidence_fingerprint,
        "retrieved_artifact": artifact_payload,
        "observation_count": len(observations),
        "group_membership_count": sum(
            len(observation["group_memberships"]) for observation in observations
        ),
        "observations": observations,
    }


class Command(BaseCommand):
    help = "Report the normalized, append-only NEET-PG weightage evidence ledger."

    def add_arguments(self, parser):
        parser.add_argument(
            "--profile-code",
            default="neet-pg-2026-editorial-allocation-v1",
            help="Current WeightageProfile code to report.",
        )
        parser.add_argument(
            "--format",
            choices=("human", "json"),
            default="human",
            help="Output format.",
        )

    def handle(self, *args, **options):
        try:
            profile = WeightageProfile.objects.select_related(
                "blueprint__exam_cycle__exam_family"
            ).get(code=options["profile_code"], is_current=True)
        except WeightageProfile.DoesNotExist as exc:
            raise CommandError(
                f"Current weightage profile {options['profile_code']!r} does not exist."
            ) from exc
        except WeightageProfile.MultipleObjectsReturned as exc:
            raise CommandError(
                f"Profile code {options['profile_code']!r} is ambiguous across blueprints."
            ) from exc

        sources = list(
            profile.evidence_sources.select_related("profile__blueprint")
            .select_related("retrieved_artifact")
            .prefetch_related(
                "observations__subject",
                "observations__subject_memberships__subject",
            )
            .order_by("source_key", "version")
        )
        status_counts = Counter(source.use_status for source in sources)
        source_payloads = [_source_payload(source) for source in sources]
        observation_count = sum(source["observation_count"] for source in source_payloads)
        included_observation_count = sum(
            observation["is_included_in_profile"]
            for source in source_payloads
            for observation in source["observations"]
        )
        artifact_receipt_count = sum(
            source["retrieved_artifact"] is not None for source in source_payloads
        )
        verified_artifact_count = sum(
            bool(source["retrieved_artifact"])
            and source["retrieved_artifact"]["has_verified_digest"]
            for source in source_payloads
        )
        grouped_membership_count = sum(
            source["group_membership_count"] for source in source_payloads
        )
        summary: dict[str, Any] = {
            "source_count": len(sources),
            "observation_count": observation_count,
            "planning_eligible_source_count": sum(source.can_inform_planning for source in sources),
            "included_observation_count": included_observation_count,
            "artifact_receipt_count": artifact_receipt_count,
            "verified_artifact_count": verified_artifact_count,
            "artifact_digest_unavailable_count": artifact_receipt_count - verified_artifact_count,
            "grouped_membership_count": grouped_membership_count,
            "official_format_only_source_count": sum(
                source.is_official_source
                and source.claim_scope == WeightageEvidenceSource.ClaimScope.FORMAT_ONLY
                for source in sources
            ),
            "excluded_incompatible_total_source_count": status_counts[
                WeightageEvidenceSource.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL
            ],
            "use_status_counts": dict(sorted(status_counts.items())),
        }
        payload: dict[str, Any] = {
            "profile": {
                "code": profile.code,
                "version": profile.version,
                "name": profile.name,
                "provenance": profile.provenance,
                "is_official": profile.is_official,
                "confidence": profile.confidence,
                "disclaimer": profile.disclaimer,
                "blueprint_code": profile.blueprint.code,
                "target_question_total": profile.blueprint.total_questions,
            },
            "summary": summary,
            "sources": source_payloads,
        }

        if options["format"] == "json":
            self.stdout.write(json.dumps(payload, indent=2, sort_keys=True))
            return

        self.stdout.write(
            f"Profile: {profile.name} ({profile.code} v{profile.version})\n"
            f"Target: {profile.blueprint.total_questions} questions; official={profile.is_official}\n"
            f"Sources: {summary['source_count']}; observations: {summary['observation_count']}\n"
            f"Planning-eligible sources: {summary['planning_eligible_source_count']}; "
            f"included observations: {summary['included_observation_count']}\n"
            f"Artifact receipts: {summary['artifact_receipt_count']}; verified digests: "
            f"{summary['verified_artifact_count']}; grouped memberships: "
            f"{summary['grouped_membership_count']}\n"
            f"Format-only official sources: {summary['official_format_only_source_count']}; "
            "incompatible-total exclusions: "
            f"{summary['excluded_incompatible_total_source_count']}"
        )
        for source in source_payloads:
            self.stdout.write(
                f"- {source['source_key']} v{source['version']}: "
                f"{source['use_status']}; declared={source['declared_question_total']}; "
                f"observations={source['observation_count']}; "
                f"grouped_memberships={source['group_membership_count']}; "
                f"official={source['is_official_source']}"
            )
