from __future__ import annotations

from datetime import date
from typing import Any

from django.core.management.base import CommandError
from django.db import transaction

from curriculum.models import (
    Subject,
    WeightageEvidenceArtifact,
    WeightageEvidenceGroupMembership,
    WeightageEvidenceObservation,
    WeightageEvidenceSource,
    WeightageProfile,
)

ACCESSED_ON = date(2026, 7, 13)
REVIEWER = "system-research-import-v1"
EXPECTED_MANIFEST_TARGET = (
    "neet-pg",
    1,
    "neet-pg-2026",
    1,
    "neet-pg-2026-official",
    1,
    "neet-pg-2026-editorial-allocation-v1",
    1,
)


def _observation(
    subject_code: str,
    source_subject_label: str,
    *,
    estimated_questions: int | None = None,
    minimum_questions: int | None = None,
    maximum_questions: int | None = None,
    subject_scope: str = WeightageEvidenceObservation.SubjectScope.EXACT_SUBJECT,
    group_member_codes: tuple[str, ...] = (),
    notes: str = "",
) -> dict[str, Any]:
    return {
        "subject_code": subject_code,
        "source_subject_label": source_subject_label,
        "subject_scope": subject_scope,
        "group_member_codes": group_member_codes,
        "estimated_questions": estimated_questions,
        "minimum_questions": minimum_questions,
        "maximum_questions": maximum_questions,
        "confidence": WeightageEvidenceSource.Confidence.LOW,
        "is_included_in_profile": False,
        "reviewer": REVIEWER,
        "notes": notes,
    }


GROUPED = WeightageEvidenceObservation.SubjectScope.GROUPED_SUBJECTS
OVERLAPPING = WeightageEvidenceObservation.SubjectScope.OVERLAPPING_CATEGORY


SOURCE_SPECS: tuple[dict[str, Any], ...] = (
    {
        "source_key": "nbems-neet-pg-2026-bulletin-format",
        "version": 1,
        "source_title": "NBEMS NEET-PG 2026 Information Bulletin v2.1",
        "source_url": "https://natboard.edu.in/viewnbeexam?exam=neetpg",
        "source_published_on": date(2026, 7, 1),
        "accessed_on": ACCESSED_ON,
        "observation_year_start": 2026,
        "observation_year_end": 2026,
        "methodology": (
            "Primary-source transcription of the current exam format only. The bulletin "
            "specifies 180 questions but publishes no subject-wise allocation."
        ),
        "declared_question_total": 180,
        "claim_scope": WeightageEvidenceSource.ClaimScope.FORMAT_ONLY,
        "provenance_tier": WeightageEvidenceSource.ProvenanceTier.OFFICIAL_CURRENT,
        "is_official_source": True,
        "confidence": WeightageEvidenceSource.Confidence.HIGH,
        "use_status": WeightageEvidenceSource.UseStatus.FORMAT_ONLY,
        "exclusion_reason": "",
        "reviewer": REVIEWER,
        "notes": (
            "Authoritative for the 2026 format baseline, not evidence of subject weightage. "
            "No subject observation may be attached to this source version."
        ),
        "observations": (),
    },
    {
        "source_key": "nbe-neet-pg-2017-official-distribution",
        "version": 1,
        "source_title": "NBE NEET-PG 2017 Information Bulletin",
        "source_url": ("https://nbe.edu.in/neetpg/pdf/NEET-PG%202017%2024-09-2016-Final-min.pdf"),
        "source_published_on": date(2016, 9, 24),
        "accessed_on": ACCESSED_ON,
        "observation_year_start": 2017,
        "observation_year_end": 2017,
        "methodology": (
            "Direct transcription of the official 2017 provisional specialty table. Grouped "
            "specialties remain grouped and are not split into invented component estimates."
        ),
        "declared_question_total": 300,
        "claim_scope": WeightageEvidenceSource.ClaimScope.SUBJECT_WEIGHTAGE,
        "provenance_tier": WeightageEvidenceSource.ProvenanceTier.OFFICIAL_HISTORICAL,
        "is_official_source": True,
        "confidence": WeightageEvidenceSource.Confidence.HIGH,
        "use_status": WeightageEvidenceSource.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL,
        "exclusion_reason": (
            "Official but obsolete: the 2017 table belongs to a 300-question, no-negative-"
            "marking format and cannot be applied to the 180-question 2026 blueprint."
        ),
        "reviewer": REVIEWER,
        "notes": (
            "Historical official evidence is retained to explain the origin of many stale "
            "secondary tables; it contributes zero planning weight for 2026."
        ),
        "observations": (
            _observation("anatomy", "ANATOMY", estimated_questions=15),
            _observation("physiology", "PHYSIOLOGY", estimated_questions=15),
            _observation("biochemistry", "BIOCHEMISTRY", estimated_questions=15),
            _observation("pharmacology", "PHARMACOLOGY", estimated_questions=20),
            _observation("microbiology", "MICROBIOLOGY", estimated_questions=20),
            _observation("pathology", "PATHOLOGY", estimated_questions=25),
            _observation("forensic-medicine", "FORENSIC MEDICINE", estimated_questions=10),
            _observation(
                "community-medicine",
                "SOCIAL AND PREVENTIVE MEDICINE",
                estimated_questions=25,
            ),
            _observation(
                "general-medicine",
                "MEDICINE, DERMATOLOGY AND VENEREOLOGY",
                estimated_questions=37,
                subject_scope=GROUPED,
                group_member_codes=("general-medicine", "dermatology"),
                notes="Grouped official row; not a General Medicine-only estimate.",
            ),
            _observation(
                "general-surgery",
                "SURGERY, ENT, ORTHOPEDICS & ANESTHESIA",
                estimated_questions=46,
                subject_scope=GROUPED,
                group_member_codes=(
                    "general-surgery",
                    "ent",
                    "orthopedics",
                    "anaesthesiology",
                ),
                notes="Grouped official row; component-subject values are unavailable.",
            ),
            _observation(
                "radiodiagnosis",
                "RADIODIAGNOSIS AND RADIOTHERAPY",
                estimated_questions=12,
                subject_scope=GROUPED,
                group_member_codes=("radiodiagnosis",),
                notes="The source gives 12 as 6+6; radiotherapy is outside the local subject.",
            ),
            _observation(
                "obstetrics-gynaecology",
                "OBSTETRICS & GYNAECOLOGY",
                estimated_questions=25,
            ),
            _observation("pediatrics", "PAEDIATRICS", estimated_questions=15),
            _observation("ophthalmology", "OPHTHALMOLOGY", estimated_questions=10),
            _observation("psychiatry", "PSYCHIATRY", estimated_questions=10),
        ),
    },
    {
        "source_key": "prepladder-neet-pg-2026-weightage",
        "version": 1,
        "source_title": "PrepLadder: NEET PG Exam Pattern 2026",
        "source_url": (
            "https://www.prepladder.com/neet-pg-study-material/exam-pattern/"
            "neet-pg-marks-distribution-latest-exam-pattern"
        ),
        "source_published_on": date(2025, 8, 25),
        "accessed_on": ACCESSED_ON,
        "observation_year_start": None,
        "observation_year_end": None,
        "methodology": (
            "Publisher-described approximate ranges based on recent exam trends. The page does "
            "not disclose a reproducible sample, coding rules, or uncertainty calculation."
        ),
        "declared_question_total": 200,
        "claim_scope": WeightageEvidenceSource.ClaimScope.SUBJECT_WEIGHTAGE,
        "provenance_tier": WeightageEvidenceSource.ProvenanceTier.SECONDARY_PUBLISHER,
        "is_official_source": False,
        "confidence": WeightageEvidenceSource.Confidence.LOW,
        "use_status": WeightageEvidenceSource.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL,
        "exclusion_reason": (
            "The page applies a 200-question baseline and contains overlapping grouped and "
            "standalone allied-subject rows, so it is incompatible with the 2026 total."
        ),
        "reviewer": REVIEWER,
        "notes": (
            "Secondary preparation guidance only. Values are stored for audit and are never "
            "presented as NBEMS allocations."
        ),
        "observations": (
            _observation("anatomy", "Anatomy", minimum_questions=15, maximum_questions=17),
            _observation("physiology", "Physiology", minimum_questions=15, maximum_questions=17),
            _observation(
                "biochemistry", "Biochemistry", minimum_questions=12, maximum_questions=15
            ),
            _observation("pathology", "Pathology", estimated_questions=25),
            _observation("pharmacology", "Pharmacology", estimated_questions=20),
            _observation("microbiology", "Microbiology", estimated_questions=20),
            _observation("forensic-medicine", "Forensic Medicine", estimated_questions=10),
            _observation(
                "community-medicine", "Social & Preventive Medicine", estimated_questions=25
            ),
            _observation(
                "general-medicine",
                "General Medicine (including Dermatology & Psychiatry)",
                minimum_questions=45,
                maximum_questions=50,
                subject_scope=GROUPED,
                group_member_codes=("general-medicine", "dermatology", "psychiatry"),
            ),
            _observation(
                "general-surgery",
                "General Surgery (including Orthopedics & Anesthesia)",
                estimated_questions=45,
                subject_scope=GROUPED,
                group_member_codes=(
                    "general-surgery",
                    "orthopedics",
                    "anaesthesiology",
                ),
            ),
            _observation("pediatrics", "Pediatrics", estimated_questions=15),
            _observation(
                "obstetrics-gynaecology",
                "Obstetrics & Gynecology",
                minimum_questions=30,
                maximum_questions=35,
            ),
            _observation("ent", "ENT", estimated_questions=10),
            _observation("ophthalmology", "Ophthalmology", estimated_questions=10),
            _observation("radiodiagnosis", "Radiology", minimum_questions=12, maximum_questions=15),
            _observation(
                "orthopedics",
                "Orthopedics",
                estimated_questions=10,
                subject_scope=OVERLAPPING,
                notes="Also included inside the source's grouped General Surgery row.",
            ),
            _observation(
                "dermatology",
                "Dermatology",
                minimum_questions=8,
                maximum_questions=10,
                subject_scope=OVERLAPPING,
                notes="Also included inside the source's grouped General Medicine row.",
            ),
            _observation(
                "psychiatry",
                "Psychiatry",
                minimum_questions=8,
                maximum_questions=10,
                subject_scope=OVERLAPPING,
                notes="Also included inside the source's grouped General Medicine row.",
            ),
            _observation(
                "anaesthesiology",
                "Anesthesia",
                minimum_questions=8,
                maximum_questions=10,
                subject_scope=OVERLAPPING,
                notes="Also included inside the source's grouped General Surgery row.",
            ),
        ),
    },
    {
        "source_key": "pw-neet-pg-2026-subject-weightage",
        "version": 1,
        "source_title": "PW: NEET PG Subject Wise Weightage 2026",
        "source_url": ("https://www.pw.live/neet-pg/exams/neet-pg-subject-wise-weightage-2026"),
        "source_published_on": date(2026, 5, 14),
        "accessed_on": ACCESSED_ON,
        "observation_year_start": None,
        "observation_year_end": None,
        "methodology": (
            "Secondary publisher table labelled for 2026 without a disclosed sampling or coding "
            "method. The displayed rows sum to the historical 300-question structure."
        ),
        "declared_question_total": 300,
        "claim_scope": WeightageEvidenceSource.ClaimScope.SUBJECT_WEIGHTAGE,
        "provenance_tier": WeightageEvidenceSource.ProvenanceTier.SECONDARY_PUBLISHER,
        "is_official_source": False,
        "confidence": WeightageEvidenceSource.Confidence.LOW,
        "use_status": WeightageEvidenceSource.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL,
        "exclusion_reason": (
            "The allocation totals 300 questions and is structurally incompatible with the "
            "current official 180-question blueprint."
        ),
        "reviewer": REVIEWER,
        "notes": "Stored as secondary historical-pattern evidence only.",
        "observations": (
            _observation("anatomy", "Anatomy", estimated_questions=17),
            _observation("physiology", "Physiology", estimated_questions=17),
            _observation("biochemistry", "Biochemistry", estimated_questions=16),
            _observation("pathology", "Clinical Pathology", estimated_questions=25),
            _observation("pharmacology", "Pharmacology", estimated_questions=20),
            _observation("microbiology", "Microbiology", estimated_questions=20),
            _observation("forensic-medicine", "Forensic Medicine", estimated_questions=10),
            _observation(
                "community-medicine", "Social and Preventive Medicine", estimated_questions=25
            ),
            _observation(
                "general-medicine",
                "General Medicine Including Dermatology, Venerology, and Psychiatry",
                estimated_questions=45,
                subject_scope=GROUPED,
                group_member_codes=("general-medicine", "dermatology", "psychiatry"),
            ),
            _observation(
                "general-surgery",
                "General Surgery Including Orthopedics, Anesthesia and Radiodiagnosis",
                estimated_questions=45,
                subject_scope=GROUPED,
                group_member_codes=(
                    "general-surgery",
                    "orthopedics",
                    "anaesthesiology",
                    "radiodiagnosis",
                ),
            ),
            _observation(
                "obstetrics-gynaecology", "Obstetrics and Gynecology", estimated_questions=30
            ),
            _observation("pediatrics", "Pediatrics", estimated_questions=10),
            _observation("ent", "ENT", estimated_questions=10),
            _observation("ophthalmology", "Ophthalmology", estimated_questions=10),
        ),
    },
    {
        "source_key": "diginerve-neet-pg-subject-wise-weightage",
        "version": 1,
        "source_title": "DigiNerve: NEET PG Subject Wise Weightage",
        "source_url": "https://www.diginerve.com/blogs/neet-pg-subject-wise-weightage/",
        "source_published_on": date(2025, 11, 27),
        "accessed_on": ACCESSED_ON,
        "observation_year_start": None,
        "observation_year_end": None,
        "methodology": (
            "Secondary publisher table without a disclosed sample, coding protocol, or "
            "uncertainty calculation. Its 14 displayed rows sum to 300 questions even though "
            "the surrounding page describes a 200-question format."
        ),
        "declared_question_total": 300,
        "claim_scope": WeightageEvidenceSource.ClaimScope.SUBJECT_WEIGHTAGE,
        "provenance_tier": WeightageEvidenceSource.ProvenanceTier.SECONDARY_PUBLISHER,
        "is_official_source": False,
        "confidence": WeightageEvidenceSource.Confidence.LOW,
        "use_status": WeightageEvidenceSource.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL,
        "exclusion_reason": (
            "The displayed allocation totals 300 and is incompatible with both the page's "
            "own 200-question narrative and the official 180-question 2026 blueprint."
        ),
        "reviewer": REVIEWER,
        "notes": (
            "The numeric pattern duplicates other secondary 300-question tables and is not "
            "treated as independent corroboration. Grouped Medicine and Surgery values remain "
            "unsplit, and this source contributes zero planning weight."
        ),
        "observations": (
            _observation("anatomy", "Anatomy", estimated_questions=17),
            _observation("physiology", "Physiology", estimated_questions=17),
            _observation("biochemistry", "Biochemistry", estimated_questions=16),
            _observation("pathology", "Pathology", estimated_questions=25),
            _observation("pharmacology", "Pharmacology", estimated_questions=20),
            _observation("microbiology", "Microbiology", estimated_questions=20),
            _observation("forensic-medicine", "Forensic Medicine", estimated_questions=10),
            _observation(
                "community-medicine",
                "Social and Preventive Medicine",
                estimated_questions=25,
            ),
            _observation(
                "general-medicine",
                "General Medicine Including Dermatology, Venereology, and Psychiatry",
                estimated_questions=45,
                subject_scope=GROUPED,
                group_member_codes=("general-medicine", "dermatology", "psychiatry"),
            ),
            _observation(
                "general-surgery",
                "General Surgery Including Orthopedics, Anesthesia and Radiodiagnosis",
                estimated_questions=45,
                subject_scope=GROUPED,
                group_member_codes=(
                    "general-surgery",
                    "orthopedics",
                    "anaesthesiology",
                    "radiodiagnosis",
                ),
            ),
            _observation(
                "obstetrics-gynaecology",
                "Obstetrics and Gynecology",
                estimated_questions=30,
            ),
            _observation("pediatrics", "Pediatrics", estimated_questions=10),
            _observation("ent", "ENT", estimated_questions=10),
            _observation("ophthalmology", "Ophthalmology", estimated_questions=10),
        ),
    },
    {
        "source_key": "collegedunia-neet-pg-2026-weightage",
        "version": 1,
        "source_title": "Collegedunia: NEET PG Chapter Wise Weightage",
        "source_url": "https://collegedunia.com/exams/neet-pg/chapter-wise-weightage",
        "source_published_on": None,
        "accessed_on": ACCESSED_ON,
        "observation_year_start": 2019,
        "observation_year_end": 2024,
        "methodology": (
            "Secondary expected-value table described as averages from a few past years. The "
            "page also presents recalled/publisher-coded historical tables; no reproducible "
            "classification protocol or uncertainty analysis is supplied."
        ),
        "declared_question_total": 200,
        "claim_scope": WeightageEvidenceSource.ClaimScope.SUBJECT_WEIGHTAGE,
        "provenance_tier": WeightageEvidenceSource.ProvenanceTier.SECONDARY_PUBLISHER,
        "is_official_source": False,
        "confidence": WeightageEvidenceSource.Confidence.LOW,
        "use_status": WeightageEvidenceSource.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL,
        "exclusion_reason": (
            "The expected allocation sums to the superseded 200-question format, not the "
            "official 180-question 2026 blueprint."
        ),
        "reviewer": REVIEWER,
        "notes": (
            "Only aggregate numeric claims are transcribed. No recalled question text or paper "
            "content is copied."
        ),
        "observations": tuple(
            _observation(subject_code, label, estimated_questions=value)
            for subject_code, label, value in (
                ("general-surgery", "Surgery", 23),
                ("general-medicine", "Medicine", 21),
                ("obstetrics-gynaecology", "Obs and Gynae", 19),
                ("community-medicine", "Community Medicine", 15),
                ("pathology", "Pathology", 14),
                ("pharmacology", "Pharmacology", 14),
                ("biochemistry", "Biochemistry", 13),
                ("microbiology", "Microbiology", 12),
                ("forensic-medicine", "FMT", 9),
                ("pediatrics", "Pediatrics", 9),
                ("ophthalmology", "Eye", 8),
                ("anatomy", "Anatomy", 7),
                ("physiology", "Physiology", 7),
                ("ent", "ENT", 7),
                ("orthopedics", "Orthopaedics", 6),
                ("dermatology", "Dermatology", 5),
                ("radiodiagnosis", "Radiology", 4),
                ("anaesthesiology", "Anesthesia", 4),
                ("psychiatry", "Psychiatry", 3),
            )
        ),
    },
    {
        "source_key": "careers360-neet-pg-2026-weightage",
        "version": 1,
        "source_title": "Careers360: NEET PG Exam Pattern 2026",
        "source_url": "https://medicine.careers360.com/articles/neet-pg-exam-pattern",
        "source_published_on": None,
        "accessed_on": ACCESSED_ON,
        "observation_year_start": None,
        "observation_year_end": None,
        "methodology": (
            "Secondary exam-pattern page. Its narrative reports the current 180-question format, "
            "but the displayed subject table reproduces a 300-question grouped allocation."
        ),
        "declared_question_total": 300,
        "claim_scope": WeightageEvidenceSource.ClaimScope.SUBJECT_WEIGHTAGE,
        "provenance_tier": WeightageEvidenceSource.ProvenanceTier.SECONDARY_PUBLISHER,
        "is_official_source": False,
        "confidence": WeightageEvidenceSource.Confidence.LOW,
        "use_status": WeightageEvidenceSource.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL,
        "exclusion_reason": (
            "The subject table totals 300 despite current-format text saying 180, so the table is "
            "internally inconsistent and incompatible with the target blueprint."
        ),
        "reviewer": REVIEWER,
        "notes": "The declared total records the table total, not the contradictory page summary.",
        "observations": (
            _observation("anatomy", "Anatomy", estimated_questions=17),
            _observation("physiology", "Physiology", estimated_questions=17),
            _observation("biochemistry", "Biochemistry", estimated_questions=16),
            _observation("pathology", "Pathology", estimated_questions=25),
            _observation("pharmacology", "Pharmacology", estimated_questions=20),
            _observation("microbiology", "Microbiology", estimated_questions=20),
            _observation("forensic-medicine", "Forensic Medicine", estimated_questions=10),
            _observation(
                "community-medicine", "Social and Preventive Medicine", estimated_questions=25
            ),
            _observation(
                "general-medicine",
                "General Medicine Including Dermatology & Venereology & Psychiatry",
                estimated_questions=45,
                subject_scope=GROUPED,
                group_member_codes=("general-medicine", "dermatology", "psychiatry"),
            ),
            _observation(
                "general-surgery",
                "General Surgery Including Orthopedics, Anaesthesia and Radiodiagnosis",
                estimated_questions=45,
                subject_scope=GROUPED,
                group_member_codes=(
                    "general-surgery",
                    "orthopedics",
                    "anaesthesiology",
                    "radiodiagnosis",
                ),
            ),
            _observation(
                "obstetrics-gynaecology", "Obstetrics and Gynaecology", estimated_questions=30
            ),
            _observation("pediatrics", "Paediatrics", estimated_questions=10),
            _observation("ent", "ENT", estimated_questions=10),
            _observation("ophthalmology", "Ophthalmology", estimated_questions=10),
        ),
    },
    {
        "source_key": "shiksha-neet-pg-2026-weightage",
        "version": 1,
        "source_title": "Shiksha: NEET PG Exam Pattern 2026 (Revised)",
        "source_url": "https://www.shiksha.com/medicine-health-sciences/neet-pg-exam-pattern",
        "source_published_on": date(2026, 7, 2),
        "accessed_on": ACCESSED_ON,
        "observation_year_start": None,
        "observation_year_end": None,
        "methodology": (
            "Secondary table attributed to student feedback and expert suggestions. The page "
            "correctly says NBEMS does not release subject weightage, but its table sums to 200 "
            "and contains implausible grouped-row values."
        ),
        "declared_question_total": 200,
        "claim_scope": WeightageEvidenceSource.ClaimScope.SUBJECT_WEIGHTAGE,
        "provenance_tier": WeightageEvidenceSource.ProvenanceTier.SECONDARY_PUBLISHER,
        "is_official_source": False,
        "confidence": WeightageEvidenceSource.Confidence.LOW,
        "use_status": WeightageEvidenceSource.UseStatus.EXCLUDED_INCOMPATIBLE_TOTAL,
        "exclusion_reason": (
            "The transcribed table totals 200, conflicts with its own current-format narrative, "
            "and cannot be reconciled to the 180-question blueprint."
        ),
        "reviewer": REVIEWER,
        "notes": (
            "Stored exactly as an excluded aggregate claim so future editors can diagnose stale "
            "or misaligned secondary tables rather than silently using them."
        ),
        "observations": (
            _observation("anatomy", "Anatomy", estimated_questions=16),
            _observation("physiology", "Physiology", estimated_questions=16),
            _observation("biochemistry", "Biochemistry", estimated_questions=13),
            _observation("pathology", "Pathology", estimated_questions=17),
            _observation("pharmacology", "Pharmacology", estimated_questions=13),
            _observation("microbiology", "Microbiology", estimated_questions=13),
            _observation("forensic-medicine", "Forensic Medicine", estimated_questions=17),
            _observation(
                "community-medicine", "Social and Preventive Medicine", estimated_questions=5
            ),
            _observation(
                "general-medicine",
                "General Medicine Including Dermatology & Venereology & Psychiatry",
                estimated_questions=30,
                subject_scope=GROUPED,
                group_member_codes=("general-medicine", "dermatology", "psychiatry"),
            ),
            _observation(
                "general-surgery",
                "General Surgery Including Orthopaedics, Anaesthesia and Radiodiagnosis",
                estimated_questions=4,
                subject_scope=GROUPED,
                group_member_codes=(
                    "general-surgery",
                    "orthopedics",
                    "anaesthesiology",
                    "radiodiagnosis",
                ),
            ),
            _observation(
                "obstetrics-gynaecology", "Obstetrics and Gynaecology", estimated_questions=20
            ),
            _observation("pediatrics", "Paediatrics", estimated_questions=3),
            _observation("ent", "ENT", estimated_questions=30),
            _observation("ophthalmology", "Ophthalmology", estimated_questions=3),
        ),
    },
)


def _artifact_spec(source_spec: dict[str, Any]) -> dict[str, Any]:
    source_key = source_spec["source_key"]
    common = {
        "retrieved_on": source_spec["accessed_on"],
        "artifact_referrer_url": source_spec["source_url"],
    }
    if source_key == "nbems-neet-pg-2026-bulletin-format":
        return {
            **common,
            "artifact_sha256": ("dc60d2bb5379f8cde413b02b97254703dd1a79446933575dfea323193b84fa1d"),
            "artifact_byte_size": 7_281_061,
            "artifact_locator": (
                "https://drive.google.com/file/d/1WmFcaFZhEAaRFrBBgTGUENX81cQwQkVT/view"
            ),
            "digest_unavailable_reason": "",
        }
    if source_key == "nbe-neet-pg-2017-official-distribution":
        return {
            **common,
            "artifact_sha256": ("04aa7138b4faf05c9cd917aa49e19c3f83857c4c5fc484c7764a5b0397462321"),
            "artifact_byte_size": 1_214_092,
            "artifact_locator": source_spec["source_url"],
            "digest_unavailable_reason": "",
        }
    return {
        **common,
        "artifact_sha256": "",
        "artifact_byte_size": None,
        "artifact_locator": "",
        "digest_unavailable_reason": (
            "No canonical response bytes were archived and hashed during the metadata review; "
            "this mutable secondary page must be re-retrieved and verified before exact artifact "
            "claims are made."
        ),
    }


def _assert_exact_manifest_target(profile: WeightageProfile) -> None:
    blueprint = profile.blueprint
    cycle = blueprint.exam_cycle
    family = cycle.exam_family
    actual = (
        family.code,
        family.version,
        cycle.code,
        cycle.version,
        blueprint.code,
        blueprint.version,
        profile.code,
        profile.version,
    )
    if actual != EXPECTED_MANIFEST_TARGET:
        raise CommandError(
            "The built-in evidence manifest is bound only to the exact NEET-PG 2026 "
            "family/cycle/blueprint/profile version."
        )
    if not (
        cycle.is_current
        and cycle.is_published
        and blueprint.is_current
        and blueprint.is_published
        and profile.is_current
        and profile.is_published
    ):
        raise CommandError(
            "The built-in evidence manifest requires the exact current, published 2026 target."
        )


def _validated_unsaved_source(
    profile: WeightageProfile,
    spec: dict[str, Any],
) -> WeightageEvidenceSource:
    values = {key: value for key, value in spec.items() if key != "observations"}
    candidate = WeightageEvidenceSource(profile=profile, **values)
    candidate.evidence_fingerprint = candidate.calculate_fingerprint()
    candidate.full_clean(validate_unique=False, validate_constraints=False)
    return candidate


def _append_source(
    profile: WeightageProfile,
    spec: dict[str, Any],
) -> tuple[WeightageEvidenceSource, bool]:
    candidate = _validated_unsaved_source(profile, spec)
    existing = WeightageEvidenceSource.objects.filter(
        profile=profile,
        source_key=candidate.source_key,
        version=candidate.version,
    ).first()
    if existing is not None:
        if (
            existing.evidence_fingerprint != existing.calculate_fingerprint()
            or existing.evidence_fingerprint != candidate.evidence_fingerprint
        ):
            raise CommandError(
                f"Weightage evidence drift for {candidate.source_key} v{candidate.version}; "
                "append a new source version instead of rewriting the ledger."
            )
        return existing, False
    candidate.save()
    return candidate, True


def _append_observation(
    *,
    source: WeightageEvidenceSource,
    subject: Subject,
    spec: dict[str, Any],
) -> tuple[WeightageEvidenceObservation, bool]:
    values = {
        key: value
        for key, value in spec.items()
        if key not in {"subject_code", "group_member_codes"}
    }
    candidate = WeightageEvidenceObservation(source=source, subject=subject, **values)
    candidate.evidence_fingerprint = candidate.calculate_fingerprint()
    candidate.full_clean(validate_unique=False, validate_constraints=False)
    existing = WeightageEvidenceObservation.objects.filter(
        source=source,
        subject=subject,
        source_subject_label=candidate.source_subject_label,
    ).first()
    if existing is not None:
        if (
            existing.evidence_fingerprint != existing.calculate_fingerprint()
            or existing.evidence_fingerprint != candidate.evidence_fingerprint
        ):
            raise CommandError(
                f"Weightage observation drift for {source.source_key} / "
                f"{candidate.source_subject_label}; append a new source version."
            )
        return existing, False
    candidate.save()
    return candidate, True


def _append_artifact(
    *,
    source: WeightageEvidenceSource,
    spec: dict[str, Any],
) -> tuple[WeightageEvidenceArtifact, bool]:
    candidate = WeightageEvidenceArtifact(source=source, **spec)
    candidate.evidence_fingerprint = candidate.calculate_fingerprint()
    candidate.full_clean(validate_unique=False, validate_constraints=False)
    existing = WeightageEvidenceArtifact.objects.filter(source=source).first()
    if existing is not None:
        if (
            existing.evidence_fingerprint != existing.calculate_fingerprint()
            or existing.evidence_fingerprint != candidate.evidence_fingerprint
        ):
            raise CommandError(
                f"Weightage artifact drift for {source.source_key}; append a new source version."
            )
        return existing, False
    candidate.save()
    return candidate, True


def _append_group_membership(
    *,
    observation: WeightageEvidenceObservation,
    subject: Subject,
    role: str,
) -> tuple[WeightageEvidenceGroupMembership, bool]:
    candidate = WeightageEvidenceGroupMembership(
        observation=observation,
        subject=subject,
        role=role,
        receives_numeric_allocation=False,
        notes=(
            "Discoverability membership only; the source reports one grouped value and no "
            "subject-level split is inferred."
        ),
    )
    candidate.evidence_fingerprint = candidate.calculate_fingerprint()
    candidate.full_clean(validate_unique=False, validate_constraints=False)
    existing = WeightageEvidenceGroupMembership.objects.filter(
        observation=observation,
        subject=subject,
    ).first()
    if existing is not None:
        if (
            existing.evidence_fingerprint != existing.calculate_fingerprint()
            or existing.evidence_fingerprint != candidate.evidence_fingerprint
        ):
            raise CommandError(
                f"Grouped-subject membership drift for {observation.source.source_key} / "
                f"{observation.source_subject_label} / {subject.code}; append a new source "
                "version."
            )
        return existing, False
    candidate.save()
    return candidate, True


@transaction.atomic
def seed_weightage_evidence(profile: WeightageProfile) -> dict[str, int]:
    """Append the reviewed metadata manifest idempotently; never scrape or replace history."""

    _assert_exact_manifest_target(profile)
    entries = list(profile.entries.select_related("subject").order_by("subject__display_order"))
    subjects = {entry.subject.code: entry.subject for entry in entries if entry.is_current}
    if len(subjects) != len(entries):
        raise CommandError(
            "The exact target profile has duplicate or non-current subject entries; "
            "evidence seeding stopped."
        )
    stats = {
        "sources_created": 0,
        "sources_existing": 0,
        "observations_created": 0,
        "observations_existing": 0,
        "artifacts_created": 0,
        "artifacts_existing": 0,
        "memberships_created": 0,
        "memberships_existing": 0,
    }
    for source_spec in SOURCE_SPECS:
        source, created = _append_source(profile, source_spec)
        stats["sources_created" if created else "sources_existing"] += 1
        _artifact, artifact_created = _append_artifact(
            source=source,
            spec=_artifact_spec(source_spec),
        )
        stats["artifacts_created" if artifact_created else "artifacts_existing"] += 1
        expected_keys: set[tuple[str, str]] = set()
        for observation_spec in source_spec["observations"]:
            subject_code = observation_spec["subject_code"]
            try:
                subject = subjects[subject_code]
            except KeyError as exc:
                raise CommandError(
                    f"Evidence source {source.source_key} references missing subject {subject_code}."
                ) from exc
            expected_keys.add((subject_code, observation_spec["source_subject_label"]))
            observation_row, observation_created = _append_observation(
                source=source,
                subject=subject,
                spec=observation_spec,
            )
            stats["observations_created" if observation_created else "observations_existing"] += 1

            group_member_codes = observation_spec["group_member_codes"]
            is_grouped = (
                observation_spec["subject_scope"]
                == WeightageEvidenceObservation.SubjectScope.GROUPED_SUBJECTS
            )
            if is_grouped != bool(group_member_codes) or (
                is_grouped and subject_code not in group_member_codes
            ):
                raise CommandError(
                    f"Grouped membership manifest is incomplete for {source.source_key} / "
                    f"{observation_spec['source_subject_label']}."
                )
            expected_member_codes: set[str] = set()
            for member_code in group_member_codes:
                try:
                    member_subject = subjects[member_code]
                except KeyError as exc:
                    raise CommandError(
                        f"Grouped evidence {source.source_key} references a subject outside "
                        f"the exact profile: {member_code}."
                    ) from exc
                role = (
                    WeightageEvidenceGroupMembership.Role.ANCHOR
                    if member_code == subject_code
                    else WeightageEvidenceGroupMembership.Role.ALLIED
                )
                _membership, membership_created = _append_group_membership(
                    observation=observation_row,
                    subject=member_subject,
                    role=role,
                )
                stats["memberships_created" if membership_created else "memberships_existing"] += 1
                expected_member_codes.add(member_code)

            existing_member_codes = set(
                observation_row.subject_memberships.values_list("subject__code", flat=True)
            )
            unexpected_members = existing_member_codes - expected_member_codes
            if unexpected_members:
                raise CommandError(
                    f"Grouped membership drift for {source.source_key} / "
                    f"{observation_row.source_subject_label}: unexpected immutable member(s) "
                    f"{sorted(unexpected_members)}; append a new source version."
                )

        existing_keys = set(
            source.observations.values_list("subject__code", "source_subject_label")
        )
        unexpected = existing_keys - expected_keys
        if unexpected:
            raise CommandError(
                f"Weightage evidence drift for {source.source_key}: unexpected immutable "
                f"observation(s) {sorted(unexpected)}; append a new source version."
            )
    return stats
