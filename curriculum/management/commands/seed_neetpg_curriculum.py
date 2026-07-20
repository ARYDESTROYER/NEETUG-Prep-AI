from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from curriculum.models import (
    BlueprintSection,
    Concept,
    Domain,
    ExamBlueprint,
    ExamCycle,
    ExamFamily,
    ScoringPolicy,
    Subject,
    Topic,
    WeightageEntry,
    WeightageProfile,
)
from curriculum.weightage_evidence import seed_weightage_evidence

OFFICIAL_SOURCE_TITLE = "NBEMS NEET-PG 2026 Information Bulletin v2.1"
OFFICIAL_SOURCE_URL = "https://drive.google.com/file/d/1WmFcaFZhEAaRFrBBgTGUENX81cQwQkVT/view"
VERIFIED_AT = datetime(2026, 7, 13, 12, 0, tzinfo=ZoneInfo("Asia/Kolkata"))

ELIGIBILITY_SUMMARY = (
    "Eligibility is governed by NBEMS Bulletin v2.1 section 4. Indian graduates require a "
    "recognized MBBS degree or provisional certificate, permanent or provisional medical "
    "registration, and completion of the one-year internship by the published cutoff. Separate "
    "rules apply to foreign medical graduates and foreign nationals; always consult the current "
    "official bulletin before applying."
)

FORMAT_CAVEAT = (
    "Bulletin v2.1 clause 5.6 currently specifies five time-bound groups of 36 questions and "
    "42 minutes each, while reserving the right to vary the actual number of timed sections for "
    "question-count or operational-feasibility reasons. Recheck later NBEMS notices."
)

SUBJECT_ALLOCATIONS = (
    ("anatomy", "Anatomy", 7),
    ("physiology", "Physiology", 7),
    ("biochemistry", "Biochemistry", 7),
    ("pharmacology", "Pharmacology", 12),
    ("pathology", "Pathology", 13),
    ("microbiology", "Microbiology", 12),
    ("forensic-medicine", "Forensic Medicine and Toxicology", 5),
    ("community-medicine", "Community Medicine", 14),
    ("general-medicine", "General Medicine", 25),
    ("pediatrics", "Pediatrics", 6),
    ("psychiatry", "Psychiatry", 4),
    ("dermatology", "Dermatology", 4),
    ("general-surgery", "General Surgery", 20),
    ("ophthalmology", "Ophthalmology", 6),
    ("ent", "Otorhinolaryngology (ENT)", 6),
    ("obstetrics-gynaecology", "Obstetrics and Gynaecology", 18),
    ("orthopedics", "Orthopedics", 6),
    ("anaesthesiology", "Anaesthesiology", 4),
    ("radiodiagnosis", "Radiodiagnosis", 4),
)

# Internal navigation scaffold, not an official NBEMS weightage or syllabus partition. These
# domains make external candidate mapping explicit without inventing a topic/concept match.
DOMAIN_ALLOCATIONS: dict[str, tuple[tuple[str, str], ...]] = {
    "anatomy": (
        ("general-anatomy", "General Anatomy"),
        ("embryology", "Embryology"),
        ("histology", "Histology"),
    ),
    "physiology": (("general-physiology", "General Physiology"),),
    "biochemistry": (
        ("general-biochemistry", "General Biochemistry"),
        ("genetics", "Genetics"),
    ),
    "pharmacology": (("general-pharmacology", "General Pharmacology"),),
    "pathology": (
        ("cytology", "Cytology"),
        ("pathological-anatomy", "Pathological Anatomy"),
    ),
    "microbiology": (
        ("general-microbiology", "General Microbiology"),
        ("immunology", "Immunology"),
        ("parasitology", "Parasitology"),
    ),
    "forensic-medicine": (("forensic-medicine-toxicology", "Forensic Medicine and Toxicology"),),
    "community-medicine": (
        ("epidemiology", "Epidemiology"),
        ("occupational-medicine", "Occupational Medicine"),
    ),
    "general-medicine": (
        ("emergency-medicine", "Emergency Medicine"),
        ("cardiology", "Cardiology"),
        ("endocrinology-metabolism", "Endocrinology and Metabolism"),
        ("hematology", "Hematology"),
        ("hepato-gastroenterology", "Hepato-Gastroenterology"),
        ("infectious-diseases", "Infectious Diseases"),
        ("nephro-urology", "Nephro-Urology"),
        ("neurology", "Neurology"),
        ("pulmonology", "Pulmonology"),
        ("rheumatology", "Rheumatology"),
    ),
    "pediatrics": (("general-pediatrics", "General Pediatrics"),),
    "psychiatry": (("general-psychiatry", "General Psychiatry"),),
    "dermatology": (("general-dermatology", "General Dermatology"),),
    "general-surgery": (("general-surgery", "General Surgery"),),
    "ophthalmology": (("general-ophthalmology", "General Ophthalmology"),),
    "ent": (("otorhinolaryngology", "Otorhinolaryngology (ENT)"),),
    "obstetrics-gynaecology": (("gynaecology-obstetrics", "Gynaecology and Obstetrics"),),
    "orthopedics": (
        ("general-orthopedics", "General Orthopedics"),
        ("rehabilitation", "Rehabilitation"),
    ),
    "anaesthesiology": (("general-anaesthesiology", "General Anaesthesiology"),),
    "radiodiagnosis": (("general-radiodiagnosis", "General Radiodiagnosis"),),
}


def _exact_versioned_row(
    model,
    *,
    lookup: dict,
    expected: dict,
    create_overrides: dict | None = None,
):
    """Return an exact immutable version or create it without rewriting an existing row."""

    existing = model.objects.filter(**lookup).first()
    if existing is not None:
        mismatches = [
            field
            for field, expected_value in expected.items()
            if getattr(existing, field) != expected_value
        ]
        if mismatches:
            raise CommandError(
                f"Existing {model._meta.label} version differs in immutable fields: "
                f"{', '.join(sorted(mismatches))}. Create a new version instead of reseeding."
            )
        return existing, False

    create_values = {**expected, **(create_overrides or {})}
    try:
        return model.objects.create(**lookup, **create_values), True
    except ValidationError as exc:
        raise CommandError(
            f"Cannot append {model._meta.label} to a published curriculum aggregate; "
            "create a new parent version."
        ) from exc


class Command(BaseCommand):
    help = "Idempotently seed the versioned NEET-PG 2026 curriculum and exam blueprint."

    @transaction.atomic
    def handle(self, *args, **options):
        official_source = {
            "source_title": OFFICIAL_SOURCE_TITLE,
            "source_url": OFFICIAL_SOURCE_URL,
            "source_published_at": date(2026, 7, 1),
            "source_verified_at": VERIFIED_AT,
            "source_notes": (
                "Verified against NBEMS Bulletin v2.1 (published 1 July 2026), including "
                "eligibility section 4, scheme clause 5.6, and non-disclosure clauses 9.7-9.11. "
                "Re-verify the NBEMS notice board before relying on this record."
            ),
        }
        family, _ = ExamFamily.objects.update_or_create(
            code="neet-pg",
            version=1,
            defaults={
                "name": "National Eligibility cum Entrance Test - Postgraduate",
                "governing_body": "National Board of Examinations in Medical Sciences",
                "description": "Indian postgraduate medical entrance examination.",
                "is_current": True,
                **official_source,
            },
        )
        scoring, _ = _exact_versioned_row(
            ScoringPolicy,
            lookup={
                "exam_family": family,
                "code": "neet-pg-2026-standard",
                "version": 1,
            },
            expected={
                "name": "NEET-PG 2026 +4/-1/0",
                "marks_correct": Decimal("4.00"),
                "marks_incorrect": Decimal("-1.00"),
                "marks_unanswered": Decimal("0.00"),
                "is_current": True,
                "is_published": True,
                **official_source,
            },
            create_overrides={"is_published": False},
        )
        scoring.publish()
        cycle, _ = _exact_versioned_row(
            ExamCycle,
            lookup={"code": "neet-pg-2026", "version": 1},
            expected={
                "exam_family": family,
                "name": "NEET-PG 2026",
                "starts_at": datetime(2026, 8, 30, 9, 0, tzinfo=ZoneInfo("Asia/Kolkata")),
                "ends_at": datetime(2026, 8, 30, 12, 30, tzinfo=ZoneInfo("Asia/Kolkata")),
                "is_single_shift": True,
                "eligibility_summary": ELIGIBILITY_SUMMARY,
                "internship_completion_cutoff": date(2026, 9, 30),
                "status": ExamCycle.Status.SCHEDULED,
                "is_current": True,
                "is_published": True,
                **official_source,
            },
            create_overrides={"is_published": False},
        )
        cycle.publish()
        blueprint, _ = _exact_versioned_row(
            ExamBlueprint,
            lookup={
                "exam_cycle": cycle,
                "code": "neet-pg-2026-official",
                "version": 1,
            },
            expected={
                "scoring_policy": scoring,
                "name": "NEET-PG 2026 official format",
                "total_questions": 180,
                "duration_minutes": 210,
                "delivery_language": "English",
                "options_per_question": 4,
                "syllabus_basis": (
                    "Subject and knowledge areas taught under the graduate medical education "
                    "curriculum approved by the former Medical Council of India, with current "
                    "regulatory authority under the National Medical Commission."
                ),
                "section_count_may_vary": True,
                "format_caveat": FORMAT_CAVEAT,
                "is_current": True,
                "is_published": True,
                **official_source,
            },
            create_overrides={"is_published": False},
        )

        for position, letter in enumerate("ABCDE", start=1):
            _exact_versioned_row(
                BlueprintSection,
                lookup={
                    "blueprint": blueprint,
                    "code": f"section-{letter.lower()}",
                    "version": 1,
                },
                expected={
                    "name": f"Section {letter}",
                    "position": position,
                    "question_count": 36,
                    "duration_minutes": 42,
                    "is_time_locked": True,
                    "is_current": True,
                    **official_source,
                },
            )
        blueprint.publish()

        subjects: dict[str, Subject] = {}
        taxonomy_source = {
            "source_title": "Internal NEET-PG curriculum taxonomy scaffold",
            "source_verified_at": VERIFIED_AT,
            "source_notes": (
                "Initial navigation taxonomy only; medical teaching content requires sourced review."
            ),
        }
        for display_order, (code, name, _questions) in enumerate(SUBJECT_ALLOCATIONS, start=1):
            subject, _ = Subject.objects.update_or_create(
                exam_family=family,
                code=code,
                version=1,
                defaults={
                    "name": name,
                    "display_order": display_order,
                    "is_active": True,
                    "is_current": True,
                    **taxonomy_source,
                },
            )
            domain, _ = Domain.objects.update_or_create(
                subject=subject,
                code=f"{code}-foundations",
                version=1,
                defaults={
                    "name": f"{name} foundations",
                    "description": (
                        "Initial subject domain anchor; expand only with reviewed taxonomy."
                    ),
                    "display_order": 1,
                    "is_active": True,
                    "is_current": True,
                    **taxonomy_source,
                },
            )
            for domain_order, (domain_code, domain_name) in enumerate(
                DOMAIN_ALLOCATIONS[code], start=2
            ):
                detailed_domain, _ = Domain.objects.update_or_create(
                    subject=subject,
                    code=domain_code,
                    version=1,
                    defaults={
                        "name": domain_name,
                        "description": (
                            "Internal candidate-mapping domain; requires editorial taxonomy review."
                        ),
                        "display_order": domain_order,
                        "is_active": True,
                        "is_current": True,
                        **taxonomy_source,
                    },
                )
                anchor_topic, _ = Topic.objects.update_or_create(
                    subject=subject,
                    code=f"{domain_code}-review-anchor",
                    version=1,
                    defaults={
                        "domain": detailed_domain,
                        "name": f"{domain_name} review anchor",
                        "description": (
                            "Broad internal navigation anchor for human-reviewed domain-level "
                            "candidate mappings; it is not a claim of fine-grained topic coverage."
                        ),
                        "display_order": domain_order,
                        "is_active": True,
                        "is_current": True,
                        **taxonomy_source,
                    },
                )
                Concept.objects.update_or_create(
                    topic=anchor_topic,
                    code=f"{domain_code}-broad-review",
                    version=1,
                    defaults={
                        "name": f"Broad {domain_name} review",
                        "description": (
                            "Coarse human-review target for a source row known only at domain "
                            "level; replace with a sourced concept before fine-grained claims."
                        ),
                        "learning_objectives": [],
                        "display_order": 1,
                        "is_active": True,
                        "is_current": True,
                        **taxonomy_source,
                    },
                )
            topic, _ = Topic.objects.update_or_create(
                subject=subject,
                code=f"{code}-foundations",
                version=1,
                defaults={
                    "domain": domain,
                    "name": f"{name} foundations",
                    "description": "Initial taxonomy anchor; expand only with reviewed source material.",
                    "display_order": 1,
                    "is_active": True,
                    "is_current": True,
                    **taxonomy_source,
                },
            )
            Concept.objects.update_or_create(
                topic=topic,
                code=f"{code}-core-foundations",
                version=1,
                defaults={
                    "name": f"Core {name} foundations",
                    "description": "Initial diagnostic concept anchor pending detailed reviewed taxonomy.",
                    "learning_objectives": [],
                    "display_order": 1,
                    "is_active": True,
                    "is_current": True,
                    **taxonomy_source,
                },
            )
            subjects[code] = subject

        profile, _ = _exact_versioned_row(
            WeightageProfile,
            lookup={
                "blueprint": blueprint,
                "code": "neet-pg-2026-editorial-allocation-v1",
                "version": 1,
            },
            expected={
                "name": "LOW-CONFIDENCE EDITORIAL subject allocation (planning only)",
                "provenance": WeightageProfile.Provenance.EDITORIAL,
                "is_official": False,
                "confidence": WeightageProfile.Confidence.LOW,
                "methodology": (
                    "Editorial planning allocation constrained to the official 180-question total."
                ),
                "disclaimer": (
                    "NOT OFFICIAL: NBEMS does not publish current subject-wise weightage. "
                    "Use only as a low-confidence planning prior and update from learner evidence."
                ),
                "is_current": True,
                "is_published": True,
                "source_title": "Internal editorial estimate; no official NBEMS subject allocation",
                "source_verified_at": VERIFIED_AT,
                "source_notes": "Never present this profile as official or guaranteed weightage.",
            },
            create_overrides={"is_published": False},
        )
        for code, _name, questions in SUBJECT_ALLOCATIONS:
            _exact_versioned_row(
                WeightageEntry,
                lookup={
                    "profile": profile,
                    "subject": subjects[code],
                    "version": 1,
                },
                expected={
                    "expected_questions": questions,
                    "confidence": Decimal("0.35"),
                    "minimum_coverage_questions": max(1, min(3, questions // 3)),
                    "is_current": True,
                    "source_title": "Internal low-confidence editorial planning allocation",
                    "source_verified_at": VERIFIED_AT,
                    "source_notes": "Estimated allocation; not an official exam blueprint.",
                },
            )

        blueprint.validate_sections()
        profile.validate_entries()
        profile.publish()
        evidence_stats = seed_weightage_evidence(profile)
        self.stdout.write(
            self.style.SUCCESS(
                "Seeded NEET-PG 2026: 180 questions, 5 sections, 19 disciplines; "
                "weightage is LOW-CONFIDENCE EDITORIAL and NOT OFFICIAL. "
                f"Evidence ledger: {evidence_stats['sources_created']} source(s), "
                f"{evidence_stats['observations_created']} observation(s), "
                f"{evidence_stats['artifacts_created']} artifact receipt(s), and "
                f"{evidence_stats['memberships_created']} grouped membership(s) appended."
            )
        )
