from __future__ import annotations

from collections.abc import Collection, Mapping
from enum import StrEnum
from typing import Any


class SelectionReason(StrEnum):
    """Stable, learner-visible reason codes frozen onto each assembled form item."""

    DIAGNOSTIC_BREADTH = "DIAGNOSTIC_BREADTH"
    MISTAKE_RETEST = "MISTAKE_RETEST"
    WEAK_CONCEPT_RETEST = "WEAK_CONCEPT_RETEST"
    GUIDED_REMEDIATION = "GUIDED_REMEDIATION"
    WEAK_SUBJECT_FOCUS = "WEAK_SUBJECT_FOCUS"
    DEPRIORITIZED_CONCEPT_SENTINEL = "DEPRIORITIZED_CONCEPT_SENTINEL"
    SENTINEL_COVERAGE = "SENTINEL_COVERAGE"
    WEAK_SUBJECT_CHECK = "WEAK_SUBJECT_CHECK"
    ROUTINE_STRENGTH_CHECK = "ROUTINE_STRENGTH_CHECK"
    RELATED_DOMAIN_TRANSFER = "RELATED_DOMAIN_TRANSFER"
    WEAK_SUBJECT_TRANSFER = "WEAK_SUBJECT_TRANSFER"
    SURPRISE_COVERAGE = "SURPRISE_COVERAGE"
    SPACED_CATALOG_REVISIT = "SPACED_CATALOG_REVISIT"
    FULL_MOCK_BLUEPRINT = "FULL_MOCK_BLUEPRINT"
    ASSESSMENT_BLUEPRINT = "ASSESSMENT_BLUEPRINT"


class LearnerSourceKind(StrEnum):
    """Conservative source labels; none of these assert an official/PYQ claim."""

    ORIGINAL_MOCK = "ORIGINAL_MOCK"
    LICENSED_SOURCE = "LICENSED_SOURCE"
    OPEN_LICENSED_SOURCE = "OPEN_LICENSED_SOURCE"
    PUBLIC_DOMAIN_SOURCE = "PUBLIC_DOMAIN_SOURCE"
    REVIEWED_SOURCE = "REVIEWED_SOURCE"


SELECTION_REASON_LABELS: dict[SelectionReason, str] = {
    SelectionReason.DIAGNOSTIC_BREADTH: "Diagnostic breadth check",
    SelectionReason.MISTAKE_RETEST: "Mistake retest",
    SelectionReason.WEAK_CONCEPT_RETEST: "Weak concept check",
    SelectionReason.GUIDED_REMEDIATION: "Guided weak-topic practice",
    SelectionReason.WEAK_SUBJECT_FOCUS: "Weak subject focus",
    SelectionReason.DEPRIORITIZED_CONCEPT_SENTINEL: "Deprioritized concept sentinel",
    SelectionReason.SENTINEL_COVERAGE: "Broad coverage sentinel",
    SelectionReason.WEAK_SUBJECT_CHECK: "Weak subject follow-up",
    SelectionReason.ROUTINE_STRENGTH_CHECK: "Routine subject strength check",
    SelectionReason.RELATED_DOMAIN_TRANSFER: "Related-domain transfer check",
    SelectionReason.WEAK_SUBJECT_TRANSFER: "Weak-subject transfer check",
    SelectionReason.SURPRISE_COVERAGE: "Mixed surprise coverage",
    SelectionReason.SPACED_CATALOG_REVISIT: "Spaced catalogue revisit",
    SelectionReason.FULL_MOCK_BLUEPRINT: "Full-mock blueprint coverage",
    SelectionReason.ASSESSMENT_BLUEPRINT: "Assessment blueprint coverage",
}

SOURCE_KIND_LABELS: dict[LearnerSourceKind, str] = {
    LearnerSourceKind.ORIGINAL_MOCK: "Original mock question",
    LearnerSourceKind.LICENSED_SOURCE: "Licensed question source",
    LearnerSourceKind.OPEN_LICENSED_SOURCE: "Openly licensed source",
    LearnerSourceKind.PUBLIC_DOMAIN_SOURCE: "Public-domain source",
    LearnerSourceKind.REVIEWED_SOURCE: "Reviewed question source",
}

PROVENANCE_TO_SOURCE_KIND: dict[str, LearnerSourceKind] = {
    "ORIGINAL": LearnerSourceKind.ORIGINAL_MOCK,
    "LICENSED": LearnerSourceKind.LICENSED_SOURCE,
    "OPEN_LICENSE": LearnerSourceKind.OPEN_LICENSED_SOURCE,
    "PUBLIC_DOMAIN": LearnerSourceKind.PUBLIC_DOMAIN_SOURCE,
}


def _bounded_text(value: Any, *, maximum: int, fallback: str = "") -> str:
    if not isinstance(value, str):
        return fallback
    normalized = " ".join(value.split()).strip()
    return normalized[:maximum] or fallback


def _selection_reason(
    *,
    mode: str,
    subject_id: str,
    concept_id: str,
    weak_subject_ids: Collection[str],
    target_concept_ids: Collection[str],
    feature_snapshot: Mapping[str, Any],
    curation: Mapping[str, Any] | None = None,
) -> SelectionReason:
    tier = str((curation or {}).get("tier", ""))
    if tier == "SPACED_CATALOG_REVISIT":
        return SelectionReason.SPACED_CATALOG_REVISIT
    if tier == "RELATED_DOMAIN_TRANSFER":
        return SelectionReason.RELATED_DOMAIN_TRANSFER
    if tier == "WEAK_SUBJECT_TRANSFER":
        return SelectionReason.WEAK_SUBJECT_TRANSFER
    if tier == "MIXED_SENTINEL_SURPRISE":
        return SelectionReason.SURPRISE_COVERAGE
    if bool(feature_snapshot.get("mistake_retest")) and concept_id in target_concept_ids:
        return SelectionReason.MISTAKE_RETEST
    if mode == "PATHFINDER":
        return SelectionReason.DIAGNOSTIC_BREADTH
    if mode == "FULL_MOCK":
        return SelectionReason.FULL_MOCK_BLUEPRINT
    if mode == "TARGETED":
        if not weak_subject_ids:
            return SelectionReason.ASSESSMENT_BLUEPRINT
        if (
            bool(feature_snapshot.get("deprioritized_sentinel"))
            and concept_id in target_concept_ids
        ):
            return SelectionReason.DEPRIORITIZED_CONCEPT_SENTINEL
        if bool(feature_snapshot.get("assisted")) and subject_id in weak_subject_ids:
            return SelectionReason.GUIDED_REMEDIATION
        if concept_id in target_concept_ids:
            return SelectionReason.WEAK_CONCEPT_RETEST
        if subject_id in weak_subject_ids:
            return SelectionReason.WEAK_SUBJECT_FOCUS
        return SelectionReason.SENTINEL_COVERAGE
    if mode == "MIXED":
        if subject_id in weak_subject_ids:
            return SelectionReason.WEAK_SUBJECT_CHECK
        return SelectionReason.ROUTINE_STRENGTH_CHECK
    return SelectionReason.ASSESSMENT_BLUEPRINT


def _reason_detail(
    reason: SelectionReason,
    *,
    subject_name: str,
    concept_name: str,
    weakness_focused: bool = False,
) -> str:
    subject = subject_name or "this subject"
    concept = concept_name or "this concept"
    revisit_detail = (
        f"This older {concept} item is being revisited because fresh weakness-focused and "
        "transfer questions were insufficient to fill the assessment; immediate repeats are "
        "avoided when possible."
        if weakness_focused
        else f"This older {concept} item is being revisited because no fresh eligible question "
        "was available to fill this assessment slot; immediate repeats are avoided when possible."
    )
    details = {
        SelectionReason.DIAGNOSTIC_BREADTH: (
            f"Included to sample {subject} fundamentals for the initial baseline. "
            "One item alone is never treated as mastery."
        ),
        SelectionReason.MISTAKE_RETEST: (
            f"A fresh {concept} item checks whether the earlier error has resolved without "
            "repeating the same question."
        ),
        SelectionReason.WEAK_CONCEPT_RETEST: (
            f"Selected to measure {concept}, a current focus within {subject}."
        ),
        SelectionReason.GUIDED_REMEDIATION: (
            f"Selected for guided practice in {subject}; assisted work stays separate from "
            "independent mastery evidence."
        ),
        SelectionReason.WEAK_SUBJECT_FOCUS: (
            f"Selected because current independent evidence makes {subject} a priority area."
        ),
        SelectionReason.DEPRIORITIZED_CONCEPT_SENTINEL: (
            f"A small fresh check monitors {concept} after intensive work was deprioritized; "
            "it can trigger restoration without returning the topic to the daily focus by default."
        ),
        SelectionReason.SENTINEL_COVERAGE: (
            f"Included outside the current weak-subject focus so {subject} still receives "
            "broad monitoring while study time concentrates elsewhere."
        ),
        SelectionReason.WEAK_SUBJECT_CHECK: (
            f"Included to recheck a currently weak area in {subject} while this mixed test "
            "preserves broad coverage."
        ),
        SelectionReason.ROUTINE_STRENGTH_CHECK: (
            f"A routine {subject} check broadens evidence beyond the current weak-topic focus "
            "without assuming that unmeasured material is already strong."
        ),
        SelectionReason.RELATED_DOMAIN_TRANSFER: (
            f"Included to test whether learning around the current weakness transfers to a "
            f"different concept in the same {subject} domain."
        ),
        SelectionReason.WEAK_SUBJECT_TRANSFER: (
            f"Included from another concept in {subject} to distinguish a narrow misconception "
            "from a broader subject-level gap."
        ),
        SelectionReason.SURPRISE_COVERAGE: (
            f"Included as mixed surprise coverage in {subject} so the focused plan does not "
            "hide emerging gaps elsewhere."
        ),
        SelectionReason.SPACED_CATALOG_REVISIT: revisit_detail,
        SelectionReason.FULL_MOCK_BLUEPRINT: (
            f"Included to preserve the frozen practice-mock blueprint and its {subject} coverage; "
            "one item does not prove mastery."
        ),
        SelectionReason.ASSESSMENT_BLUEPRINT: (
            "Included to satisfy this assessment's frozen coverage blueprint."
        ),
    }
    return details[reason]


def build_selection_rationale_snapshot(
    *,
    mode: str,
    subject_id: str,
    subject_name: str,
    concept_id: str,
    concept_name: str,
    weak_subject_ids: Collection[str],
    target_concept_ids: Collection[str],
    feature_snapshot: Mapping[str, Any],
    weightage: Mapping[str, Any] | None,
    curation: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    weakness_focused = bool(weak_subject_ids or target_concept_ids)
    reason = _selection_reason(
        mode=mode,
        subject_id=subject_id,
        concept_id=concept_id,
        weak_subject_ids=weak_subject_ids,
        target_concept_ids=target_concept_ids,
        feature_snapshot=feature_snapshot,
        curation=curation,
    )
    return {
        "code": reason.value,
        "label": SELECTION_REASON_LABELS[reason],
        "detail": _reason_detail(
            reason,
            subject_name=subject_name,
            concept_name=concept_name,
            weakness_focused=weakness_focused,
        ),
        "weakness_focused": weakness_focused,
        "subject": {"id": subject_id, "name": subject_name},
        "concept": {"id": concept_id, "name": concept_name},
        "weightage": dict(weightage) if weightage is not None else None,
    }


def build_source_snapshot(
    *,
    provenance: str,
    title: str,
    publisher: str,
    publication_year: int | None,
) -> dict[str, Any]:
    kind = PROVENANCE_TO_SOURCE_KIND.get(provenance, LearnerSourceKind.REVIEWED_SOURCE)
    return {
        "kind": kind.value,
        "label": SOURCE_KIND_LABELS[kind],
        "title": _bounded_text(title, maximum=500, fallback="Reviewed source record"),
        "publisher": _bounded_text(publisher, maximum=255) or None,
        "publication_year": publication_year,
        # The current content model has no separately reviewed official-exam-release gate.
        # Stay conservative even when a source happens to be a government publication.
        "official_exam_question": False,
    }


def _safe_named_target(value: Any) -> dict[str, str] | None:
    if not isinstance(value, Mapping):
        return None
    identifier = _bounded_text(value.get("id"), maximum=64)
    name = _bounded_text(value.get("name"), maximum=240)
    if not identifier or not name:
        return None
    return {"id": identifier, "name": name}


def _safe_weightage(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, Mapping):
        return None
    expected = value.get("expected_questions")
    total = value.get("total_questions")
    if not isinstance(expected, int) or not isinstance(total, int) or expected < 1 or total < 1:
        return None
    is_official = value.get("is_official") is True
    provenance = _bounded_text(value.get("provenance"), maximum=16, fallback="INTERNAL")
    # Never allow a malformed snapshot to imply official provenance.
    if is_official and provenance != "OFFICIAL":
        is_official = False
    return {
        "profile_name": _bounded_text(value.get("profile_name"), maximum=240),
        "expected_questions": expected,
        "total_questions": total,
        "provenance": provenance,
        "is_official": is_official,
        "confidence": _bounded_text(value.get("confidence"), maximum=16),
        "entry_confidence": _bounded_text(value.get("entry_confidence"), maximum=16),
        "basis_label": _bounded_text(
            value.get("basis_label"),
            maximum=180,
            fallback=(
                "Official published allocation"
                if is_official
                else "Editorial estimate, not an official NBEMS allocation"
            ),
        ),
        "disclaimer": _bounded_text(value.get("disclaimer"), maximum=500),
    }


def learner_selection_rationale(
    form_item: Any,
    *,
    include_details: bool = False,
) -> dict[str, Any]:
    metadata = (
        form_item.selection_metadata if isinstance(form_item.selection_metadata, dict) else {}
    )
    snapshot = metadata.get("selection_rationale")
    if not isinstance(snapshot, Mapping):
        snapshot = {}
    try:
        reason = SelectionReason(str(snapshot.get("code", "")))
    except ValueError:
        reason = SelectionReason.ASSESSMENT_BLUEPRINT
    subject = _safe_named_target(snapshot.get("subject"))
    concept = _safe_named_target(snapshot.get("concept")) if include_details else None
    detail = _bounded_text(snapshot.get("detail"), maximum=800) if include_details else ""
    if not detail:
        detail = _reason_detail(
            reason,
            subject_name=subject["name"] if subject else "",
            concept_name=concept["name"] if include_details and concept else "",
            weakness_focused=snapshot.get("weakness_focused") is True,
        )
    return {
        "code": reason.value,
        "label": SELECTION_REASON_LABELS[reason],
        "detail": detail,
        "subject": subject,
        "concept": concept,
        "weightage": _safe_weightage(snapshot.get("weightage")),
    }


def learner_source_display(form_item: Any, *, include_details: bool = False) -> dict[str, Any]:
    metadata = (
        form_item.selection_metadata if isinstance(form_item.selection_metadata, dict) else {}
    )
    snapshot = metadata.get("source_snapshot")
    if not isinstance(snapshot, Mapping):
        snapshot = {}
    try:
        kind = LearnerSourceKind(str(snapshot.get("kind", "")))
    except ValueError:
        kind = PROVENANCE_TO_SOURCE_KIND.get(
            str(form_item.item_version.source.provenance),
            LearnerSourceKind.REVIEWED_SOURCE,
        )
    source = form_item.item_version.source
    display: dict[str, Any] = {
        "kind": kind.value,
        "label": SOURCE_KIND_LABELS[kind],
        "official_exam_question": False,
    }
    if include_details:
        display.update(
            {
                "title": _bounded_text(
                    snapshot.get("title"),
                    maximum=500,
                    fallback=_bounded_text(
                        source.title,
                        maximum=500,
                        fallback="Reviewed source record",
                    ),
                ),
                "publisher": _bounded_text(
                    snapshot.get("publisher"),
                    maximum=255,
                    fallback=_bounded_text(source.publisher, maximum=255),
                )
                or None,
                "publication_year": (
                    snapshot.get("publication_year")
                    if isinstance(snapshot.get("publication_year"), int)
                    else source.publication_year
                ),
                "citation": _bounded_text(
                    form_item.item_version.source_citation,
                    maximum=2_000,
                ),
                "url": source.url or None,
            }
        )
    return display
